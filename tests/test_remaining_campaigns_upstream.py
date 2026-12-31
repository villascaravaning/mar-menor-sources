"""Synthetic source-label fixtures only, not portal data."""
import unittest
import numpy as np
from scripts.validators.audit_remaining_campaigns_upstream import group,time_summary

class CampaignTests(unittest.TestCase):
    def test_group_scope(self):
        self.assertEqual(group("Oceanography/CURR/DMMEM_ESTACIO_JUN2017_CURR.nc"),"DMMEM_ESTACIO")
        self.assertEqual(group("Hydrology/PR/IEO_PR_ANNUAL.nc"),"IEO_PR_ANNUAL")
        self.assertIsNone(group("DMMEM_BELICH_TEMPERATURE.nc"))
    def test_nominal_month_only(self):
        t=np.array([0.,30.,31.,np.nan]);r=time_summary(t,np.ones(4,dtype=bool),"1970-01")
        self.assertEqual(r["cells_after_nominal_campaign_month"],1);self.assertEqual(r["numeric_without_time"],1)
        self.assertTrue(r["nominal_month_is_not_a_validated_campaign_boundary"])
    def test_missing_not_counted(self):
        r=time_summary(np.array([0.,31.]),np.array([True,False]),"1970-01")
        self.assertEqual(r["cells_after_nominal_campaign_month"],0)
    def test_shape_mismatch_rejected(self):
        with self.assertRaises((ValueError,RuntimeError)):time_summary(np.array([0.]),np.array([True,True]))
if __name__=="__main__":unittest.main()
