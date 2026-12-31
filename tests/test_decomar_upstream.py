import unittest
import numpy as np
from scripts.validators.audit_decomar_upstream import (compare_coordinates, mask_counts, keyset, date_keys, aligned_time)

class DecomarUpstream(unittest.TestCase):
    def test_fill_flag_one_remains_missing(self):
        m={"dimensions":["time"],"shape":(3,),"mask":np.array([True,False,True]),
           "raw":np.array([-9999.,0.,-9999.]),"attrs":{"_FillValue":-9999,"missing_value":-9999}}
        q={"dimensions":["time"],"shape":(3,),"data":np.array([1.,1.,9.]),
           "attrs":{"flag_values":[1,9],"flag_meanings":"good_value missing_value"}}
        finite, conflict, counts=mask_counts(m,q)
        self.assertEqual(finite.tolist(),[False,True,False])
        self.assertEqual(conflict.tolist(),[True,False,False])
        self.assertEqual(counts["conflicts_equal_declared_fill"],1)
        self.assertEqual(counts["screenable_flag1_finite_cells"],1)

    def test_equal_codes_do_not_prove_equal_coordinates(self):
        a={"X":(1.,1.),"Y":(2.,2.),"Z":(3.,3.)}
        b={"Y":(1.,1.),"X":(2.,2.),"Z":(3.,3.)}
        same,d=compare_coordinates(a,b)
        self.assertEqual(same,{"Z"})
        self.assertEqual(d["same_code_coordinate_disagreements"],2)
        self.assertEqual(d["disagreeing_codes_with_unique_other_code_coordinate_match"],2)
        self.assertEqual(d["unique_other_code_targets"],2)

    def test_ambiguous_other_coordinates_are_not_unique(self):
        _,d=compare_coordinates({"X":(1.,1.)},{"X":(2.,2.),"Y":(1.,1.),"Z":(1.,1.)})
        self.assertEqual(d["disagreeing_codes_with_unique_other_code_coordinate_match"],0)

    def test_date_match_not_exact_timestamp(self):
        a={("X",100)};b={("X",200)}
        self.assertFalse(a&b)
        self.assertEqual(date_keys(a),date_keys(b))

    def test_duplicate_keys_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):
            keyset(np.array([1.,1.]),np.array(["X","X"]),np.array([True,True]))

    def test_missing_time_rejected_for_finite_selection(self):
        with self.assertRaises((ValueError,RuntimeError)):
            keyset(np.array([np.nan]),np.array(["X"]),np.array([True]))

    def test_grid_axis_and_calendar(self):
        v={"time":{"dimensions":["time"],"shape":(2,),"attrs":{"units":"days since 1970-01-01 00:00:00","calendar":"standard"},"data":np.array([1.,2.])}}
        m={"dimensions":["time","station_name"],"shape":(2,2)}
        t,s=aligned_time(v,m,("X","Y"))
        self.assertEqual(t.tolist(),[[86400,86400],[172800,172800]])
        self.assertEqual(s.tolist(),[["X","Y"],["X","Y"]])
        v["time"]["attrs"]["calendar"]="360_day"
        with self.assertRaises((ValueError,RuntimeError)):
            aligned_time(v,m,("X","Y"))

if __name__=="__main__":unittest.main()
