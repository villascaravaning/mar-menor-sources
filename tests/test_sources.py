import unittest
from scripts.validators.validate_sources import validate

class SourceTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(validate([]), 0)
    def test_unlicensed(self):
        with self.assertRaises(AssertionError):
            validate([{"source_id":"test","approval_status":"approved"}])
