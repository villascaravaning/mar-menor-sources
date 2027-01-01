"""Publish only the three previously approved manual factual references, not source payloads."""
import argparse
import json
from pathlib import Path
from scripts.processors.build_portal_feed import build as build_registry, encode, require

# Exact reviewed FIELDS and values, including the original payload digest.
# A changed date, link, field, identity, or approval needs renewed review.
PINS = {
    "boe-api": ("eceb65c2dc68ad35512ebe6489414d632451baab11967f00b6dab0c794b10794", {
        "identifier": "BOE-A-2022-16019", "number": "19/2022",
        "publication_date": "2022-10-03", "provider_metadata_updated": "2025-12-20T15:14:04Z",
        "source_link": "https://www.boe.es/buscar/doc.php?id=BOE-A-2022-16019"}),
    "crossref-works": ("2b52584073b8819f18ccba453ea9589e1913b6de69d43a0c4870d21ebabec3ab", {
        "doi": "10.1016/j.marpolbul.2025.118347", "publication_month": "2025-11",
        "type": "journal-article", "source_link": "https://doi.org/10.1016/j.marpolbul.2025.118347"}),
    "datacite-metadata": ("8b599f580f7b699afc2864a5159f77166ec4aff42f463968216d813eb06314f2", {
        "doi": "10.5281/zenodo.25014052", "publication_date": "2026-12-09",
        "type": "Dataset", "source_link": "https://doi.org/10.5281/zenodo.25014052"}),
}
REVIEW = "2026-12-30"

def project(register, audit, revision):
    require(audit["review_date"] == REVIEW, "manual audit revision changed")
    result = []
    for sid, (digest, expected) in PINS.items():
        rows = [s for s in register["sources"] if s["source_id"] == sid]
        checks = [s for s in audit["results"] if s["source_id"] == sid]
        require(len(rows) == len(checks) == 1, "manual reference missing or duplicate")
        row, check = rows[0], checks[0]
        if row["approval_status"] != "approved":
            continue
        ev = row["validation_evidence"]
        require(ev["approval_scope_type"] == "manual_reference_snapshot" and
                ev["display_mode"] == "reference_only" and
                ev["scheduled_collection_allowed"] is False and
                ev["production_runtime_verified"] is False, "scope changed")
        require(set(ev["allowed_fields"]) == set(expected) and
                len(ev["allowed_fields"]) == len(expected), "field allowlist changed")
        require(check["status"] == "passed" and ev["sha256"] == digest and
                check["transport"]["sha256"] == digest and
                ev["payload_url"] == check["url"] and
                ev["record_count"] == check["result"]["record_count"] == 1 and
                check["result"]["explicit_lagoon_title_match"] is True and
                set(check["result"]["allowed_fields"]) == set(expected), "audit identity changed")
        actual = {k: (ev[k] if k == "source_link" else check["result"][k]) for k in expected}
        require(actual == expected, "reference values changed")
        result.append({"source_id": sid, "payload_sha256": digest,
                       "reviewed_on": REVIEW, "fields": actual})
    return {"schema_version": 1, "kind": "manual_reference_only",
            "source_registry_blob_sha": revision, "references": result}

def build(root):
    root = Path(root)
    registry = build_registry(root)
    require((root/"data/portal/kilderegister.json").read_bytes() == encode(registry).encode(),
            "public source register stale")
    return project(json.loads((root/"data/kilderegister.json").read_text()),
                   json.loads((root/"metadata/conditional-source-live-audit.json").read_text()),
                   registry["source_registry_blob_sha"])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = args.root/"data/portal/manual_references.json"
    data = build(args.root)
    raw = encode(data).encode()
    if args.check:
        require(output.read_bytes() == raw, "manual reference projection changed")
    else:
        tmp = output.with_suffix(".json.tmp")
        tmp.write_bytes(raw)
        tmp.replace(output)
    print("PASS:", len(data["references"]), "manual factual references; no environmental measurements")

if __name__ == "__main__":
    main()
