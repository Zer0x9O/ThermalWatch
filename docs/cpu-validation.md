# Comparing CPU package temperature

B7 compares the saved CPU helper series with a CSV from HWiNFO64. This is a software cross-check of the same processor. Agreement alone cannot establish physical accuracy. The first laptop comparison is recorded below.

## Roles

| Component | Role |
| --- | --- |
| ThermalWatch.CpuProbe | Standalone C# helper for bounded diagnostics |
| LibreHardwareMonitorLib 0.9.6 | Library used by the helper to refresh hardware and enumerate CPU sensors |
| PawnIO | Optional Windows driver used by supported low-level library interfaces. Version 2.2.0 was present during laptop testing. |
| NVIDIA NVML and nvidia-ml-py | Separate GPU collection path |
| [HWiNFO64](https://www.hwinfo.com/download/) | Optional external reference for a manually exported log |
| thermalwatch.validate_cpu | Standard-library Python command that reads two local files |

The laptop returned finite temperature values under elevation with PawnIO running. The experiment did not isolate the driver's contribution. Installing HWiNFO is unnecessary for regular ThermalWatch use. Obtain it separately and follow its license. No HWiNFO files are bundled.

## Local recording paths

Run the examples from the ThermalWatch repository root. The convention for this guide is `output/validation/`. Git ignores the output directory. The validator also accepts explicit paths elsewhere. Existing recordings stay where they are.

```powershell
# Prepare local storage and verify the ignore rule before saving any measurements.
$folder = Join-Path (Get-Location) 'output/validation'
git check-ignore --quiet -- output/validation/example.csv
if ($LASTEXITCODE -ne 0) { throw 'Check the output directory ignore rule first.' }
New-Item -ItemType Directory -Force -Path $folder | Out-Null

# Choose a fresh run name for each trial and check for earlier files.
$run = 'Idle-02'
$csv = Join-Path $folder "HWiNFO-$run.csv"
$series = Join-Path $folder "ThermalWatch-$run.json"
if ((Test-Path $csv) -or (Test-Path $series)) { throw 'Choose a new run name.' }
$csv
$series
```

For an existing comparison, supply the original file paths or copy the two files into this directory. Keep raw logs private. Do not force-add ignored files.

## Capture on the same PC

1. Keep the workload stable. Start a new HWiNFO log at the CSV path printed above. Include CPU Package in Celsius. Record the date order, local UTC offset and polling interval. Aim for one-second polling.
2. Wait about five seconds. Run the reviewed Release helper from the repository root. This command shows the explicit administrator option used on the test laptop. Use a separate administrator terminal for that mode only. For standard sampling, remove the final flag.

```powershell
# Capture the local UTC offset and run a bounded series. Keep warnings on stderr.
Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'
$dll = '.\helpers\ThermalWatch.CpuProbe\bin\Release\net10.0\ThermalWatch.CpuProbe.dll'
$json = dotnet $dll --series --duration 60 --interval-ms 1000 --allow-elevated
if ($LASTEXITCODE -ne 0) { throw 'Inspect the helper result before continuing.' }
$json
```

3. Stop HWiNFO a few seconds after the series finishes. Copy only the JSON line. Close the administrator terminal. Use a standard text editor to save that line as UTF-8 at the JSON path printed above. Keep Python and the editor at standard privileges.
4. Return to the original standard terminal. Check the one-based package columns and the processor group for this particular export.

```powershell
# Confirm the selected file and identify eligible package channels.
python -m thermalwatch.validate_cpu $csv --list

# Example only. Substitute the actual column, date order and UTC offset.
python -m thermalwatch.validate_cpu $csv --series $series --column 117 --date-order dmy --offset=-05:00
```

Repeat the comparison for each relevant Celsius package group. Exclude power, maximum temperature and distance to TjMax columns. Resolve ambiguous headings before comparing.

The one-minute window schedules starts at seconds 0 through 59. Slow refreshes can skip slots. Compare planned starts, completed scans and matched pairs separately. The validator uses UTC scan starts to align overlapping logs offline.

The CSV must begin with date and 24-hour time columns and use four-digit years. Date orders are mdy, dmy and ymd. The reference heading must be CPU Package [°C], optionally followed by a bracketed index. The parser accepts comma, tab and semicolon separators. Use `--sensor` with the full package ID if the helper reports multiple packages. Capture a new run if the clock offset changes.

## Explaining missing pairs

Review `reason_counts`, `scan_diagnostics` and `reference_gaps` for each group. The [measurement quality guide](measurement-quality.md) explains the timing evidence and documents the four intervals found in Idle 01. The validator leaves measurements unchanged and computes error metrics on the original paired observations.

## Idle 01 paired laptop capture

The December 30, 2026 i7-10870H capture began at 15:12:33.373 UTC. ThermalWatch started all 60 scheduled scans, with a mean interval of 1000.151 ms. All 60 package readings were finite. The final scan started 8.91 ms after its target. A one-minute window schedules starts at seconds 0 through 59.

The 95 HWiNFO rows use day.month.year and UTC minus five hours. An iGPU VID field appeared after 47 data rows. The final header preserved all original sensor positions and identified columns 117 (DTS) and 149 (Enhanced). The parser ignores confirmed appended fields and refuses changes that shift the original headings.

With a 600 ms tolerance, each comparison paired 52 of 60 scans. Scans 32, 33, 36, 37, 38, 40, 46 and 47 had no match. Median reference time minus scan start was -187.8 ms. No missing values were interpolated.

| Metric | DTS | Enhanced |
| --- | ---: | ---: |
| Mean absolute difference (°C) | 6.115 | 6.327 |
| RMSE (°C) | 8.057 | 8.641 |
| Median absolute difference (°C) | 5 | 4 |
| Maximum absolute difference (°C) | 26 | 22 |
| Mean ThermalWatch minus reference (°C) | -2.808 | +0.481 |
| Pearson correlation | 0.2185 | 0.2368 |

At scan 22 ThermalWatch read 65 °C and DTS reported 91 °C about 182 ms earlier. The two HWiNFO groups differed by 5.79 °C on average in absolute terms across the same matches. These results show weak agreement in short-term changes. Timing and sensor semantics remain possible explanations. Neither source is a calibrated reference. Repeat with steadier reference logging before choosing a comparison group or correction.

### Reproduction and interpretation

The laptop reproduced the table above with both groups. All 49 Python tests and 47 C# checks passed. The 13 offline validator tests are part of that Python total. This verifies calculation consistency on the supplied files. The physical accuracy of the readings remains unresolved.

The paired fraction was 52/60 (86.7%) per group. Eight scans had finite package temperatures but no reference match. Negative lag means the reference timestamp came first. Median lag was approximately -187.792 ms. A small signed bias can hide large differences of opposite signs. Pearson correlation describes how readings vary together and is undefined for constant traces.

Run this example from the repository root with the original Idle 01 files. Use a standard terminal. Check group names and dates again for every new recording.

```powershell
# Use the two local files from the same recording window.
$csv = Join-Path '.' 'output/validation/HWiNFO-Idle-01.csv'
$series = Join-Path '.' 'output/validation/ThermalWatch-Idle-01.json'
python -m thermalwatch.validate_cpu $csv --list

# These one-based positions were verified only for Idle 01.
foreach ($column in 117, 149) {
    $raw = python -m thermalwatch.validate_cpu $csv --series $series --column $column --date-order dmy --offset=-05:00 --tolerance-ms 600
    if ($LASTEXITCODE -ne 0) { throw "Comparison failed for column $column" }
    ($raw | ConvertFrom-Json) | Select-Object group, scans, matched, unmatched_scans, mae_c, rmse_c, bias_c, pearson_r, median_lag_ms
}
```

For the next trial, retain both groups, record the polling interval and check for gaps before comparing temperatures. Avoid a correction offset based on this run.

## Laptop CSV format check

On December 30, 2026 the laptop export used day.month.year, a local 24-hour clock with variable-width fields and UTC minus five hours. The three reference rows spanned 4.006 seconds. The final group labels identified two Celsius package columns.

| Local time | DTS (117) | Enhanced (149) |
| --- | ---: | ---: |
| 09:49:07.390 | 63 | 63 |
| 09:49:09.395 | 79 | 64 |
| 09:49:11.396 | 67 | 69 |

These values verify import only. No matching ThermalWatch series was recorded in the supplied files. Run `--list` for every new CSV. Compare each group separately and report both results. Never average the two or select a group based on which agrees best. The observed two-second interval can limit matches with a six-scan series. Prefer a one-second reference interval when available.

## Reading the report

The command compares scan start times with reference timestamps. Positive lag means the reference timestamp is later. It greedily picks the closest available pairs within 600 ms, breaking ties in scan and CSV order. Each row is used once. No interpolation or replacement of missing data occurs. This method can leave scans unmatched. Check coverage and individual differences before interpreting averages. Adjust `--tolerance-ms` only for a documented timing reason (1 to 2000).

Each difference is ThermalWatch minus HWiNFO in °C. MAE is the mean absolute difference. RMSE is the square root of the mean squared difference. Median and maximum use absolute differences. Unmatched scans are excluded. Zero matches produce a command error. A successful command means a comparison was possible. It does not certify sensor accuracy.

Record versions, workload, timing, selected sensor IDs, matched count and error metrics. Repeat before drawing conclusions. Power, clocks, voltage, utilization and per-core comparisons need synchronized series of their own. Review output before sharing and keep raw logs private.
