"""Generate the public metadata-only Mar Menor source index. Offline, fail closed."""
import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from scripts.validators.validate_sources import validate_repository

FIELDS = ("source_id", "category", "name", "institution", "source_url",
          "resource_type", "access_type", "approval_status")
CATEGORIES = {"regional_monitoring", "historical_science", "restoration", "hydrology",
              "legislation", "agriculture", "meteorology", "satellite_marine",
              "biodiversity", "research", "economy_funding"}
STATUSES = {"approved", "conditional", "pending", "link_only"}
REFERENCE_IDS = {"boe-api", "crossref-works", "datacite-metadata"}
RESOURCE_TYPES = {"collection", "dataset", "document", "portal", "service"}
SECRET_QUERY = {"token", "access_token", "apikey", "api_key", "key", "secret",
                "password", "signature", "sig", "authorization", "auth"}
REPOSITORY = "https://github.com/villascaravaning/mar-menor-sources"


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def safe_url(value):
    parsed = urlsplit(value)
    return (parsed.scheme == "https" and bool(parsed.hostname)
            and parsed.username is None and parsed.password is None
            and parsed.port in (None, 443) and not any(ch.isspace() for ch in value)
            and not any(k.lower() in SECRET_QUERY for k, _ in parse_qsl(parsed.query)))


def build(root):
    root = Path(root)
    validate_repository(root)
    raw = (root / "data/kilderegister.json").read_bytes()
    register = json.loads(raw)
    require(register["schema_version"] == 1, "unsupported source register schema")
    require(len(register["sources"]) == 106, "source count requires re-review")
    require({s["category"] for s in register["sources"]} == CATEGORIES, "category mismatch")
    rows = []
    for source in register["sources"]:
        row = {field: source[field] for field in FIELDS}
        require(all(isinstance(v, str) and 0 < len(v) <= 512 and
                    v.strip() == v and not any(ord(ch) < 32 for ch in v)
                    for v in row.values()), "invalid visible field")
        require(re.fullmatch(r"[a-z0-9][a-z0-9-]*", row["source_id"]), "invalid source id")
        require(safe_url(row["source_url"]), "unsafe source URL")
        require(row["resource_type"] in RESOURCE_TYPES and row["approval_status"] in STATUSES,
                "unexpected source type or status")
        if row["approval_status"] == "approved":
            ev = source.get("validation_evidence", {})
            require(row["source_id"] in REFERENCE_IDS and
                    ev.get("approval_scope_type") == "manual_reference_snapshot" and
                    ev.get("display_mode") == "reference_only" and
                    ev.get("scheduled_collection_allowed") is False and
                    ev.get("production_runtime_verified") is False,
                    "new product approval requires a separate release review")
        rows.append(row)
    require(len({s["source_id"] for s in rows}) == len(rows), "duplicate source id")
    reviewed = max(date.fromisoformat(s["reviewed_on"]) for s in register["sources"]).isoformat()
    revision = hashlib.sha1(f"blob {len(raw)}\x00".encode() + raw).hexdigest()
    from scripts.processors.build_environmental_release import release_count
    approved_product_count = release_count(root, register, revision)
    result = {
        "schema_version": 1,
        "registry_kind": "reconstructed",
        "repository": REPOSITORY,
        "snapshot": reviewed,
        "source_registry_blob_sha": revision,
        "approved_environmental_products": approved_product_count,
        "sources": rows,
    }
    return result


def encode(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--check", action="store_true", help="verify exact generated file, do not write")
    args = parser.parse_args()
    output = args.root / "data/portal/kilderegister.json"
    data = build(args.root)
    expected = encode(data).encode("utf-8")
    if args.check:
        require(output.read_bytes() == expected, "portal projection is stale or modified")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        tmp = output.with_suffix(".json.tmp")
        tmp.write_bytes(expected)
        tmp.replace(output)
    print("PASS:", len(data["sources"]), "reference entries,", dict(Counter(
        s["approval_status"] for s in data["sources"])), "; no measurement values")


if __name__ == "__main__":
    main()
