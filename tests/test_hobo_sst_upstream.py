"""Synthetic fixtures only, not environmental observations."""
import unittest
import numpy as np
from scripts.validators.audit_hobo_sst_upstream import dates, coverage, diagnostics, compare_by_label, read_scalar

class HoboSstTests(unittest.TestCase):
    def test_day_axis(self):
        self.assertEqual(dates(np.array([0,86400,172800])),["1970-01-01","1970-01-02","1970-01-03"])
    def test_noncontiguous_days_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):dates(np.array([0,172800]))
    def test_not_midnight_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):dates(np.array([3600,90000]))
    def test_missing_runs(self):
        r=coverage(["2000-02-01","2000-02-02","2000-02-03","2000-02-04"],np.array([False,False,True,False]))
        self.assertEqual(r["longest_missing_run_days"],2)
        self.assertEqual(r["partial_axis_boundary_months"],1)
        self.assertEqual(r["days_with_finite_values"],1)
    def test_leap_month_coverage(self):
        labels=[f"2000-02-{d:02}" for d in range(1,30)]
        r=coverage(labels,np.ones(29,dtype=bool))
        self.assertEqual(r["full_months_with_all_finite_days"],1)
    def test_diagnostics_no_pairs(self):
        self.assertEqual(diagnostics(np.array([]),np.array([])),{"numeric_pairs":0})
    def test_known_arithmetic(self):
        r=diagnostics(np.array([1.,2.,3.]),np.array([2.,2.,2.]))
        self.assertEqual(r["strict_numeric_matches"],1)
        self.assertEqual(r["sst_minus_logger_mean_difference_degC"],0)
        self.assertAlmostEqual(r["root_mean_square_difference_degC"],np.sqrt(2/3),places=6)
        self.assertIsNone(r["pearson_r"])
    def test_shared_missing_and_axis_absent_distinct(self):
        r=compare_by_label(np.array([0,86400,172800]),np.array([1.,np.nan,3.]),np.array([86400,172800,259200]),np.array([2.,4.,6.]))
        self.assertEqual(r["shared_date_labels"],2)
        self.assertEqual(r["numeric_pairs"],1)
        self.assertEqual(r["logger_missing_satellite_finite"],1)
        self.assertEqual(r["logger_finite_labels_outside_satellite_axis"],1)
        self.assertFalse(r["independent_validation"])
    def test_no_overlap_no_fit(self):
        r=compare_by_label(np.array([0]),np.array([1.]),np.array([86400]),np.array([2.]))
        self.assertEqual(r["numeric_pairs"],0);self.assertFalse(r["calibration_reproduced"])
    def test_duplicate_day_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):
            compare_by_label(np.array([0,0]),np.array([1.,2.]),np.array([0]),np.array([1.]))
    def test_non_scalar_is_not_fixed_deployment(self):
        with self.assertRaises((ValueError,RuntimeError)):
            read_scalar({"depth":{"dimensions":["time"],"shape":(1,),"attrs":{"units":"meters"},"data":np.array([1.])}},"depth","meters")

if __name__=="__main__":unittest.main()
