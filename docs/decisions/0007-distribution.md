# 0007 · Distribute a self-contained core with optional integrations

[Decision index](README.md) · [CPU access](0002-windows-cpu-sensors.md) · [Roadmap](../../ROADMAP.md)

| Field | Value |
| --- | --- |
| Status | Accepted |
| Decided on | 2026-12-29 |
| Scope | Product architecture and release formats |

## Decision

ThermalWatch should start without another monitoring application running. Keep inventory, the demo, the dashboard and supported built-in providers independent of optional integrations. A missing sensor must carry a reason. Never substitute simulated data for a failed live query.

Python remains the main application. The Windows CPU helper will call LibreHardwareMonitorLib directly. Its inclusion in the core does not require the LibreHardwareMonitor desktop application. Hardware drivers and permissions remain separate prerequisites where needed. Future integrations may add devices such as specialized cooling controllers. Keep them opt-in and isolate errors so an absent integration cannot stop another provider.

## Alternatives and costs

A core-only product would simplify testing but leave specialized devices without an integration path. Requiring a third-party monitor would couple startup to another application's availability. The hybrid design adds compatibility testing and requires a clear source label when two providers expose a similar reading.

## Release targets

| Format | Intended use | Acceptance check |
| --- | --- | --- |
| Portable ZIP | Extract and launch without installing the main application | Test a clean Windows account without a development environment. Explain any driver prerequisites before requesting changes. |
| Windows installer | Managed setup, upgrade and removal | Check upgrade and removal without deleting user recordings. |
| Source checkout | Development, testing and inspection | Document Python setup, helper build, exact dependencies, test commands and expected unsupported states. |

These are release goals. A GitHub source archive is distinct from a runnable portable build. Before publishing, verify dependency licenses, include notices, document runtime and driver requirements, and test each format without optional integrations.

## Failure and recovery

Disable a failing integration without disabling the core. If a package cannot satisfy its distribution requirements, hold that artifact and document the remaining installation path. Revisit this decision if an integration becomes mandatory for basic operation.
