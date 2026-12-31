"""Small synthetic fixtures for arithmetic/control tests, never portal data."""
import unittest
from pathlib import Path
import tempfile
import numpy as np
from scripts.validators.audit_sat_corr_upstream import monthly_axis, monthly_station_means, compare, private_output, ROOT

class SatCorrTests(unittest.TestCase):
    def test_month_axis(self):
        self.assertEqual(monthly_axis(np.array([0,31*86400,59*86400])),["1970-01","1970-02","1970-03"])
    def test_month_gap_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):monthly_axis(np.array([0,59*86400]))
    def test_non_midnight_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):monthly_axis(np.array([3600]))
    def test_unequal_sample_counts_station_weight(self):
        m=monthly_station_means(["a","a","a"],np.array([[2.,10.],[4.,np.nan],[6.,np.nan]]))
        self.assertEqual(m["a"],(2,7.))
    def test_no_values_no_estimate(self):
        self.assertEqual(monthly_station_means(["a"],np.array([[np.nan,np.nan]]))["a"],(0,None))
    def test_partial_station_no_estimate(self):
        self.assertEqual(monthly_station_means(["a"],np.array([[2.,np.nan]]))["a"],(1,None))
    def test_missing_satellite_separate(self):
        r=compare(["a","b","c"],np.array([3.,np.nan,1.]),["a","b","c"],np.array([[1.,3.],[1.,2.],[1.,np.nan]]))
        self.assertEqual(r["numeric_pairs"],1)
        self.assertEqual(r["complete_station_months_satellite_missing"],1)
        self.assertEqual(r["shared_months_partial_station_presence"],1)
        self.assertEqual(r["mean_absolute_difference_mg_m3"],1.)
    def test_no_pairs_no_metrics(self):
        r=compare(["a"],np.array([3.]),["b"],np.array([[1.]]))
        self.assertEqual(r["numeric_pairs"],0);self.assertNotIn("pearson_r",r)
    def test_negative_not_implicitly_removed(self):
        r=compare(["a"],np.array([3.]),["a"],np.array([[-1.,1.]]))
        self.assertEqual(r["negative_source_cells_in_shared_months"],1)
        self.assertEqual(r["mean_absolute_difference_mg_m3"],3.)
        self.assertTrue(r["comparison_is_not_independent_validation"])
    def test_repository_output_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):private_output(ROOT/"metadata"/"private.json")
    def test_existing_output_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"audit.json";p.touch()
            with self.assertRaises((ValueError,RuntimeError)):private_output(p)
    def test_duplicate_satellite_months_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):compare(["a","a"],np.array([1.,2.]),["a"],np.array([[2.]]))

if __name__=="__main__":unittest.main()
