from datetime import date
import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from scripts.processors.build_research_references import project,date_interval
from scripts.validators.verify_public_release import check
ROOT=Path(__file__).resolve().parents[1]
class Research(unittest.TestCase):
    def setUp(self):
        self.registry=json.loads((ROOT/'data/portal/kilderegister.json').read_text())
        self.manual=json.loads((ROOT/'data/portal/manual_references.json').read_text())
    def test_exact_factual_bibliography(self):
        r=project(self.registry,self.manual)['references']
        self.assertEqual(len(r),16)
        self.assertEqual(sum(v['kind']=='article' for v in r),13)
        self.assertEqual(sum(v['kind']=='dataset' for v in r),2)
        self.assertEqual(sum(v['kind']=='model_archive' for v in r),1)
        self.assertEqual(len({v['doi'] for v in r}),16)
        self.assertEqual(next(v for v in r if v['source_id']=='crossref-works')['publication'],'2025-11')
        self.assertEqual(next(v for v in r if v['source_id']=='digital-csic-pfas-study')['scope'],'comparative')
        self.assertTrue(all('abstract' not in v and 'authors' not in v for v in r))
    def test_precision(self):
        self.assertEqual(date_interval('2006'),(date(2006,1,1),date(2006,12,31)))
        self.assertEqual(date_interval('2024-02'),(date(2024,2,1),date(2024,2,29)))
        self.assertEqual(date_interval('2024-03-01'),(date(2024,3,1),date(2024,3,1)))
        with self.assertRaises((ValueError,TypeError)):date_interval('2024-02-30')
    def test_registry_status_and_manual_doi_are_pinned(self):
        r=copy.deepcopy(self.registry);next(v for v in r['sources'] if v['source_id']=='pubmed-eutils')['approval_status']='approved'
        with self.assertRaisesRegex(ValueError,'research source scope changed'):project(r,self.manual)
        m=copy.deepcopy(self.manual);next(v for v in m['references'] if v['source_id']=='crossref-works')['fields']['publication_month']='2025-07'
        with self.assertRaisesRegex(ValueError,'prior approved DOI or date changed'):project(self.registry,m)
    def test_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for name in ('data','metadata'):shutil.copytree(ROOT/name,root/name)
            f=root/'data/portal/research_references.json'
            f.write_text(f.read_text().replace('2025-11','2025-07'))
            with self.assertRaisesRegex(ValueError,'research references differ'):check(root)
