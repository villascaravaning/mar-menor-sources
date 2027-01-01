import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from scripts.processors.build_funding_references import project
from scripts.validators.verify_public_release import check
ROOT=Path(__file__).resolve().parents[1]
class Funding(unittest.TestCase):
    def setUp(self):
        self.registry=json.loads((ROOT/'data/portal/kilderegister.json').read_text())
    def test_exact_precision_and_scope(self):
        d=project(self.registry)
        self.assertEqual(len(d['reports']),6)
        self.assertEqual(len(d['projects']),3)
        self.assertIsNone(d['reports'][0]['plan_million_eur'])
        self.assertEqual(d['reports'][2]['committed_million_eur'],'165.041')
        self.assertEqual(d['reports'][-1]['executed_million_eur'],'164.5')
        self.assertEqual(d['projects'][-1]['amounts_eur']['eu_contribution'],'3972313.71')
    def test_scope_and_identity_change_rejected(self):
        for field,value in [('approval_status','approved'),('source_url','https://example.com/'),('category','research')]:
            r=copy.deepcopy(self.registry)
            next(s for s in r['sources'] if s['source_id']=='cordis-smartlagoon')[field]=value
            with self.assertRaisesRegex(ValueError,'funding source scope changed'):project(r)
    def test_projection_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for name in ('data','metadata'):shutil.copytree(ROOT/name,root/name)
            f=root/'data/portal/funding_references.json'
            f.write_text(f.read_text().replace('"164.5"','"164.6"'))
            with self.assertRaisesRegex(ValueError,'funding references differ'):check(root)
