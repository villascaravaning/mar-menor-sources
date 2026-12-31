"""Synthetic parsing/overlap gate checks and real audit evidence."""
from datetime import datetime
import json
from pathlib import Path
import unittest
import numpy as np
from scripts.validators.audit_smlg_v2 import rows_by_time, overlap, val
from scripts.validators.validate_sources import ValidationError
ROOT=Path(__file__).resolve().parents[1]
class V2Tests(unittest.TestCase):
    def test_duplicates_and_malformed_entire_rows_excluded(self):
        rows=[["2024-01-01","1"],["2024-01-01","2"],["2024-01-02","3"],["\x00bad","4"],["2024-01-03"],[None,None]]
        d,s=rows_by_time(["TIMESTAMP","test"],rows)
        self.assertEqual(list(d),[datetime(2024,1,2)])
        self.assertEqual((s["ambiguous_time_labels"],s["rows_excluded_for_duplicate_labels"],s["malformed_rows"],s["blank_rows"]),(1,2,2,1))
    def test_no_time_shift(self):
        t=datetime(2024,1,1,0,10);r={datetime(2024,1,1):["2024-01-01",2.]}
        result,ix=overlap([t],np.array([[2.]]),["TIMESTAMP","test"],r,["test"])
        self.assertEqual(ix,[]);self.assertEqual(result["value_comparison"],"not_possible_no_exact_common_labels")
    def test_no_cross_sensor_match(self):
        t=datetime(2024,1,1)
        result,_=overlap([t],np.array([[5.]]),["TIMESTAMP","sensor"],{t:[t,5.]},[])
        self.assertEqual(result["exact_common_time_labels"],1)
        self.assertEqual(result["value_comparison"],"not_possible_missing_comparable_sensor_columns")
        self.assertNotIn("numerical_screen",result)
    def test_invalid_nonfinite(self):
        with self.assertRaises(ValidationError):val("inf")
    def test_label_match_not_approval(self):
        t=datetime(2024,1,1)
        result,_=overlap([t],np.array([[1.]]),["TIMESTAMP","test"],{t:[t,1.]},["test"])
        self.assertEqual(result["numerical_screen"]["strict_matches"],1)
        self.assertEqual(result["value_comparison"],"diagnostic_different_sampling_intervals_not_equivalent")
    def test_actual_evidence(self):
        a=json.loads((ROOT/"metadata/smlg-v2-audit.json").read_text())
        self.assertEqual((a["source_files_hash_verified"],a["total_bytes"]),(9,55949905))
        self.assertEqual(sum(p["numeric_cells"] for p in a["products"].values()),126298)
        self.assertEqual(sum(p["numeric_cells_after_article_end_date"] for p in a["products"].values()),6542)
        for p in a["products"].values():self.assertEqual(p["decision"],"unresolved_original_export_and_processing_required")
        self.assertFalse(a["production_approved"])
        self.assertEqual(a["public_measurement_products_approved"],0)
    def test_actual_logger_comparisons(self):
        a=json.loads((ROOT/"metadata/smlg-v2-audit.json").read_text())
        screens=[x["products"]["THM_TEMP_SW_V2"]["numerical_screen"] for x in a["upstream_exports"] if "numerical_screen" in x["products"]["THM_TEMP_SW_V2"]]
        self.assertEqual(sum(x["common_numeric"] for x in screens),56945)
        self.assertEqual(sum(x["strict_matches"] for x in screens),0)
        self.assertEqual(sum(x["malformed_rows"] for x in a["upstream_exports"]),3)
        self.assertFalse(any(x["sea_bird_salinity_column_found"] for x in a["upstream_exports"]))
    def test_public_measurement_gate(self):
        a=json.loads((ROOT/"metadata/final-readiness-audit.json").read_text())
        self.assertEqual(a["display_policy"]["historical_graphs"]["approved_series"],[])
        self.assertFalse(a["display_policy"]["automation_enabled"])
