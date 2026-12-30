"""Synthetic unit-test fixtures only; not project environmental data."""
import unittest
try:
    import numpy as np
    from scripts.validators.audit_water_quality import position_axes, summarise_months, kind_for, EPOCH
    from scripts.validators.validate_sources import ValidationError
    HAVE_GEO = True
except (ImportError, OSError):
    HAVE_GEO = False

@unittest.skipUnless(HAVE_GEO, "system geospatial dependencies required")
class WaterQualityTests(unittest.TestCase):
    def setUp(self):
        self.field = {"dimensions": ["time", "depth"], "shape": (2, 3),
                      "attrs": {"comment": "SMARTLAGOON buoy at a fixed location"}}
        self.coords = {n: {"dimensions": ["station"], "shape": (1,), "data": np.array([a])}
                       for n,a in (("latitude", 1.), ("longitude", 2.))}
    def test_explicit_fixed_station_only(self):
        lat,lon,method = position_axes("Biogeochemical/OXY/SMLG_OXY.nc",self.field,self.coords)
        self.assertEqual(method,"documented_fixed_single_station")
        self.assertEqual(lat.shape,(2,3))
        self.assertTrue(np.all(lon==2))
        self.assertEqual(position_axes("other.nc",self.field,self.coords)[2],"unresolved")
    def test_singleton_without_comment_not_inferred(self):
        f={**self.field,"attrs":{}}
        self.assertEqual(position_axes("SMLG_OXY.nc",f,self.coords)[2],"unresolved")
    def test_multiple_stations_not_inferred(self):
        c={**self.coords,"latitude":{"dimensions":["station"],"shape":(2,),"data":np.array([1.,2.])}}
        self.assertEqual(position_axes("SMLG_OXY.nc",self.field,c)[2],"unresolved")
    def test_months_keep_depths_separate_and_no_gap_fill(self):
        values={(0,1,1,2):2.,(1,1,1,2):4.,(0,3,1,2):7.,(91,1,1,2):9.}
        r=summarise_months(values,"oxygen","test","example")["records"]
        self.assertEqual(len(r),3)
        self.assertEqual(sum(x["sample_count"] for x in r),4)
        self.assertEqual(r[0]["sample_mean"],3)
    def test_saturation_above_100_not_rejected(self):
        x=summarise_months({(0,3,1,2):101.},"oxygen_saturation","test","example")
        self.assertEqual(x["records"][0]["sample_mean"],101)
    def test_negative_candidate_rejected(self):
        with self.assertRaises(ValidationError):
            summarise_months({(0,3,1,2):-1.},"oxygen","test","example")
    def test_distinct_method_classes(self):
        self.assertEqual(kind_for("BELICH_SAT_TURB.nc","turbidity"),"satellite_product_separate")
        self.assertEqual(kind_for("DMMEM_BELICH_CHL.nc","chlorophyll"),"discrete_lab_spectrophotometry")
        self.assertEqual(kind_for("DMMEM_BELICH_KD.nc","light_attenuation"),"derived_optical_indicator_not_secchi")
