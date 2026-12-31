import unittest
import numpy as np
from scripts.validators.audit_belich_upstream import compare_formula, keyed_station

class BelichUpstream(unittest.TestCase):
    def test_formula_exact_keys_not_array_order(self):
        target={(1,"A",4):3,(2,"B",4):6}
        a={(2,"B",4):3,(1,"A",4):1}
        b={(1,"A",4):2,(2,"B",4):3}
        result=compare_formula(target,[a,b],lambda x,y:x+y)
        self.assertEqual(result["strict_matches"],2)

    def test_no_nearest_time_or_depth(self):
        result=compare_formula({(1,"A",4):2},[{(2,"A",4):2},{(1,"A",5):2}],lambda a,b:a+b)
        self.assertEqual(result["compared"],0)
        self.assertEqual(result["target_without_all_components"],1)

    def test_zero_denominator_not_a_zero_measurement(self):
        result=compare_formula({(1,"A",4):1},[{(1,"A",4):2},{(1,"A",4):0}],lambda x,y:x/y if y else None)
        self.assertEqual(result["undefined_formula_keys"],1)
        self.assertEqual(result["compared"],0)

    def test_strict_vs_rounding_screen(self):
        result=compare_formula({(1,"A",4):1.001},[{(1,"A",4):1}],lambda x:x)
        self.assertEqual(result["strict_matches"],0)
        self.assertEqual(result["sensitivity_matches_by_relative_tolerance"]["0.01"],1)

    def test_station_axis_explicit_and_transposed(self):
        coords={"latitude":{"dimensions":["station"],"data":np.arange(4.)},
                "longitude":{"dimensions":["station"],"data":np.arange(4.)},
                "crs":{"attrs":{"epsg_code":"EPSG:4326"}},
                "time":{"attrs":{"units":"days since 1970-01-01 00:00:00","calendar":"standard"},"data":np.array([1.,2.])},
                "depth":{"attrs":{"units":"m"},"dimensions":["depth"],"data":np.array([0.,4.])},
                "station_name":{"dimensions":["name_strlen","station"],"shape":(1,4),"text_bytes":b"MACB"}}
        values=np.arange(16.).reshape(2,2,4)
        a,_,_,_=keyed_station(coords,{"dimensions":["time","depth","station"],"data":values})
        b,_,_,_=keyed_station(coords,{"dimensions":["station","time","depth"],"data":values.transpose(2,0,1)})
        self.assertEqual(a,b)
        self.assertEqual(a[(86400,"M",4.)],4)

    def test_station_duplicate_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):
            keyed_station({"station":{"dimensions":["station_name","unit_char_len"],"shape":(4,1),"text_bytes":b"AACM"}},
                          {"dimensions":["time","station_name"]})

if __name__=="__main__":unittest.main()
