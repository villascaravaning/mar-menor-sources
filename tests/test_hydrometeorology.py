"""Synthetic software fixtures only, not project measurements."""
import unittest
from datetime import date
try:
    import numpy as np
    from scripts.validators.audit_hydrometeorology import monthly_rain,month_start_hour,exact_hour_bounds,cross_flow,axis
    from scripts.validators.audit_groundwater_map import raster_counts
    from scripts.validators.validate_sources import ValidationError
    HAVE=True
except (ImportError,OSError):
    HAVE=False

@unittest.skipUnless(HAVE,"system geospatial dependencies required")
class HydroTests(unittest.TestCase):
    def month(self):
        start,end=map(month_start_hour,(date(2024,2,1),date(2024,3,1)))
        h=np.column_stack((np.arange(start,end),np.arange(start+1,end+1)))
        return h,np.ones(len(h)),np.ones(len(h),dtype=bool)
    def test_leap_month_uses_bound_start(self):
        h,v,g=self.month()
        r,s=monthly_rain(h,v,g,date(2024,2,1))
        self.assertEqual(r,[{"month":"2024-02","hour_count":696,"precipitation_sum_mm":696.}])
    def test_missing_not_zero_or_partial_total(self):
        h,v,g=self.month();g[12]=False
        r,s=monthly_rain(h,v,g,date(2024,2,1))
        self.assertEqual(r,[]);self.assertEqual(s["incomplete"],1)
    def test_outage_and_partial_installation(self):
        h,v,g=self.month()
        r,s=monthly_rain(h,v,g,date(2024,2,15))
        self.assertEqual(r,[]);self.assertEqual(s["partial_boundary"],1)
        r,s=monthly_rain(np.delete(h,23,axis=0),np.delete(v,23),np.delete(g,23),date(2024,2,1))
        self.assertEqual(r,[]);self.assertEqual(s["incomplete"],1)
    def test_negative_invalidates_total(self):
        h,v,g=self.month();v[0]=-1
        self.assertEqual(monthly_rain(h,v,g,date(2024,2,1))[0],[])
    def test_non_hour_lattice_fail_closed(self):
        with self.assertRaises(ValidationError):exact_hour_bounds(np.array([[.001,.001+1/24]]),1)
    def test_flow_cross_check_requires_all_24_hours(self):
        bh=np.column_stack((np.arange(24),np.arange(1,25)))
        day=(np.array([[0,24]]),np.array([2.]),np.array([172800.]),np.array([True]),np.array([True]))
        hour=(bh,np.full(24,2.),np.full(24,7200.),np.ones(24,dtype=bool),np.ones(24,dtype=bool))
        r=cross_flow(day,hour);self.assertEqual(r["mean_flow"]["matches_by_relative_tolerance"]["1e-06"],1)
        self.assertEqual(r["sum_volume"]["pairs"],1)
        hour[3][0]=False
        r=cross_flow(day,hour);self.assertEqual(r["mean_flow"]["pairs"],0);self.assertEqual(r["sum_volume"]["pairs"],1)
    def test_raster_nodata_distinct_from_zero(self):
        v=np.array([[0.,-32768.,1.],[2.,np.nan,-1.]])
        a=raster_counts(v,-32768);self.assertEqual(a,{"pixels":6,"numeric":4,"nodata_or_nonfinite":2,"negative_numeric":1,"zero_numeric":1})
        r=raster_counts(v,-32768,np.array([[1,0,0],[0,1,1]]))
        self.assertEqual(r,{"pixels":3,"numeric":2,"nodata_or_nonfinite":1,"negative_numeric":1,"zero_numeric":1})
    def test_duplicate_time_rejected(self):
        v={"time":{"data":np.array([0.,0.]),"attrs":{"units":"days since 1970-01-01 00:00:00"}}}
        with self.assertRaises(ValidationError):axis(v)
