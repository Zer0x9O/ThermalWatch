"""Exercise offline matching with synthetic fixtures and no hardware access."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from thermalwatch.validate_cpu import compare, number, reference, series, table


class ValidationTests(unittest.TestCase):
    # Shared UTC instant for unambiguous offset and tolerance checks.
    t = datetime(2026, 12, 30, 14, tzinfo=timezone.utc)
    header = ["Date", "Time", "CPU Package [°C]", "CPU Package [°C]"]

    # Missing values must stay distinct from a valid measured zero.
    def test_numbers(self):
        self.assertEqual(number("0"), 0)
        for missing in ("N/A", "NaN", "inf", None, True):
            self.assertIsNone(number(missing))

    def test_windows_csv(self):
        # Select the second identical heading and ignore a repeated footer.
        with TemporaryDirectory() as folder:
            path = Path(folder) / "sample.csv"
            heading = ";".join(self.header)
            path.write_text(heading+"\n30.12.2026;9:00:00.000;45;62,5\n"+heading, encoding="cp1252")
            self.assertEqual(reference(*table(path), 4, "dmy", "-0500"), [(self.t, 62.5)])

    def test_variable_width_clock(self):
        # A decimal fraction is a fraction of a second, including leading zeros.
        rows = [["30.12.2026", "9:4:7.039", "63", "64"]]
        result = reference(self.header, rows, 3, "dmy", "-05:00")
        self.assertEqual(result[0][0], self.t + timedelta(minutes=4, seconds=7, milliseconds=39))

    def test_group_footer(self):
        # Group labels distinguish duplicate headings and never count as samples.
        from thermalwatch.validate_cpu import split_footer
        rows = [["30.12.2026", "9:49:7.390", "79", "64"], self.header,
                ["", "", "CPU: DTS", "CPU: Enhanced"]]
        self.assertEqual(split_footer(self.header, rows)[1][3], "CPU: Enhanced")
        self.assertEqual([v for _, v in reference(self.header, rows, 4, "dmy", "-0500")], [64])

    def test_bad_time(self):
        # Relax field width only. Invalid seconds remain an error.
        with self.assertRaises(ValueError):
            reference(self.header, [["30.12.2026", "9:49:60", "63", "64"]], 3, "dmy", "-0500")

    def test_appended_sensor(self):
        # Model a sensor appearing at the end of a log with a trailing comma.
        from thermalwatch.validate_cpu import split_footer
        header = self.header + [""]
        rows = [["30.12.2026", "9:00:00", "65", "70", ""],
                ["30.12.2026", "9:00:01", "66", "69", "1.0", ""],
                self.header + ["VID [V]", ""], ["", "", "DTS", "Enhanced", "GPU", ""]]
        self.assertEqual(split_footer(header, rows)[1][3], "Enhanced")
        self.assertEqual([v for _,v in reference(header, rows, 4, "dmy", "-0500")], [70, 69])

    def test_shifted_schema(self):
        # Insertion before a selected CPU column makes its identity ambiguous.
        with self.assertRaises(ValueError):
            reference(self.header, [["Date", "Time", "New", *self.header[2:]],
                                    ["", "", "A", "B", "C"]], 3, "dmy", "-0500")

    def test_constant_trace(self):
        # A single pair has a signed difference but no meaningful correlation.
        result = compare([(self.t, 60)], [(self.t, 62)], 600)
        self.assertIsNone(result["pearson_r"])
        self.assertEqual(result["bias_c"], -2)

    # The same package label can also designate power in watts.
    def test_wrong_metric(self):
        with self.assertRaises(ValueError):
            reference(["Date", "Time", "CPU Package [W]"], [], 3, "mdy", "+0000")

    # Do not compute a zero error when no timestamps overlap.
    def test_no_overlap(self):
        with self.assertRaises(ValueError):
            compare([(self.t, 1)], [(self.t+timedelta(seconds=1), 2)], 600)

    # One reference reading can support only one matched pair.
    def test_no_reuse(self):
        out = compare([(self.t, 1), (self.t, 2), (self.t, None)], [(self.t, 1)], 600)
        self.assertEqual(out["unmatched_scans"], [2, 3])
        self.assertEqual(out["missing_cpu"], 1)

    # Absolute errors of 3 and 4 yield MAE 3.5 and RMSE sqrt(12.5).
    def test_metrics(self):
        later = self.t+timedelta(seconds=1)
        out = compare([(self.t, 65), (later, 62)], [(self.t, 62), (later, 66)], 600)
        self.assertEqual((out["mae_c"], out["rmse_c"], out["maximum_absolute_c"]), (3.5, 3.536, 4))

    def test_series(self):
        # PowerShell may produce a UTF-16 JSON file with multiple package IDs.
        with TemporaryDirectory() as folder:
            path = Path(folder) / "run.json"
            readings = [dict(Id=k, Value=54, Unit="°C") for k in ("a", "b")]
            scan = dict(StartedUtc=self.t.isoformat(), CPUs=[dict(Packages=readings)])
            path.write_text(json.dumps(dict(Source="LibreHardwareMonitorLib", ExitCode=0, Scans=[scan])), encoding="utf-16")
            with self.assertRaises(ValueError):
                series(path)
            self.assertEqual(series(path, "a"), ("a", [(self.t, 54)]))
