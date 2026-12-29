"""Small synthetic fixtures test the audit mechanics, never project measurements."""
import unittest
try:
    import numpy as np
    from scripts.validators.audit_historical_netcdf import broadcast_coord, time_range, audit_member
    AVAILABLE=True
except (ImportError, OSError):
    AVAILABLE=False

@unittest.skipUnless(AVAILABLE, "optional NumPy/system libnetcdf required")
class NetCDFAuditTests(unittest.TestCase):
    def test_alignment_named_dimensions(self):
        coord={"dimensions":["time"],"data":np.array([1.,2.])}
        field={"dimensions":["station","time"],"shape":(3,2)}
        np.testing.assert_array_equal(broadcast_coord(coord,field),[[1,2],[1,2],[1,2]])
    def test_alignment_unknown_dimension(self):
        self.assertIsNone(broadcast_coord({"dimensions":["bad"],"data":np.array([1.])},{"dimensions":["time"],"shape":(1,)}))
    def test_date_range_excludes_missing(self):
        v={"attrs":{"units":"days since 1970-01-01 00:00:00","calendar":"standard"},"data":np.array([np.nan,1.,2.])}
        self.assertEqual(time_range(v),["1970-01-02T00:00:00+00:00","1970-01-03T00:00:00+00:00"])
    def test_flag_inconsistent(self):
        t={"attrs":{"units":"days since 1970-01-01 00:00:00"},"data":np.array([1.,2.]),"mask":np.array([False,False]),"dimensions":["time"],"shape":(2,)}
        d={"attrs":{"units":"m","ancillary_variables":"test_qc"},"data":np.array([3.,np.nan]),"mask":np.array([False,True]),"dimensions":["time"],"shape":(2,)}
        qc={"attrs":{"standard_name":"status_flag","flag_values":[1,9],"flag_meanings":"good_value missing_value"},"data":np.array([9.,1.]),"mask":np.array([False,False]),"dimensions":["time"],"shape":(2,)}
        r=audit_member("test.nc",{"variables":{"time":t,"test":d,"test_qc":qc},"attrs":{},"format":1,"dims":{"time":2}},"m")
        q=r["measurements"][0]["qc"][0]
        self.assertEqual(q["valid_cells_flagged_missing"],1)
        self.assertEqual(q["missing_cells_flagged_good"],1)
