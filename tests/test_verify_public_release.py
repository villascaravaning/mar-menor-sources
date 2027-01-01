import shutil
import tempfile
import unittest
from pathlib import Path
from scripts.validators.verify_public_release import check
ROOT=Path(__file__).resolve().parents[1]
class PublicRelease(unittest.TestCase):
    def test_actual_projection(self):
        result=check(ROOT)
        self.assertEqual(result['registry_entries'],106)
        self.assertEqual(result['dated_official_references'],9)
        self.assertEqual(result['approved_observation_products'],0)
    def test_modified_map_or_extra_payload_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for name in ('data','metadata'):
                shutil.copytree(ROOT/name,root/name)
            m=root/'data/portal/lagoon_map.json'
            m.write_bytes(m.read_bytes()+b' ')
            with self.assertRaisesRegex(ValueError,'map snapshot changed'):check(root)
            m.write_bytes((ROOT/'data/portal/lagoon_map.json').read_bytes())
            (root/'data/portal/unreviewed.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'unexpected public projection'):check(root)

    def test_timeline_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for name in ('data','metadata'):
                shutil.copytree(ROOT/name,root/name)
            t=root/'data/portal/timeline_references.json'
            t.write_text(t.read_text().replace('2020-08-17','2020-07-27'))
            with self.assertRaisesRegex(ValueError,'timeline references differ'):
                check(root)
