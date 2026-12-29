# 0002 — Choose a Windows CPU temperature source

[Decision index](README.md) · [Provider contract](0003-provider-contract.md) · [Phase B](../../ROADMAP.md)

| Field | Value |
| --- | --- |
| Status | Proposed |
| Proposed on | 2026-12-29 |
| Decided on | Pending |
| Scope | Phase B, Windows CPU temperature acquisition |

## Question

Which interface can supply identifiable package and core temperatures on both test systems while keeping the browser and main program unprivileged?

## Constraints and options

Inventory identifies a processor. It does not establish access to a sensor. The first experiment should collect one labelled temperature on demand. No CPU provider has been selected or installed.

| Candidate | Evidence needed | Operational cost to investigate |
| --- | --- | --- |
| Continue with inventory only | Verify that missing measurements stay explicit | No new dependency, but no CPU telemetry |
| Windows management interfaces | Establish what each reported thermal zone actually measures | Check unit conversions, update frequency and platform-specific mappings |
| A separate LibreHardwareMonitor reader | Verify package and core labels on both machines | Review runtime, licensing, privilege and driver requirements |
| A vendor-specific reader | Confirm supported processor generations and sensor meanings | Evaluate portability, installation and maintenance per vendor |

## Proposed experiment

Run a read-only comparison on the i7-10870H and i9-14900K. Document the source, sensor label, original unit, time, access requirements and comparison tool. Never label an unidentified thermal zone as a CPU package. Do not guess core type from its position in a list.

## Acceptance and rollback

- [ ] Verify one identifiable package temperature or a precise reason for its absence on each machine.
- [ ] Distinguish physical cores from logical processors. Verify any performance and efficiency labels independently.
- [ ] Confirm that denied access or a failed CPU query leaves GPU readings usable.
- [ ] Test terminal and browser output together, including disconnection.
- [ ] Review privilege, privacy and distribution requirements before adopting a dependency.

Keep the experiment isolated. If a candidate fails these checks, retain the NVIDIA-only live path and document the limitation. Record the final choice and evidence here after review.
