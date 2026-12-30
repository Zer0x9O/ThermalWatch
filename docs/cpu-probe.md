# Windows CPU temperature probe

## Manual CPU privilege comparison

Only the standalone Windows CPU helper accepts explicit administrator diagnostics. Standard commands still refuse administrator sampling. ThermalWatch never requests elevation automatically. See [CPU validation](cpu-validation.md) for the roles of LibreHardwareMonitorLib, PawnIO and HWiNFO64 and the offline comparison procedure.

### Reading a timed report

`PlannedScans` counts scheduled starts. `ActualScans` counts completed snapshots, including snapshots with missing values. Check the individual package entries before interpreting either number. The [Idle 01 comparison](cpu-validation.md) had 60 finite readings and 52 matches per reference group.

### Timed CPU package series

Use `--series --duration 60 --interval-ms 1000` for a one-minute window. Duration accepts 1 to 300 whole seconds and interval accepts 500 to 5000 milliseconds up to the window length. Both options are required together in this order. On an administrator token append `--allow-elevated` last. The helper never requests elevation or writes files. The default series still collects six scans.

### Discovering CPU channels

From a standard terminal, run `dotnet $dll --discover` with the Release helper path defined below or supplied directly. The helper refreshes each CPU twice, one second apart, then prints the second snapshot. It reports the top-level CPU channels exposed by LibreHardwareMonitor. It does not save the report or change hardware settings.

Use only a reviewed, trusted build for a manual administrator comparison. The separate administrator command is `dotnet $dll --discover --allow-elevated`. Close the administrator window after testing. No automatic elevation occurs.

Compare entries by processor ID and sensor ID. Keep the original label, provider type and unit. Null means unavailable or unknown for that field. Preserve numeric zero and assess its plausibility separately. Distance to TjMax is a temperature difference. Do not include it in averages of core temperatures. Other temperature labels retain their provider type and require review before aggregation.

For discovery only, exit 0 indicates at least one finite channel, 1 indicates refusal, 2 indicates no finite channels and 3 indicates a processor, library or cleanup failure. Check individual channel errors even on success. Discovery alone cannot validate package accuracy or throttling.

### B6 laptop discovery on 2026-12-30

The Intel Core i7-10870H snapshots started at 14:23:15 UTC with standard privileges and 14:26:20 UTC with administrator privileges. Both reported exit 0 and no probe or cleanup errors. Counts below show finite values divided by exposed channels.

| Category | Standard | Administrator |
| --- | ---: | ---: |
| Load | 18/18 | 18/18 |
| Temperature | 0/11 | 11/11 |
| Thermal headroom | 0/8 | 8/8 |
| Clock | 0/8 | 9/9 |
| Power | 4/4 (all zero) | 4/4 |
| Voltage | Absent | 9/9 |
| Total | 22/49 | 59/59 |

All 49 standard IDs matched by processor and sensor ID with identical labels, types, categories and units. Of those, 27 missing values became finite. The additional ten channels comprised bus speed (100.36 MHz), CPU Core voltage (1.204 V) and eight individual core voltages. Neither inventory exposed a dedicated throttling channel.

The elevated snapshot showed a package temperature of 63 °C, a core average of 61.5 °C and a minimum distance to TjMax of 37 °C. The eight core clocks ranged from 4114.92 to 4315.65 MHz. CPU Total was 0.58% in the standard run and 0.69% in the elevated run.

| Provider label | Standard (W) | Administrator (W) |
| --- | ---: | ---: |
| CPU Package | 0 | 20.60 |
| CPU Cores | 0 | 15.38 |
| CPU Memory | 0 | 1.15 |
| CPU Platform | 0 | 66.17 |

Keep each power domain separate. The four standard zeros require verification. These snapshots were taken about three minutes apart and cannot isolate the cause of the difference. Repeat at comparable loads and compare matching domains against a second tool before relying on the readings. Independent accuracy and desktop compatibility remain open.

### Laptop results on 2026-12-30

The Windows 11 laptop used an Intel Core i7-10870H and the Release CPU helper with LibreHardwareMonitorLib. PawnIO was installed and running during the comparison. The standard probe exposed 19 entries with no finite values. Administrator access with explicit consent returned all 19 values.

| Token | Probe arguments | Finite entries | Exit |
| --- | --- | --- | --- |
| Standard | `--once` | 0/19 | 2 |
| Standard | `--once --allow-elevated` | Refused before sampling | 1 |
| Administrator | `--once` | Refused before sampling | 1 |
| Administrator | `--once --allow-elevated` | 19/19 | 0 |
| Administrator | `--series --allow-elevated` | 19/19 each scan | 0 |

The single reading at 13:53:53 UTC reported CPU Package at 69 °C, Core Max at 69 °C and Core Average at 66 °C. Cores 1 through 8 reported 65, 66, 69, 66, 66, 65, 63 and 68 °C. Their distances to TjMax were 35, 34, 31, 34, 34, 35, 37 and 32 °C. These eight margins measure headroom. The 19 entries include summary values and margins.

| Scan | Start UTC (milliseconds) | CPU Package (°C) |
| --- | --- | --- |
| 1 | 13:54:49.519 | 65 |
| 2 | 13:54:50.656 | 63 |
| 3 | 13:54:51.792 | 63 |
| 4 | 13:54:52.927 | 62 |
| 5 | 13:54:54.063 | 62 |
| 6 | 13:54:55.200 | 78 |

The package identifier was `/intelcpu/0/temperature/10` throughout this run. Resolve labels per device on other systems. The six starts spanned 5.681 seconds. The median was 63 °C and the mean was 65.5 °C. Both elevated runs completed without reported sampling or cleanup errors.

These results establish access on this configuration. They do not establish sensor accuracy, the exact driver permission involved, or desktop compatibility. No synchronized workload or throttle data explains the last sample. Earlier unavailable readings below describe earlier tests.

### Repeating the comparison

Build and test from a standard terminal. Use the same trusted Release DLL for both runs. Compare `dotnet $dll --once` with `dotnet $dll --once --allow-elevated` in a separate administrator terminal. For six scans use `--series` in place of `--once`. Close the administrator window afterward.

Check Administrator, package values, errors and exit status. Code 1 means refusal, 2 means no finite package candidate, 3 indicates an error and 0 indicates a finite candidate. A finite value alone cannot establish accuracy. Record the results separately from simulated data.


[CPU decision](decisions/0002-windows-cpu-sensors.md) · [Source](../helpers/ThermalWatch.CpuProbe/Program.cs) · [Tests](../helpers/ThermalWatch.CpuProbe/ProbeTests.cs)

## Evidence so far

On the i7-10870H laptop, the isolated build check restored LibreHardwareMonitorLib 0.9.6 with SDK 10.0.405 and loaded the library on runtime 10.0.16. That check inspected types only. The repository helper also compiled successfully. The desktop comparison is pending.

## Laptop sensor results

On 2026-12-29 at 18:54:54 UTC, the Release build ran once on the Intel Core i7-10870H under standard permissions. The working tree included the B4 changes on top of commit `87fccbc`. All 25 Python tests and all 10 C# self-checks passed. The helper used LibreHardwareMonitorLib 0.9.6.

| Channel group | Discovered | Finite values |
| --- | ---: | ---: |
| CPU Package | 1 | 0 |
| Core temperatures | 8 | 0 |
| Core distances to TjMax | 8 | 0 |
| Core Max and Core Average | 2 | 0 |

The package label matched at `/intelcpu/0/temperature/10`. Its `PackageCandidate` flag was true because the label matched. The report's `PackageCandidateFound` flag was false because no matching channel had a finite value. Exit code 2 preserves that distinction. The scan and cleanup reported no top-level exception.

All 19 output values were null. The helper maps both absent and non-finite inputs to null, so this report cannot distinguish them. No measured temperature or evidence of overheating came from this scan. The cause remains undetermined.

### Driver registration check

The laptop returned no matching entries in Win32_SystemDriver. The command below returned Windows error 1060.

```powershell
# Read the existing service registration without starting or changing the driver.
sc.exe query PawnIO
```

[Microsoft's service error reference](https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--1000-1299-) identifies 1060 as an absent service registration. A stopped service would still have a registration. This result does not indicate a permission denial.

[LibreHardwareMonitor 0.9.6](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/tag/v0.9.6) includes PawnIO module updates. The [upstream hardware access discussion](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/discussions/2149) motivated a follow-up test. The [comparison](doctor.md#pawnio-comparison) reproduced all 19 missing readings with the service running.

For an optional comparison, record the driver version, service state and privilege level before repeating the same probe. Keep the helper binary, processor and standard permissions unchanged. Compare readings by identifier and label. If values remain unavailable, investigate access separately. Follow the [security policy](../SECURITY.md) and leave the NVIDIA path independent.

### Repeat the inventory check

Check driver visibility without changing system settings. A matching entry only shows that Windows lists a driver. It cannot establish that the library can use it. A failed query and an empty query are separate outcomes.

```powershell
# Limit output to matching driver names and state.
try {
    $drivers = @(Get-CimInstance -ClassName Win32_SystemDriver -Filter "Name LIKE '%PawnIO%' OR DisplayName LIKE '%PawnIO%'" -ErrorAction Stop)
    if ($drivers.Count) {
        $drivers | Select-Object Name, DisplayName, State, StartMode
    } else {
        Write-Output "No matching PawnIO driver entry returned."
    }
} catch {
    Write-Warning $_.Exception.Message
}
```

Record the result separately. Do not infer that a driver is required or that access was denied from this scan alone. Verify a finite package value against an independent reading before mapping it to a live channel.

## Run from the repository root

Use a normal Windows PowerShell terminal. The build downloads dependencies through NuGet. The probe requests CPU sensors through the library and does not ask for elevation or install drivers. It refuses an administrator token. Do not approve unexpected prompts or weaken Windows security settings.

```powershell
# Compile the project and run the fourteen checks without opening hardware.
$project = ".\helpers\ThermalWatch.CpuProbe"
dotnet build $project --configuration Release --source https://api.nuget.org/v3/index.json
if ($LASTEXITCODE -ne 0) { throw "Build failed" }
$dll = "$project\bin\Release\net10.0\ThermalWatch.CpuProbe.dll"
dotnet $dll --self-test
if ($LASTEXITCODE -ne 0) { throw "Self-test failed" }

# Run the physical probe once with a 20-second limit.
python -c "import subprocess,sys; sys.exit(subprocess.run(['dotnet',sys.argv[1],'--once'],timeout=20).returncode)" $dll
$LASTEXITCODE
```

A timeout stops the child process. If Python reports TimeoutExpired, record a timeout and do not reuse any partial output. Never launch a stale binary after a failed build.

## Read the result

| Exit | Meaning | Follow-up |
| --- | --- | --- |
| 0 | At least one finite CPU Package candidate | Compare with an independently labelled package sensor at a similar time and workload. |
| 1 | Usage, platform or privilege check failed | Read the terminal message. Confirm Windows and standard permissions. |
| 2 | CPU detected but no matching usable package reading | Inspect device errors, original labels and values. Preserve individual core measurements. |
| 3 | Initialization, enumeration or cleanup failed, or no CPU appeared | Record the reported error. The library may not identify the underlying cause. |

The helper reads temperature channels on top-level CPU devices only. Each reading retains its identifier, original label and Celsius unit. The exact package label match ignores case and outer whitespace. A matching label is provisional. Zero is preserved, while null and non-finite values remain unavailable. Timestamps delimit the scan in UTC. They do not establish the time of the hardware's last refresh.

No historical recording, browser integration, automatic privilege retry or thermal diagnosis occurs. Review identifiers and device labels before sharing results. For each physical check record the processor, revision, access level, time, source, label, unit, value or error, and any independent comparison. Do not infer that a missing channel requires elevation.

## Code walkthrough

1. The [project file](../helpers/ThermalWatch.CpuProbe/ThermalWatch.CpuProbe.csproj) targets .NET 10 and pins the direct package version. It keeps C# compilation separate from Python.
2. Main dispatches the three explicit modes. The self-test checks classification using in-memory inputs without calling Computer.Open.
3. Probe enables CPU discovery, requests one update per CPU per scan and closes the library in a finally block. A sample failure cannot replace the existing NVIDIA provider because this command runs separately.
4. Reading.From preserves nullable values. Found checks all processors independently of their model names. The helper prints JSON to standard output. A later Python adapter will map verified channels to the shared provider contract.

## Repeated sampling experiment

The laptop event search returned Service Control Manager event 7045 for PawnIO installation at 14:27:55 local time on 2026-12-29. The filtered ten-minute System and Application output contained no explicit access denial. The filter suppressed query errors, so this observation cannot establish successful access or exclude a denial.

The post-installation one-shot check lasted about 89 milliseconds, including opening and closing the library. To test whether readings appear after the first update, keep a single library instance open for six refreshes under standard permissions. Wait one second between completed scans. Actual scan start times can be more than a second apart.

```powershell
# Rebuild with the existing restored package and fail before using an old binary.
$project = '.\helpers\ThermalWatch.CpuProbe'
dotnet build $project -c Release --no-restore
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
$dll = "$project\bin\Release\net10.0\ThermalWatch.CpuProbe.dll"
dotnet $dll --self-test
if ($LASTEXITCODE -ne 0) { throw 'Self-check failed' }

# A bounded child process keeps the test separate from the dashboard.
python -c "import subprocess,sys; sys.exit(subprocess.run(['dotnet',sys.argv[1],'--series'],timeout=25).returncode)" $dll
$LASTEXITCODE
```

Each scan reports the UTC start, CPU identifier, total and finite channel counts, package candidates and device errors. Exit 0 indicates a finite package candidate in at least one scan. Exit 2 means no finite package candidate in the completed series. Exit 3 indicates a device, initialization or cleanup problem. Exit 1 indicates an execution issue. A Python timeout is a failed run. Inspect individual scans for intermittent loss.

A later value would justify investigating startup timing. Six missing samples only show that the short delay did not help in this run. This experiment cannot establish the need for administrator access, rule out longer delays or diagnose overheating. No persistent session is created.

### Laptop series results

The Windows 11 laptop ran the Release helper against the Intel Core i7-10870H on 2026-12-29 under standard permissions after the PawnIO comparison. The library stayed open throughout. The build passed, as did 36 Python tests and 14 C# self-checks.

| Scan | UTC start, truncated to milliseconds | Finite channels | CPU Package |
| --- | --- | --- | --- |
| 1 | 19:39:30.871 | 0/19 | null |
| 2 | 19:39:31.887 | 0/19 | null |
| 3 | 19:39:32.904 | 0/19 | null |
| 4 | 19:39:33.908 | 0/19 | null |
| 5 | 19:39:34.912 | 0/19 | null |
| 6 | 19:39:35.928 | 0/19 | null |

The first and last scan starts were 5.057 seconds apart. The package identifier remained `/intelcpu/0/temperature/10`. All 114 channel observations were unavailable. No device, session or cleanup error was reported. The process returned 2 because no finite package candidate appeared.

A brief wait did not restore readings in this run. The result cannot establish a permission failure, exclude a longer delay or diagnose overheating. Keep the existing access controls. The next question is whether the probe can open the driver device.

If a local diagnostic trace is authorized, isolate the probe process by PID and look for a device open associated with PawnIO. Distinguish a successful open, a denied request and no observable event. A successful open alone does not establish that subsequent sensor requests worked. Keep raw traces out of the repository because they can include paths, account names and unrelated activity.

## Combined environment check

After a successful Release build, run `python -m thermalwatch doctor --sensors` in a standard terminal. The [laptop report](doctor.md#windows-laptop-baseline) reproduced the standalone result of 0 of 19 finite CPU channels while returning 19 of 23 NVIDIA counters. No driver is installed or enabled.
