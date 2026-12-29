# ThermalWatch architecture decisions

Why does the live monitor use NVIDIA's Python bindings when a single PowerShell command can print a temperature? [ADR 0001](0001-nvidia-sensor-access.md) explains the choice, the costs it introduced and what would justify revisiting it.

An **architecture decision record (ADR)** captures one choice that affects how ThermalWatch works. Read it when you need to understand the constraints behind the current design or decide whether those constraints still apply.

[Project overview](../../README.md) · [Architecture](../architecture.md) · [Development guide](../development-guide.md) · [Roadmap](../../ROADMAP.md) · [New record template](template.md)

## Decision index

| ID | Decision | Status | Decision date | Scope |
| --- | --- | --- | --- | --- |
| [0001](0001-nvidia-sensor-access.md) | Use NVML Python bindings for NVIDIA monitoring | Accepted | 2026-12-28 | Live sensor collection |
| [0002](0002-windows-cpu-sensors.md) | Choose a Windows CPU temperature source | Accepted | 2026-12-29 | CPU design |
| [0003](0003-provider-contract.md) | Share one measurement contract across providers | Accepted | Retrospective | Provider interface |
| [0004](0004-demo-storage.md) | Store demo sessions in SQLite and export CSV | Accepted | Retrospective | Demo recording |
| [0005](0005-json-settings.md) | Store live sampling settings in JSON | Accepted | Retrospective | Configuration |
| [0006](0006-local-dashboard.md) | Share the latest sample over a local browser connection | Accepted | Retrospective | Live monitoring |
| [0007](0007-distribution.md) | Distribute an independent core with optional integrations | Accepted | 2026-12-29 | Packaging |
| [0008](0008-optional-drivers.md) | Keep driver setup optional and separate from diagnostics | Accepted | 2026-12-29 | Security and diagnostics |

The index includes historical decisions. **Accepted** means the design was chosen. Release status and verification progress belong in the [changelog](../../CHANGELOG.md) and roadmap.

## When to write a record

What could break if the decision changes? If the answer involves a public interface, stored data, privileges, dependencies or how users interpret a measurement, write down the reasoning.

| Example change | Where to document it | Why |
| --- | --- | --- |
| Choose a Windows CPU sensor provider | ADR and architecture | The choice affects hardware support, permissions and deployment. |
| Decide what survives a sudden shutdown | ADR and database documentation | Commit frequency affects both data loss and disk activity. |
| Decide whether a missing sample can be estimated | ADR and algorithm notes | Interpolation changes what a replay can establish. |
| Add an RTX 3070 test result | Development guide or compatibility table | It adds evidence about an existing choice. |
| Fix a mislabeled chart axis | Regression test and pull request | The existing measurement contract still applies. |

## Find the right document

| Question | Start here |
| --- | --- |
| Why was this approach chosen? | The record linked in the index |
| How do the pieces fit together today? | [Architecture](../architecture.md) |
| How do I run or modify the implementation? | [Development guide](../development-guide.md) |
| How is a value calculated? | [Algorithms](../algorithms.md) |
| What happened during the recorded gaming session? | [Gaming baseline](../gaming-baseline.md) |
| What still needs work? | [Roadmap](../../ROADMAP.md) |

## Write a record

1. Search this index and open pull requests for a related decision. If new evidence supports the same choice, add a dated evidence note or link.
2. Copy [template.md](template.md). Choose the next unused four-digit ID and a short lowercase filename, such as `0009-example-topic.md`. Keep the ID stable. Check for numbering conflicts before merging.
3. Start with **Proposed**. State the question in one sentence. Compare viable options against the same criteria, including what happens if the current design stays in place.
4. Add a row to the index. Link affected code, tests and documentation. Include only sanitized examples.
5. Record the review outcome and date. If accepted, update the architecture and relevant user instructions. If rejected, explain which constraint ruled it out.
6. When implementation evidence arrives, distinguish automated tests, physical checks and untested assumptions. Link detailed results instead of maintaining separate copies of every measurement.

For an existing design, label the record **retrospective**. Use the original decision date when known. Identify the implementation and avoid inventing review outcomes.

## How decisions change

```mermaid
flowchart TD
    P["Proposed"] --> Q{"Review outcome"}
    Q -->|More evidence needed| P
    Q -->|Declined| R["Rejected"]
    Q -->|Chosen| A["Accepted"]
    A --> E{"New evidence changes the choice?"}
    E -->|No| N["Add a dated evidence note"]
    E -->|Yes| B["Propose a replacement"]
    B --> C{"Replacement accepted?"}
    C -->|No| K["Keep the original in effect"]
    C -->|Yes| S["Mark the original Superseded and link both records"]
```

- **Proposed** · The choice is open for review.
- **Accepted** · The decision guides implementation within its stated scope.
- **Rejected** · The proposal was considered and declined. Keep the rationale.
- **Superseded** · A later accepted record replaces the decision. Link to the replacement from the old record and back from the new one.

Keep the original reasoning intact. Correct factual errors with a dated clarification. A new proposal alone does not invalidate an accepted decision.

## Review checklist

- [ ] Can a reader explain the decision and its strongest alternative?
- [ ] Are observations clearly separated from assumptions and goals?
- [ ] Are the effects on permissions, privacy, compatibility and maintenance clear?
- [ ] Does the record explain what happens if the preferred approach fails?
- [ ] Is there a practical verification step and a reason to reconsider?
- [ ] Do the index, record and related documentation agree?

## Next hardware validation

[ADR 0002](0002-windows-cpu-sensors.md) selects direct library access for Windows CPU temperatures. Compare access permissions, sensor identity, deployment requirements, licensing and behavior when only some sensors are available. Check both the i7-10870H and i9-14900K before claiming compatibility. The NVIDIA decision sets no requirement for the CPU provider.
