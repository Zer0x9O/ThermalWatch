# Measurement quality and timing

**B8.1 offline diagnostics** · 30 December 2026 · Baseline commit `2d8f662`

The first milestone explains why each CPU package scan did or did not receive a reference match. Raw readings and B7 matches are preserved.

## Evidence from Idle 01

The i7-10870H helper returned 60 finite CPU package temperatures in 60 scheduled scans. The HWiNFO log contained 95 data rows over a longer recording window. The validator matched 52 scans to DTS and 52 to Enhanced at a 600 ms tolerance. Both groups missed the same eight scans.

The following intervals are consecutive HWiNFO timestamps in local time (UTC−05:00). Scan numbers start at one.

| Earlier row | Later row | Interval | Unmatched scans | Nearest row distance by scan |
| --- | --- | ---: | --- | --- |
| 10:13:03.198 | 10:13:06.186 | 2.988 s | 32, 33 | 1186 ms, 806 ms |
| 10:13:07.193 | 10:13:11.201 | 4.008 s | 36, 37, 38 | 1192 ms, 1821 ms, 819 ms |
| 10:13:11.201 | 10:13:13.192 | 1.991 s | 40 | 806 ms |
| 10:13:17.198 | 10:13:20.190 | 2.992 s | 46, 47 | 1186 ms, 803 ms |

Every missed scan had a nearest reference timestamp more than 600 ms away, even allowing reuse. The timestamps explain the missing matches. The reason for the logging gaps remains unknown.

The 52 paired observations raise a separate question. Mean absolute differences were 6.115 °C against DTS and 6.327 °C against Enhanced. The two HWiNFO groups themselves differed by 5.79 °C on average in absolute terms. The median paired reference time was about 188 ms earlier than the helper scan start. Timing differences may contribute to disagreement. The experiment cannot establish a calibration offset or identify the more accurate source.

## B8.1 • Explain unmatched scans

The offline validator keeps the B7 pairing algorithm, units and default tolerance. The CPU helper and privileges are unchanged. Sensor ID, group and column apply to the entire report.

- `planned_scans` comes from the helper and is null when omitted. `collected` counts snapshots and `finite_scans` counts finite package values.
- `coverage_pct` is 100 times matched pairs divided by collected scans.
- `reason_counts` includes the observed outcomes. `scan_diagnostics` gives scan-level evidence.
- `reference_gaps` groups unmatched scans by the two enclosing UTC timestamps. Duration is the interval between rows. It does not measure driver downtime.
- If there are no matches the command returns an error with counts. Invalid captures and helper failures are rejected before alignment.

## Design decisions

| Decision | B8.1 scope and next steps |
| --- | --- |
| Detailed evidence | Report reasons, source identity and timestamps for offline comparisons. |
| Original measurements | Preserve raw values. Future manual calibration must remain optional and traceable. |
| Dashboard | Plan individual indicators and a dedicated diagnostics view. |
| Gaps | Preserve missing readings and group reference intervals. Explain causes only with evidence. |
| Runtime performance | Plan opt-in resource, provider, sampling, storage and dashboard timing reports. |
| External references | Start with HWiNFO. Plan adapters for NVIDIA-SMI, Core Temp and other sources with explicit sensor mapping. |

## Reason priority

Evaluate the following conditions in order for each scan. Reject an invalid schema or ambiguous sensor selection before evaluating scans.

| Outcome | Evidence |
| --- | --- |
| `matched` | The existing one-to-one algorithm assigned a finite pair. |
| `missing_sample` | The selected package reading was absent, non-finite or accompanied by a reading error. |
| `no_reference_rows` | The CSV had no data timestamps. |
| `outside_window` | The scan was outside the reference time range with no row within tolerance. |
| `reference_gap` | The scan was between reference rows and no timestamp was within tolerance. |
| `missing_reference_value` | Rows were present within tolerance but none had a finite value for the selected column. |
| `reference_already_used` | Every eligible row was assigned to another scan. |

Record scan number, UTC scan start, selected package ID, reference group, column, nearest timestamp distance and assigned lag where available. Preserve the distinction between the nearest timestamp and the row actually assigned. Resolve ties by original CSV row order. Define lag as reference time minus scan start and temperature difference as helper minus reference.

Report scheduled, collected, finite and matched counts separately. Use collected scans as the denominator for match coverage. For Idle 01, collection was 60/60 and match coverage was 52/60 (86.7%). When no pairs exist, preserve the existing command error and give the reason counts. Do not publish zero error metrics for an empty comparison.

## B8.2 • Planned sensor quality checks

- Retain provider, device ID, sensor ID, source label, unit and measurement category. Keep duplicate package groups distinct.
- Store a finite zero as measured. Flag questionable power readings for review only with supporting context. An idle utilization of zero is valid.
- Mark access denial only when a provider explicitly reports it. Preserve unknown causes when a provider returns no value.
- Use evidence of an old timestamp or failed refresh to identify stale readings. Repeated temperatures alone cannot prove staleness.
- Keep temperature differences such as distance to TjMax separate from absolute temperatures. Never average multiple power domains or substitute missing readings with zero.

## Verification and next experiment

1. Run synthetic fixtures covering each reason, exactly 600 ms versus 601 ms, tied timestamps, duplicate labels, missing rows and one-to-one competition. Include a constant-temperature case with undefined correlation.
2. Replay Idle 01 privately. Require identical matched scan numbers and B7 metrics for both columns, with exactly eight reference gaps and zero missing helper readings. Keep real exports under the ignored `output/validation/` directory.
3. Repeat the idle experiment with a new run name, the same one-second target intervals and the same 600 ms tolerance. Begin reference logging five seconds early and stop five seconds late. Record power mode, polling settings, software versions and any background workload changes.
4. Inspect reference gaps and match coverage first. Compare both groups using the original tolerance. If the two groups have different matched sets, also report their common subset. Keep conclusions about timing separate from conclusions about sensor accuracy.
5. Update the validation guide, algorithm notes, tests and changelog with observed results. Keep raw recordings private. No calibration or preferred reference group is proposed.

The next checkpoint is B8.2. Defer dashboard integration and automated quality decisions until the diagnostic evidence is reproducible.
