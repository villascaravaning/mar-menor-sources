"""Synthetic software fixtures only; not project environmental data."""
import unittest
try:
    import numpy as np
    from scripts.validators.audit_nutrients import (
        units_allowed, semantic_scope, monthly_product, derived_checks,
        censor_summary, overlap, flag_masks, LOD_CHANGE
    )
    from scripts.validators.validate_sources import ValidationError
    HAVE_GEO=True
except (ImportError, OSError):
    HAVE_GEO=False

@unittest.skipUnless(HAVE_GEO, "system geospatial dependencies required")
class NutrientTests(unittest.TestCase):
    def test_exact_concentration_unit(self):
        f="Biogeochemical/NO3/DMMEM_BELICH_NO3.nc"
        self.assertTrue(units_allowed(f,"nitrate","umol L-1"))
        self.assertFalse(units_allowed(f,"nitrate","mg N L-1"))
        self.assertFalse(units_allowed(f,"nitrate","mg NO3 L-1"))

    def test_flow_and_volume_not_interchangeable(self):
        c="Hydrology/FLOW/CARM_Albujon_FLOW.nc"
        h="Hydrology/FLOW/CHS_Albujon_FLOW_DAILY.nc"
        v="water_volume_transport_in_river_channel"
        a="accumulated_water_volume_transport"
        self.assertTrue(units_allowed(c,v,"L s-1"))
        self.assertFalse(units_allowed(c,v,"m3 s-1"))
        self.assertTrue(units_allowed(h,v,"m3 s-1"))
        self.assertTrue(units_allowed(h,a,"m3"))
        self.assertFalse(units_allowed(h,a,"m3 s-1"))

    def test_measurement_classes_separate(self):
        self.assertEqual(semantic_scope("Biogeochemical/NO3_OX/example.nc","nitrate"),
                         "post_oxidation_exclude_from_unoxidized_series")
        self.assertEqual(semantic_scope("Biogeochemical/DIN/example.nc","din"),
                         "source_derived_not_independent_measurement")
        self.assertEqual(semantic_scope("Hydrology/PO4/CARM_Albujon_PO4.nc","phosphate"),
                         "albujon_external_input_not_lagoon_concentration")

    def test_months_and_coordinate_slots_no_gap_fill(self):
        x={(0,4,1,1):2.,(1,4,1,1):4.,(0,4,1,2):7.,(91,4,1,1):9.}
        r=monthly_product(x,"NO3","synthetic","not-a-source")["records"]
        self.assertEqual(len(r),3)
        self.assertEqual(r[0]["sample_mean"],3)
        self.assertEqual(sum(i["sample_count"] for i in r),4)
        self.assertNotIn("1970-02",{i["month"] for i in r})

    def test_reject_other_depth_or_derived_analyte(self):
        for x,p in [({(0,3,1,1):2.},"NO3"),({(0,4,1,1):2.},"DIN"),
                    ({(0,4,1,1):-1.},"PO4")]:
            with self.assertRaises(ValidationError):
                monthly_product(x,p,"synthetic","not-a-source")

    def test_derived_screen_not_reconstruction(self):
        k1=(0,4,1,1); k2=(1,4,1,1); k3=(2,4,1,1)
        m={p:{k1:1.,k2:1.,k3:1.} for p in ("NO3","NO2","NH4")}
        m.update(PO4={k1:1.,k2:0.,k3:1.},DIN={k1:3.,k2:3.,k3:3.},
                 NPR={k1:3.,k2:1.,k3:5.})
        r=derived_checks(m)
        self.assertEqual(r["DIN"]["within_screening_tolerance"],3)
        self.assertEqual(r["NPR"]["within_screening_tolerance"],1)
        self.assertEqual(r["NPR"]["outside_screening_tolerance"],1)
        self.assertEqual(r["NPR"]["zero_or_negative_phosphate_excluded"],1)

    def test_detection_change_not_zero_imputation(self):
        t=np.array([LOD_CHANGE-1.,LOD_CHANGE+0.3,LOD_CHANGE+1.,LOD_CHANGE+2.])
        r=censor_summary(t,np.array([0.,0.,0.,5.]),np.array([True,True,False,True]))
        self.assertEqual(r["before_2024_04_17"],{"numeric":1,"source_zero":1})
        self.assertEqual(r["on_2024_04_17"],{"numeric":1,"source_zero":1})
        self.assertEqual(r["after_2024_04_17"],{"numeric":1,"source_zero":0})

    def test_overlap_date_labels_only(self):
        self.assertEqual(overlap({1,3},{2,3}),{"common_date_labels":1,"left_only":1,"right_only":1})

    def test_missing_good_flag_excluded(self):
        f={"dimensions":["time"],"shape":(3,),"mask":np.array([True,False,False]),
           "attrs":{"ancillary_variables":"qc"}}
        q={"dimensions":["time"],"shape":(3,),"data":np.array([1.,1.,9.]),
           "attrs":{"flag_values":[1.,9.],"flag_meanings":"good_value missing_value"}}
        good,r=flag_masks(f,{"qc":q})
        self.assertEqual(good.tolist(),[False,True,False])
        self.assertEqual(r,{"numeric_other_flag":1,"missing_flag_1":1,"unknown_flag":0})
