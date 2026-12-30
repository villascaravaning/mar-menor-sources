import datetime as dt
import tempfile
import unittest
from pathlib import Path
try:
    from scripts.validators.audit_temperature_salinity import (local_preview,write_private_preview,days_range,key_values,dates_csv,TRANSITION)
    import numpy as np
    HAVE_GEO=True
except (ImportError,OSError):
    HAVE_GEO=False
from scripts.validators.validate_sources import ValidationError

@unittest.skipUnless(HAVE_GEO,"system geospatial dependencies required")
class HistoricalCandidateTests(unittest.TestCase):
    def test_preview_counts_and_no_missing_months(self):
        v={(TRANSITION,4.,1.,2.):10.,(TRANSITION+1,4.,1.,2.):20.,
           (TRANSITION+80,4.,1.,2.):30.,(TRANSITION,4.,2.,3.):40.}
        x=local_preview(v,"b"*64)
        self.assertFalse(x["production_approved"])
        self.assertEqual(len(x["records"]),3)
        self.assertEqual(sum(r["sample_count"] for r in x["records"]),4)
        self.assertEqual(x["records"][0]["sample_mean_celsius"],15)
        self.assertEqual(x["station_slots"],2)
    def test_preview_rejects_wrong_scope(self):
        for k in ((TRANSITION-1,4.,1.,2.),(TRANSITION,2.,1.,2.)):
            with self.assertRaises(ValidationError):local_preview({k:10.},"b"*64)
    def test_exact_duplicate_key_rejected(self):
        a=np.array([1.,1.]);m=np.array([True,True])
        with self.assertRaises(ValidationError):key_values(a,a,a,a,a,m)
    def test_private_guard(self):
        from scripts.validators.audit_temperature_salinity import ROOT
        with self.assertRaises(ValidationError):write_private_preview(ROOT/"data"/"preview.json",{})
        with tempfile.TemporaryDirectory(prefix="candidate_private_") as td:
            p=Path(td)/"test.json"
            write_private_preview(p,{"production_approved":False})
            with self.assertRaises(FileExistsError):write_private_preview(p,{})
    def test_csv_dates_exact(self):
        b=b"Fecha,Medias,Desviaciones\n2024/01/01,1,1\n2024/01/01,2,2\n"
        self.assertEqual(dates_csv(b),{dt.date(2024,1,1)})
    def test_source_date_range(self):
        a=np.array([TRANSITION+.7,TRANSITION+1.1])
        self.assertEqual(days_range(a,np.array([True,False])),["2022-10-26","2022-10-26"])
