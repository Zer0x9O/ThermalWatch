# ThermalWatch

> [!WARNING]
> **ThermalWatch is a work in progress.** The dashboard and demo currently use simulated temperature readings.
>
> Found a bug, a missing feature, or something unclear in the documentation? Please open a GitHub issue and tell us what you expected. See [how to report a problem](.github/CONTRIBUTING.md#report-a-problem) for what to include.

ThermalWatch is a project for investigating what happened to a computer’s temperatures just before a freeze. Did a component get unusually hot? Did the sensors keep reporting long enough to tell?

**Current status** — You can explore an interrupted recording in the browser, create a sample SQLite database and CSV file, and list the processors and display adapters on a Windows computer. Live sensor recording is the next milestone.

[Quick start](#quick-start) · [Progress](#progress) · [File guide](#file-guide) · [Code walkthrough](#code-walkthrough) · [Planned architecture](#planned-architecture)

## Quick start

Open PowerShell in the folder containing this README. Use Python 3.14 for development. The Python code uses the standard library, so there are no packages to install.

### Explore a recording

```powershell
Start-Process .\prototype\index.html
```

Replay opens at **01:38**. The GPU reads 72°C, up from a first-minute median of 58°C. Reported GPU power holds at 350 W. Select **Last valid sample**, then advance one second. At **01:53** the readings disappear.

That gap matters. The GPU warmed up, but the recording tells us nothing about its temperature during the final eight seconds. We can describe the rise and still leave the cause of the freeze open.

### Run the command-line tools

```powershell
python -m thermalwatch inventory
python -m thermalwatch demo
python -m unittest discover -s tests -v
```

| Command | What to expect |
| --- | --- |
| `inventory` | Windows PowerShell lists processor and display adapter names. It does not read temperatures. |
| `demo` | Python writes a two-minute sample session and prints the first-minute medians for GPU temperature, CPU temperature and GPU power. |
| `unittest` | Six tests check the sample data, export behavior and inventory handling. |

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

## Progress

### Available today

- [x] Build the six-page offline dashboard prototype.
- [x] Show CPU and GPU profiles together with filters for individual components.
- [x] Add replay controls, event markers and visible gaps in the temperature chart.
- [x] Write a Windows inventory command for processors and display adapters.
- [x] Save simulated readings to SQLite and export them to CSV.
- [x] Add an algorithm exercise, automated tests and a GitHub Actions workflow.

### Next milestone — live recording on Windows

- [ ] Verify device discovery on a desktop and a laptop, including systems with multiple graphics adapters.
- [ ] Read a real temperature through a hardware provider and display the device, sensor, unit and source.
- [ ] Explain why a reading is unavailable when a sensor is missing or access is denied.
- [ ] Connect manual Start and Stop controls to a background recorder that keeps running when the browser closes.
- [ ] Recover the last committed readings after an unexpected shutdown and mark the session interrupted.

### Later releases

- [ ] Build separate thermal profiles for comparable workloads on each component.
- [ ] Detect sustained temperature changes and show the readings behind each finding.
- [ ] Replay saved sessions, compare runs and export an offline investigation report.
- [ ] Package a portable Windows executable and an installer with a background service.
- [ ] Extend platform support in order, starting with Linux, then Android, macOS and iPhone. Sensor coverage will depend on the device and operating system.

## File guide

### Application and tests

| File | Responsibility |
| --- | --- |
| [thermalwatch/__init__.py](thermalwatch/__init__.py) | Marks the directory as a Python package. Importing it opens no files and starts no recording. |
| [thermalwatch/__main__.py](thermalwatch/__main__.py) | Reads command-line arguments, chooses the inventory or demo path and reports common errors. |
| [thermalwatch/inventory.py](thermalwatch/inventory.py) | Asks Windows for processor and display adapter names and converts the results to Python records. |
| [thermalwatch/demo.py](thermalwatch/demo.py) | Creates sample values, saves them in batches, exports the CSV and calculates the medians. |
| [thermalwatch/schema.sql](thermalwatch/schema.sql) | Defines the database tables, their relationships and the rules for valid and missing readings. |
| [prototype/index.html](prototype/index.html) | Contains the dashboard’s HTML, styles and JavaScript. Open the local file in a browser to use the prototype. |
| [tests/test_recording.py](tests/test_recording.py) | Checks the interruption, reference readings, database constraints, CSV output, multiple adapters and behavior outside Windows. |

### Documentation and repository files

| File | Responsibility |
| --- | --- |
| [README.md](README.md) | Explains how to run the project, follow the code and check development progress. |
| [docs/architecture.md](docs/architecture.md) | Describes recording and recovery decisions, the proposed local API and the order of future releases. |
| [docs/algorithms.md](docs/algorithms.md) | Shows how to query the gap, implement a median by hand and compare it with the standard library. |
| [.github/workflows/tests.yml](.github/workflows/tests.yml) | Configures test runs for pushes and pull requests on Windows and Ubuntu using Python 3.12 and 3.14. |
| [.gitignore](.gitignore) | Keeps local recordings, database files, virtual environments, editor settings and build output out of new commits. |
| [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md) | Explains how to report sensor issues, protect personal details and test changes. |
| [LICENSE](LICENSE) | Contains the MIT license and the copyright notice to retain when sharing the code. |

## Code walkthrough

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

In `inventory.py`, `discover()` checks the operating system before launching PowerShell. The query reads `Win32_Processor` and `Win32_VideoController`. For each device it keeps two fields, `kind` and `model`. PowerShell returns JSON and `json.loads()` turns that text into a Python list. The command has a 20-second timeout.

### 2. Build one second of data

In `demo.py`, `run()` creates the output folder and opens the database. It calls `record()`, which asks `samples(second)` for three values at each timestamp. Try these calls in a Python shell from the project root.

```python
from thermalwatch.demo import samples

print(samples(98))   # (72.0, 65.0, 350)
print(samples(113))  # (None, None, None)
```

The tuple always follows the order in `CHANNELS` — GPU core temperature, CPU package temperature and GPU power. The temperature curves use sine waves to imitate small fluctuations. After 70 seconds the GPU curve rises by up to 14°C. After second 112 all three values become `None`.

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

For the next development milestone, see the [architecture notes](docs/architecture.md). To experiment with the existing data first, follow the [recording lab](docs/algorithms.md).

## Design credits

AI was used to generate the dashboard styles, color palettes, and flowcharts in this README.
