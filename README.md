# ThermalWatch

## Measurement quality

The [offline validator](docs/measurement-quality.md) reports why scans went unmatched and groups them by reference interval. The first laptop recording had 60 finite package readings and 52 matches per group. Four gaps in the external log accounted for all eight unmatched scans.

## Windows CPU diagnostics

The standalone helper can list channels with `--discover`, take a single reading with `--once` or collect package temperatures with `--series`. The [probe guide](docs/cpu-probe.md) explains the separate administrator consent check. ThermalWatch never requests elevation automatically.

On an i7-10870H laptop, standard discovery returned 22 finite values across 49 channels, including four zero power readings that need verification. Elevated discovery returned 59 finite values across 59 channels. The temperature probe returned 0 of 19 finite entries under standard access and 19 of 19 with explicit administrator consent.

The first [offline HWiNFO comparison](docs/cpu-validation.md) paired 52 of 60 scans with each package group. Temperature agreement remains under investigation. Use `--list` to identify the groups in each export. HWiNFO is optional.


[Architecture decisions](docs/decisions/README.md) · [Decision template](docs/decisions/template.md)

[Development guide](docs/development-guide.md) · Follow a hardware scan, inspect a recording and run the tests.

> [!WARNING]
> **ThermalWatch is a work in progress.** The offline demo uses simulated temperatures. Run `python -m thermalwatch.live --dashboard` for live NVIDIA readings.
>
> Found a bug, a missing feature, or something unclear in the documentation? Please open a GitHub issue and describe what you expected. See [how to report a problem](.github/CONTRIBUTING.md#report-a-problem) for what to include.

ThermalWatch is a project for investigating what happened to a computer’s temperatures just before a freeze. Did a component get unusually hot? Did the sensors keep reporting long enough to tell?

[Zer0x9O](https://github.com/Zer0x9O) is the sole developer and maintainer of ThermalWatch.

**Current status**

You can explore an interrupted recording in the browser, create a sample SQLite database and CSV file, and list the processors and display adapters on a Windows computer. Live NVIDIA monitoring is separate from the recording demo.

The [laptop CPU probe](docs/decisions/0002-windows-cpu-sensors.md#laptop-probe) identified the processor but returned no package temperature. Live CPU support is still under investigation.

[Quick start](#quick-start) · [Progress](#progress) · [Roadmap](ROADMAP.md) · [File guide](#file-guide) · [Code walkthrough](#code-walkthrough) · [Planned architecture](#planned-architecture) · [Credits](#credits)

## Quick start

Open PowerShell in the folder containing this README. Use Python 3.14 for development. The demo and inventory use the standard library. Live NVIDIA monitoring requires the optional NVIDIA bindings.

### Show your hardware on Windows

```powershell
python -m thermalwatch.dashboard
```

The launcher opens `output/dashboard.html`. Monitor and Profiles list the devices Windows detected when you ran the command. Run it again to refresh the list. Keep the snapshot local because it contains your hardware details.

In Profiles, **GPU only** keeps all display adapters, including integrated graphics. **CPU only** shows processors. **All components** restores the full inventory. Monitor always shows the full list.

**The charts use a simulated session.** Even if Windows finds two GPUs, the example still has one GPU temperature series. It belongs to neither adapter.

### Explore a recording without scanning hardware

```powershell
Start-Process .\prototype\index.html
```

Replay opens at **01:38**. The GPU reads 72°C, up from a first-minute median of 58°C. Reported GPU power holds at 350 W. Select **Last valid sample**, then advance one second. At **01:53** the readings disappear.

That gap matters. The GPU warmed up before the gap. Its temperature during the final eight seconds is unknown, and the cause of the freeze remains open.

### Run the command-line tools

```powershell
python -m thermalwatch inventory
python -m thermalwatch demo
python -m unittest discover -s tests -v
```

| Command | What to expect |
| --- | --- |
| `inventory` | Windows PowerShell lists CPU details and display adapters with separate local labels. It does not read temperatures. |
| `demo` | Python writes a two-minute sample session and prints the first-minute medians for GPU temperature, CPU temperature and GPU power. |
| `unittest` | Automated tests cover live monitoring, the dashboard, inventory, sample data and exports. |

The demo runs on its own. It does not require the inventory command or an open browser. The browser has its own copy of the example and does not load the SQLite file.

### Find your results

| Generated file | What it contains |
| --- | --- |
| `output/demo/session.sqlite` | Session details, sensor definitions and timestamped readings |
| `output/demo/readings.csv` | The same readings in a table, with units and a quality label for each value |

Every run needs a new destination so earlier recordings stay intact. To save a second run on your Desktop, use a fresh folder name.

```powershell
$desktop = [Environment]::GetFolderPath('Desktop')
python -m thermalwatch demo --out (Join-Path $desktop 'ThermalWatch-Run-02')
```

### Verified Windows inventory

Running `python -m thermalwatch inventory` on a Windows laptop with Python 3.14.11 produced this output.

```text
Windows inventory only. Temperature support has not been tested.
CPU [cpu-1 / CPU0]  Intel(R) Core(TM) i7-10870H CPU @ 2.20GHz
  Manufacturer: GenuineIntel
  Physical cores: 8
  Logical processors: 16
Display adapter [display-1 / VideoController1]  NVIDIA GeForce RTX 3070 Laptop GPU
Display adapter [display-2 / VideoController2]  Intel(R) UHD Graphics
```

### Desktop inventory on Windows

ThermalWatch v0.1.1 returned this inventory with Python 3.14.7.

```text
Windows inventory only. Temperature support has not been tested.
CPU [cpu-1 / CPU0]  Intel(R) Core(TM) i9-14900K
  Manufacturer: GenuineIntel
  Physical cores: 24
  Logical processors: 32
Display adapter [display-1 / VideoController1]  NVIDIA GeForce RTX 4090
```

All 16 tests passed and the dashboard launcher saved a snapshot. Windows reported one display adapter. See the [hardware checks](ROADMAP.md#hardware-checks) for the laptop comparison.

## Progress

- [x] Build the offline dashboard, sample recorder, CSV export and test suite.
- [x] Add a Windows command to list processors and display adapters.
- [x] Verify hardware discovery on a Windows system with multiple graphics adapters.
- [ ] **Up next · v0.2.0** · read the first live temperature and explain unavailable sensors.

See the [full roadmap](ROADMAP.md) for hardware checks, release milestones and future platforms.

**Dashboard update (v0.1.1)** · Monitor and Profiles now show detected devices separately from the simulated readings.

## File guide

### Application and tests

| File | Responsibility |
| --- | --- |
| [thermalwatch/__init__.py](thermalwatch/__init__.py) | Marks the directory as a Python package. Importing it opens no files and starts no recording. |
| [thermalwatch/__main__.py](thermalwatch/__main__.py) | Reads command-line arguments, chooses the inventory or demo path and reports common errors. |
| [thermalwatch/dashboard.py](thermalwatch/dashboard.py) | Scans Windows devices, builds a local HTML snapshot and opens the browser. |
| [thermalwatch/inventory.py](thermalwatch/inventory.py) | Asks Windows for processor and display adapter names and converts the results to Python records. |
| [thermalwatch/demo.py](thermalwatch/demo.py) | Creates sample values, saves them in batches, exports the CSV and calculates the medians. |
| [thermalwatch/schema.sql](thermalwatch/schema.sql) | Defines the database tables, their relationships and the rules for valid and missing readings. |
| [prototype/index.html](prototype/index.html) | Defines the six dashboard screens. Open this file in a browser with the other two prototype files beside it. |
| [prototype/styles.css](prototype/styles.css) | Sets the dashboard colors, spacing, chart layout and narrow-screen rules. |
| [prototype/script.js](prototype/script.js) | Handles simulated recordings, profile filters, replay, navigation and downloads. |
| [tests/test_recording.py](tests/test_recording.py) | Checks the interruption, reference readings, database constraints and CSV output. |
| [tests/test_dashboard.py](tests/test_dashboard.py) | Checks both inventory panels, asset paths, partial results and replacement of stale data. |
| [tests/test_inventory.py](tests/test_inventory.py) | Checks CPU details, duplicate adapters, missing fields, query failures and platform handling. |
| [tests/test_decisions.py](tests/test_decisions.py) | Checks the decision index, local file links, statuses and numbered code references. |

### Documentation and repository files

| File | Responsibility |
| --- | --- |
| [README.md](README.md) | Explains how to run the project, follow the code and check development progress. |
| [CHANGELOG.md](CHANGELOG.md) | Summarizes changes by version. |
| [ROADMAP.md](ROADMAP.md) | Tracks hardware checks, release milestones and future platform support. |
| [docs/architecture.md](docs/architecture.md) | Describes recording and recovery decisions, the proposed local API and the order of future releases. |
| [docs/algorithms.md](docs/algorithms.md) | Shows how to query the gap, implement a median by hand and compare it with the standard library. |
| [docs/decisions/README.md](docs/decisions/README.md) | Indexes the reasons behind design choices, proposed changes and evidence. |
| [.github/workflows/tests.yml](.github/workflows/tests.yml) | Configures test runs for pushes and pull requests on Windows and Ubuntu using Python 3.12 and 3.14. |
| [.gitignore](.gitignore) | Keeps local recordings, database files, virtual environments, editor settings and build output out of new commits. |
| [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md) | Explains how to report sensor issues, protect personal details and test changes. |
| [credits.md](credits.md) | Credits the authors and projects behind ThermalWatch. |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | Identifies upstream copyright and license notices. |
| [SECURITY.md](SECURITY.md) | Explains private reporting and the planned CPU permission policy. |
| [docs/dependencies.md](docs/dependencies.md) | Tracks versions, purposes, licenses and maintenance checks. |
| [LICENSE](LICENSE) | Contains the MIT license and the copyright notice to retain when sharing the code. |
| [docs/gaming-baseline.md](docs/gaming-baseline.md) | Documents a physical gaming session, GPU temperatures, power consumption, PCIe behavior and hardware configuration. |
## Code walkthrough

### How the dashboard gets device names

`python -m thermalwatch.dashboard` runs a separate module. Its `main()` calls `discover()`, then `build()` reads the template. `render_inventory()` escapes device names and warnings so the browser treats them as text. The launcher inserts the result into both panels and adjusts the paths to the stylesheet and script.

```mermaid
flowchart TD
    A["Launch dashboard"] --> B["Query processors and display adapters"]
    B --> C{"Any query warnings?"}
    C -->|Yes| D["Keep available devices and warnings"]
    C -->|No| E["List detected devices"]
    D --> F["Write local snapshot"]
    E --> F
    F --> G["Open Monitor and Profiles"]
    H["Simulated session"] --> I["Draw sample charts"]
    I --> G
```

### 1. Follow a command

When you run `python -m thermalwatch`, Python loads the package and executes `__main__.py`. Its `main()` function uses `argparse` to select a command. Only the demo accepts an output folder.

```mermaid
flowchart TD
    A["python -m thermalwatch"] --> B{"Which command?"}
    B -->|inventory| C{"Running on Windows?"}
    C -->|Yes| D["Query processors and adapters"]
    D --> E["Print device names"]
    C -->|No| F["Explain the platform requirement"]
    B -->|demo| G{"New output folder?"}
    G -->|Yes| H["Record the sample session"]
    H --> I["Export CSV and print medians"]
    G -->|No| J["Ask for a new destination"]
```

In `inventory.py`, `discover()` runs separate Windows CIM queries for processors and graphics adapters. Each query has a 20-second timeout. If only one succeeds, the command prints those devices and a warning about the other query. If both return no usable devices, the command exits with an error.

The `query()` function converts PowerShell JSON into a list of records. Then `normalize()` builds a `Device` for every row. Local labels such as `display-1` distinguish identical models within a scan. They can change after a reboot. Unknown core counts appear as unavailable.

Example formatting from simulated data:

```text
CPU [cpu-1 / CPU0]  Example CPU
  Manufacturer: Example
  Physical cores: 8
  Logical processors: 16
Display adapter [display-1]  Integrated
Display adapter [display-2]  Discrete
```

Compare the results on your own machine with Device Manager. For core counts, check Task Manager under Performance → CPU.

### 2. Build one second of data

In `demo.py`, `run()` creates the output folder and opens the database. It calls `record()`, which asks `samples(second)` for three values at each timestamp. Try these calls in a Python shell from the project root.

```python
from thermalwatch.demo import samples

print(samples(98))   # (72.0, 65.0, 350)
print(samples(113))  # (None, None, None)
```

The tuple follows the order in `CHANNELS`, starting with GPU core temperature, CPU package temperature and GPU power. The temperature curves use sine waves to imitate small fluctuations. After 70 seconds the GPU curve rises by up to 14°C. After second 112 all three values become `None`.

### 3. Store readings without hiding gaps

```mermaid
flowchart TD
    A["Read three values for one timestamp"] --> B{"Does this channel have a value?"}
    B -->|Yes| C["Store the number as valid"]
    B -->|No| D["Store NULL as missing"]
    C --> E{"More channels?"}
    D --> E
    E -->|Yes| B
    E -->|No| F["Commit the timestamp together"]
    F --> G{"More timestamps?"}
    G -->|Yes| A
    G -->|No| H["Mark the demo interrupted"]
```

The SQL schema separates three kinds of information.

| Table | What one row means | Example |
| --- | --- | --- |
| `sessions` | One recording and its state | Session 1, demo, interrupted |
| `channels` | One measurement on one device | Channel 1, GPU core, °C |
| `readings` | One observation at an elapsed time | Channel 1, 98,000 ms, 72°C, valid |

The database uses the pair `(channel_id, elapsed_ms)` to prevent duplicate readings. A `CHECK` constraint requires a number for a valid reading and a null for a missing, stale or timed-out reading. That preserves the difference between a measured zero and a sensor that stopped responding.

Inside `record()`, each `with db:` block around the sensor loop commits all three rows together or rolls them back if an insert fails. The demo deliberately marks the session interrupted. Recovery from an actual system freeze is still on the checklist.

### 4. Check the result

The loop includes both endpoints, from second 0 through 120. That gives **121 timestamps × 3 channels = 363 rows**. Seconds 113 through 120 account for **24 missing readings**. Run this query in a SQLite viewer to verify the totals.

```sql
SELECT quality, COUNT(*) AS reading_count
FROM readings
GROUP BY quality
ORDER BY quality;
```

| Quality | Expected rows |
| --- | ---: |
| missing | 24 |
| valid | 339 |

The `export()` function joins each reading to its channel so the CSV includes the device, sensor and unit. Missing values appear as empty cells. Back in `run()`, the query selects valid readings from the first 60 seconds of each channel. Python’s `statistics.median()` returns **58.0°C for the GPU**, **65.0°C for the CPU** and **350.0 W for GPU power** after rounding.

### 5. Follow the dashboard controls

The browser keeps two separate sets of data. Profiles, Anomalies and Replay use the fixed example called Session 024. Monitor lets you create temporary demo runs and download their CSV files from Sessions. Reloading clears those temporary runs.

| Screen | What the JavaScript does |
| --- | --- |
| Monitor | `recordDemo()` starts or stops a timer. Each `tick()` adds a sample and redraws the live trace. |
| Profiles | `profile()` groups the first minute of readings by rounded degree. Each sensor keeps its own median, even in the combined view. |
| Anomalies | `jump()` opens Replay at the selected event. The example findings are predefined. |
| Replay | `draw()` moves the cursor and updates the readings. `play()` and `pause()` control the timer. The lines stop at the last available sample. |
| Sessions | `saveCSV()` downloads the selected recording. `report()` downloads a text summary of the fixed example. |
| Settings | The sampling interval and recording limit apply to the next demo capture. Replay speed changes the playback timer. |

### 6. Understand the tests

`RecordingTests` creates a fresh in-memory SQLite database for each test. It checks the values at 01:38, the transition into the gap, invalid combinations of quality and value, blank CSV cells and protection against overwriting a folder.

`InventoryTests` substitutes a sample PowerShell response containing two adapters and checks the message shown outside Windows. The workflow also runs the inventory command directly on its Windows runner. A physical machine is still needed to verify sensor coverage.

## Planned architecture

The next step is to give the background recorder ownership of the recording. That way, closing a browser tab won’t end an investigation. This diagram shows the intended connections once live collection is available.

```mermaid
flowchart TD
    A["Discover hardware"] --> B["Identify readable sensors"]
    B --> C["Wait for manual Start"]
    C --> D["Background recorder"]
    D --> E["SQLite session history"]
    E --> F["Thermal profiles"]
    F --> G["Anomaly detection"]
    E --> H["Replay timeline"]
    G --> I["Local API"]
    H --> I
    F --> I
    I --> J["Browser dashboard"]
    J --> K["Save report or CSV"]
```

To work on hardware discovery, start with the [hardware checks](ROADMAP.md#hardware-checks). To experiment with the existing data first, follow the [recording lab](docs/algorithms.md).


## NVIDIA temperature check

A [Windows desktop check](docs/development-guide.md#nvidia-sensor-check-on-windows) confirmed that `nvidia-smi` can read the RTX 4090 GPU temperature. The v0.1.1 dashboard still shows simulated readings. Use the separate NVIDIA live monitor for direct Python access.

## NVIDIA live monitor (v0.2.0 in development)

The [RTX 3070 Laptop GPU check](docs/development-guide.md#laptop-nvml-verification) returned 19 of 23 fields. Thermal margin, hottest point, memory temperature and fan speed were unavailable. The laptop dashboard displayed live readings and cleared them after Ctrl+C.

[Desktop verification](docs/development-guide.md#desktop-nvml-verification) confirmed one-shot and continuous NVIDIA readings and a visual check of the live dashboard on a Windows RTX 4090. The hottest point and memory temperature were unavailable on this setup.

Run these commands in the project virtual environment with an NVIDIA driver installed.

```powershell
# Install optional bindings and request a single sample.
python -m pip install -r requirements-nvidia.txt
python -m thermalwatch.live

# Stream to the terminal and the local browser together. Ctrl+C stops both.
python -m thermalwatch.live --dashboard --interval 2
```

Use `--watch` for continuous terminal output alone. The new live page is separate from the six-screen demo. The original inventory, dashboard snapshot and recording demo still work without NVIDIA bindings. Live mode holds only the latest sample in memory and starts no recording.

See [the walkthrough](docs/development-guide.md#live-monitor-walkthrough) and [native call exercise](docs/native-integration.md).

## Planned distribution

The [distribution plan](docs/decisions/0007-distribution.md) combines an independently usable core with optional integrations. Planned formats include a runnable portable ZIP, a Windows installer and documented source setup. Windows CPU monitoring is still in development.

## Experimental Windows CPU probe

The [laptop sensor check](docs/cpu-probe.md#laptop-sensor-results) found 19 temperature channels and no usable values. The [follow-up check](docs/doctor.md#pawnio-comparison) returned the same result when a standard user ran the probe with PawnIO active. The [six-scan check](docs/cpu-probe.md#laptop-series-results) also returned no finite CPU temperatures. The Python dashboard still shows live NVIDIA data only.

| File | Purpose |
| --- | --- |
| [Project](helpers/ThermalWatch.CpuProbe/ThermalWatch.CpuProbe.csproj) | Selects .NET 10 and LibreHardwareMonitorLib 0.9.6. |
| [Program.cs](helpers/ThermalWatch.CpuProbe/Program.cs) | Prints one CPU scan or a [six-scan timing check](docs/cpu-probe.md#repeated-sampling-experiment). |
| [ProbeTests.cs](helpers/ThermalWatch.CpuProbe/ProbeTests.cs) | Tests missing readings and package label handling without hardware. |

## Environment diagnostics

Use `python -m thermalwatch doctor` for local environment checks. Add `--sensors` for a one-time hardware check or `--driver-guide` for optional setup instructions. No driver is installed by these commands. The [Windows laptop check](docs/doctor.md#windows-laptop-baseline) returned 19 of 23 NVIDIA counters while all 19 CPU temperature channels were unavailable.

| File | Purpose |
| --- | --- |
| [thermalwatch/doctor.py](thermalwatch/doctor.py) | Checks dependencies, service registration and optional readings. |
| [tests/test_doctor.py](tests/test_doctor.py) | Exercises missing drivers, timeouts, privacy and sensor interpretation. |
| [docs/doctor.md](docs/doctor.md) | Explains report states and optional setup. |
| [Driver decision](docs/decisions/0008-optional-drivers.md) | Records the choice to keep PawnIO optional. |

Review the [threat model](SECURITY.md#threat-model) before evaluating a system driver.

## Credits

Thanks to Martin Malík and REALiX, s.r.o. for [HWiNFO®](https://www.hwinfo.com/), used for independent CPU sensor comparisons. See [credits](credits.md) for details.

See [Credits and acknowledgments](credits.md) for the authors and projects behind ThermalWatch.

[Third-party notices](THIRD_PARTY_NOTICES.md) · [Dependencies](docs/dependencies.md) · [Security policy](SECURITY.md)
