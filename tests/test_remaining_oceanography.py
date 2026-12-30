"""Synthetic software fixtures only, not project observations."""
import unittest
from unittest.mock import patch
try:
    import numpy as np
    from scripts.validators.audit_remaining_oceanography import (
        circular_distance,vector_diagnostics,scope,private_product,depth_axis,PH,COND,TRANSITION
    )
    from scripts.validators.audit_upct_model_slice import decode_times,rows,classify_grid
    from scripts.validators.validate_sources import ValidationError
    HAVE=True
except (ImportError,OSError):
    HAVE=False

@unittest.skipUnless(HAVE,"system geospatial dependencies required")
class OceanTests(unittest.TestCase):
    def test_circular_distance(self):
        self.assertAlmostEqual(float(circular_distance(np.array([359.9]),np.array([.1]))[0]),.2)
    def test_current_direction_zero_undefined_and_missing_pair(self):
        e=np.array([1.,0.,1.]);n=np.array([0.,0.,0.]);s=np.array([1.,0.,1.]);d=np.array([90.,0.,90.])
        eg=np.array([True,True,True]);ng=np.array([True,True,False]);sg=dg=eg
        r=vector_diagnostics(e,n,s,d,eg,ng,sg,dg)
        self.assertEqual(r["component_pairs"],2)
        self.assertEqual(r["speed_matches"],2)
        self.assertEqual(r["speed_without_components"],1)
        self.assertEqual(r["direction_matches"],1)
        self.assertEqual(r["direction_present_for_zero_vector"],1)
    def test_depth_role_distinct(self):
        f={"dimensions":["height_above_sea_floor"],"shape":(2,)}
        d={"dimensions":["height_above_sea_floor"],"shape":(2,),"data":np.array([.1,.2]),"attrs":{"units":"m","positive":"up"}}
        _,role=depth_axis("Oceanography/CURR/DMMEM_ESTACIO_TEST.nc","sea_water_speed",f,{"height_above_sea_floor":d})
        self.assertEqual(role,"height_above_seafloor_not_depth")
    def test_ph_sample_median_surface_and_transition(self):
        v={(TRANSITION,0,1,1):7.,(TRANSITION+1,0,1,1):8.,(TRANSITION+2,0,1,1):10.}
        r=private_product(PH,v,"synthetic")["records"][0]
        self.assertEqual(r["sample_median_pH"],8)
        self.assertEqual(r["sample_count"],3)
        with self.assertRaises(ValidationError):private_product(PH,{(TRANSITION,2.75,1,1):8.},"synthetic")
    def test_cond_raw_and_normalized_separate(self):
        for n,k in zip(COND,("conductivity","conductivity_normalized_25C")):
            r=private_product(n,{(0,1,1,1):2.,(1,1,1,1):4.},"synthetic")
            self.assertEqual(r["parameter"],k)
            self.assertEqual(r["records"][0]["arithmetic_sample_mean_S_m"],3)
            with self.assertRaises(ValidationError):private_product(n,{(0,4,1,1):3.},"synthetic")
    def test_scope_model_not_observation_types(self):
        self.assertEqual(scope("Oceanography/SL/VENOM_SL.nc","sea_level_anomaly"),"harbour_relative_to_processed_median_not_absolute_datum")
        self.assertEqual(scope("Particles and Optics/SPM/IEO_COMUHIST_3_SPM.nc","suspended_particulate_matter"),"gravimetric_discrete_sample_not_turbidity")
    def test_model_time_uses_values_not_filename(self):
        text="Dataset {} arbitrary.nc;\n---------------------------------------------\nocean_time[2]\n0.000003, 3000.000003\n"
        t,delta=decode_times(text,2)
        self.assertEqual(t,["2020-01-01T00:00:00","2020-01-01T00:50:00"])
        self.assertEqual(delta,[3000])
    def test_model_time_reject_duplicate_and_unverified_fraction(self):
        for vals in ("0, 0","0, 0.4"):
            with self.assertRaises(ValidationError):decode_times("DDS\n---------------------------------------------\nocean_time[2]\n"+vals,2)
    def test_grid_rows_check_indexes(self):
        text="DDS\n---------------------------------------------\nmask_rho[11][11]\n"+"\n".join(f"[{i}], "+", ".join(["1"]*11) for i in range(11))
        self.assertEqual(rows(text,"mask_rho").shape,(11,11))
        with self.assertRaises(ValidationError):rows(text.replace("[2],","[1],",1),"mask_rho")
    def test_grid_masks_and_geometry_mandatory(self):
        x=np.ones((2,2));m=np.array([[1,1],[0,1]]);w=np.array([[1,0],[1,1]])
        with patch("scripts.validators.audit_upct_model_slice.geographic_mask",return_value=np.array([[1,1],[1,2]])):
            r=classify_grid(x,x,m,w,x,None,None)
        self.assertEqual(r["both_masks_water_inside_polygon"],1)
        self.assertEqual(r["both_masks_water_outside_polygon"],1)
        self.assertEqual(r["mask_disagreement"],2)
        with self.assertRaises(ValidationError):classify_grid(x,x,x*2,w,x,None,None)
