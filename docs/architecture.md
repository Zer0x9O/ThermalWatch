# ThermalWatch architecture

## Offline quality diagnostics

The Python validator passes its completed one-to-one assignment to `validation_diagnostics.explain`. That function uses timestamp evidence to classify each collected scan. It has no driver, recording or dashboard access. The [B8 plan](measurement-quality.md) separates these comparison results from future sensor reliability flags.

## CPU collection and offline comparison

The C# helper reads CPU channels through LibreHardwareMonitorLib. PawnIO supports low-level Windows access. NVIDIA collection uses NVML independently. The helper checks consent before physical sampling and sends warnings to stderr so stdout remains machine-readable JSON.

Discovery preserves the provider type alongside the reporting category. Finite counts include zero. Keep headroom separate from temperatures and review suspicious power values before aggregating them.

Timed series use a monotonic clock to schedule scans. UTC marks each scan start before the CPU refresh. The [offline validator](cpu-validation.md) pairs these timestamps with HWiNFO rows without launching the helper or accessing hardware. A matched pair can represent two different acquisition instants. The separate diagnostic path does not add CPU measurements to the live dashboard.


## Why the recording comes first

During a hard freeze the dashboard may be the first thing to stop responding. After a restart, the useful evidence is the last batch that made it to disk. The recorder should work even if the browser is closed.

In the sample session the GPU moves from a first-minute median of 58°C to 72°C at 01:38 while power stays at 350 W. The final valid sample arrives at 01:52. The demo deliberately leaves the final eight seconds blank, so the gap has a known duration. In a real interruption the end time may be unknown. A missing thermal flag cannot clear a component of suspicion.

## Files in this checkout

| File | Responsibility |
| --- | --- |
| thermalwatch/__init__.py | Declares the package without starting sensors or opening files |
| thermalwatch/__main__.py | Parses commands, selects the operation and reports user errors |
| thermalwatch/dashboard.py | Builds a local inventory snapshot from the offline template |
| tests/test_dashboard.py | Checks snapshot contents, asset paths, warnings and empty scans |
| thermalwatch/inventory.py | Calls Windows CIM through PowerShell and returns component names |
| thermalwatch/demo.py | Builds the sample, commits batches, computes medians and exports CSV |
| thermalwatch/schema.sql | Creates the three recording tables and checks data quality |
| prototype/index.html | Six offline screens with the Slate layout, Graphite colors and Caliper mark |
| tests/test_recording.py | Verifies storage, export and gap handling |
| tests/test_inventory.py | Exercises inventory with simulated Windows responses |
| .github/workflows/tests.yml | Runs tests on Windows and Linux and exercises inventory on Windows |
| .gitignore | Excludes local recordings, build products and development settings |

The dashboard launcher writes device names and warnings to `output/dashboard.html`. The snapshot uses the CSS and JavaScript in `prototype/`, so keep those directories together. Refreshing the browser reloads the saved snapshot. Running the launcher again queries Windows. The launcher starts no server and records no temperatures.

The browser and Python demo use the same scenario independently. The browser rounds its values for display. The database retains full precision.

## Recording format

One session owns multiple channels. Each channel owns a time-ordered series. A channel identifies a device, sensor and unit. For example, gpu0 has separate core temperature and power channels. Device keys in this first schema are local to a recording.

| Table | Primary key | Important fields |
| --- | --- | --- |
| sessions | id | source, created_utc, state |
| channels | id | session_id, device_key, sensor, unit |
| readings | channel_id and elapsed_ms | value, quality |

The demo uses one fresh database per run. The single writer commits a full timestamp together, with foreign keys enabled, WAL journaling and synchronous FULL. A valid observation needs a number. A missing, stale or timed-out observation needs a null. No smoothing across gaps. A valid zero remains a zero.

## Planned Windows application

1. **Discovery.** Enumerate devices on demand. Add local adapter identifiers before matching sensors, since two cards can share a model name. Keep identifiers out of shared exports. Each read-only provider reports its channels, units, minimum sampling interval and access status. Evaluate a LibreHardwareMonitorLib bridge for general coverage and NVML for additional NVIDIA metrics. Prefer one source per channel. If a sensor is unsupported or permission is denied, explain that in Monitor.
2. **Capture.** Start only on a manual request. Freeze the sensor list and JSON settings for the session. Use monotonic elapsed time plus UTC anchors. Time out slow providers independently. Persist the recording state before the first sample. Add schema versioning, provider metadata, per-channel availability and end times before real capture.
3. **Recovery.** Acquire the single-writer lock before looking for abandoned sessions. Mark an unfinished recording interrupted, recover committed readings and report the last successful timestamp per channel. Never resume recording automatically. Test process termination against a disposable database, including an interruption halfway through a batch. The current demo explicitly marks its interruption and does not implement recovery.
4. **Analysis.** Use statistics.median for the first reference. Later use NumPy for larger arrays and scaled Manhattan distances between comparable workloads. Match on power and load before comparing temperature. Keep GPU core, GPU hotspot and CPU package separate. A combined chart shares axes, never a pooled temperature. Record the reference window, sensor, algorithm version and missing coverage with each finding. An explicit thermal slowdown flag establishes a limit event, not the cause of a freeze.
5. **Presentation.** The background process owns capture. A per-user launcher opens the local dashboard. Use a loopback-only gateway, a one-time launch token, origin checks and user-scoped access to the service. Keep the web process unprivileged. A desktop companion handles Save As and resolves the user's Desktop. Avoid passing arbitrary filesystem paths to the service.

## Planned dashboard contract

| Screen | Request | Behavior |
| --- | --- | --- |
| Monitor | GET /devices, POST /sessions | List capabilities before Start. Reject a second active recording |
| Monitor | POST /sessions/{id}/stop | Return the saved state even if Stop is repeated |
| Profiles | GET /sessions/{id}/profiles | Return summaries by channel. Default to all components |
| Anomalies | GET /sessions/{id}/findings | Include timestamps and a link to the matching replay position |
| Replay | GET /sessions/{id}/readings?after_ms= | Page complete batches in ascending order. Preserve gaps |
| Sessions | GET /sessions, GET /sessions/{id}/export | List recovered sessions and download sanitized data |
| Settings | GET /settings, PUT /settings | Validate JSON and apply changes to the next session |

Start with periodic requests for committed batches. Reconnecting clients resume from the last complete timestamp. Evaluate a streaming API only if measured latency calls for one. No network server is included in this checkout.

## Delivery order

- **Next milestone** · verify Windows inventory on a desktop and laptop. Add one read-only temperature provider and tests for multiple adapters, missing sensors and denied access. Display which sensors are real before enabling Start.
- **Recorder** · manual Start and Stop, persistent sessions, interruption recovery and CSV export. Confirm the browser can close without ending a recording.
- **Investigation** · connect the six screens, compare comparable workloads, validate event jumps and measure false alerts. Export offline HTML and CSV with optional notes.
- **Distribution** · test the same core from Python, a portable Windows executable and a demand-start Windows service. Review provider licenses and required privileges before bundling.
- **Later platforms** · Linux first, followed by Android, macOS and iPhone. Keep the recording format portable. Native mobile collectors may only expose thermal states. Keep those separate from readings in degrees Celsius.

## First Windows check

Run inventory in a normal PowerShell window. Compare the names and count with the CPU and display adapters in Device Manager. Record duplicate or virtual adapters separately. If a model is missing, preserve the error and OS version. The first provider test should show at least one labeled reading or an explicit reason that the sensor cannot be read.

## Proposed v0.2.0 sensor path

Use NVIDIA Management Library (NVML) directly for the first on-demand temperature reading. Keep the NVIDIA dependency optional so inventory and the demo work without an NVIDIA driver. Use [the command-line check](development-guide.md#nvidia-sensor-check-on-windows) for comparison during development.

```mermaid
flowchart TD
    A["Request one sample"] --> B{"Provider available?"}
    B -->|No| C["Report the reason"]
    B -->|Yes| D["Identify each GPU through NVML"]
    D --> E{"Temperature available?"}
    E -->|Yes| F["Return value, unit, source and time"]
    E -->|No| G["Return missing value and reason"]
    F --> H["Show results per device"]
    G --> H
```

Match devices by a verified identifier when correlating inventory and provider results. Enumeration order can differ. If matching is uncertain, retain the provider's identity and flag the uncertainty. Keep identifiers local. Release provider resources even on errors.

A failure on one GPU should leave other results available. Keep missing values distinct from zero. Never substitute a demo sample in a live result. Keep this first check read-only and independent of recording.

## First live implementation

```mermaid
flowchart TD
    A["Read JSON and CLI overrides"] --> B["Initialize NVML"]
    B --> C["Enumerate NVIDIA devices"]
    C --> D{"Counter readable?"}
    D -->|Yes| E["Value and unit"]
    D -->|No| F["Missing value and reason"]
    E --> G["Timestamped snapshot"]
    F --> G
    G --> H["Terminal"]
    G --> I["Optional loopback page"]
    G --> J{"Continue?"}
    J -->|Yes| C
    J -->|No| K["Release NVML"]
```

The terminal owns the polling loop. Live mode has a read-only server on an ephemeral IPv4 loopback port with a random session URL, restricted assets and host and origin checks. Keep the URL private. The browser reads the latest snapshot and clears stale data. Closing a tab leaves sampling running until Ctrl+C. This is a foreground development monitor. A background service and durable sessions remain future work.

GPU ordinals only label the current scan. The provider never pairs an NVML index with the Windows adapter order. Calls run synchronously, so a stalled driver may delay the next sample. A failed initialization stops live mode. A failed individual measurement leaves other counters available.

## Per-device sensor availability

The [laptop check](development-guide.md#laptop-nvml-verification) returned a valid GPU temperature without a thermal margin or fan speed. Keep each unsupported field unavailable. A numeric fan speed of zero on another device is a distinct result. Never substitute a target temperature for a missing thermal margin.

## Design rationale

The [decision index](decisions/README.md) distinguishes accepted architecture from open questions.

| Boundary | Decision | Implementation |
| --- | --- | --- |
| Device access | [NVIDIA bindings](decisions/0001-nvidia-sensor-access.md) | [NVIDIA reader](../thermalwatch/sensors/nvidia.py) |
| Provider output | [Shared measurements](decisions/0003-provider-contract.md) | [Models](../thermalwatch/sensors/models.py) |
| Demo persistence | [SQLite and CSV](decisions/0004-demo-storage.md) | [Schema](../thermalwatch/schema.sql) |
| Sampling interval | [JSON settings](decisions/0005-json-settings.md) | [Defaults](../live.json) |
| Live display | [Loopback dashboard](decisions/0006-local-dashboard.md) | [Live command](../thermalwatch/live.py) |

[CPU sensor access](decisions/0002-windows-cpu-sensors.md) is selected for implementation. The shipped development path currently polls NVIDIA devices only.

## Planned Windows CPU data path

[CPU decision](decisions/0002-windows-cpu-sensors.md) · [Distribution](decisions/0007-distribution.md)

```mermaid
flowchart TD
    A[Python sampler] --> B[NVIDIA provider]
    A --> C[Windows CPU helper]
    A --> D{Optional integration enabled?}
    D -->|Yes| E[Additional provider]
    D -->|No| F[Skip integration]
    C --> G[LibreHardwareMonitorLib]
    G --> H{Restricted reading?}
    H -->|Yes| I{User consents after warning?}
    I -->|No| J[Report unavailable]
    I -->|Yes| K[Request elevation for helper only]
    K -->|Denied| J
    K -->|Allowed| L[Read available sensors]
    H -->|No| L
    L --> M[Python snapshot]
    J --> M
    B --> M
    E --> M
    M --> N[Terminal]
    M --> O[Local dashboard]
```

Keep each provider on a bounded timeout. A failed helper must leave the GPU result visible. Treat a lost connection as stale and clear the affected readings. The browser must never receive a privileged command interface.

### Current CPU experiment

The [isolated console probe](cpu-probe.md) emits one JSON report. Provider integration, elevation and recurring polling remain future work. The probe shares no state with the NVIDIA sampler.

## Health checks

The [doctor command](doctor.md) separates passive inventory from explicit sensor collection. It invokes a prebuilt CPU reader and the existing NVIDIA provider in separate bounded processes, without connecting to the browser. The [threat model](../SECURITY.md#threat-model) documents process and driver boundaries.
