import copy
import json
import unittest
from pathlib import Path
from scripts.processors.build_manual_references import build, project, PINS
from scripts.processors.build_portal_feed import encode
ROOT = Path(__file__).resolve().parents[1]

class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.register = json.loads((ROOT/"data/kilderegister.json").read_text())
        self.audit = json.loads((ROOT/"metadata/conditional-source-live-audit.json").read_text())
        self.rev = json.loads((ROOT/"data/portal/kilderegister.json").read_text())["source_registry_blob_sha"]
    def project(self):
        return project(self.register, self.audit, self.rev)
    def test_exact_projection(self):
        data = build(ROOT)
        self.assertEqual(len(data["references"]), 3)
        self.assertEqual((ROOT/"data/portal/manual_references.json").read_bytes(), encode(data).encode())
        for row in data["references"]:
            self.assertEqual(row["fields"], PINS[row["source_id"]][1])
    def test_revoked_scope_hidden(self):
        next(s for s in self.register["sources"] if s["source_id"] == "boe-api")["approval_status"] = "conditional"
        self.assertNotIn("boe-api", [r["source_id"] for r in self.project()["references"]])
    def test_digest_change_rejected(self):
        next(s for s in self.audit["results"] if s["source_id"] == "boe-api")["transport"]["sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "audit identity"):
            self.project()
    def test_changed_date_rejected(self):
        next(s for s in self.audit["results"] if s["source_id"] == "crossref-works")["result"]["publication_month"] = "2025-12"
        with self.assertRaisesRegex(ValueError, "values changed"):
            self.project()
    def test_extra_field_rejected(self):
        next(s for s in self.register["sources"] if s["source_id"] == "datacite-metadata")["validation_evidence"]["allowed_fields"].append("abstract")
        with self.assertRaisesRegex(ValueError, "allowlist"):
            self.project()
    def test_extra_audit_payload_not_projected(self):
        next(s for s in self.audit["results"] if s["source_id"] == "datacite-metadata")["result"]["abstract"] = "not approved"
        self.assertNotIn("abstract", encode(self.project()))
    def test_duplicate_rejected(self):
        self.audit["results"].append(copy.deepcopy(next(s for s in self.audit["results"] if s["source_id"] == "crossref-works")))
        with self.assertRaisesRegex(ValueError, "missing or duplicate"):
            self.project()
