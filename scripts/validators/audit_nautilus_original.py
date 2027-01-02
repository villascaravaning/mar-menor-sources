"""Read-only, version-pinned audit of the s-Nautilus original archive file.

Reports structural and screening counts, never measurement values or products.
The source file must be obtained separately from the publisher. This module
does not fetch data, change source bytes, infer units or approve publication.
"""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

RECORD = "11359174"
SIZE = 59233
MD5 = "196038133807187cadcb72d2aa5c2b30"
SHA256 = "7fbaa0408962ee14028cb8b8554e1befcbccd286559d936bd46db93a3346cdf4"
HEADER = ("Time", "Depth", "DO", "EC", "T", "TBox", "Batt3")
NUMERIC = HEADER[1:]
# Screening limit from the associated research paper, not a sensor calibration.
DEPTH_SCREEN_M = Decimal("7")
DATE_PATTERN = re.compile(r"[0-9]{1,2}/[0-9]{1,2}/[0-9]{4} [0-9]{1,2}:[0-9]{2}:[0-9]{2}")
NUMBER_PATTERN = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def verify_original(payload: bytes) -> dict:
    md5 = hashlib.md5(payload, usedforsecurity=False).hexdigest()
    sha256 = hashlib.sha256(payload).hexdigest()
    if (len(payload), md5, sha256) != (SIZE, MD5, SHA256):
        raise ValueError("Source byte length or version-pinned checksum mismatch")
    return {"bytes": len(payload), "publisher_md5": md5, "audit_sha256": sha256}


def scan(payload: bytes) -> dict:
    """Parse strictly; report counts only. No repair, dropping or imputation."""
    reader = csv.reader(io.StringIO(payload.decode("utf-8"), newline=""), strict=True)
    if tuple(next(reader, [])) != HEADER:
        raise ValueError("Unexpected source header")
    dates, row_counts = [], Counter()
    zero, negative = dict.fromkeys(NUMERIC, 0), dict.fromkeys(NUMERIC, 0)
    above, paired_zero = 0, 0
    for line, row in enumerate(reader, 2):
        if len(row) != len(HEADER) or not DATE_PATTERN.fullmatch(row[0]):
            raise ValueError(f"Invalid record shape or time label at row {line}")
        try:
            date = datetime.strptime(row[0], "%d/%m/%Y %H:%M:%S")
            values = {}
            for key, raw in zip(NUMERIC, row[1:]):
                if not NUMBER_PATTERN.fullmatch(raw):
                    raise ValueError("Invalid numeric token")
                value = Decimal(raw)
                if not value.is_finite():
                    raise ValueError("Nonfinite numeric token")
                values[key] = value
        except (ValueError, InvalidOperation) as exc:
            raise ValueError(f"Invalid record at row {line}") from exc
        dates.append(date)
        row_counts[tuple(row)] += 1
        for key, value in values.items():
            zero[key] += int(value == 0)
            negative[key] += int(value < 0)
        above += int(values["Depth"] > DEPTH_SCREEN_M)
        paired_zero += int(values["EC"] == values["T"] == 0)
    if not dates:
        raise ValueError("No data rows")
    days = {d.date() for d in dates}
    gaps = [int((b - a).total_seconds()) for a, b in zip(dates, dates[1:])]
    ordered_dates = sorted(set(dates))
    chronological_gaps = [
        int((b - a).total_seconds()) for a, b in zip(ordered_dates, ordered_dates[1:])
    ]
    first, last = min(dates), max(dates)
    return {
        "rows": len(dates),
        "columns": list(HEADER),
        "strict_shape_and_finite_numeric_parse": True,
        "distinct_time_labels": len(ordered_dates),
        "duplicate_time_labels_excess": len(dates) - len(ordered_dates),
        "exact_duplicate_rows_excess": len(dates) - len(row_counts),
        "backward_adjacent_time_labels": sum(gap < 0 for gap in gaps),
        "equal_adjacent_time_labels": sum(gap == 0 for gap in gaps),
        "first_label_date": first.date().isoformat(),
        "last_label_date": last.date().isoformat(),
        "date_labels_inclusive_span_days": (last.date() - first.date()).days + 1,
        "dates_represented": len(days),
        "maximum_adjacent_distinct_time_label_gap_seconds": max(chronological_gaps, default=0),
        "zero_counts": zero,
        "negative_counts": negative,
        "depth_raw_above_stated_metres_screen_7": above,
        "paired_ec_and_temperature_zero_rows": paired_zero,
    }


def audit(payload: bytes) -> dict:
    integrity = verify_original(payload)
    return {
        "source_id": "zenodo-nautilus-11359174",
        "record_url": "https://zenodo.org/records/" + RECORD,
        "version_doi": "10.5281/zenodo." + RECORD,
        "filename": "s-Nautilus_Dataset.txt",
        "integrity": integrity,
        "observed_date_format": "day/month/year hour:minute:second",
        "timezone_verified": False,
        "counts": scan(payload),
        "release_status": "blocked",
        "approved_environmental_products": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Local exact original file (not committed)")
    args = parser.parse_args()
    print(json.dumps(audit(args.original.read_bytes()), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
