"""Read-only, fail-closed Zenodo connection/integrity probe. No data ingestion.

Default: request the pinned public record and latest-version metadata.
--download: additionally verify all pinned files, in a disposable temp directory.
--metadata-file: inspect a previously supplied JSON response without network.
--verify-local: validate existing publisher files, without rewriting them.
Only the JSON diagnostic summary is emitted; no raw observations or API secrets.
"""
import argparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import http.client
import json
from pathlib import Path, PurePosixPath
import re
import socket
import tempfile
import time
import zipfile
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

from scripts.validators.validate_historical_archive import inspect_file
from scripts.validators.validate_sources import require, ValidationError

SOURCE_ID = "historical-integrated-24086446"
RECORD_ID = "25014052"
PARENT_ID = "24086446"
API = "https://zenodo.org/api/records/" + RECORD_ID
LATEST = API + "/versions/latest"
USER_AGENT = "MarMenorSurveillance/0.1 (https://github.com/villascaravaning/mar-menor-sources)"
METADATA_ACCEPT = "application/vnd.inveniordm.v1+json"
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_RETRY_WAIT = 60
MAX_ATTEMPTS = 3
TIMEOUT = 30
MAX_TRANSFER_SECONDS = 180
RETRY_CODES = {429, 500, 502, 503, 504}

class ProbeError(RuntimeError):
    """Sanitized, structured error; no remote response bodies or credentials."""
    def __init__(self, kind, status=None):
        self.kind, self.status = kind, status
        super().__init__(kind)

def public_zenodo_url(url):
    try:
        p = urlsplit(url)
        return (p.scheme == "https" and p.netloc == "zenodo.org" and not p.query
                and not p.fragment and p.path.startswith("/api/records/"))
    except (ValueError, TypeError, AttributeError):
        return False

class ZenodoRedirects(HTTPRedirectHandler):
    """Only allow HTTPS redirects to the same exact Zenodo API host."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not public_zenodo_url(newurl):
            raise ProbeError("redirect_outside_public_zenodo_api", code)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def delay_for(headers, attempt):
    value = headers.get("Retry-After") if headers else None
    if value:
        try:
            delay = int(value)
        except (ValueError, TypeError):
            try:
                delay = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
            except (TypeError, ValueError, OverflowError):
                delay = 2 ** attempt
        if delay > MAX_RETRY_WAIT:
            raise ProbeError("server_requested_longer_backoff")
        return max(0, delay)
    return 2 ** attempt

class Client:
    def __init__(self, opener=None, sleep=time.sleep, attempts=MAX_ATTEMPTS, timeout=TIMEOUT):
        self.opener = opener or build_opener(ZenodoRedirects())
        self.sleep, self.attempts, self.timeout = sleep, attempts, timeout

    def request(self, url, consumer, accept):
        if not public_zenodo_url(url):
            raise ProbeError("unexpected_api_url")
        for attempt in range(1, self.attempts + 1):
            try:
                req = Request(url, method="GET", headers={"User-Agent": USER_AGENT,
                              "Accept": accept, "Accept-Encoding": "identity"})
                with self.opener.open(req, timeout=self.timeout) as response:
                    if response.status != 200:
                        raise ProbeError("unexpected_http_status", response.status)
                    if not public_zenodo_url(response.geturl()):
                        raise ProbeError("unexpected_final_url")
                    return consumer(response), attempt
            except HTTPError as exc:
                code, headers = exc.code, exc.headers
                exc.close()
                if code not in RETRY_CODES or attempt == self.attempts:
                    raise ProbeError("http_error", code) from None
                self.sleep(delay_for(headers, attempt))
            except (URLError, TimeoutError, socket.timeout, ConnectionError, http.client.IncompleteRead) as exc:
                if attempt == self.attempts:
                    # Report reason category, not full exception text/URLs.
                    reason = getattr(exc, "reason", exc)
                    if isinstance(reason, socket.gaierror):
                        kind = "dns_resolution_failed"
                    elif isinstance(reason, (TimeoutError, socket.timeout)):
                        kind = "network_timeout"
                    else:
                        kind = "network_error"
                    raise ProbeError(kind) from None
                self.sleep(2 ** attempt)

    def json(self, url):
        def read_json(response):
            if response.headers.get_content_type() not in ("application/json", "application/vnd.inveniordm.v1+json"):
                raise ProbeError("unexpected_metadata_content_type")
            raw = response.read(MAX_JSON_BYTES+1)
            if len(raw) > MAX_JSON_BYTES:
                raise ProbeError("metadata_limit_exceeded")
            try:
                result = json.loads(raw)
            except (UnicodeError, json.JSONDecodeError):
                raise ProbeError("invalid_json_response") from None
            if not isinstance(result, dict):
                raise ProbeError("metadata_not_object")
            return result
        return self.request(url, read_json, METADATA_ACCEPT)

    def download(self, url, path, expected):
        def stream(response):
            length = response.headers.get("Content-Length")
            if length is not None and (not length.isdecimal() or int(length) != expected):
                raise ProbeError("unexpected_content_length")
            content_type = response.headers.get_content_type()
            if content_type in {"text/html", "application/json", "application/problem+json"}:
                raise ProbeError("unexpected_file_content_type")
            n = 0
            started = time.monotonic()
            # Each retry starts from zero; the file exists only in temporary storage.
            with path.open("wb") as file:
                while True:
                    if time.monotonic() - started > MAX_TRANSFER_SECONDS:
                        raise ProbeError("transfer_deadline_exceeded")
                    chunk = response.read(64 * 1024)
                    if not chunk:
                        break
                    n += len(chunk)
                    if n > expected:
                        raise ProbeError("file_size_limit_exceeded")
                    file.write(chunk)
            if n != expected:
                raise ProbeError("truncated_file")
            return n
        return self.request(url, stream, "*/*")

def pinned_inventory(root):
    register = json.loads((root / "data/kilderegister.json").read_text(encoding="utf-8"))
    rows = [s for s in register["sources"] if s["source_id"] == SOURCE_ID]
    require(len(rows) == 1, "unique pinned source required")
    s = rows[0]
    require(s["version_doi"] == "10.5281/zenodo." + RECORD_ID, "pinned DOI changed")
    require(s["concept_doi"] == "10.5281/zenodo." + PARENT_ID, "pinned concept changed")
    inventory = {f["name"]: f for f in s["source_file_inventory"]}
    require(len(inventory) == len(s["source_file_inventory"]) == 9, "pinned inventory changed")
    for name, f in inventory.items():
        require(PurePosixPath(name).name == name and not any(c in name for c in ("\\",":","\x00")), "unsafe pinned name")
        require(type(f.get("size")) is int and 0 < f["size"] <= 100*1024*1024, "invalid file size limit")
        require(bool(re.fullmatch(r"[a-f0-9]{32}", f.get("md5",""))), "invalid MD5")
        require(bool(re.fullmatch(r"[a-f0-9]{64}", f.get("sha256",""))), "missing reviewed SHA-256")
    return inventory

def check_identity(record, *, pinned=False):
    require(isinstance(record, dict), "record must be an object")
    rid = str(record.get("id",""))
    require(re.fullmatch(r"[0-9]+",rid) is not None, "invalid record ID")
    require(str(record["parent"]["id"]) == PARENT_ID, "wrong concept record")
    require(record["pids"]["doi"]["identifier"] == "10.5281/zenodo." + rid, "version DOI mismatch")
    require(record["parent"]["pids"]["doi"]["identifier"] == "10.5281/zenodo." + PARENT_ID, "concept DOI mismatch")
    require(record.get("is_published") is True and record.get("is_draft") is False, "record is not published")
    version = record["versions"]["index"]
    require(type(version) is int and version >= 1, "invalid version index")
    if pinned:
        require(rid == RECORD_ID and version == 4, "unexpected pinned version")
    return rid, version

def check_metadata(record, inventory):
    rid, version = check_identity(record, pinned=True)
    access = record["access"]
    require(access.get("record") == "public" and access.get("files") == "public"
            and access.get("embargo",{}).get("active") is False, "not unrestricted public data")
    rights = record["metadata"]["rights"]
    require({x["id"] for x in rights} == {"cc-by-4.0"}, "license metadata differs from approved reference")
    entries = record["files"]["entries"]
    require(isinstance(entries, dict) and set(entries) == set(inventory), "file inventory has changed")
    require(record["links"]["latest"] == LATEST, "latest-version link differs")
    urls = {}
    for name, expected in inventory.items():
        item = entries[name]
        require(item["key"] == name, "file key mismatch")
        require(item["access"]["hidden"] is False, "file is hidden")
        require(type(item["size"]) is int and item["size"] == expected["size"], "file size changed")
        require(item["checksum"] == "md5:" + expected["md5"], "publisher checksum changed")
        url = item["links"]["content"]
        require(url == API + "/files/" + quote(name,safe="") + "/content", "unexpected download URL")
        require(public_zenodo_url(url), "download URL not permitted")
        urls[name] = url
    return {"record_id":rid,"version_index":version,"license":"CC BY 4.0",
            "expected_file_count":len(urls),"expected_bytes":sum(x["size"] for x in inventory.values())}, urls

def check_latest(record):
    rid, version = check_identity(record)
    require(record["versions"].get("is_latest") is True, "latest result is not marked latest")
    require(version >= 4, "latest result predates pinned version")
    if rid == RECORD_ID:
        require(version == 4, "latest version index conflicts with pinned record")
    else:
        require(version > 4, "new record ID without newer version index")
    return {"record_id":rid,"version_index":version,"new_version_requires_review":rid != RECORD_ID}

def verify(path, expected):
    result = inspect_file(path, expected)
    require(result["sha256"] == expected["sha256"], "reviewed SHA-256 mismatch")
    return {"name":expected["name"],"bytes":expected["size"],"publisher_md5_match":True,
            "reviewed_sha256_match":True,"integrity_status":result["status"],
            "netcdf_candidates":len(result.get("netcdf_candidates",[]))}

def error_info(exc):
    if isinstance(exc, ProbeError):
        return {"error":exc.kind,"http_status":exc.status}
    if isinstance(exc, ValidationError):
        # require() messages are explicit checks, not untrusted response bodies.
        return {"error":"validation_failed","detail":str(exc)}
    if isinstance(exc, KeyError):
        return {"error":"unexpected_metadata_schema","missing_field":str(exc.args[0])}
    return {"error":type(exc).__name__}

def probe(inventory, client, *, snapshot=None, download=False, local=None):
    report = {"scope":"Read-only test; no ingestion, publication or dataset approval",
              "source_id":SOURCE_ID,"pinned_record_id":RECORD_ID,"concept_record_id":PARENT_ID,
              "mode":"offline_snapshot" if snapshot is not None else "live_api",
              "files":[],"production_approved":False,"live_file_download_verified":False}
    phase = "record_metadata"
    try:
        if snapshot is None:
            record, attempts = client.json(API)
            report["record_http_attempts"] = attempts
        else:
            record = snapshot
        info, urls = check_metadata(record, inventory)
        report["metadata"] = {"status":"matched_pinned_inventory",**info}
        if snapshot is None:
            phase = "latest_version"
            latest, attempts = client.json(LATEST)
            report["latest_http_attempts"] = attempts
            report["latest"] = check_latest(latest)
            if report["latest"]["new_version_requires_review"]:
                report["status"] = "new_version_review_required"
                return report
        else:
            report["latest"] = {"status":"not_live_checked"}
        phase = "file_integrity"
        if download and snapshot is not None:
            raise ProbeError("download_requires_live_metadata")
        if download or local is not None:
            # Raw downloads only in OS temporary storage; cleanup on ordinary completion/failure.
            with tempfile.TemporaryDirectory(prefix="zenodo-probe-") as directory:
                temp = Path(directory)
                for name, expected in inventory.items():
                    result = None
                    if local is not None:
                        local_path = local / name
                        if local_path.is_file():
                            try:
                                result = {**verify(local_path,expected),"origin":"existing_local_file"}
                            except (OSError,ValueError,RuntimeError,zipfile.BadZipFile) as exc:
                                if not download:
                                    result = {"name":name,**error_info(exc)}
                    if result is None and download:
                        try:
                            path = temp / name
                            _, attempts = client.download(urls[name], path, expected["size"])
                            result = {**verify(path,expected),"origin":"live_api_download","http_attempts":attempts}
                        except (OSError,ValueError,RuntimeError,zipfile.BadZipFile) as exc:
                            result = {"name":name,**error_info(exc)}
                    if result is None:
                        result = {"name":name,"error":"local_file_missing"}
                    report["files"].append(result)
            if any("error" in row for row in report["files"]):
                report["status"] = "file_validation_failed"
            else:
                report["status"] = "file_integrity_passed"
                report["live_file_download_verified"] = all(row["origin"]=="live_api_download" for row in report["files"])
        else:
            report["status"] = "metadata_only_passed"
    except (ProbeError, ValidationError, KeyError, TypeError, AttributeError, OSError, ValueError) as exc:
        report.update(status="blocked",phase=phase,**error_info(exc))
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata-file", type=Path, help="offline publisher JSON snapshot, no network")
    parser.add_argument("--download", action="store_true", help="explicit live download test, temporary files only")
    parser.add_argument("--verify-local", type=Path, help="verify/reuse already retrieved originals")
    args = parser.parse_args()
    if args.metadata_file and args.download:
        parser.error("--download requires live metadata")
    root = Path(__file__).resolve().parents[2]
    inventory = pinned_inventory(root)
    snapshot = None
    if args.metadata_file:
        if args.metadata_file.stat().st_size > MAX_JSON_BYTES:
            parser.error("metadata file exceeds size limit")
        snapshot = json.loads(args.metadata_file.read_text(encoding="utf-8"))
    report = probe(inventory, Client(), snapshot=snapshot, download=args.download, local=args.verify_local)
    print(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False))
    return 0 if report["status"] in {"file_integrity_passed","metadata_only_passed"} else 1

if __name__ == "__main__":
    raise SystemExit(main())
