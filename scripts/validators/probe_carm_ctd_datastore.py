"""One-off public CKAN metadata/data comparison; no measurements in the audit output."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

from scripts.validators.probe_priority_sources import fetch as fetch_upct, csv_summary
from scripts.validators.probe_zenodo_api import USER_AGENT, ProbeError
from scripts.validators.validate_sources import require, ValidationError

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://datosabiertos.regiondemurcia.es/admin/api/3/action/"
HOST = "datosabiertos.regiondemurcia.es"
PREFIX = "parametros-fisico-quimicos-biologicos-del-mar-menor-"
PARAMS = {"temperature": "temperatura", "salinity": "salinidad", "oxygen": "oxigeno",
          "turbidity": "turbidez", "transparency": "transparencia", "chlorophyll": "clorofila"}
COLS = ["Fecha", "Medias", "Desviaciones"]
LIMIT = 2 * 1024 * 1024
MAX_ROWS = 1000

def permitted(u):
    p = urlsplit(u)
    return p.scheme == "https" and p.netloc == HOST and p.path.startswith("/admin/api/3/action/") and not p.fragment

class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not permitted(newurl):
            raise ProbeError("redirect_outside_allowed_scope", code)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def fetch(action, **params):
    require(action in {"package_show", "datastore_search", "package_search"}, "unapproved CKAN action")
    url = BASE + action + "?" + urlencode(params)
    require(permitted(url), "unapproved URL")
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                                    "Accept-Encoding": "identity"}, method="GET")
    with build_opener(Redirect()).open(request, timeout=15) as f:
        require(f.status == 200 and permitted(f.geturl()), "unexpected CKAN transport")
        raw = f.read(LIMIT+1)
        require(0 < len(raw) <= LIMIT, "response limit or empty body")
        require(f.headers.get_content_type() == "application/json", "not a JSON response")
        data = json.loads(raw)
        require(data.get("success") is True and isinstance(data.get("result"), dict), "CKAN response not successful")
        return data["result"], {"url": url, "http_status": 200, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def package_meta(package, slug, expected_url):
    require(package.get("name") == slug and package.get("private") is False
            and package.get("state") == "active", "wrong/non-public package")
    resources = package.get("resources", [])
    matches = [r for r in resources if r.get("url") == expected_url]
    require(len(matches) == 1, "expected UPCT resource not found uniquely")
    r = matches[0]
    require(r.get("datastore_active") is True and isinstance(r.get("id"),str), "datastore not active")
    extras = {e["key"]: e.get("value") for e in package.get("extras",[]) if isinstance(e,dict) and "key" in e}
    return {"package_id": package.get("id"), "package_name": slug, "package_metadata_modified": package.get("metadata_modified"),
            "package_license_id": package.get("license_id"), "package_license_title": package.get("license_title"),
            "license_uri_extra": extras.get("licenseURI"),
            "declared_update_frequency": extras.get("frequency") or extras.get("Frequency"),
            "resource_id": r["id"], "resource_url": r["url"], "resource_last_modified": r.get("last_modified"),
            "resource_count": len(resources), "other_resource_count": len(resources)-1,
            "datastore_active": True}

def datastore_csv(result, resource_id):
    require(result.get("resource_id") == resource_id, "unexpected resource ID")
    fields = [f.get("id") for f in result.get("fields", [])]
    require(set(fields) == {"_id", *COLS} and len(fields) == 4, "unexpected datastore fields")
    total = result.get("total"); records = result.get("records")
    require(type(total) is int and 0 < total <= MAX_ROWS and isinstance(records, list)
            and len(records) == total, "partial, empty or oversized datastore result")
    require(result.get("total_was_estimated",False) is not True,"estimated total")
    ids = set(); out = io.StringIO(newline=""); w = csv.writer(out); w.writerow(COLS)
    for r in records:
        require(isinstance(r,dict) and set(r) == set(fields) and type(r["_id"]) is int and r["_id"] not in ids, "invalid record shape or duplicate ID")
        ids.add(r["_id"])
        require(all(isinstance(r[c],str) for c in COLS), "unexpected cell type")
        w.writerow([r[c] for c in COLS])
    return out.getvalue().encode("utf-8")

def numeric_multiset(body):
    """Compare exact decimal values and dates, preserving duplicate-row multiplicity."""
    summary = csv_summary(body)
    require(summary["invalid_rows"] == 0 and summary["missing_value_rows"] == 0, "data not fit for exact numeric comparison")
    reader = csv.reader(io.StringIO(body.decode("utf-8-sig"),newline="")); next(reader)
    return Counter((d,Decimal(v),Decimal(s)) for d,v,s in reader)

def compare_rows(ckan, upct):
    a,b = numeric_multiset(ckan),numeric_multiset(upct)
    return {"numeric_row_multisets_equal": a == b, "ckan_only_rows": sum((a-b).values()),
            "upct_only_rows": sum((b-a).values()), "method": "Exact date text and Decimal means/deviations; multiplicity preserved; order not required."}

def failure(e):
    if isinstance(e,HTTPError):
        code=e.code; e.close(); return {"reason":"http_error","http_status":code}
    if isinstance(e,ProbeError): return {"reason":e.kind,"http_status":e.status}
    if isinstance(e,(URLError,TimeoutError,ConnectionError)): return {"reason":"network_error_or_timeout"}
    return {"reason":"validation_failed","detail":type(e).__name__}

ERRORS = (HTTPError, ProbeError, URLError, TimeoutError, ConnectionError, OSError, ValidationError, ValueError, TypeError, KeyError)

def probe_one(param, slug, registered_url, prior):
    r = {"source_id":"upct-l4-"+param, "production_approved":False}
    try:
        p,transport = fetch("package_show",id=PREFIX+slug)
        meta=package_meta(p,PREFIX+slug,registered_url)
        r.update(package_transport=transport, package=meta)
        d,de=fetch("datastore_search",resource_id=meta["resource_id"],limit=MAX_ROWS)
        raw=datastore_csv(d,meta["resource_id"])
        r.update(datastore_transport=de,datastore_summary=csv_summary(raw))
        r["status"]="datastore_parsed"
    except ERRORS as e:
        r.update(status="blocked_or_unverified",failure=failure(e));return r
    try:
        u,ue=fetch_upct(registered_url,"text/csv")
        r.update(upct_transport=ue,upct_summary=csv_summary(u),
                 upct_sha_matches_prior=ue["sha256"]==prior["transport"]["sha256"])
        r["comparison"]=compare_rows(raw,u)
        r["status"]="compared"
    except ERRORS as e:
        r["comparison_failure"]=failure(e)
    return r

def catalogue_search():
    """Bounded catalogue search; report metadata only for relevant named datasets."""
    q='title:"Mar Menor"'
    try:
        r,e=fetch("package_search",q=q,rows=100)
        rows=r.get("results"); total=r.get("count")
        require(type(total) is int and isinstance(rows,list) and len(rows)<=100,"invalid search result")
        return {"transport":e,"query":q,"total_catalogue_matches":total,"returned":len(rows),
                "complete_result":len(rows)==total,
                "packages":[{"name":p.get("name"),"title":p.get("title"),
                             "metadata_modified":p.get("metadata_modified"),
                             "resource_count":len(p.get("resources",[]))}
                            for p in rows if isinstance(p,dict) and "mar menor" in str(p.get("title","")).lower()]}
    except ERRORS as exc:
        return {"failure":failure(exc)}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.parse_args()
    reg={s["source_id"]:s for s in json.loads((ROOT/"data/kilderegister.json").read_text())["sources"]}
    old={s["source_id"]:s for s in json.loads((ROOT/"metadata/priority-api-test-results.json").read_text())["results"]}
    results=[]
    # Sequential requests to avoid concurrent bulk load. No retries for CKAN.
    for p,s in PARAMS.items():
        sid="upct-l4-"+p
        results.append(probe_one(p,s,reg[sid]["api_url"],old[sid]))
    search=catalogue_search()
    print(json.dumps({"scope":"Manually executed bounded public CKAN API + registered UPCT CSV comparisons. No raw measurements returned in output. No automatic collection or production approval.",
                      "results":results,"catalogue_search":search,"production_approved":False},indent=2,ensure_ascii=False,allow_nan=False))

if __name__=="__main__":main()
