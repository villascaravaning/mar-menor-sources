import datetime as dt
import hashlib
import unittest

from scripts.validators.audit_environmental_candidates import (
    check_file, coordinate, exact_lagoon, group, kind, summarize, VARIABLE_UNITS,
)
from scripts.validators.validate_sources import ValidationError

def synthetic(**kwargs):
    # Synthetic test fixture only, NOT an environmental record; never in data/.
    r={v:None for v in VARIABLE_UNITS}
    r.update(System="Lagoon",System_1="Lagoon",Porewater_type="Lagoon",
             Day=dt.date(2000,1,1),Time=dt.time(12),Station="fixture",Sampling_depth=0,
             Lat=0.0,Lon=0.0)
    r.update(kwargs)
    return r

class CandidateTests(unittest.TestCase):
    def test_exact_intersection(self):
        self.assertTrue(exact_lagoon(synthetic(),"inside",True))
        self.assertFalse(exact_lagoon(synthetic(System_1="Piezometer"),"inside"))
        self.assertFalse(exact_lagoon(synthetic(Porewater_type="Porewater_M"),"inside"))
        for c in ("outside","boundary","invalid"):
            self.assertFalse(exact_lagoon(synthetic(),c))
    def test_depth_and_day(self):
        self.assertTrue(exact_lagoon(synthetic(Sampling_depth=None),"inside"))
        for depth in (None,"1",float("nan"),-1,True):
            self.assertFalse(exact_lagoon(synthetic(Sampling_depth=depth),"inside",True))
        self.assertFalse(exact_lagoon(synthetic(Day="2000-01-01"),"inside"))
    def test_no_coordinate_repair(self):
        self.assertIsNone(coordinate(synthetic(Lon="0")))
        self.assertIsNone(coordinate(synthetic(Lat=91)))
        self.assertIsNone(coordinate(synthetic(Lon=float("inf"))))
        self.assertEqual(coordinate(synthetic()),(0.0,0.0))
    def test_group(self):
        self.assertEqual(group(synthetic(System_1="Soil ")),"Soil")
        with self.assertRaises(ValidationError):group(synthetic(System_1="other"))
    def test_missing_and_units(self):
        rows=[synthetic(DO=0,DO_mgL=None),synthetic(DO=None,DO_mgL=1)]
        m=summarize(rows)
        self.assertEqual(m["repeated_station_day_time_depth_rows"],1)
        self.assertEqual(m["variables"]["DO"]["numeric"],1)
        self.assertEqual(m["variables"]["DO"]["zero"],1)
        self.assertEqual(m["variables"]["DO_mgL"]["missing"],1)
        self.assertNotEqual(m["variables"]["DO"]["source_unit"],m["variables"]["DO_mgL"]["source_unit"])
        self.assertEqual(kind(True),"non_numeric")
        self.assertEqual(kind(float("inf")),"non_numeric")
    def test_checksum_fail_closed(self):
        b=b"fixture";md5=hashlib.md5(b).hexdigest()
        self.assertTrue(check_file(b,len(b),md5)["md5_verified"])
        with self.assertRaises(ValidationError):check_file(b,len(b)+1,md5)
        with self.assertRaises(ValidationError):check_file(b,len(b),"0"*32)
