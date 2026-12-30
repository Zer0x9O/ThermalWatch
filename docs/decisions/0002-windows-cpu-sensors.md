# 0002 · Choose a Windows CPU temperature source

[Decision index](README.md) · [Provider contract](0003-provider-contract.md) · [Phase B](../../ROADMAP.md)

| Field | Value |
| --- | --- |
| Status | Accepted |
| Proposed on | 2026-12-29 |
| Decided on | 2026-12-29 |
| Scope | Phase B, Windows CPU temperature acquisition |

## Question

Which interface can supply identifiable package and core temperatures on both test systems while keeping the browser and main program unprivileged?

## Constraints and options

Inventory identifies a processor. It does not establish access to a sensor. The first experiment should collect one labelled temperature on demand. The selected provider has not yet been validated.

| Candidate | Evidence needed | Operational cost to investigate |
| --- | --- | --- |
| Continue with inventory only | Verify that missing measurements stay explicit | No new dependency, but no CPU telemetry |
| Windows management interfaces | Establish what each reported thermal zone actually measures | Check unit conversions, update frequency and platform-specific mappings |
| A separate LibreHardwareMonitor reader | Verify package and core labels on both machines | Review runtime, licensing, privilege and driver requirements |
| A vendor-specific reader | Confirm supported processor generations and sensor meanings | Evaluate portability, installation and maintenance per vendor |

## Selected design

Call LibreHardwareMonitorLib directly from a separate Windows helper. The experiment uses C#. Python owns polling, presentation and provider coordination. The helper exposes read-only sensor operations. No external monitoring application or published WMI namespace is required by this design.

Start with standard permissions. If a reading requires elevation, explain the reason and affected sensors before requesting consent. Only the helper may request elevation. Declining or cancelling must preserve the rest of the session, including NVIDIA readings. Do not install drivers silently. Review the transport, caller validation, helper lifetime, dependencies and driver requirements before enabling privileged operation.

Collect identifiable package and core temperatures, maximum core readings, limits, thermal headroom, throttle indicators, power, voltage, clocks and utilization where available. Preserve source, device, sensor identity, units and timestamps. Keep voltage requests distinct from measured voltages. Never infer a throttle flag from temperature alone.

This decision selects a design. The [laptop comparison](../doctor.md#pawnio-comparison) is complete. A usable package reading and the desktop comparison remain pending. See [distribution](0007-distribution.md) for the distinction between built-in providers and optional integrations.

## Hardware experiment

Run a read-only comparison on the i7-10870H and i9-14900K. Document the source, sensor label, original unit, time, access requirements and comparison tool. Never label an unidentified thermal zone as a CPU package. Do not guess core type from its position in a list.

## Acceptance and rollback

- [ ] Verify one identifiable package temperature or a precise reason for its absence on each machine.
- [ ] Distinguish physical cores from logical processors. Verify any performance and efficiency labels independently.
- [ ] Confirm that denied access or a failed CPU query leaves GPU readings usable.
- [ ] Test terminal and browser output together, including disconnection.
- [ ] Review privilege, privacy and distribution requirements before adopting a dependency.

Keep the experiment isolated. If a candidate fails these checks, retain the NVIDIA-only live path and document the limitation. Record the hardware evidence here after each check.

## Laptop probe

On 2026-12-29, the standalone discovery probe ran against the Windows laptop at revision `0b18674`.
The timestamps below are UTC query start times. No temperature sample was obtained.

| Time | Query | Result |
| --- | --- | --- |
| 18:03:20 | `root\cimv2` / `Win32_Processor` | Intel Core i7-10870H, 8 physical cores and 16 logical processors |
| 18:03:22 | `root\wmi` / `MSAcpi_ThermalZoneTemperature` | `0x8004100C` · operation unsupported |
| 18:03:22 | `root\LibreHardwareMonitor` / `Sensor` | `0x8004100E` · namespace absent at query time |

The [WMI error definitions](https://learn.microsoft.com/en-us/windows/win32/wmisdk/wmi-error-constants)
distinguish these results from permission errors. Neither query establishes whether
the processor exposes a usable package sensor through another interface.
The missing namespace alone cannot establish whether an application is installed.

Next, check an independent reader for a labelled CPU Package value. Record the
reader version, hardware access requirements, timestamp, original unit and value.
Compare that label with the programmatic output before mapping the channel.
Repeat the check on the desktop. Keep compatibility claims open until both
machines have evidence and failure isolation has been tested.

## Build evidence

The isolated laptop project restored and loaded LibreHardwareMonitorLib 0.9.6 with the .NET 10 SDK. The [first physical scan](../cpu-probe.md#laptop-sensor-results) identified the package label but produced no finite readings. The [driver check](../cpu-probe.md#driver-registration-check) found no registered PawnIO service. The subsequent running-service test also returned no usable temperature.

The [timing experiment](../cpu-probe.md#repeated-sampling-experiment) keeps standard permissions in place. Event 7045 documents installation only. The filtered output did not establish a permission failure. The [six-scan comparison](../cpu-probe.md#laptop-series-results) found no improvement over one scan. Keep privilege changes outside this experiment.

## Driver policy

[ADR 0008](0008-optional-drivers.md) keeps PawnIO optional. The direct library experiment can return unavailable readings. Evaluate alternative readers separately if required.

## Manual CPU privilege comparison

This amendment supersedes the earlier blanket refusal only for bounded manual comparisons. The additional flag keeps accidental administrator launches from sampling hardware. The single discovery snapshot uses the same consent boundary as temperature sampling. No service or automatic retry is introduced. The [i7-10870H comparison](../cpu-probe.md) supports keeping administrator access confined to the helper.
