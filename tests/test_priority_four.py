"""Numerical and gate tests, synthetic fixtures only; read real diagnostic counts."""
import json
import unittest
from datetime import datetime
from pathlib import Path
import numpy as np
from scripts.validators.audit_priority_four import compare, summarize, time_seconds, git_blob, code_axis
from scripts.validators.validate_sources import ValidationError
ROOT=Path(__file__).resolve().parents[1]
class PriorityFourTests(unittest.TestCase):
    def test_roundoff_time(self):
        sec,_=time_seconds([0.,1/24]);self.assertEqual(sec.tolist(),[0,3600])
    def test_reject_duplicate_time(self):
        with self.assertRaises(ValidationError):time_seconds([1,1])
    def test_nonintegral_seconds(self):
        with self.assertRaises(ValidationError):time_seconds([0,.1/86400])
    def test_compare_missing(self):
        x=np.array([[1.,np.nan]]);y=np.array([[1.,2.]])
        s=compare(x,y);self.assertEqual(s["common_numeric"],1);self.assertEqual(s["upstream_only_numeric"],1);self.assertFalse(s["missing_masks_exact"])
    def test_permutation_is_not_same_key(self):
        y=np.array([[1.,2.],[3.,np.nan],[5.,6.]])
        x=y.ravel(order="F").reshape(y.shape,order="C")
        self.assertNotEqual(compare(x,y)["strict_matches"],5)
        self.assertEqual(compare(x,y.ravel(order="F").reshape(y.shape,order="C"))["strict_matches"],5)
    def test_months_not_filled(self):
        r,s=summarize([datetime(2024,1,1),datetime(2024,3,1)],["a"],np.array([[2.],[3.]]))
        self.assertEqual([x["month"] for x in r],["2024-01","2024-03"]);self.assertEqual(s["input_samples"],2)
    def test_screen_does_not_remove(self):
        r,s=summarize([datetime(2024,1,1),datetime(2024,1,2)],["a"],np.array([[1.],[3.]]),limit=2)
        self.assertEqual(r[0]["sample_mean"],2);self.assertEqual(r[0]["above_screen_count"],1);self.assertEqual(s["above_screen_affected_month_records"],1)
    def test_git_hash(self):
        self.assertEqual(git_blob(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
    def test_real_gate(self):
        r=json.loads((ROOT/"metadata/priority-four-audit.json").read_text())
        self.assertFalse(r["production_approved"]);self.assertEqual(r["public_measurement_products_approved"],0)
        self.assertEqual(r["results"]["oxygen"]["strict_matches"],39712)
        sat=r["results"]["oxygen_saturation"]
        self.assertEqual(sat["strict_matches"],3);self.assertTrue(sat["decision"].startswith("quarantine"))
        self.assertEqual(sat["column_major_to_row_major_hypothesis"]["strict_matches"],39712)
        self.assertEqual(sat["monthly_records"],61)
    def test_quarantine_in_consolidated_audit(self):
        r=json.loads((ROOT/"metadata/final-readiness-audit.json").read_text())
        p=next(x for x in r["candidate_review"]["products"] if x["product_id"]=="oxygen_saturation")
        self.assertEqual(p["display_mode"],"quarantined_original_required")
        self.assertEqual(r["display_policy"]["approved_measurement_products"],[])
