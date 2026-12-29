import json
from pathlib import Path

def validate(sources):
    ids = set()
    for s in sources:
        assert s["source_id"] not in ids, "Duplicate source ID"
        ids.add(s["source_id"])
        if s.get("approval_status") == "approved":
            for key in ("source_url", "license", "license_url", "last_verified", "attribution"):
                assert s.get(key), f"Missing {key}"
            for key in ("automated_access", "redistribution", "modification"):
                assert s.get(key) is True, f"Unconfirmed {key}"
    return len(ids)

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    print(validate(json.loads((root / "data/kilderegister.json").read_text())["sources"]))
