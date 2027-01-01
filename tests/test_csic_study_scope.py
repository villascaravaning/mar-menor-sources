"""Synthetic software fixtures; never public observations."""
from datetime import date
import unittest
from scripts.validators.audit_csic_study_scope import surface_screen, STUDY, CROSS
from scripts.validators.validate_sources import ValidationError

class StudyScope(unittest.TestCase):
    def row(self,**changes):
        return {'Study':STUDY,'System':'Lagoon','System_1':'Lagoon','Porewater_type':'Lagoon',
                'Day':date(2020,1,1),'Sampling_depth':0.5,'Station':'L2','Lat':0.,'Lon':0.,
                'TEMP':0.,'SAL':None,'DO_mgL':None,**changes}
    def test_strict_scope_preserves_zero_and_missing(self):
        rows=[self.row(),self.row(Study=STUDY+'; '+CROSS,Day=date(2020,1,2),Lat=0.1),
              self.row(System_1='Lagoon_shore'),self.row(Sampling_depth=1),self.row(Study=CROSS),self.row()]
        v=surface_screen(rows,['inside']*5+['outside'])
        self.assertEqual(v['surface_half_metre_rows'],2)
        self.assertEqual(v['surface_also_microbiology_study_rows'],1)
        self.assertEqual(v['surface_numeric_cells_by_parameter']['TEMP']['numeric'],2)
        self.assertEqual(v['surface_numeric_cells_by_parameter']['SAL']['missing'],2)
        self.assertEqual(v['distinct_coordinate_pairs_per_station_label_distribution'],{'2':1})
        self.assertFalse(v['approved'])
    def test_duplicate_day_signalled_not_merged(self):
        v=surface_screen([self.row(),self.row()],['inside','inside'])
        self.assertEqual(v['repeated_station_day_keys'],1)
    def test_empty_or_mismatch_rejected(self):
        with self.assertRaises(ValidationError):surface_screen([self.row()],[])
        with self.assertRaises(ValidationError):surface_screen([self.row()],['outside'])
