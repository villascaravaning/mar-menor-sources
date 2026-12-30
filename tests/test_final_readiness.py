"""Synthetic gate tests and real register/metadata consistency tests; no sample values published."""
import json
import math
import unittest
from pathlib import Path
from scripts.validators.audit_final_readiness import (inspect_records, month_range, month_key, select_period, source_queue, display_policy)
from scripts.validators.validate_sources import ValidationError

ROOT=Path(__file__).resolve().parents[1]

class FinalReadinessTests(unittest.TestCase):
    def row(self, month="2024-01", value=1, n=1, station="test"):
        return dict(month=month, value=value, count=n, site=station)
    def inspect(self, rows, **kw):
        return inspect_records(rows,["site"],"count","value",**kw)
    def test_calendar_range(self):
        self.assertEqual(list(month_range("2023-12","2024-02")),["2023-12","2024-01","2024-02"])
    def test_invalid_calendar(self):
        for date in ["2024-00","2024-13","2024-1","2024-01-01"]:
            with self.assertRaises((ValidationError,ValueError)):month_key(date)
    def test_reversed_period(self):
        with self.assertRaises(ValidationError):select_period([],"2024-02","2024-01")
    def test_period_only_existing_records(self):
        rows=[self.row("2024-01"),self.row("2024-03")]
        self.assertEqual(select_period(rows,"2024-02","2024-03"),rows[1:])
        self.assertEqual(select_period(rows,"2024-02","2024-02"),[])
        self.assertEqual(self.inspect(rows)["interior_absent_series_month_labels"],1)
    def test_multiple_series_not_duplicate(self):
        self.assertEqual(self.inspect([self.row(),self.row(station="another")])["series_count"],2)
    def test_duplicate_keys(self):
        with self.assertRaises(ValidationError):self.inspect([self.row(),self.row(value=2)])
    def test_nonfinite_or_non_numeric(self):
        for value in (float("nan"),float("inf"),"1",True,None):
            with self.assertRaises(ValidationError):self.inspect([self.row(value=value)])
    def test_invalid_counts(self):
        for n in (False,0,-1,None,1.2):
            with self.assertRaises(ValidationError):self.inspect([self.row(n=n)])
    def test_rain_leap_month(self):
        self.assertEqual(self.inspect([self.row("2024-02",n=29*24)],full_hour=True)["records"],1)
        with self.assertRaises(ValidationError):self.inspect([self.row("2024-02",n=28*24)],full_hour=True)
    def test_rain_reject_negative(self):
        with self.assertRaises(ValidationError):self.inspect([self.row("2024-02",value=-1,n=29*24)],full_hour=True)
    def test_no_extra_fields(self):
        with self.assertRaises(ValidationError):self.inspect([dict(self.row(),latitude=1)])
    def test_real_review_complete(self):
        q=source_queue(ROOT)
        self.assertEqual(q["source_count"],106)
        self.assertEqual(q["approval_counts"],{"approved":3,"conditional":31,"pending":35,"link_only":37})
        self.assertEqual(sum(q["priority_counts"].values()),106)
        d=display_policy(ROOT,q)
        self.assertEqual(len(d["approved_manual_reference_scopes"]),3)
        self.assertEqual(d["approved_measurement_products"],[])
        self.assertEqual(d["historical_graphs"]["approved_series"],[])
        self.assertFalse(d["automation_enabled"])
        self.assertFalse(d["website_published"])
        self.assertTrue(all(v=="not_verified" for v in d["current_dashboard"].values()))
    def test_committed_manifest_reproduces_queue_and_policy(self):
        saved=json.loads((ROOT/"metadata/final-readiness-audit.json").read_text())
        queue=source_queue(ROOT)
        self.assertEqual(saved["source_review"],queue)
        self.assertEqual(saved["display_policy"],display_policy(ROOT,queue))
        c=saved["candidate_review"]
        self.assertFalse(c["production_approved"])
        self.assertEqual(c["product_count"],13)
        self.assertEqual(c["records"],sum(p["records"] for p in c["products"]))
        self.assertEqual(c["input_cells"],sum(p["input_cells"] for p in c["products"]))
        self.assertTrue(all("records" in p and type(p["records"]) is int and "display_mode" in p for p in c["products"]))
