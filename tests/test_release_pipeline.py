"""Software fixtures only; no fabricated data in the released products."""
import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.processors.build_environmental_release import build, validate_product, CHECKS
from scripts.processors.build_lagoon_map import ARCHIVE_SHA, ATTRIBUTION, ID
from scripts.processors.build_portal_feed import encode
ROOT=Path(__file__).resolve().parents[1]

class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.approval={"product_id":"test-only","source_id":"historical-integrated-24086446",
                       "candidate_sha256":"a"*64,"approved_on":"2027-01-01",
                       "checks":{k:{"status":"passed","evidence":"TEST FIXTURE ONLY"} for k in CHECKS}}
        self.reg={"sources":[{"source_id":"historical-integrated-24086446","approval_status":"conditional"}]}
        self.product={"product_id":"test-only","source_id":"historical-integrated-24086446",
                      "parameter":"oxygen","unit":"mg/L","station_id":"test-only","station_name":"TEST ONLY",
                      "depth_m":1,"longitude":0,"latitude":0,"source_url":"https://example.invalid",
                      "source_version":"TEST","source_sha256":"b"*64,"license_url":"https://example.invalid/license",
                      "attribution":"TEST","reviewed_on":"2027-01-01","date_basis":"TEST",
                      "method":"TEST","resolution":"day","start":"2026-01-01","end":"2026-01-03",
                      "points":[{"date":"2026-01-01","value":1,"count":1},
                                {"date":"2026-01-02","value":None,"count":0},
                                {"date":"2026-01-03","value":0,"count":1}]}
    def test_actual_release_empty_exact(self):
        actual=build(ROOT,ROOT/"no-candidates-present")
        self.assertEqual(actual["products"],[])
        self.assertEqual(encode(actual),(ROOT/"data/portal/environmental_release.json").read_text())
    def test_missing_period_must_be_explicit(self):
        validate_product(self.product,self.approval,self.reg)
        self.product["points"].pop(1)
        with self.assertRaisesRegex(ValueError,"omitted"):
            validate_product(self.product,self.approval,self.reg)
    def test_failed_or_missing_evidence(self):
        self.approval["checks"]["quality_missingness"]["status"]="pending"
        with self.assertRaisesRegex(ValueError,"not passed"):
            validate_product(self.product,self.approval,self.reg)
    def test_pending_source_or_unknown_unit_rejected(self):
        self.reg["sources"][0]["approval_status"]="pending"
        with self.assertRaisesRegex(ValueError,"source not reviewed"):
            validate_product(self.product,self.approval,self.reg)
        self.reg["sources"][0]["approval_status"]="conditional"
        self.product["unit"]="%"
        with self.assertRaisesRegex(ValueError,"unit"):
            validate_product(self.product,self.approval,self.reg)
    def test_no_missing_zero_substitution(self):
        self.product["points"][1]["value"]=0
        with self.assertRaisesRegex(ValueError,"value/count"):
            validate_product(self.product,self.approval,self.reg)
    def test_duplicate_rejected(self):
        self.product["points"][2]["date"]="2026-01-02"
        with self.assertRaisesRegex(ValueError,"duplicate"):
            validate_product(self.product,self.approval,self.reg)
    def test_map_reference_is_exact_official_scope(self):
        m=json.loads((ROOT/"data/portal/lagoon_map.json").read_text())
        self.assertEqual(m["id"],ID)
        self.assertEqual(m["source_archive_sha256"],ARCHIVE_SHA)
        self.assertEqual(m["attribution"],ATTRIBUTION)
        self.assertEqual(m["official_area_km2"],135.128)
        self.assertEqual(m["geometry"]["type"],"MultiPolygon")
        self.assertEqual(m["version"],"2023-09-25")
if __name__=="__main__":unittest.main()
