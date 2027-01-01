import copy
import json
import unittest
from pathlib import Path
from scripts.processors.build_monitoring_references import project
from scripts.processors.build_portal_feed import encode

ROOT=Path(__file__).resolve().parents[1]
class MonitoringReferences(unittest.TestCase):
    def setUp(self):
        self.registry=json.loads((ROOT/'data/portal/kilderegister.json').read_text())
    def test_exact_metadata_only(self):
        result=project(self.registry)
        self.assertEqual(encode(result),(ROOT/'data/portal/monitoring_references.json').read_text())
        self.assertEqual(len(result['references']),10)
        self.assertTrue(all(set(r)=={'id','label','source_id','source_status','start','end','date_basis','blocker','source_link','registered_link','review_link'} for r in result['references']))
        rows={r['id']:r for r in result['references']}
        self.assertEqual(rows['eurogel']['start'],'2003-01')
        self.assertEqual(rows['imida-ctd']['start'],rows['imida-ctd']['end'])
        self.assertEqual(rows['l4-transparency']['start'],'2016-08-08')
        self.assertEqual(rows['smartlagoon']['date_basis'],'deployment')
    def test_source_scope_change_blocks(self):
        changed=copy.deepcopy(self.registry)
        next(s for s in changed['sources'] if s['source_id']=='canal-ctd')['approval_status']='approved'
        with self.assertRaisesRegex(ValueError,'source scope changed'):project(changed)
