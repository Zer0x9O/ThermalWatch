"""Compare saved CPU package readings with a local HWiNFO CSV, offline."""
import argparse
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import statistics

from .validation_diagnostics import explain


def decode(path):
    """Accept Windows PowerShell output, UTF-8 and legacy Western CSV exports."""
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")


def table(path):
    """Keep repeated headers distinct by using one-based physical column numbers."""
    lines = decode(path).splitlines()
    if not lines:
        raise ValueError("Empty CSV")
    separator = max(",;\t", key=lines[0].count)
    rows = csv.reader(lines, delimiter=separator, strict=True)
    header = [s.strip() for s in next(rows)]
    if len(header) < 3:
        raise ValueError("Expected date, time and at least one sensor column")
    return header, rows


def split_footer(header, rows):
    """Accept an expanded footer only when all original sensor positions match."""
    content = [row for row in rows if any(cell.strip() for cell in row)]
    groups = [""] * len(header)
    if len(content) < 2 or any(cell.strip() for cell in content[-1][:2]):
        return content, groups

    # The final empty field in HWiNFO exports is a delimiter, not a sensor.
    def fields(row):
        return row[:-1] if row and not row[-1].strip() else row

    final = [cell.strip() for cell in content[-2]]
    initial = fields(header)
    expanded = fields(final)
    if (len(content[-1]) != len(final) or expanded[:len(initial)] != initial
            or len(expanded) < len(initial)):
        raise ValueError("Inconsistent HWiNFO footer or changed sensor order")
    if final != header and (len(expanded) == len(initial) or
                            bool(final[-1]) != bool(header[-1])):
        raise ValueError("Unexpected HWiNFO header layout")

    # Keep only channels present at the start. Never shift or pad a CPU reading.
    groups[:len(initial)] = [cell.strip() for cell in content[-1][:len(initial)]]
    records = []
    for line, row in enumerate(content[:-2], 2):
        if len(row) == len(header):
            records.append(row)
        elif len(row) == len(final) and (header[-1] or not row[-1].strip()):
            records.append(row[:len(initial)] + header[len(initial):])
        else:
            raise ValueError(f"Unexpected column count at CSV line {line}")
    return records, groups


def number(raw):
    """Preserve measured zero. Reject booleans, placeholders and non-finite data."""
    if raw is None or isinstance(raw, bool):
        return None
    try:
        value = float(str(raw).strip().replace(",", "."))
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def series(path, sensor=None, *, include_plan=False):
    """Use one stable package ID. Never combine two processors or fill a gap."""
    doc = json.loads(decode(path))
    if not isinstance(doc, dict) or doc.get("Source") != "LibreHardwareMonitorLib" or not doc.get("Scans"):
        raise ValueError("Expected the CPU helper's --series JSON")
    if doc.get("Error") or doc.get("CleanupError") or doc.get("ExitCode") != 0:
        raise ValueError("Resolve helper errors or missing package readings before comparison")
    known, frames = set(), []
    for scan in doc["Scans"]:
        stamp = datetime.fromisoformat(scan["StartedUtc"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("Missing UTC offset in helper timestamp")
        values = {}
        for cpu in scan["CPUs"]:
            for reading in cpu["Packages"]:
                key = reading["Id"]
                if not key or key in values or reading["Unit"] != "°C":
                    raise ValueError("Missing or duplicate package ID, or unexpected unit")
                known.add(key)
                values[key] = None if cpu.get("Error") or reading.get("Error") else number(reading["Value"])
        frames.append((stamp, values))
    if sensor is None and len(known) == 1:
        sensor = next(iter(known))
    if not sensor or sensor not in known:
        raise ValueError("Select --sensor from " + ", ".join(sorted(known)))
    # Older captures may not include the requested count. Never infer it from received rows.
    samples = [(stamp, values.get(sensor)) for stamp, values in frames]
    if include_plan:
        return sensor, samples, doc.get("PlannedScans")
    return sensor, samples


def reference(header, rows, column, date_order, offset):
    """Read a single Celsius package column using the log's local date convention."""
    if not 3 <= column <= len(header):
        raise ValueError("Column outside CSV sensor range")
    label = header[column - 1]
    if not re.fullmatch(r"CPU Package\s*\[°C\](?:\s*\[\d+\])?", label, re.I):
        raise ValueError("Select a CPU Package [°C] column from --list")
    zone = datetime.strptime(offset, "%z").tzinfo
    out = []
    records, _ = split_footer(header, rows)
    for line, row in enumerate(records, 2):
        if not any(cell.strip() for cell in row):
            continue
        # HWiNFO may repeat the column names at the end of a log.
        if [s.strip() for s in row] == header:
            continue
        if len(row) != len(header):
            raise ValueError(f"Unexpected column count at CSV line {line}")
        try:
            parts = re.split(r"[./-]", row[0].strip())
            if len(parts) != 3:
                raise ValueError
            calendar = dict(zip(date_order, map(int, parts)))
            clock = row[1].strip().replace(",", ".")
            # HWiNFO may omit leading zeros in any of the three time fields.
            match = re.fullmatch(r"([0-9]{1,2}):([0-9]{1,2}):([0-9]{1,2})(?:[.]([0-9]{1,6}))?", clock)
            if not match:
                raise ValueError
            hour, minute, second = map(int, match.groups()[:3])
            micros = int((match[4] or "").ljust(6, "0"))
            stamp = datetime(calendar["y"], calendar["m"], calendar["d"],
                             hour, minute, second, micros)
            if calendar["y"] < 1000:
                raise ValueError
        except ValueError:
            raise ValueError(f"Check --date-order and 24-hour time at CSV line {line}") from None
        # Apply the recorded UTC offset rather than the analysis computer's local zone.
        out.append((stamp.replace(tzinfo=zone), number(row[column - 1])))
    return out


def compare(samples, reference_rows, tolerance_ms):
    """Match the closest available pairs first without reusing any CSV row."""
    if not 0 < tolerance_ms <= 2000:
        raise ValueError("Use a tolerance between 1 and 2000 ms")
    # The tolerance applies to each pair. Never shift a whole trace to improve agreement.
    candidates = []
    for i, (stamp, value) in enumerate(samples):
        if value is None:
            continue
        for j, (other, reading) in enumerate(reference_rows):
            lag = (other - stamp).total_seconds() * 1000
            if reading is not None and abs(lag) <= tolerance_ms:
                candidates.append((abs(lag), i, j, lag))
    matched, used = {}, set()
    # Sorting by absolute lag, then scan and row index, makes ties reproducible.
    # Greedy matching may leave a finite scan unmatched when two scans share a neighbor.
    for _, i, j, lag in sorted(candidates):
        if i not in matched and j not in used:
            matched[i] = (j, lag)
            used.add(j)
    # Explain the finished assignment without changing the B7 selection rule.
    diagnostics = explain(samples, reference_rows, matched, tolerance_ms)
    if not matched:
        reasons = ", ".join(f"{k}={v}" for k, v in diagnostics["reason_counts"].items())
        raise ValueError("No matched readings. " + (reasons or "No scans collected."))
    # Report every paired observation so a short series remains auditable.
    pairs, errors = [], []
    for i in sorted(matched):
        j, lag = matched[i]
        value, other = samples[i][1], reference_rows[j][1]
        # Positive temperature bias means the helper read higher. Lag uses the opposite
        # order because it describes when the reference arrived relative to scan start.
        delta = value - other
        errors.append(abs(delta))
        pairs.append(dict(scan=i+1, utc=samples[i][0].astimezone(timezone.utc).isoformat(),
                          lag_ms=round(lag, 3), thermalwatch_c=value, reference_c=other,
                          difference_c=round(delta, 3)))
    # A constant series has no defined Pearson correlation.
    left = [p["thermalwatch_c"] for p in pairs]
    right = [p["reference_c"] for p in pairs]
    corr = None
    if len(set(left)) > 1 and len(set(right)) > 1:
        corr = round(statistics.correlation(left, right), 4)
    # Use only matched pairs in the statistics. Unmatched indices are one-based.
    # Correlation measures co-variation and cannot certify sensor calibration.
    return dict(bias_c=round(statistics.mean(a-b for a,b in zip(left, right)), 3),
                pearson_r=corr, median_lag_ms=statistics.median(p["lag_ms"] for p in pairs),
                scans=len(samples), matched=len(pairs), missing_cpu=sum(v is None for _, v in samples),
                unmatched_scans=[i+1 for i in range(len(samples)) if i not in matched],
                mae_c=round(statistics.mean(errors), 3),
                rmse_c=round(math.sqrt(statistics.mean(x*x for x in errors)), 3),
                median_absolute_c=round(statistics.median(errors), 3),
                maximum_absolute_c=max(errors), pairs=pairs, **diagnostics)


def main():
    """Report only relevant headings or comparison data. Never launch the probe."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="List CPU Package columns")
    mode.add_argument("--series", type=Path, help="Saved helper JSON")
    parser.add_argument("--column", type=int, help="One-based CSV column")
    parser.add_argument("--sensor", help="ThermalWatch package sensor ID")
    parser.add_argument("--date-order", choices=["mdy", "dmy", "ymd"])
    parser.add_argument("--offset", help="Local UTC offset at capture, e.g. --offset=-05:00")
    parser.add_argument("--tolerance-ms", type=int, default=600)
    args = parser.parse_args()
    try:
        header, rows = table(args.csv)
        # Report only the group attached to each package column.
        rows, groups = split_footer(header, rows)
        # Retain physical column numbers, including duplicate temperature labels.
        if args.list:
            for index, label in enumerate(header, 1):
                if "cpu package" in label.lower():
                    # A missing footer means the group is unknown. Never guess from a column number.
                    print(index, label, groups[index - 1] or "(group unavailable)")
            return
        if not (args.column and args.date_order and args.offset):
            parser.error("Comparison requires --column, --date-order and --offset")
        sensor, samples, planned = series(args.series, args.sensor, include_plan=True)
        values = reference(header, rows, args.column, args.date_order, args.offset)
        summary = compare(samples, values, args.tolerance_ms)
        print(json.dumps(dict(sensor=sensor, planned_scans=planned, column=args.column, label=header[args.column-1],
                              group=groups[args.column - 1], tolerance_ms=args.tolerance_ms, **summary), indent=2, allow_nan=False))
    except (ValueError, TypeError, KeyError, OSError, csv.Error, OverflowError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
