import unittest
import numpy as np
from scripts.validators.audit_eurogel_upstream import bottom_overlap, spatial_mask, times_and_depth, array_summary


class EurogelUpstream(unittest.TestCase):
    def test_exact_nominal_bottom_overlap(self):
        p=np.array([[[1.,2.,3.],[4.,5.,np.nan]]])
        b=np.array([[3.,5.]])
        r=bottom_overlap(p,b,np.array([0.,1.,2.]),np.array([2.,1.5]))
        self.assertEqual(r["same_nominal_time_station_depth_common_finite"],1)
        self.assertEqual(r["same_nominal_time_station_depth_strict_numeric_match"],1)
        self.assertEqual(r["bottom_matches_deepest_profile_with_different_nominal_depth"],1)

    def test_mismatch_at_same_depth_is_not_equal(self):
        r=bottom_overlap(np.array([[[1.,2.]]]),np.array([[9.]]),np.array([0.,1.]),np.array([1.]))
        self.assertEqual(r["same_nominal_time_station_depth_common_finite"],1)
        self.assertEqual(r["same_nominal_time_station_depth_strict_numeric_match"],0)

    def test_absence_does_not_create_overlap(self):
        r=bottom_overlap(np.array([[[np.nan,np.nan],[0.,1.]]]),np.array([[0.,np.nan]]),
                         np.array([0.,1.]),np.array([1.,1.]))
        self.assertEqual(r["finite_bottom_without_finite_profile"],1)
        self.assertEqual(r["missing_bottom_with_finite_profile"],1)
        self.assertEqual(r["same_nominal_time_station_depth_common_finite"],0)

    def test_polygon_broadcast_does_not_merge_outside(self):
        g=spatial_mask(["inside","outside","boundary"],(2,3,2))
        self.assertEqual(int((g=="inside").sum()),4)
        self.assertEqual(int((g=="outside").sum()),4)
        self.assertEqual(int((g=="boundary").sum()),4)

    def test_bad_polygon_axis_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):
            spatial_mask(["inside"],(2,2,2))

    def test_chlorophyll_missing_depth_kept(self):
        v={"time":{"dimensions":["time"],"attrs":{"units":"days since 1970-01-01 00:00:00","calendar":"standard"},
                   "data":np.array([1.,2.])}}
        ts,ds,bs=times_and_depth(v,["X"])
        self.assertEqual(ts.tolist(),[86400,172800])
        self.assertIsNone(ds)
        self.assertIsNone(bs)

    def test_depth_and_station_bottom_positive(self):
        v={"time":{"dimensions":["time"],"attrs":{"units":"days since 1970-01-01 00:00:00","calendar":"standard"},
                   "data":np.array([1.,2.])},
           "depth":{"dimensions":["depth"],"attrs":{"units":"meters","positive":"down"},"data":np.array([0.,1.])},
           "station_bottom_depth":{"dimensions":["station_name"],"shape":(1,),"attrs":{"units":"m"},"data":np.array([1.])}}
        _,ds,bs=times_and_depth(v,["X"])
        self.assertEqual(ds.tolist(),[0.,1.])
        self.assertEqual(bs.tolist(),[1.])
        v["station_bottom_depth"]["data"][0]=0
        with self.assertRaises((ValueError,RuntimeError)):
            times_and_depth(v,["X"])

    def test_screen_below_bottom_and_negative_without_repair(self):
        a=np.array([[[1.,-0.1],[2.,np.nan]]])
        m={"dimensions":["time","station_name","depth"],"shape":a.shape,"mask":~np.isfinite(a),
           "data":a,"raw":np.where(np.isfinite(a),a,-9999.),"attrs":{"units":"1","_FillValue":-9999,"missing_value":-9999}}
        q={"dimensions":m["dimensions"],"shape":a.shape,"data":np.where(m["mask"],9,1),
           "attrs":{"flag_values":[1,9],"flag_meanings":"good_value missing_value"}}
        r=array_summary(m,q,np.array([86400]),["X","Y"],["inside","outside"],np.array([0.,2.]),np.array([1.,2.]))
        self.assertEqual(r["finite_cells_deeper_than_declared_station_bottom"],1)
        self.assertEqual(r["negative_finite_inside"],1)
        self.assertEqual(r["by_polygon"]["outside"]["finite"],1)
        self.assertEqual(r["finite_cells"],3)


if __name__=="__main__":unittest.main()
