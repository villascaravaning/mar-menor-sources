"""Synthetic gate tests and real diagnostic evidence checks."""
import json
from pathlib import Path
import unittest
import numpy as np
from scripts.validators.audit_smlg_upstream import normalize,keyed
from scripts.validators.validate_sources import ValidationError
ROOT=Path(__file__).resolve().parents[1]
class SmartlagoonTests(unittest.TestCase):
    def test_station_first(self):
        x=np.arange(6).reshape(1,3,2)
        np.testing.assert_array_equal(normalize(x,["station","time","depth"],(1,3)),x[0])
    def test_station_last(self):
        x=np.arange(6).reshape(3,2,1)
        np.testing.assert_array_equal(normalize(x,["time","depth","station"],(1,3)),x[:,:,0])
    def test_reject_multi_station(self):
        with self.assertRaises(ValidationError):normalize(np.zeros((2,3)),["station","time"],())
    def test_keyed_omitted_missing(self):
        y=np.array([[1.],[np.nan],[3.]])
        self.assertTrue(keyed(y[[0,2]],[1,3],y,[1,2,3])["keyed_match_pass"])
    def test_reject_omitted_numeric(self):
        y=np.array([[1.],[2.],[3.]])
        self.assertFalse(keyed(y[[0,2]],[1,3],y,[1,2,3])["keyed_match_pass"])
    def test_no_time_shift(self):
        with self.assertRaises(ValidationError):keyed(np.ones((1,1)),[2],np.ones((1,1)),[1])
    def test_sorted_not_keyed(self):
        y=np.array([[1.,2.],[3.,4.]])
        r=keyed(y[::-1],[1,2],y,[1,2])
        self.assertEqual(r["sorted_numeric_multiset_matches"],4)
        self.assertFalse(r["keyed_match_pass"])
    def test_manifest(self):
        a=json.loads((ROOT/"metadata/smlg-upstream-audit.json").read_text())
        self.assertEqual((a["member_count"],a["keyed_pass_count"],a["quarantined_count"],a["unresolved_count"]),(18,12,3,3))
        self.assertFalse(a["production_approved"])
        for k,n in (("COND",3),("COND_25C",5)):
            self.assertEqual(a["members"][k]["strict_matches"],n)
            self.assertEqual(a["members"][k]["original_private_summary_counts"]["monthly_records"],56)
            self.assertTrue(a["members"][k]["decision"].startswith("quarantine"))
        for k in ("SAL_V2","CND_TEMP_SW_V2","THM_TEMP_SW_V2"):
            self.assertEqual(a["members"][k]["common_qc_workbook_timestamp_labels"],0)
    def test_gate(self):
        a=json.loads((ROOT/"metadata/final-readiness-audit.json").read_text())
        self.assertEqual({p["product_id"] for p in a["candidate_review"]["products"] if p["display_mode"]=="quarantined_original_required"},
                         {"oxygen_saturation","conductivity","conductivity_normalized_25C"})
        self.assertEqual(a["display_policy"]["approved_measurement_products"],[])
