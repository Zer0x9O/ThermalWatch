# ThermalWatch development guide

## Testing measurement quality

Use `python -m unittest discover -s tests -p test_validation_diagnostics.py -v` to run the nine diagnostic tests without hardware. Replay the two [Idle 01 comparisons](cpu-validation.md) at 600 ms. Compare the original paired scans and metrics before reviewing the new [diagnostic fields](measurement-quality.md).

## Reproducing CPU validation

Build the Release helper as a standard user. Run its `--self-test` mode to exercise the permission matrix and virtual clock without hardware access. The [probe guide](cpu-probe.md) covers physical tests and the [validation guide](cpu-validation.md) covers paired recordings.

| Laptop checkpoint | Python tests | C# checks |
| --- | ---: | ---: |
| B5 | 36 | 27 |
| B6 | 36 | 37 |
| B7 Idle 01 | 49 | 47 |

The 13 validator tests are included in the 49 Python tests. Run them separately with `python -m unittest discover -s tests -p test_validate_cpu.py -v`.

Before comparing a new recording, verify date order, UTC offset and sensor groups. Match discovery snapshots by processor and sensor ID. Check scan coverage and timing before interpreting differences. Keep the original captures private and record the settings alongside summary results.


[Quick start](../README.md#quick-start) · [Architecture](architecture.md) · [Recording lab](algorithms.md) · [Roadmap](../ROADMAP.md)

**Scope · v0.1.1** · ThermalWatch can identify hardware on Windows and replay a simulated interruption. The most useful question to ask while reading the code is *where did this value come from?*

For example, Profiles can list two graphics adapters beside a single GPU temperature chart. Windows supplied both adapter names. A JavaScript function generated the chart. Neither adapter reported that temperature.

## 1. Trace a reading back to its source

Run commands from the repository root. The current Python modules use the standard library. The inventory and dashboard launchers also require Windows PowerShell.

| Start here | What happens | Where to look |
| --- | --- | --- |
| `python -m thermalwatch inventory` | Windows returns processor and display adapter details. | Terminal output and warnings |
| `python -m thermalwatch.dashboard` | A fresh scan supplies names to the browser. | `output/dashboard.html` |
| Open `prototype/index.html` directly | The browser loads the sample without a hardware scan. | The hardware panel explains how to run the launcher. |
| `python -m thermalwatch demo` | Python generates a synthetic session. | `output/demo/session.sqlite` and `output/demo/readings.csv` |

The browser and Python implement the same example independently. Editing the database will have no effect on the browser chart.

```mermaid
flowchart TD
    A["Windows CIM"] --> B["discover()"]
    B --> C["Inventory command"]
    B --> D["Dashboard launcher"]
    C --> E["Terminal device list"]
    D --> F["Local HTML snapshot"]
    F --> G["Monitor and Profiles"]
    H["Browser simulation"] --> G
    I["Python simulation"] --> J["SQLite session"]
    J --> K["CSV export"]
    J --> L["First-minute medians"]
```

## 2. Follow a Windows inventory request

Python loads [the package](../thermalwatch/__init__.py) and runs [__main__.py](../thermalwatch/__main__.py). The argument parser requires an explicit command. Running `inventory` leaves the recording directory untouched.

In [inventory.py](../thermalwatch/inventory.py), follow these functions in order.

1. **`discover()`** checks the platform and queries processors and display adapters separately. Each query has a 20-second timeout. An adapter timeout can still leave a usable CPU result.
2. **`query()`** asks PowerShell to read selected fields from `Win32_Processor` or `Win32_VideoController`. These Windows management classes expose device information through CIM. PowerShell returns JSON. Python checks that the decoded result is a list of records.
3. **`normalize()`** turns each record into a frozen `Device` dataclass. Its fields give the rest of the program a consistent vocabulary. A missing model becomes `Unavailable`. An invalid core count becomes `None`.
4. **`describe()`** formats the terminal output. Warnings go to the error stream so a caller can handle them separately. If no devices remain, the inventory command reports an error.

### Exercise · distinguish identical cards

Run this in a Python console opened at the project root. It works without Windows because the example supplies its own input.

```python
from thermalwatch.inventory import normalize

# Simulate two adapters that share a model name.
rows = [
    {"Name": "Example GPU", "DeviceID": "VideoController1"},
    {"Name": "Example GPU", "DeviceID": "VideoController2"},
]
cards = normalize("Display adapter", rows)

# Each row needs a separate identity within this scan.
assert cards[0].model == cards[1].model
assert cards[0].key != cards[1].key
for card in cards:
    print(card.key, card.model)
```

The ordinal in `display-1` depends on enumeration order. Windows can change that order after a reboot. A future recorder needs a reliable way to match a sensor to a device before comparing sessions. Pairing the first Windows adapter with the first GPU returned by a sensor library could mislabel a reading.

### Windows hardware checks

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

**Why both machines matter.** The old prototype showed an i9-14900K and RTX 4090 on every computer. Those names happen to match this desktop. The laptop exposed the bug. To check the fix on the desktop, compare the generated inventory with the terminal output, then open the template directly. The template should show launch instructions without any model names.

## 3. Follow the dashboard launcher

Running `python -m thermalwatch.dashboard` executes [dashboard.py](../thermalwatch/dashboard.py) directly. Its `main()` calls `discover()`, passes the result to `build()` and asks the default browser to open the saved page.

- **`render_inventory()`** escapes model names, labels and warning messages before inserting them into HTML. A name containing `<` should appear as text.
- **`build()`** reads [index.html](../prototype/index.html), checks the two inventory placeholders and fills both panels. It adjusts the relative paths to [styles.css](../prototype/styles.css) and [script.js](../prototype/script.js) before writing the snapshot.
- **`profile(k)`** in JavaScript changes the visible inventory rows and sample series. The selector is scoped to Profiles so filtering leaves Monitor intact.

| Profiles selection | Expected laptop inventory | Sample chart |
| --- | --- | --- |
| All components | Processor and both adapters | CPU and GPU |
| GPU only | NVIDIA and Intel adapters | One simulated GPU series |
| CPU only | Intel processor | One simulated CPU series |

On the desktop, expect **GPU only** to list the RTX 4090 and **CPU only** to list the i9-14900K. Check that **All components** restores both. Snapshot generation succeeded on this machine. The filter behavior still needs a visual check.

A browser refresh reloads the saved file. Rerun the launcher to query Windows again. Keep the snapshot beside the original project structure so its asset links resolve. The generated file contains local hardware details. Review it before sharing. The [ignore rules](../.gitignore) keep ordinary generated output out of commits.

### Why the snapshot exists

The original prototype displayed fixed model names. The launcher lets the same template work on different machines without writing a user's device information into source files. It also avoids running a server for a one-time inventory. Live updates will require a different data path.

## 4. Reproduce the interruption

Use a fresh destination each time. The demo refuses to overwrite a recording directory.

```powershell
# Give each practice session its own folder.
$run = Join-Path "output" ("lab-" + (Get-Date -Format "yyyyMMdd-HHmmss-fff"))
python -m thermalwatch demo --out $run

# Group CSV rows by their quality label.
Import-Csv (Join-Path $run "readings.csv") | Group-Object quality
```

In [demo.py](../thermalwatch/demo.py), `samples(second)` returns GPU core temperature, CPU package temperature and GPU power in the order defined by `CHANNELS`. Keep the tuple and channel definitions aligned. Swapping the first two values would produce plausible numbers under the wrong labels.

| Elapsed time | Observation | Why it matters |
| --- | --- | --- |
| 00:00–00:59 | 60 values per channel | Reference window for the median |
| 01:10 | GPU warming term begins at zero | The simulated rise follows the reference window. |
| 01:38 | GPU 72°C, CPU 65°C, GPU power 350 W | Both sine terms cross zero here. |
| 01:52 | Last valid sample | The last observation available for comparison |
| 01:53–02:00 | Eight missing timestamps | No measured value can be inferred across the gap. |

The loop includes both endpoints, so a 120-second span contains 121 timestamps. Three channels produce **363 rows**. Expect **339 valid** and **24 missing**. The demo creates the gap deliberately. A real freeze could stop the program before it writes any missing rows.

## 5. Read the database

[The SQL schema](../thermalwatch/schema.sql) separates a recording from its channels and their observations.

| Table | One row represents | Important constraint |
| --- | --- | --- |
| `sessions` | A run with a source and state | State is recording, complete or interrupted. |
| `channels` | One sensor on one device in a run | Session, device key and sensor form a unique combination. |
| `readings` | One channel at one elapsed millisecond | The channel and elapsed time form the primary key. |

A valid reading requires a numeric value. The schema uses SQL `NULL` for missing, timed-out and stale values. Replacing a missing temperature with zero would invent a cooling event and distort the statistics.

Open the generated database in a SQLite viewer and run this query.

```sql
-- Count all rows, then count only rows with a numeric observation.
SELECT c.device_key, c.sensor, c.unit,
       COUNT(*) AS total_rows,
       COUNT(r.value) AS observed,
       COUNT(*) - COUNT(r.value) AS unavailable,
       MAX(CASE WHEN r.quality = 'valid' THEN r.elapsed_ms END) AS last_valid_ms
FROM channels AS c
JOIN readings AS r ON r.channel_id = c.id
WHERE c.session_id = 1
GROUP BY c.id, c.device_key, c.sensor, c.unit
ORDER BY c.id;
```

Each channel should show **121 total, 113 observed, 8 unavailable and 112000 last valid milliseconds**. The difference between the two counts works because `COUNT(column)` skips SQL nulls.

### Transactions and exports

`record()` enables foreign keys, write-ahead logging and full synchronization. Each timestamp gets a transaction containing all three observations. An insertion failure rolls back that timestamp as a group. Frequent commits cost extra storage operations, a trade-off to measure when live sampling begins.

`export()` joins readings with their channels so the CSV includes units, sensor names and device labels. Python writes the CSV in exclusive creation mode to protect earlier exports. The demo uses a fresh database and assumes channel IDs start at one. A recorder that reuses a database must use the IDs actually assigned by SQLite.

## 6. Interpret the sample

The reference window selects valid readings with `elapsed_ms < 60000`. Python's `statistics.median` sorts the values conceptually and takes the middle value, averaging the two middle values for an even count. Keep channels and units separate.

```python
from statistics import median
from thermalwatch.demo import samples

# Use the same first minute as the recorder.
baseline = median(samples(second)[0] for second in range(60))
gpu_at_98 = samples(98)[0]

# Round only for display so the comparison keeps its original precision.
print(f"Reference {baseline:.1f} C, change {gpu_at_98 - baseline:+.1f} C")
```

The GPU is about 14°C above its first-minute median at 01:38. That difference alone cannot establish a cooling failure. The workload, sensor limits and remaining eight seconds are unknown. See [the algorithm exercises](algorithms.md) for a manual median implementation.

In the browser, `draw()` updates the replay cursor and cards. `jump()` moves to an event. Compare 01:52 with 01:53 to see how the interface handles loss of data. A manually started browser demo session is temporary. The Python demo writes files independently.

## 7. Test a change

```powershell
# Run the full suite from the checkout root.
python -m unittest discover -s tests -v
```

The v0.1.1 suite contains 16 tests.

| Test module | Count | What failures can reveal |
| --- | ---: | --- |
| [test_inventory.py](../tests/test_inventory.py) | 8 | A malformed response crashes discovery, a timeout loses other devices, or two labels collide. |
| [test_dashboard.py](../tests/test_dashboard.py) | 4 | A snapshot loses adapters, retains stale names, breaks asset references or renders unsafe text. |
| [test_recording.py](../tests/test_recording.py) | 4 | An invalid reading reaches storage, a reference value changes, or the export or gap is wrong. |

The [GitHub Actions workflow](../.github/workflows/tests.yml) runs on pushes and pull requests. Its matrix pairs Windows and Ubuntu with Python 3.12 and 3.14. Each job runs tests and the demo. Windows jobs also invoke inventory. A hosted runner has its own devices, so the physical checks document how the application behaves on two different Windows configurations.

### Manual check after a dashboard change

1. Compare the terminal inventory with Device Manager. Use Task Manager for CPU core and logical processor counts.
2. Launch the dashboard and compare Monitor and Profiles with the terminal results.
3. Try all three profile filters. Return to Monitor and check that every adapter remains visible.
4. Open the template directly and confirm it gives launch instructions without claiming to have scanned hardware.
5. Check the transition from 01:52 to 01:53. The display should show a gap instead of a zero reading.

## 8. Prepare a contribution

Start with a focused branch from an updated `master`. Reproduce the problem, add a test when possible, and make the smallest change that addresses it. Review `git diff` and `git diff --check` before staging files. New files appear in `git status` and enter the staged diff after `git add`.

Use the pull request to explain the behavior, the checks performed and any hardware limitations. Follow the [contribution guide](../.github/CONTRIBUTING.md). Keep source changes and local recordings separate.

| Document | Update it when… |
| --- | --- |
| [README](../README.md) | A command, file or user-visible behavior changes. |
| [Roadmap](../ROADMAP.md) | A milestone or verification step changes status. |
| [Changelog](../CHANGELOG.md) | Preparing a release with user-facing changes. |
| [Architecture](architecture.md) | Component responsibilities or data flow change. |
| This guide | A new code path, design decision or reproducible exercise needs explanation. |

The v0.1.0 release introduced Windows discovery. The v0.1.1 patch corrected dashboard identification. A branch groups related work, a merge brings it into the shared history, and an annotated tag identifies a release commit. A documentation-only update can be merged without publishing a new version.

## 9. Original sensor milestone

The NVIDIA provider now reads real temperatures. [CPU sensor access](decisions/0002-windows-cpu-sensors.md) is pending hardware validation. For v0.2.0, the useful result is a device, sensor name, value, unit and provider, or a specific reason the reading is unavailable. Keep demo data confined to demo paths. A missing sensor must never silently trigger a simulated substitute.

Later milestones cover manual recording, interruption recovery, workload profiles, anomaly detection and replay. The [roadmap](../ROADMAP.md) tracks their status.

## Glossary

| Term | Meaning in ThermalWatch |
| --- | --- |
| CIM | Common Information Model, used here to query Windows device information. |
| Inventory | Devices visible during one scan. |
| Telemetry | Measurements collected over time, such as temperature or power. |
| Channel | One device and sensor combination with a defined unit. |
| Snapshot | A saved view of the inventory at launch time. |
| Baseline | A reference statistic from a defined interval. |
| Transaction | A group of database changes that commit or roll back together. |
| Regression | A change that breaks behavior that previously worked. |

## NVIDIA sensor check on Windows

On December 28, 2026, NVIDIA's command-line tool returned a live GPU temperature on a desktop GeForce RTX 4090 with KMD 621.47 and CUDA UMD 13.5. ThermalWatch v0.1.1 still uses simulated chart data. The later [laptop check](#laptop-nvml-verification) covers direct NVML sampling.

### Reproduce the check

Run these read-only commands in PowerShell. The first checks basic access. The second captures workload context. The third distinguishes current temperatures from limits.

```powershell
# Check whether the driver exposes a GPU temperature.
nvidia-smi --query-gpu=name,temperature.gpu --format=csv

# Capture temperature, power, utilization, memory and clocks together.
nvidia-smi --query-gpu=name,temperature.gpu,power.draw,utilization.gpu,utilization.memory,memory.used,memory.total,clocks.gr,clocks.mem --format=csv

# Inspect optional sensors and thermal limits.
nvidia-smi -q -d TEMPERATURE
```

### Observations

The first query returned 29.25°C. The extended query returned the following values.

| Measurement | Result |
| --- | --- |
| GPU temperature | 29.22°C |
| Reported power draw | 15.96 W |
| GPU utilization | 2% |
| Memory utilization | 2% |
| Memory used / total | 982 / 24,564 MiB |
| Graphics / memory clocks | 210 / 405 MHz |

The detailed report at 17:00:56 showed 29.31°C. These are separate samples at light load. Their timestamps and coverage are insufficient to explain a freeze.

| Detailed field | Value | Interpretation |
| --- | --- | --- |
| GPU Current Temp | 29.31°C | Current GPU temperature |
| GPU Current Max Temp | N/A | Hottest-point value unavailable in this report |
| Memory Current Temp | N/A | Memory temperature unavailable in this report |
| GPU Current T.Limit Temp | 55°C | Remaining margin to the maximum operating temperature |
| GPU Max Operating T.Limit | 0°C | Reference point on the margin scale |
| GPU Slowdown T.Limit | −2°C | Relative slowdown threshold |
| GPU Shutdown T.Limit | −7°C | Relative shutdown threshold |
| GPU Target Temperature | 84°C | Target under load, separate from the shutdown specification |
| Memory Max Operating T.Limit | N/A | Memory limit unavailable in this report |

A shrinking margin means less thermal headroom. A negative threshold is meaningful on that scale. Preserve unavailable fields as missing and avoid inferring a cause from `N/A` alone.

### Next check

Read the same GPU through the proposed Python provider and compare it with a fresh command-line query under similar load. Record the device, sensor, source, unit, sample time and status. Allow for different sampling times and precision. Both paths use NVIDIA's driver, so agreement checks the integration without independently calibrating the sensor.

References: [NVIDIA System Management Interface](https://docs.nvidia.com/deploy/nvidia-smi/) and [NVML API reference](https://docs.nvidia.com/deploy/nvml-api/latest/nvml-api-reference.html).

## Desktop NVML verification

On December 28, 2026, the Windows desktop ran Python 3.14.7 with nvidia-ml-py 13.620.70. All 23 automated tests passed. A separate physical check produced one terminal sample and ten samples in dashboard mode at two-second intervals from 22:31:52 to 22:32:10 UTC.

| RTX 4090 observation | Result across all 11 samples |
| --- | --- |
| GPU temperature and thermal margin | 29°C and 55°C |
| Hardware and software thermal slowdown | Both inactive |
| GPU utilization | 0–10% |
| Power draw and enforced limit | 8.234–11.907 W drawn, 500 W limit |
| Performance state | P8 |
| Current PCIe link and replay counter | Gen 1 ×8, zero replays reported |
| Hottest point and memory temperature | Both returned Not Supported |

Each sample returned 21 of 23 requested fields. The earlier driver query showed approximately 29.3°C and a 55°C margin at a different time. These short, low-load observations cannot establish what happened during a freeze. The terminal confirms collection in dashboard mode. The live dashboard passed a visual check on the desktop. Confirm separately that stopping the collector clears stale readings.

### PCIe link comparison

A follow-up driver query reported a current link of Gen 1 ×8 and a maximum of Gen 3 ×16 for this configuration. The current link matched the earlier ThermalWatch samples. The maximum came from the driver query alone.

```powershell
# Compare current and maximum values alongside GPU utilization every two seconds.
nvidia-smi --query-gpu=timestamp,utilization.gpu,pcie.link.gen.current,pcie.link.gen.max,pcie.link.width.current,pcie.link.width.max --format=csv -l 2
```

Observe the link during normal GPU activity and press Ctrl+C to finish. [NVIDIA's documentation](https://docs.nvidia.com/deploy/nvidia-smi/) explains that current link speed and width can drop at idle. This snapshot does not identify the cause of a freeze. Link generation and lane count are separate measurements.

## Live monitor walkthrough

1. [live.json](../live.json) defines the default two-second interval. [live.py](../thermalwatch/live.py) reads JSON using Python's standard library. The optional `--interval` overrides it for one command. The allowed interval is 0.5–60 seconds.
2. [requirements-nvidia.txt](../requirements-nvidia.txt) pins the optional package. Python imports it as `pynvml` only when running live mode. [The sensor package](../thermalwatch/sensors/__init__.py) starts no hardware operations on import.
3. [models.py](../thermalwatch/sensors/models.py) defines a provider protocol and three records. A provider returns a snapshot, a snapshot groups devices, and a device contains readings. A future CPU reader can implement the same method.
4. [nvidia.py](../thermalwatch/sensors/nvidia.py) receives a library object. Tests can supply a fake object in its place. Each counter has its own error boundary. The cache lasts one device sample, so paired values from the same call stay together.
5. The terminal formats the snapshot. The optional browser uses [HTML](../prototype/live/index.html) for structure, [CSS](../prototype/live/live.css) for layout and [JavaScript](../prototype/live/live.js) to fetch and render the same data. A second tab never starts another driver poll.
6. [test_live.py](../tests/test_live.py) exercises unavailable counters, duplicate model names, partial failure, empty scans, settings, shutdown and the read-only endpoint. Run `python -m unittest discover -s tests -v`. The [native exercise](native-integration.md) explains which tasks the binding handles.

### Check the live monitor

Start with a single reading. Compare the device and temperature with a fresh `nvidia-smi --query-gpu=name,temperature.gpu --format=csv` query. Whole-degree precision and sampling times can differ. Confirm that unavailable counters carry a reason. Start the dashboard and compare timestamps with the terminal. Stop the terminal with Ctrl+C and verify that the browser clears readings. Do not share the session URL. No recording is created.
## Gaming baseline investigation

A gaming session was recorded on a Windows desktop equipped with an
NVIDIA GeForce RTX 4090. The recording provides a reference for
comparing future thermal measurements and investigating system
behavior under load.

The investigation covers:

- GPU temperature and power consumption.
- GPU utilization and clock frequencies.
- PCIe generation and negotiated lane width.
- Motherboard PCIe lane sharing.
- Recording quality and measurement limitations.

See the [gaming baseline investigation](gaming-baseline.md)
for the complete results.

## Laptop NVML verification

On December 29, 2026, ThermalWatch at `e3c6208` ran on Windows with Python 3.14.11, nvidia-ml-py 13.620.70 and NVIDIA driver 621.47. All 23 automated tests passed. Windows inventory listed the Intel Core i7-10870H, Intel UHD Graphics and RTX 3070 Laptop GPU. The NVIDIA provider enumerated the NVIDIA adapter.

The terminal captured a single sample at 16:47:07 UTC and five dashboard-mode samples from 16:47:17 through 16:47:25 UTC, two seconds apart. Each sample included 19 values and four explicit unsupported results.

| Observed field | RTX 3070 Laptop GPU | RTX 4090 desktop |
| --- | --- | --- |
| Values returned per sample | 19 of 23 | 21 of 23 |
| GPU temperature | 55–56°C | 29°C |
| Thermal margin | Unsupported | 55°C |
| Hottest point and memory temperature | Both unsupported | Both unsupported |
| Fan speed | Unsupported | 0% reported |
| Hardware and software thermal slowdown | Inactive | Inactive |
| Power draw | 17.290–18.388 W | 8.234–11.907 W |
| Enforced limit during sampling | 35 W | 500 W |
| GPU utilization | 0–6% | 0–10% |
| Total VRAM | 8,192 MiB | 24,564 MiB |

These short observations used different machines and workloads. They establish field availability. The power limits describe the sampled state. The observations do not establish a cooling problem or a sustained power ceiling.

NVIDIA-SMI reported 54.25°C and 54.34°C in separate queries before ThermalWatch returned 55°C. The tools sampled at different times and display different precision. Both reported 100% memory activity. ThermalWatch reported 321.5 MiB allocated out of 8,192 MiB. See [memory activity and capacity](algorithms.md#memory-activity-and-capacity).

The laptop browser displayed the RTX 3070 Laptop GPU and live measurements. After Ctrl+C stopped the collector, the page cleared the measurements and displayed `NO LIVE DATA`. Both behaviors were verified manually on December 29, 2026.

## Follow a decision into the code

Start with [the decision index](decisions/README.md). Search the source for `ADR 0003` and follow a reading from the provider into the snapshot. Compare the laptop's unsupported fan speed with the desktop's reported zero. That difference is why the model keeps a value and a failure reason separate.

[Decision tests](../tests/test_decisions.py) check the index against the files, compare statuses, resolve relative file links and verify numbered source references. The tests do not check external sites, Markdown fragments or whether a proposed design works on hardware. Run them with `python -m unittest discover -s tests -p "test_decisions.py" -v`.

## Reading the sampling configuration

In [live.json](../live.json), `interval_seconds` sets the delay target between samples in seconds.
Use a number from 0.5 through 60. For example, `python -m thermalwatch.live --watch --interval 1`
requests one sample per second for that run and leaves the file unchanged.
If a poll takes longer than the interval, the collector waits before polling again.
Keep comments outside the JSON file so the standard parser can read it.

## Windows CPU sensor investigation

For the [laptop CPU probe](decisions/0002-windows-cpu-sensors.md#laptop-probe), run each query separately in PowerShell. A failed query should leave the other results visible.

```powershell
# Identify the processor independently of temperature access.
Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors

# Keep firmware zones unassigned unless the hardware mapping is documented.
Get-CimInstance -Namespace root\wmi -ClassName MSAcpi_ThermalZoneTemperature | Select-Object InstanceName, CurrentTemperature

# Check optional published sensors without launching an external application.
Get-CimInstance -Namespace root\LibreHardwareMonitor -ClassName Sensor -Filter "SensorType='Temperature'" | Select-Object Parent, Identifier, Name, Value
```

Keep CPU package, individual core and maximum core readings separate. If a source is unavailable, preserve its error and continue checking other sources.

## Preparing the Windows CPU experiment

Check the development machine with `dotnet --list-sdks` and `dotnet --list-runtimes` from a normal terminal. A runtime alone cannot build the CPU helper. The SDK is a development tool, not a prerequisite for running the existing Python demo.

The first helper experiment should request one labelled package temperature without elevation. Record the sensor identifier, value, unit, timestamp and access result. Keep privileged access disabled until consent and failure paths have tests. See the [release targets](decisions/0007-distribution.md).

### First CPU build check

The laptop loaded LibreHardwareMonitorLib 0.9.6 with SDK 10.0.405 and runtime 10.0.16 in an isolated test. The [repository probe](cpu-probe.md#laptop-sensor-results) built successfully and passed ten checks. The first laptop scan returned exit code 2. Finding a channel and reading a value are separate checks.

## Investigating missing readings

Use the [series experiment](cpu-probe.md#repeated-sampling-experiment) to vary timing without changing access. The injected delay and sample callbacks let tests simulate a delayed reading followed by a gap without sleeping. The [physical run](cpu-probe.md#laptop-series-results) returned no usable readings. Passing the synthetic checks verifies the handling of a delayed value without establishing that hardware will supply one.

The [laptop comparison](doctor.md#pawnio-comparison) illustrates why service state, process permissions and successful measurements need separate evidence. Keep the timestamp and exit code with each result.

Start with `python -m thermalwatch doctor`. Compare the registration result with `python -m thermalwatch doctor --sensors` under the same account. The first describes the environment. The second checks usable values. See the [interpretation table](doctor.md) and [threat model](../SECURITY.md#threat-model).
