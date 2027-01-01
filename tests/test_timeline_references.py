import copy
import json
from pathlib import Path
import unittest
from scripts.processors.build_timeline_references import build, project

ROOT = Path(__file__).resolve().parents[1]
class TimelineReferences(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads((ROOT/'data/portal/kilderegister.json').read_text())
    def test_exact_dated_references(self):
        actual = build(ROOT)
        self.assertEqual(actual, json.loads((ROOT/'data/portal/timeline_references.json').read_text()))
        events = actual['events']
        self.assertEqual(len(events), 9)
        self.assertEqual(len({x['source_id'] for x in events}), 9)
        self.assertEqual([x['publication_date'] for x in events], sorted(x['publication_date'] for x in events))
        self.assertEqual(sum(x['kind']=='boe_publication' for x in events), 7)
        self.assertEqual(sum(x['kind']=='miteco_announcement' for x in events), 2)
        self.assertEqual(next(x for x in events if x['source_id']=='boe-ley-19-2022')['publication_date'],'2022-10-03')
    def test_changed_source_scope_rejected(self):
        for field, value in [('source_url','https://example.com/'),('approval_status','conditional'),('category','research')]:
            r=copy.deepcopy(self.registry)
            next(x for x in r['sources'] if x['source_id']=='boe-ley-3-2020')[field]=value
            with self.assertRaisesRegex(ValueError,'scope changed'):
                project(r)
