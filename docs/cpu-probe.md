# Windows CPU temperature probe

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

[LibreHardwareMonitor 0.9.6](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/tag/v0.9.6) includes PawnIO module updates. The [upstream hardware access discussion](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/discussions/2149) makes the absent driver a plausible explanation for the 19 unavailable readings. No comparison with a registered driver has been made on this laptop.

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
# Compile the project and run the ten checks without opening hardware.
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
2. Main dispatches the two explicit modes. The self-test checks classification using in-memory inputs without calling Computer.Open.
3. Probe enables CPU discovery, requests one update per CPU and closes the library in a finally block. A sample failure cannot replace the existing NVIDIA provider because this command runs separately.
4. Reading.From preserves nullable values. Found checks all processors independently of their model names. The helper prints JSON to standard output. A later Python adapter will map verified channels to the shared provider contract.

## Combined environment check

After a successful Release build, run `python -m thermalwatch doctor --sensors` in a standard terminal. The [laptop report](doctor.md#windows-laptop-baseline) reproduced the standalone result of 0 of 19 finite CPU channels while returning 19 of 23 NVIDIA counters. No driver is installed or enabled.
