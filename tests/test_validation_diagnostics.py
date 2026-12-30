"""Synthetic timestamps isolate alignment errors from sensor and driver behavior."""
from datetime import datetime, timedelta, timezone
import unittest

from thermalwatch.validate_cpu import compare
from thermalwatch.validation_diagnostics import explain


class DiagnosticsTests(unittest.TestCase):
    def at(self, ms):
        """Represent the two input clocks with one deterministic UTC origin."""
        return datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=ms)

    def test_boundary(self):
        # The 600 ms limit includes its endpoints.
        out = compare([(self.at(0), 0)], [(self.at(600), 0)], 600)
        self.assertEqual(out["reason_counts"], {"matched": 1})
        self.assertEqual(out["coverage_pct"], 100)

    def test_outside(self):
        with self.assertRaisesRegex(ValueError, "outside_window=1"):
            compare([(self.at(0), 10)], [(self.at(601), 10)], 600)

    def test_empty_reference(self):
        with self.assertRaisesRegex(ValueError, "no_reference_rows=1"):
            compare([(self.at(0), 10)], [], 600)

    def test_missing_helper(self):
        # A missing sample takes priority over a gap in the other file.
        report = explain([(self.at(0), None)], [], {}, 600)
        self.assertEqual(report["reason_counts"], {"missing_sample": 1})

    def test_null_reference(self):
        with self.assertRaisesRegex(ValueError, "missing_reference_value=1"):
            compare([(self.at(0), 10)], [(self.at(0), None)], 600)

    def test_competition(self):
        # Only the closer sample can claim this row.
        result = compare([(self.at(0), 2), (self.at(5), 3)], [(self.at(5), 4)], 600)
        self.assertEqual(result["reason_counts"], {"reference_already_used": 1, "matched": 1})
        self.assertEqual(result["unmatched_scans"], [1])

    def test_tie(self):
        # An equal distance falls back to the original reference row order.
        result = compare([(self.at(0), 4)], [(self.at(5), 7), (self.at(-5), 4)], 600)
        row = result["scan_diagnostics"][0]
        self.assertEqual(row["assigned_lag_ms"], 5)
        self.assertEqual(row["nearest_utc"], row["assigned_utc"])

    def test_gap_grouping(self):
        rows = [(self.at(0), 1), (self.at(3000), 2)]
        result = compare([(self.at(i), 1) for i in (0, 1000, 2000, 3000)], rows, 600)
        self.assertEqual(result["reference_gaps"][0]["scans"], [2, 3])
        self.assertEqual(result["reference_gaps"][0]["duration_ms"], 3000)
        self.assertEqual(result["finite_scans"], 4)
        self.assertEqual(result["coverage_pct"], 50)

    def test_nearest_missing(self):
        # The closest timestamp can be different from the assigned finite value.
        result = compare([(self.at(0), 4)], [(self.at(2), None), (self.at(6), 4)], 600)
        row = result["scan_diagnostics"][0]
        self.assertEqual((row["nearest_ms"], row["assigned_lag_ms"]), (2, 6))
