# ThermalWatch roadmap

## Manual CPU privilege comparison

- [x] Add explicit consent for a bounded CPU helper comparison.
- [x] Compare standard and administrator readings on the same laptop build. See [laptop results](docs/cpu-probe.md).
- [x] Compare standard and elevated CPU channel inventories on the laptop.
- [x] Add offline CPU package comparison and synthetic tests.
- [x] Verify CSV parsing and package group identification on a laptop export.
- [x] Add configurable sampling windows for paired CPU package logs.
- [x] Record a paired laptop series and review timing and differences.
- [x] Explain unmatched scans and group reference gaps in offline CPU comparisons.
- [ ] Repeat the idle comparison before selecting a package reference.
- [ ] Implement evidence-based quality flags and retain original values.
- [ ] Add per-sensor indicators and a diagnostics dashboard.
- [ ] Add optional runtime performance measurements and additional reference providers.
- [ ] Cross-check zero power readings under comparable workloads.
- [x] Compare the laptop package series with both HWiNFO groups. See [Idle 01](docs/cpu-validation.md).
- [ ] Repeat the paired experiment on the desktop and verify its sensor mapping independently.


**Next milestone · v0.2.0, live sensor collection**

Did the sensors record unusual heat before the computer stopped responding? Interpreting a reading starts with identifying the device that produced it.

[Quick start](README.md#quick-start) · [Hardware checks](#hardware-checks) · [Planned releases](#planned-releases) · [Platform support](#platform-support)

Version numbers describe the intended release order. A checked box means the work is complete. Published releases will have their own changelog.

## Project foundation

- [x] Build the six-page offline dashboard prototype.
- [x] Show CPU and GPU profiles together with filters for individual components.
- [x] Add replay controls, event markers and visible gaps in the temperature chart.
- [x] Write a Windows inventory command for processors and display adapters.
- [x] Save simulated readings to SQLite and export them to CSV.
- [x] Add an algorithm exercise, automated tests and a GitHub Actions workflow.

## v0.1.0 · Hardware discovery

### Start here

Open PowerShell in the repository root and run these commands in a regular user session.

```powershell
python --version
python -m unittest discover -s tests -v
python -m thermalwatch inventory
```

Compare the output with **Device Manager → Processors** and **Display adapters**. Windows may repeat a processor name for each logical processor. Compare CPU model names rather than counting those entries. Check each display adapter separately, including integrated graphics.

### Work checklist

Automated inventory tests use simulated Windows responses. Separate inventory runs on a physical Windows laptop and desktop confirmed device discovery on both systems.

See the [development guide](docs/development-guide.md) for the inventory walkthrough and manual checks.

- [x] List processor and display adapter names through Windows CIM.
- [x] Test a simulated response containing two adapters.
- [x] Explain how to run the demo when inventory is unavailable outside Windows.
- [x] Verify hardware discovery on a physical Windows laptop.
- [x] Verify hardware discovery on a physical Windows desktop.
- [x] Add CPU manufacturer, physical core count and logical processor count. Show unknown values as unavailable.
- [x] Give each adapter a separate local identity so two cards with the same model name can be distinguished.
- [x] Preserve available results when one hardware query fails. Identify which query failed.
- [x] Test duplicate model names, empty results, missing fields and a timed-out query.
- [x] Update the README with a short example of the verified output.

### Hardware checks

| Component | Detected hardware | Result |
| --- | --- | --- |
| CPU | Intel Core i7-10870H | Passed |
| Physical cores | 8 | Passed |
| Logical processors | 16 | Passed |
| Dedicated GPU | NVIDIA GeForce RTX 3070 Laptop GPU | Passed |
| Integrated GPU | Intel UHD Graphics | Passed |

Tested on Windows using Python 3.14.11.

For each check, record the Windows version, Python version, expected devices and any missing or unexpected entries. Keep machine names, serial numbers and personal paths out of shared results. Follow the [reporting guide](.github/CONTRIBUTING.md#report-a-problem) for reproducible issues.

#### Windows inventory comparison (v0.1.1)

| Windows inventory | Laptop | Desktop |
| --- | --- | --- |
| Python | 3.14.11 | 3.14.7 |
| Processor | Intel Core i7-10870H | Intel Core i9-14900K |
| Manufacturer | GenuineIntel | GenuineIntel |
| Physical cores | 8 | 24 |
| Logical processors | 16 | 32 |
| Display adapter 1 | NVIDIA GeForce RTX 3070 Laptop GPU | NVIDIA GeForce RTX 4090 |
| Display adapter 2 | Intel UHD Graphics | No second adapter reported |
| v0.1.1 automated tests | 16/16 passed | 16/16 passed |
| Dashboard | Profiles showed all three devices | Snapshot generated |

Windows returned two display adapters on the laptop and one on the desktop. The desktop scan alone cannot explain why integrated graphics did not appear. Neither check measured live temperatures.

## v0.1.1 · Dashboard hardware identification

- [x] Show the Windows inventory in Monitor and Profiles.
- [x] Keep the demo charts separate from detected device names.
- [x] Verify that Profiles lists one CPU and both graphics adapters on the Windows laptop.

All 16 automated tests passed locally. The next step is to read one real temperature and report its component, sensor, unit and source.

## Planned releases

### v0.2.0 · Live sensor collection

- [x] Establish a [gaming baseline](docs/gaming-baseline.md) with NVIDIA-SMI on the Windows desktop.
- [x] Confirm RTX 4090 temperature access with [NVIDIA's command-line tool](docs/development-guide.md#nvidia-sensor-check-on-windows) on Windows.
- [ ] Verify a direct NVML temperature read in Python against a fresh desktop query.
- [x] Repeat the sensor check on the RTX 3070 Laptop GPU.

- [x] Read a real temperature and show the component, sensor, value, unit and provider.
- [ ] Distinguish an unsupported sensor from denied access, a timeout or a stale reading.
- [ ] Compare readings on physical hardware and document which devices were tested.

#### Windows CPU sensor investigation

- [x] Document the [initial Windows CPU probe on the i7-10870H](docs/decisions/0002-windows-cpu-sensors.md#laptop-probe).
- [ ] Verify a labelled CPU package temperature on the laptop and repeat the comparison on the desktop.

### v0.3.0 · Recording engine

- [ ] Start and stop recording manually. Keep recording when the browser closes.
- [ ] Commit each timestamp to SQLite and recover the last complete batch after an interruption.
- [ ] Test an abrupt exit during a write. Mark the session interrupted and leave any unknown end time blank.

### v0.4.0 · Thermal profiling

- [ ] Build a separate reference for each sensor using comparable workloads.
- [ ] Show all components together by default and let users filter by component.
- [ ] Show how many valid samples support each reference and flag insufficient history.

### v0.5.0 · Anomaly detection

- [ ] Detect sustained temperature changes and record the readings behind each finding.
- [ ] Report hardware throttle flags separately from statistical deviations.
- [ ] Test short spikes, gradual rises and missing samples. Measure false alerts and detection delay.

### v0.6.0 · Thermal replay

- [ ] Replay stored sessions with a shared cursor, playback controls and event markers.
- [ ] Compare two recordings and jump directly to the last valid reading.
- [ ] Check that the chart leaves gaps wherever a sensor stopped reporting.

### v0.7.0 · Dashboard integration

- [ ] Connect all six dashboard pages to the local recorder through the [planned API](docs/architecture.md).
- [ ] Reopen the browser during a recording and verify that readings appear once and in order.
- [ ] Keep sample sessions visibly separate from hardware recordings.

### v0.8.0 · Reporting and exports

- [ ] Let users save CSV, JSON and standalone HTML reports to the Desktop or another folder.
- [ ] Include sensor coverage and missing intervals. Exclude personal paths and device serial numbers by default.
- [ ] Compare exported readings with the saved session and replay cursor.

### v0.9.0 · Release candidate

- [ ] Test the Python entry point, portable executable and Windows service installer on clean systems.
- [ ] Measure CPU, memory and disk use during extended recordings.
- [ ] Review dependency licenses, update instructions and test removal of the service.

### v1.0.0 · Stable Windows release

- [ ] Verify discovery, capture, interruption recovery, replay and export on the documented hardware matrix.
- [ ] Publish tested configurations, known limitations, installation instructions and release notes.

## Platform support

Windows comes first. The order below reflects development priorities. Support for each platform depends on verifying its sensors on physical hardware.

1. **Linux** · start with hardware monitoring interfaces and reuse the recording format.
2. **Android** · evaluate available thermal readings and background recording limits.
3. **macOS** · verify which measurements or system thermal states are available on physical hardware.
4. **iPhone** · test thermal state reporting and session behavior on a device.

If a platform reports only a thermal state, show that state directly. Never convert it into a guessed temperature.

## v0.2.0 implementation phases

- [x] Document existing design choices in the [decision index](docs/decisions/README.md).
- [x] Select the [Windows CPU sensor interface](docs/decisions/0002-windows-cpu-sensors.md) for Phase B.

- [x] Verify [laptop NVIDIA sampling](docs/development-guide.md#laptop-nvml-verification), including the one-shot command, dashboard sampling loop and unsupported fields.
- [x] Confirm laptop browser rendering and clearing of stale readings after Ctrl+C.

- [x] Phase A implementation · optional NVIDIA reader, single and continuous sampling, JSON settings, terminal and browser views.
- [x] Phase A desktop · read the GPU temperature through NVML once and continuously. Confirm that unavailable sensors preserve other results.
- [x] Phase A desktop · visually verify the live dashboard and compare the observed PCIe link with the driver report.
- [ ] Phase A desktop · compare a fresh temperature query with both views and confirm that stopping the collector clears stale values.
- [ ] Phase B · add a CPU provider, distinguish package and core sensors and validate units in both views.
- [ ] Phase C · evaluate additional providers, device matching and mixed hardware. Document support per platform.

Keep anomaly detection focused on thermal behavior. Power, utilization, clocks and PCIe counters provide context. After thermal recording and replay are reliable, evaluate broader hardware diagnostics as a separate project milestone, including driver events, power and PCIe history. Require evidence before attributing failures.

### Phase B CPU probe

- [x] Verify library restore, compilation and assembly loading in an isolated laptop project.
- [x] Add an experimental [one-shot CPU helper](docs/cpu-probe.md) and hardware-free tests.
- [x] Build the repository helper and pass its ten checks on Windows.
- [x] Document the [first laptop scan](docs/cpu-probe.md#laptop-sensor-results).
- [x] Record the [missing PawnIO service](docs/cpu-probe.md#driver-registration-check) on the i7-10870H laptop.
- [ ] Identify why no finite CPU temperatures were returned under standard permissions.
- [ ] Confirm package identity and compare readings on the laptop and desktop.
- [ ] Integrate verified CPU channels with the CLI and browser. Keep the GPU usable after CPU failure.

### Diagnostics and optional drivers

- [x] Add the [doctor command](docs/doctor.md), offline driver guidance and a [threat model](SECURITY.md#threat-model).
- [x] Verify [laptop diagnostics](docs/doctor.md#windows-laptop-baseline) with standard permissions and an unregistered PawnIO service.
- [ ] Repeat the combined doctor checks on the desktop with standard permissions.
- [x] Compare [standard-user readings before and after PawnIO installation](docs/doctor.md#pawnio-comparison) on the laptop.
- [x] Review filtered laptop events. Only the service installation event appeared.
- [x] Record the [six-scan laptop result](docs/cpu-probe.md#laptop-series-results). All 19 channels remained unavailable.
- [ ] Determine whether the standard-user probe can open the driver device.
- [ ] Investigate driver access and library compatibility without relaxing device permissions.
- [ ] Investigate alternative CPU readers and expand diagnostics alongside new providers.

## Distribution milestones

See [the distribution decision](docs/decisions/0007-distribution.md).

- [x] Select a hybrid architecture with an independent core and optional integrations.
- [ ] Test the direct CPU library helper, permission warning and cancellation path.
- [ ] Verify core operation with optional integrations absent or offline.
- [ ] Publish a tested portable ZIP and Windows installer with dependency notices.
- [ ] Verify source build instructions on a clean checkout.
