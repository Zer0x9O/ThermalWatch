# Changelog

## Unreleased

- Explain unmatched CPU scans, report coverage and group gaps in reference logs.

- Use project-relative validation paths and acknowledge HWiNFO as an optional external reference.

- Document the Idle 01 comparison reproduced on Windows, including eight unmatched scans and the limits of the reference readings.
- Add configurable CPU package sampling windows and report planned and actual scan counts.
- Handle appended HWiNFO channels, report signed bias and correlation, and document the first paired idle run.
- Support variable-width HWiNFO timestamps and distinguish package columns using sensor group labels.
- Added an offline CPU package comparison command for saved helper JSON and HWiNFO CSV files.
- Added CPU channel discovery with separate thermal headroom labels. Documented the 49 and 59 channel laptop inventories and flagged standard power readings for verification.
- Added opt-in administrator CPU diagnostics and privilege checks for both sampling modes. Verified single and repeated CPU package readings on the i7-10870H laptop.

- Added a bounded CPU probe series and four offline checks for delayed and missing readings. The existing doctor command continues to request one scan. The [laptop series](docs/cpu-probe.md#laptop-series-results) found no finite values in six consecutive scans.

- Added [environment diagnostics](docs/doctor.md), optional PawnIO guidance and a [threat model](SECURITY.md#threat-model). No automatic driver installation or elevation. Verified on Windows 11 that the NVIDIA sample remained available when the CPU probe returned no usable readings.

- Added an experimental [Windows CPU temperature probe](docs/cpu-probe.md) with hardware-free tests. The laptop build and self-checks passed. The first physical scan returned 19 unavailable readings. A [follow-up scan](docs/doctor.md#pawnio-comparison) with PawnIO running still returned 0 of 19 usable CPU values. NVIDIA reported 19 of 23 counters in both checks.

- Added project credits, third-party notices, dependency details and a security policy. The offline dashboard now shows `N/A` for missing readings.

- Selected direct Windows CPU library access and a hybrid distribution plan. Hardware validation and release packaging remain pending.
- Documented the [Windows laptop CPU probe](docs/decisions/0002-windows-cpu-sensors.md#laptop-probe) and the two unavailable sensor interfaces.

- Clarified sole maintainership and expanded code comments across the monitoring, replay and test paths.

- Added the [architecture decision index](docs/decisions/README.md), a proposal template, source references and automated consistency checks. The CPU design is recorded in ADR 0002.

- Verified one-shot and continuous NVML sampling on the RTX 3070 Laptop GPU. Four unsupported counters left the other 19 readings available. The laptop dashboard displayed live readings and cleared them after Ctrl+C.

- Added optional NVIDIA live readings in the terminal and a local browser monitor. Verified terminal readings and the live dashboard on a Windows RTX 4090.

- Documented the Windows RTX 4090 sensor check and proposed NVML integration.

## v0.1.1 · Dashboard Hardware Identification

- Removed fixed CPU and GPU model names from Monitor and Profiles.
- Added `python -m thermalwatch.dashboard` to scan Windows hardware and open a local snapshot.
- Updated the Profiles filters to keep every adapter visible in the GPU view.
- Labeled temperature and power readings as simulated. Opening the prototype directly skips hardware detection.
- Added four tests for dashboard generation, including partial inventory and stale device removal.

## v0.1.0 · Windows Hardware Discovery

### Hardware inventory

- List Windows processors and display adapters with `python -m thermalwatch inventory`.
- Show the CPU manufacturer, physical core count and logical processor count. Missing fields appear as unavailable.
- Give each display adapter a separate label within a scan, including adapters with identical model names.
- Report a failed or timed-out query while preserving results from the other device class.

### Recording demo

- Create a simulated session in SQLite and export readings to CSV.
- Explore the sample session in the offline dashboard. Compare CPU and GPU profiles, jump to events and inspect the eight-second gap at the end of the recording.

### Verification and limitations

All 12 automated tests passed on the merged branch. A Windows laptop running Python 3.14.11 reported an Intel Core i7-10870H with 8 physical cores and 16 logical processors, an NVIDIA GeForce RTX 3070 Laptop GPU and Intel UHD Graphics.

The inventory command reads real device details. The dashboard and recording demo use synthetic temperatures. Live sensor collection is planned for v0.2.0.

[Hardware discovery pull request](https://github.com/Zer0x9O/ThermalWatch/pull/1)
