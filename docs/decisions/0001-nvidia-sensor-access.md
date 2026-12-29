# 0001 · Use NVML Python bindings for NVIDIA monitoring

[Decision index](README.md) · [Architecture](../architecture.md) · [Live monitor walkthrough](../development-guide.md#live-monitor-walkthrough)

| Field | Value |
| --- | --- |
| Status | Accepted |
| Decision date | 2026-12-28 |
| Record type | Retrospective |
| Scope | NVIDIA provider on the v0.2.0 development branch |
| Implementation | [e3c6208](https://github.com/Zer0x9O/ThermalWatch/commit/e3c6208) |

## Question

How should ThermalWatch collect repeated NVIDIA measurements while keeping inventory and the offline demo usable on machines without an NVIDIA driver?

## Context

Windows inventory can list a graphics adapter without proving that its temperature is readable. A desktop check with NVIDIA-SMI returned a GPU temperature while other fields were unavailable. The live monitor needs to preserve valid readings, report individual failures and feed the terminal and browser from one sampling loop.

## Options considered

| Approach | Repeated sampling | Handling missing fields | Maintenance cost |
| --- | --- | --- | --- |
| Continue using NVIDIA-SMI as the collector | Launch a process for each query or manage a streaming subprocess | Parse output and distinguish unavailable fields from command failures | Maintain command arguments, parsing and process cleanup |
| Use the NVIDIA Management Library (NVML) through Python bindings | Initialize once and query devices in process | Handle library exceptions and per-field status codes | Maintain one optional package and verify compatibility with drivers |
| Call NVML directly with Python ctypes | Initialize once and query devices in process | Translate native return codes and structures in Python | Maintain signatures, pointers, structure layouts and library loading |

## Decision

Use [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/) for the production NVIDIA provider. Import its Python module as `pynvml` when the live command starts. Keep NVIDIA-SMI for comparison and direct native calls for the [educational exercise](../native-integration.md).

The bindings let the provider handle failures per measurement without maintaining a native wrapper or an output parser. The trade-off is an extra dependency for NVIDIA users. Other providers can choose different access methods.

## Consequences

- [The live command](../../thermalwatch/live.py) owns initialization, sampling and shutdown. The terminal and browser consume the same snapshot.
- [The provider](../../thermalwatch/sensors/nvidia.py) reports an unavailable field with a reason. A fan reading of zero remains a valid value.
- [The shared models](../../thermalwatch/sensors/models.py) keep hardware-specific calls out of presentation code.
- [The optional dependency](../../requirements-nvidia.txt) needs compatibility checks when updated. A blocking driver call can delay the current sampling loop.
- A missing driver prevents live NVIDIA monitoring. Inventory and the demo remain separate. Never substitute simulated values for a missing hardware reading.

## Verification

| Check | Evidence | Limitation |
| --- | --- | --- |
| Automated provider tests | [Live tests](../../tests/test_live.py) exercise partial failures, duplicate names, empty scans and cleanup. | Simulated driver responses cannot prove physical access. |
| Desktop, 2026-12-28 | The RTX 4090 returned 21 of 23 requested fields. | Hottest-point and memory temperatures were unavailable. |
| Laptop, 2026-12-29 | The RTX 3070 Laptop GPU returned 19 of 23 fields. The browser cleared readings after Ctrl+C. | Thermal margin and fan speed were also unavailable. |

The laptop evidence arrived after the original decision. Both devices returned usable temperatures despite different sensor coverage. NVIDIA-SMI and the provider rely on the same driver. Comparing them checks integration and units without independently calibrating a sensor.

## Rollback and reconsideration

If an update breaks live monitoring, stop the collector and restore the last tested provider and dependency pair. Keep inventory and demo commands available. Preserve the failing version and sanitized error in the issue report.

Revisit this decision if a required sensor is available only through another supported interface, driver calls repeatedly block collection, or the bindings stop supporting a target platform. Compare a replacement against the same physical checks before switching.
