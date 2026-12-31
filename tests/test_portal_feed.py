import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.processors.build_portal_feed import build, encode, FIELDS, safe_url

ROOT = Path(__file__).resolve().parents[1]


class PortalFeedTests(unittest.TestCase):
    def test_projection_is_exact_and_metadata_only(self):
        data = build(ROOT)
        self.assertEqual(len(data["sources"]), 106)
        self.assertEqual(data["approved_environmental_products"], 0)
        self.assertTrue(all(set(s) == set(FIELDS) for s in data["sources"]))
        self.assertEqual((ROOT/"data/portal/kilderegister.json").read_bytes(), encode(data).encode())

    def test_source_links_reject_unsafe_urls(self):
        for url in ["http://example.org", "https://user:pass@example.org",
                    "https://example.org/?token=test", "https://example.org:81"]:
            self.assertFalse(safe_url(url))
        self.assertTrue(safe_url("https://example.org/?id=123"))

    def test_rejects_new_approved_measurement_even_after_base_validation(self):
        original = json.loads((ROOT/"data/kilderegister.json").read_bytes())
        changed = copy.deepcopy(original)
        row = next(s for s in changed["sources"] if s["source_id"] == "upct-l4-temperature")
        row["approval_status"] = "approved"
        with patch("scripts.processors.build_portal_feed.validate_repository"), \
             patch("scripts.processors.build_portal_feed.Path.read_bytes",
                   return_value=json.dumps(changed).encode()):
            with self.assertRaisesRegex(ValueError, "new product approval"):
                build(ROOT)

    def test_fails_closed_when_inconsistent_source_manifests(self):
        with patch("scripts.processors.build_portal_feed.validate_repository",
                   side_effect=ValueError("inconsistent manifests")):
            with self.assertRaisesRegex(ValueError, "inconsistent manifests"):
                build(ROOT)

if __name__ == "__main__":
    unittest.main()
