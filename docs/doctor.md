# Environment diagnostics

## Interpreting CPU diagnostics

Doctor refuses elevated sensor checks and never forwards the consent flag. On the tested laptop, a standard 0/19 temperature result coexisted with successful [standalone elevated sampling](cpu-probe.md). Discovery enumerated 59 channels across six categories when elevated.

The [offline comparison](cpu-validation.md) counts matched timestamps separately. A missing match does not imply that the CPU helper failed. Doctor does not require HWiNFO.


[Overview](../README.md) · [Driver decision](decisions/0008-optional-drivers.md) · [Threat model](../SECURITY.md#threat-model)

Run from a trusted ThermalWatch checkout with the usual virtual environment and a standard terminal. Only use a CPU helper you built or verified. The diagnostic does not verify binary signatures.

```powershell
# Check environment and Windows service registration without sampling.
python -m thermalwatch doctor

# Optionally collect a single CPU and NVIDIA report.
python -m thermalwatch doctor --sensors

# Display installation guidance offline. Nothing is downloaded or launched.
python -m thermalwatch doctor --driver-guide
```

## Reading the report

The first command lists OS, Python version and process bitness, .NET SDKs and runtimes found by the selected dotnet host, and the optional Python bindings. Windows adds CPU and adapter inventory, the exact PawnIO service query and Release DLL presence. A package version does not establish driver access. The per-process timeout is 10 seconds for version and service checks and 20 seconds for each Windows inventory query and sensor worker. Checks run sequentially.

| Result | Interpretation | Next step |
| --- | --- | --- |
| Not registered (1060) | The named service was absent | Skip it or read the guide |
| Registered, stopped or running | Windows lists the service | Check actual readings separately |
| State unconfirmed | Windows accepted the query but the state was not recognized | Inspect `sc.exe query PawnIO` locally |
| Access denied or query failed | Registration is unknown | Keep restrictions intact and record the error |
| CPU helper missing | No Release DLL at the expected path | Follow the [build instructions](cpu-probe.md) if CPU checks are wanted |
| CPU 0, zero finite readings | Labels were found but values are unavailable | Compare with the [laptop record](cpu-probe.md#laptop-sensor-results) |
| NVML unavailable | Driver or bindings could not supply a sample | Check the [NVIDIA dependency](dependencies.md) and run the existing live command |

Sensor mode runs the CPU helper on Windows and the NVIDIA worker independently. It shows readable and unavailable labels. A CPU package candidate still needs physical validation. Only a non-elevated Windows session can run both probes. The report is printed locally. No dashboard, installer, service change or recording is requested. Device names and versions can identify a machine, so redact output before sharing.

Exit 0 means the report completed, even with unavailable features. Exit 1 means the Windows sensor check refused elevated execution. Invalid command arguments exit 2. The child probe's [exit codes](cpu-probe.md#read-the-result) are separate.

## Windows laptop baseline

On 2026-12-29, the Windows 11 laptop ran the doctor command with Python 3.14.11 (64-bit), .NET SDK 10.0.405, runtime 10.0.16, LibreHardwareMonitorLib 0.9.6 and nvidia-ml-py 13.620.70. The Python suite passed all 36 tests. The separate C# probe had previously passed its ten self-checks.

| Check | Observed result |
| --- | --- |
| CLI registration | Help listed demo, inventory and doctor. |
| Passive check | Identified the Intel Core i7-10870H, RTX 3070 Laptop GPU and Intel UHD Graphics. Found the Release DLL and skipped sampling. |
| Driver query | PawnIO was not registered (1060). |
| CPU sample | All 19 temperature channels were unavailable, including CPU Package. This matched the [standalone probe](cpu-probe.md#laptop-sensor-results). |
| NVIDIA sample | Driver 621.47 returned 19 of 23 counters. GPU temperature was readable. Thermal margin, GPU hottest point, memory temperature and fan speed were unavailable. |
| Driver guide | Printed optional setup and privilege guidance without launching an installer. |

The same invocation reported unavailable CPU channels and usable GPU counters. This verifies partial operation on this laptop. It does not establish why the CPU readings were unavailable, whether the CPU overheated or whether installing a driver would resolve access.

For a comparison, record the machine, build, driver state, privilege level and channel labels. Change one condition at a time. Repeat the same checks and compare like channels. Desktop verification remains open.

## PawnIO comparison

The i7-10870H laptop ran the Release CPU probe under standard permissions before and after installing PawnIO. Both scans used LibreHardwareMonitorLib 0.9.6. The follow-up used ThermalWatch revision `34f22a9`. Times below refer to the standalone CPU scans on 2026-12-29 UTC. NVIDIA counts come from the corresponding doctor checks.

| Observation | Before, 18:54:54 | After, 19:29:27 |
| --- | --- | --- |
| PawnIO service | Not registered (1060) | Running (4), manual start |
| CPU channels with finite values | 0 of 19 | 0 of 19 |
| CPU Package | Label present, value null | Same identifier and null value |
| Standalone exit code | 2 | 2 |
| RTX 3070 Laptop GPU | 19 of 23 readable | 19 of 23 readable |

Windows reported a valid signature for the PawnIO 2.2.0 installer. Its size and SHA-256 matched the release metadata. Both the service query and CIM confirmed the running driver. The startup mode describes how the service starts and is separate from its current state.

The follow-up returned no top-level or cleanup exception. The four unavailable NVIDIA counters remained thermal margin, GPU hottest point, memory temperature and fan speed. The CPU reader still reported no finite package value at `/intelcpu/0/temperature/10`. Installation alone did not restore readings under these conditions.

### What remains unknown

The report has no explicit access-denied result. It cannot distinguish driver permissions from other library or platform limitations. No temperature or overheating conclusion follows from these missing values. Review narrowly time-matched Windows events for corroboration before designing a privilege comparison. A missing event is inconclusive. Keep the existing safeguards in place.

The filtered Windows event search showed service installation only. The [six-scan experiment](cpu-probe.md#laptop-series-results) reproduced the missing values in one process.

## Optional guided setup

Skipping setup preserves the current configuration. PawnIO is a kernel driver with hardware control capabilities. It can affect other applications and requires a separate trust decision. Read the [official project page](https://pawnio.eu/) before proceeding. If you choose to install, obtain the official signed edition there, verify the publisher and signature, and leave device access restrictions intact. Cancel on unexpected prompts. Do not select the unrestricted edition or disable Windows security. The installer may request administrator approval. Keep ThermalWatch and the terminal at standard privilege.

After an approved change, repeat both checks with the same build and compare labels, values and permissions. Record the edition and version. A registered service alone cannot prove accessibility. If readings remain unavailable, keep monitoring other devices and investigate independently. Review the vendor's removal procedure and other applications that depend on the driver before uninstalling.
