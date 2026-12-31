"""Small synthetic fixtures for validation mechanics; not environmental records."""
import unittest
import numpy as np
from scripts.validators.audit_comuhist_upstream import times, vertical, keyed, pair_counts, coordinates

def var(data,dims,attrs=None):
    a=np.asarray(data,dtype=float)
    return {"data":a,"shape":a.shape,"dimensions":dims,"attrs":attrs or {}}

class ComuhistTests(unittest.TestCase):
    def test_exact_time(self):
        v={"time":var([0,1.5],["time"],{"units":"days since 1970-01-01 00:00:00","calendar":"standard"})}
        self.assertEqual(times(v).tolist(),[0,129600])
    def test_duplicate_time_rejected(self):
        v={"time":var([0,0],["time"],{"units":"days since 1970-01-01 00:00:00","calendar":"standard"})}
        with self.assertRaises((ValueError,RuntimeError)):times(v)
    def test_keys_do_not_depend_on_storage_order(self):
        a=keyed(np.array([[[1],[2]]]),[0],["x","y"],["surface"])
        b=keyed(np.array([[[2],[1]]]),[0],["y","x"],["surface"])
        self.assertEqual(pair_counts(a,b)["strict_matches"],2)
    def test_pair_masks_and_absent_distinct(self):
        a={(0,"x","a"):1.,(0,"y","a"):float("nan"),(0,"z","a"):2.}
        b={(0,"x","a"):float("nan"),(0,"y","a"):3.}
        self.assertEqual(pair_counts(a,b),{"shared_keys":2,"common_finite":0,"strict_matches":0,
            "first_finite_second_missing":1,"second_finite_first_missing":1,
            "first_finite_keys_absent_second":1,"second_finite_keys_absent_first":0})
    def test_depth_placeholder_not_physical(self):
        v={"depth":var([0,5.25],["depth"],{"units":"meters","positive":"down","comment":"not measured depths"})}
        m=var([[[1,2]]],["time","station_name","depth"])
        levels,depth,meta=vertical(v,m,1,1,1)
        self.assertEqual(levels,("surface","bottom"))
        self.assertIsNone(depth)
        self.assertIn("placeholder",meta["vertical_kind"])
    def test_placeholder_requires_explicit_metadata(self):
        v={"depth":var([0,5.25],["depth"],{"units":"meters","positive":"down"})}
        m=var([[[1,2]]],["time","station_name","depth"])
        with self.assertRaises((ValueError,RuntimeError)):vertical(v,m,3,1,1)
    def test_group2_missing_depth_not_imputed(self):
        d=var([[[0,2,float("nan")]]],["time","station_name","level"],{"positive":"down","units":"m"})
        v={"level":var([0,1,2],["level"],{"units":"1"}),"depth":d}
        levels,depth,meta=vertical(v,var([[[1,2,3]]],d["dimensions"]),2,1,1)
        self.assertEqual(levels,("surface","mid-water","bottom"))
        self.assertTrue(np.isnan(depth[0,0,2]))
        self.assertEqual(meta["missing_depth_cells"],1)
    def test_categorical_station_duplicate_rejected(self):
        st={"dimensions":["station","station_strlen"],"shape":(2,1),"text_bytes":b"xx"}
        with self.assertRaises((ValueError,RuntimeError)):coordinates({"station_code":st})
    def test_no_assumed_oxidation_equivalence(self):
        a={(0,"x","surface"):2.}
        b={(0,"x","surface"):3.}
        self.assertEqual(pair_counts(a,b)["strict_matches"],0)

if __name__=="__main__":unittest.main()
