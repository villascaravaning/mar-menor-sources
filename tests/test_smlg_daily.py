import json
import math
from datetime import datetime
from pathlib import Path
import tempfile
import unittest
from scripts.validators.audit_smlg_daily import screen, label_screen, daily_stats, pinned, DAILY, HOURLY
from scripts.validators.validate_sources import ValidationError

ROOT=Path(__file__).resolve().parents[1]
class SmlgDailyTests(unittest.TestCase):
    def test_exact_timestamp_not_day_join(self):
        a=datetime(2023,1,1);b=datetime(2023,1,1,0,1)
        result=screen({a:{'x':1.}},{b:{'x':1.}},('x',))
        self.assertEqual(result['exact_common_labels'],0)
        self.assertEqual(result['columns']['x']['qc_numeric_outside_common_labels'],1)
    def test_missing_and_changed_values_separate(self):
        a=datetime(2023,1,1);b=datetime(2023,1,2);c=datetime(2023,1,3)
        result=screen({a:{'x':1.},b:{'x':math.nan},c:{'x':2.}},
                      {a:{'x':1.},b:{'x':2.},c:{'x':3.}},('x',))['columns']['x']
        self.assertEqual(result['common_numeric'],2)
        self.assertEqual(result['strict_matches'],1)
        self.assertEqual(result['other_only_numeric_common_label'],1)
        self.assertEqual(result['qc_only_numeric_common_label'],0)
    def test_before_deployment_not_treated_as_lagoon_observations(self):
        rows={datetime(2022,10,13):{'O2_conc1_Avg':2.},datetime(2022,10,14):{'O2_conc1_Avg':math.nan}}
        stats=label_screen(rows,('O2_conc1_Avg',))['columns']['O2_conc1_Avg']
        self.assertEqual((stats['finite'],stats['missing'],stats['before_deployment'],stats['inside_source_date_span']),(1,1,1,0))
    def test_bad_hash_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data';p.write_bytes(b'changed')
            with self.assertRaises(ValidationError):pinned(p,(7,'0'*40,'0'*64))
    def test_real_audit_counts(self):
        a=json.loads((ROOT/'metadata/smlg-daily-audit.json').read_text())
        self.assertEqual(len(a['inventory']),7)
        self.assertEqual((a['daily_qc_row_screen']['physical_rows'],a['daily_qc_row_screen']['unique_usable_time_labels']),(599,596))
        self.assertEqual(a['daily_qc_row_screen']['duplicate_groups'],[{'label':'2023-05-29T00:00:00','rows':3,'identical_selected_raw_fields':True}])
        self.assertEqual(a['daily_qc_labels']['time_labels'],{'00:00:00':465,'00:01:00':131})
        self.assertEqual(sum(r['before_deployment'] for r in a['daily_qc_labels']['columns'].values()),234)
        self.assertEqual(sum(r['maintenance_gap'] for r in a['daily_qc_labels']['columns'].values()),23)
        merged=a['qc_vs_merged_daily']['columns']
        self.assertEqual(set(merged),set(DAILY))
        self.assertEqual(sum(r['common_numeric'] for r in merged.values()),10176)
        self.assertEqual(sum(r['strict_matches'] for r in merged.values()),10176)
        self.assertEqual(sum(r['other_only_numeric_common_label'] for r in merged.values()),106)
        for group,expected,keys in [('daily_logger_comparisons',10091,DAILY),('hourly_logger_comparisons',111159,HOURLY)]:
            comparisons=[r['comparison']['columns'] for r in a[group]]
            self.assertTrue(all(set(c)==set(keys) for c in comparisons))
            self.assertEqual(sum(r['strict_matches'] for c in comparisons for r in c.values()),expected)
            self.assertEqual(sum(r['common_numeric'] for c in comparisons for r in c.values()),expected)
        self.assertTrue(all(r['min_mean_max_order_conflicts']==0 for r in a['daily_oxygen_triple_screen'].values()))
        self.assertFalse(a['production_approved'])
        self.assertEqual(a['public_measurement_products_approved'],0)
