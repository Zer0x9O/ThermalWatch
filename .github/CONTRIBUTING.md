# Contributing to ThermalWatch

## CPU comparison reports

For [offline validation](../docs/cpu-validation.md), include the helper version or commit, workload, polling interval, date order, UTC offset, reference group, tolerance and matched counts. Distinguish a missing helper value from a missing reference match. Share sanitized summaries and synthetic test cases. Keep raw hardware exports and personal paths out of commits.

For a suspected vulnerability, follow the [security policy](../SECURITY.md) before sharing details. For dependency changes, follow the [maintenance checklist](../docs/dependencies.md#changing-a-dependency).

A useful contribution can be as small as a set of steps that reproduces a missing reading. If you’re new to the project, start with the [README](../README.md) and try the sample session.

## Report a problem

Describe what you ran, what you expected and what happened instead. Include the operating system, Python version and ThermalWatch revision if known. Specify whether you used the browser prototype, the command-line demo or Windows inventory.

For a hardware issue, include the component model, sensor name, expected unit and provider if known. For example, if Windows lists two graphics adapters and inventory shows only one, identify the missing adapter. The current inventory command lists devices. The offline demo uses simulated readings. The separate live dashboard uses NVIDIA hardware.

Remove computer names, account names, serial numbers and personal paths from screenshots and logs. If a few invented readings reproduce the problem, share those instead of a full recording.

## Set up a local copy

Fork the repository, clone your fork and open PowerShell in the folder containing README.md. Use Python 3.14 for development. Only live NVIDIA monitoring requires the optional NVIDIA bindings.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests -v
```

The [architecture notes](../docs/architecture.md) describe how the recorder and dashboard will fit together. The [recording lab](../docs/algorithms.md) walks through the sample data.

## Make a change

Create a branch for one change. Follow the surrounding code style, use descriptive names and explain any non-obvious calculations. Keep hardware-specific calls separate from the code that stores and analyzes readings.

When adding a sensor, document its unit, source and supported hardware. Explain what happens if the device disappears or access is denied. Keep a measured zero distinct from a missing value.

## Check your work

Run the test command above again. For a bug fix, include a test that reproduces the original failure. For a dashboard change, open the prototype and check the affected screens. If you change replay, step from 01:52 to 01:53 and confirm the chart leaves the gap blank.

The [test workflow](workflows/tests.yml) runs on Windows and Ubuntu. It does not publish releases or push changes.

## Open a pull request

Describe the problem, summarize the change and list the checks you ran. Identify any physical hardware you tested and any results that came from simulated data. Update the documentation if a command or user-facing behavior changed.

Contributions are made under the [MIT license](../LICENSE).

## Reporting a sensor check

Use the [NVIDIA check](../docs/development-guide.md#nvidia-sensor-check-on-windows) as an example. Include the GPU model, driver version, workload, command and relevant readings. Preserve `N/A` and distinguish vendor-tool results from ThermalWatch output. Remove usernames, local paths, UUIDs and serial numbers before sharing. Update the guide and roadmap when a new check changes the evidence.

## Testing a live provider

Run the full test suite with the optional dependency absent as well as installed. Keep hardware out of automated test requirements. Report provider, driver, device model, workload, interval, observed units and missing counters for physical checks. Remove local URLs and identifiers. Update the README, roadmap, development guide, relevant design and algorithm notes, test coverage and unreleased changelog with each increment.

## Verifying a laptop provider

Compare inventory with the provider's supported devices. Report unsupported measurements separately from zeros. Distinguish terminal sampling from visual browser verification. Check both the rendered readings and the disconnected state after Ctrl+C. See the [laptop example](../docs/development-guide.md#laptop-nvml-verification).

## Propose an architectural change

Check the [decision index](../docs/decisions/README.md) before changing a provider, storage format, sampling contract or privilege boundary. Copy the [record template](../docs/decisions/template.md), compare the options, link the implementation and tests, and add the new row to the index. Mark open questions Proposed. When replacing an accepted decision, link both records and preserve the original reasoning.

Run `python -m unittest discover -s tests -v` before opening the pull request. Check links and diagrams in the rendered Markdown. Keep hardware verification separate from automated test results.

## Testing CPU probe changes

Run the [hardware-free C# checks](../docs/cpu-probe.md) in addition to the Python suite. Report physical observations separately. Keep build products and personal sensor reports out of commits.

## Diagnostic changes

Check [doctor](../docs/doctor.md) with optional components missing and review the [threat model](../SECURITY.md#threat-model). Use synthetic reports in tests and redact machine-specific output in issues.
