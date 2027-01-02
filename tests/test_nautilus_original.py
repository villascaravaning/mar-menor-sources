"""Synthetic parser cases; no experimental measurements are embedded."""
import json
import unittest
from pathlib import Path
from scripts.validators.audit_nautilus_original import audit, scan, MD5, SHA256, SIZE

HEADER = b"Time,Depth,DO,EC,T,TBox,Batt3\n"
ROW = b"20/06/2022 10:00:00,1,1,1,1,1,1\n"


class NautilusAuditTests(unittest.TestCase):
    def test_exact_input_is_required(self):
        with self.assertRaisesRegex(ValueError, "checksum"):
            audit(HEADER + ROW)

    def test_day_first_and_duplicate_labels(self):
        report = scan(HEADER + ROW + ROW)
        self.assertEqual(report["rows"], 2)
        self.assertEqual(report["first_label_date"], "2022-06-20")
        self.assertEqual(report["duplicate_time_labels_excess"], 1)
        self.assertEqual(report["exact_duplicate_rows_excess"], 1)

    def test_screening_is_count_only_and_preserves_zero_rows(self):
        report = scan(HEADER + b"20/06/2022 10:00:00,8,2,0,0,1,1\n")
        self.assertEqual(report["depth_raw_above_stated_metres_screen_7"], 1)
        self.assertEqual(report["paired_ec_and_temperature_zero_rows"], 1)
        self.assertEqual(report["rows"], 1)
        self.assertEqual(report["zero_counts"]["T"], 1)
        self.assertNotIn("observations", report)

    def test_distinct_labels_in_chronological_order_without_sorting_original(self):
        earlier = ROW.replace(b"10:00:00", b"09:00:00")
        report = scan(HEADER + ROW + earlier + ROW)
        self.assertEqual(report["backward_adjacent_time_labels"], 1)
        self.assertEqual(report["maximum_adjacent_distinct_time_label_gap_seconds"], 3600)

    def test_incomplete_or_extra_fields_rejected(self):
        for row in [ROW.rstrip(b"\n") + b",1\n", ROW.replace(b",1\n", b"\n")]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                scan(HEADER + row)

    def test_invalid_times_and_values_rejected(self):
        for row in [
            ROW.replace(b"20/06/2022", b"31/06/2022"),
            ROW.replace(b",1,", b",NaN,", 1),
            ROW.replace(b",1,", b",Infinity,", 1),
            ROW.replace(b",1,", b",,", 1),
        ]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                scan(HEADER + row)

    def test_wrong_header_or_empty_input_rejected(self):
        for data in [b"", HEADER, HEADER.replace(b"Depth", b"depth") + ROW]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                scan(data)

    def test_committed_manifest_is_count_only_and_remains_blocked(self):
        manifest = json.loads(
            (Path(__file__).resolve().parents[1] / "metadata/nautilus-original-audit.json").read_text()
        )
        self.assertEqual(manifest["integrity"], {
            "bytes": SIZE, "publisher_md5": MD5, "audit_sha256": SHA256,
        })
        self.assertEqual(manifest["release_status"], "blocked")
        self.assertEqual(manifest["approved_environmental_products"], 0)
        self.assertFalse(manifest["timezone_verified"])
        counts = manifest["counts"]
        self.assertEqual(counts["rows"] - counts["distinct_time_labels"],
                         counts["duplicate_time_labels_excess"])
        self.assertEqual(counts["rows"], 1281)
        self.assertEqual(counts["depth_raw_above_stated_metres_screen_7"], 499)
        self.assertEqual(counts["paired_ec_and_temperature_zero_rows"], 347)
        self.assertNotIn("observations", manifest)
