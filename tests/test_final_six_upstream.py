"""Synthetic code fixtures, not portal data or environmental observations."""
import tempfile
import unittest
from pathlib import Path
import numpy as np
from scripts.validators.audit_final_six_upstream import (decode_imida, canonical_profile,
    compare_profiles, shared_daily_labels, period_screen, daily_rain_screen, EPOCH)
from scripts.validators.audit_sat_corr_upstream import private_output, ROOT
from datetime import datetime

class FinalSixTests(unittest.TestCase):
    def test_string_axis_not_row_major_station(self):
        q={"dimensions":["name_strlen","station"],"shape":(3,2),"text_bytes":b"AB0012"}
        self.assertEqual(decode_imida(q),("A01","B02"))
    def test_duplicate_station_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):
            decode_imida({"dimensions":["name_strlen","station"],"shape":(2,2),"text_bytes":b"AA11"})
    def test_transpose_by_named_axes(self):
        a=np.arange(24).reshape(2,3,4)
        b=canonical_profile({"dimensions":["time","depth","station"],"data":a})
        self.assertEqual(b.shape,(4,2,3));self.assertEqual(b[3,1,2],a[1,2,3])
    def test_unknown_axes_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):
            canonical_profile({"dimensions":["time","depth","level"],"data":np.zeros((2,2,2))})
    def test_profile_axes_and_masks(self):
        co=(("x",),np.array([1.]),np.array([2.]),np.array([0]),np.array([1,2]))
        a=(*co,np.array([[[True,False]]]))
        b=(*co,np.array([[[True,True]]]))
        r=compare_profiles(a,b);self.assertEqual(r["common_numeric_key_cells"],1);self.assertFalse(r["identical_numeric_masks"])
        c=(("other",),*co[1:],a[-1]);self.assertFalse(compare_profiles(a,c)["all_named_axes_exactly_equal"])
    def test_date_labels_not_sample_identity(self):
        r=shared_daily_labels(np.array([1.,2.,3.]),np.array([True,False,True]),np.array([2.,3.,4.]),np.array([True,True,True]))
        self.assertEqual(r["shared_date_labels"],2);self.assertEqual(r["both_finite_on_label"],1);self.assertFalse(r["same_sampling_event_verified"])
    def test_date_label_fraction_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):
            shared_daily_labels(np.array([1.5]),np.array([True]),np.array([1.]),np.array([True]))
    def test_deployment_period_inclusive_end(self):
        r=period_screen(np.array([0.,1.5,2.,3.]),np.ones(4,dtype=bool),"1970-01-02","1970-01-03")
        self.assertEqual((r["numeric_before_documented_start"],r["numeric_within_documented_dates"],r["numeric_after_documented_end"]),(1,2,1))
    def test_complete_day_only(self):
        start=(datetime(2012,1,1)-EPOCH).days*24
        h=np.column_stack((np.arange(start,start+48),np.arange(start+1,start+49)))
        values=np.ones(48);good=np.ones(48,dtype=bool);good[25]=False
        rows=[{"EST":"X","FECHA":"01/01/12","PREC":"24.0"},{"EST":"X","FECHA":"02/01/12","PREC":"24.0"}]
        r=daily_rain_screen(h,values,good,rows,2012,"X")
        self.assertEqual(r["complete_source_calendar_days_compared"],1);self.assertEqual(r["strict_matches"],1)
        self.assertFalse(r["independent_measurement_verified"])
    def test_daily_duplicate_rejected(self):
        h=np.column_stack((np.arange(24),np.arange(1,25)))
        row={"EST":"X","FECHA":"01/01/12","PREC":"0.0"}
        with self.assertRaises((ValueError,RuntimeError)):
            daily_rain_screen(h,np.zeros(24),np.ones(24,dtype=bool),[row,row],2012,"X")
    def test_private_guard(self):
        with self.assertRaises((ValueError,RuntimeError)):private_output(ROOT/"metadata/diagnostic.json")

if __name__=="__main__":unittest.main()
