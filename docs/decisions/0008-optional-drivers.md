# 0008 · Keep driver setup optional and separate from diagnostics

[Decision index](README.md) · [CPU design](0002-windows-cpu-sensors.md) · [Threat model](../../SECURITY.md#threat-model)

| Field | Value |
| --- | --- |
| Status | Accepted |
| Scope | Environment diagnostics and hardware access |

## Context

The [laptop scan](../cpu-probe.md#laptop-sensor-results) returned 19 labels without usable measurements. Windows reported no registered PawnIO service. The [follow-up](../doctor.md#pawnio-comparison) found the service running with no change in usable readings. Keep registration and sensor availability as separate checks.

## Decision

Keep PawnIO optional. The doctor command distinguishes missing registration, denied access, failed queries and registered services. Explicit sensor checks observe capability independently. A separate guide explains potential benefits, system-wide implications, the signed distribution and how to decline. Installation stays under user control. No installer is fetched or executed. Evaluate alternative providers later.

## Alternatives and consequences

Mandatory setup would impose driver changes on GPU-only users. Silent setup would hide a privileged operation. A separate guide leaves one manual step but lets users review the publisher and choose whether to proceed. The application must remain usable without a driver.

## Verification and recovery

Run [diagnostic tests](../../tests/test_doctor.py), then compare the [report](../doctor.md) to independent hardware checks. Preserve the standard-user path after cancellation. If diagnostics regress, use the original inventory and NVIDIA commands independently. Revisit this decision before adding an installer launcher, a privileged broker or an alternative sensor source.

## Manual CPU privilege comparison

The comparison makes no installer or driver configuration changes. Keep the driver state constant across both runs. The [laptop test](../cpu-probe.md) found that a running driver alone did not yield finite standard readings. Driver necessity was not tested under elevation.
