"""Describe B7 pair assignments without altering raw values or matching decisions."""
from bisect import bisect_left
from collections import Counter
from datetime import timedelta, timezone


def utc(stamp):
    """Use one time basis for both files, including daylight offset conversions."""
    return stamp.astimezone(timezone.utc).isoformat()


def explain(samples, rows, matched, tolerance_ms):
    """Return a reason for every collected scan and evidence for each reference gap."""
    # Keep the original row index to break timestamp ties in file order.
    first = {}
    for index, (stamp, _) in enumerate(rows):
        first.setdefault(stamp, index)
    stamps = sorted(first)
    valid = sorted({stamp for stamp, value in rows if value is not None})
    limit = timedelta(milliseconds=tolerance_ms)
    counts = Counter()
    evidence = []
    gaps = {}
    for scan, (stamp, value) in enumerate(samples):
        pos = bisect_left(stamps, stamp)
        # The closest timestamp must be the preceding or following distinct time.
        nearby = stamps[max(0, pos-1):pos+1]
        nearest = min(nearby, key=lambda t: (abs(t-stamp), first[t]), default=None)
        distance = abs(nearest - stamp) if nearest is not None else None
        item = dict(scan=scan+1, utc=utc(stamp), assigned_lag_ms=None,
                    nearest_utc=utc(nearest) if nearest is not None else None,
                    nearest_ms=round(distance.total_seconds()*1000, 3) if distance is not None else None)
        if scan in matched:
            reason = "matched"
            row, lag = matched[scan]
            item.update(assigned_lag_ms=round(lag, 3), assigned_utc=utc(rows[row][0]))
        elif value is None:
            reason = "missing_sample"
        elif nearest is None:
            reason = "no_reference_rows"
        elif distance > limit:
            if pos == 0 or pos == len(stamps):
                reason = "outside_window"
            else:
                # Count the interval once even if several scans lie inside it.
                reason = "reference_gap"
                start, end = stamps[pos-1], stamps[pos]
                gap = gaps.setdefault((start, end), dict(
                    start_utc=utc(start), end_utc=utc(end),
                    duration_ms=round((end-start).total_seconds()*1000, 3), scans=[]))
                gap["scans"].append(scan+1)
        else:
            # A finite candidate left unmatched by the greedy pass was already taken.
            idx = bisect_left(valid, stamp-limit)
            eligible = idx < len(valid) and valid[idx] <= stamp+limit
            reason = "reference_already_used" if eligible else "missing_reference_value"
        counts[reason] += 1
        evidence.append(dict(item, reason=reason))
    return dict(reason_counts=dict(counts), scan_diagnostics=evidence,
                reference_gaps=list(gaps.values()), collected=len(samples),
                finite_scans=sum(v is not None for _, v in samples),
                coverage_pct=round(100*len(matched)/len(samples), 3) if samples else None)
