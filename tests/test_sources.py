import copy
import unittest
from pathlib import Path

from scripts.validators.validate_sources import (ValidationError, validate, validate_repository,
                                                REQUIRED_EVIDENCE_CHECKS)


class SourceTests(unittest.TestCase):
    def setUp(self):
        # Synthetic fixtures test the gate; never part of the project's data.
        self.s = dict(source_id="test", category="regional_monitoring", name="Test only",
                      institution="Test", source_url="https://example.invalid", resource_type="dataset",
                      access_type="CSV", geographic_scope="Test area", technical_status="pending",
                      approval_status="pending", reviewed_on="2026-12-29", api_url=None,
                      license=None, license_url=None, attribution=None, automated_access=None,
                      redistribution=None, modification=None, payload_checked_on=None)
        self.l = {k: self.s[k] for k in ("source_id", "license", "license_url", "attribution",
                   "automated_access", "redistribution", "modification", "reviewed_on")}
        self.l["status"] = "pending"
        self.d = {k: self.s[k] for k in ("source_id", "category", "approval_status",
                  "technical_status", "source_url", "api_url", "payload_checked_on")}
        self.d["blockers"] = ["TEST"]

    def test_empty(self):
        self.assertEqual(validate([]), 0)

    def test_valid_pending(self):
        self.assertEqual(validate([self.s], [self.l], [self.d]), 1)

    def test_unlicensed(self):
        self.s["approval_status"] = "approved"
        with self.assertRaises(ValidationError):
            validate([self.s])

    def test_duplicate(self):
        with self.assertRaises(ValidationError):
            validate([self.s, self.s])

    def test_missing_manifest(self):
        with self.assertRaises(ValidationError):
            validate([self.s], [], [self.d])

    def test_invalid_parent(self):
        self.s["parent_source_id"] = "unknown"
        with self.assertRaises(ValidationError):
            validate([self.s])

    def test_cycle(self):
        other = dict(self.s, source_id="other", parent_source_id="test")
        self.s["parent_source_id"] = "other"
        with self.assertRaises(ValidationError):
            validate([self.s, other])

    def test_invalid_status(self):
        self.s["approval_status"] = "approve"
        with self.assertRaises(ValidationError):
            validate([self.s])

    def test_license_mismatch(self):
        self.l["modification"] = True
        with self.assertRaises(ValidationError):
            validate([self.s], [self.l], [self.d])

    def test_no_blocker_for_pending(self):
        self.d["blockers"] = []
        with self.assertRaises(ValidationError):
            validate([self.s], [self.l], [self.d])

    def test_approval_without_evidence(self):
        self.s.update(approval_status="approved", technical_status="payload_validated",
                      data_kind="observation", last_verified="2026-12-29",
                      coverage_start="2026-01-01", coverage_end="2026-12-20",
                      payload_checked_on="2026-12-29", license="Test License",
                      license_url="https://example.invalid/license", api_url="https://example.invalid/data",
                      attribution="Test", personal_data="checked", units="m",
                      automated_access=True, redistribution=True, modification=True)
        for k in self.l:
            if k in self.s:
                self.l[k] = self.s[k]
        self.l["status"] = "approved"
        self.d.update(approval_status="approved", technical_status="payload_validated",
                      api_url=self.s["api_url"], payload_checked_on=self.s["payload_checked_on"], blockers=[])
        with self.assertRaises(ValidationError):
            validate([self.s], [self.l], [self.d])
        # Hypothetical complete fixture tests mechanics, not provider evidence.
        e = dict(payload_url=self.s["api_url"], sha256="a"*64, payload_bytes=123,
                 record_count=1, approved_scope="Test only", quality_policy="Test only",
                 display_mode="historical_only",
                 checks={k: {"status": "passed", "reference": "fixture",
                             "checked_on": "2026-12-29"} for k in REQUIRED_EVIDENCE_CHECKS})
        self.s["validation_evidence"] = e
        self.d["validation_evidence"] = copy.deepcopy(e)
        self.assertEqual(validate([self.s], [self.l], [self.d]), 1)
        e["display_mode"] = "current_eligible"
        e["max_age_days"] = 1
        self.d["validation_evidence"] = copy.deepcopy(e)
        with self.assertRaises(ValidationError):
            validate([self.s], [self.l], [self.d])

    def test_repository(self):
        self.assertGreater(validate_repository(Path(__file__).resolve().parents[1]), 0)
