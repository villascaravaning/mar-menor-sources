import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.validators.validate_historical_archive import inspect_directory


class ArchiveTests(unittest.TestCase):
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            result = inspect_directory(d, [{"name":"a.zip","size":1,"md5":"x"}])
            self.assertEqual(result[0]["status"], "missing")

    def test_checksum_failure(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.zip"
            p.write_bytes(b"bad")
            result = inspect_directory(d, [{"name":"a.zip","size":3,"md5":"x"}])
            self.assertEqual(result[0]["status"], "failed")

    def test_unsafe_zip_path(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.zip"
            with zipfile.ZipFile(p, "w") as archive:
                archive.writestr("../bad.nc", b"CDF\x01")
            result = inspect_directory(d, [{"name":"a.zip","size":p.stat().st_size,
                                            "md5":hashlib.md5(p.read_bytes()).hexdigest()}])
            self.assertEqual(result[0]["status"], "failed")
