# 0003 · Share one measurement contract across providers

[Decision index](README.md) · [Models](../../thermalwatch/sensors/models.py) · [NVIDIA provider](../../thermalwatch/sensors/nvidia.py)

| Field | Value |
| --- | --- |
| Status | Accepted |
| Record type | Retrospective |
| Implementation | e3c6208 |

## Context and choice

A laptop can report a GPU temperature while declining its fan speed. If a single missing counter invalidates the whole sample, an investigation loses useful evidence. Passing raw vendor objects to the terminal and browser would also duplicate conversion and error handling.

Use a Python protocol with a sample method. A snapshot holds a source, collection time and devices. Each device groups readings. Each reading carries a label, value, unit and optional error. Preserve zero and signed margins. Represent unavailable data with a missing value and a reason.

## Trade-offs and verification

A protocol lets tests inject a fake provider without loading a driver. It does not validate units at runtime. Providers must perform conversions and preserve identity. GPU indices are local to a scan. The current command runs one provider and uses the GPU temperature label for its success check. Before combining CPU and GPU results, define channel identities and success criteria independent of display labels.

[Live tests](../../tests/test_live.py) exercise missing fields and partial device failures. See the [physical checks](../development-guide.md#laptop-nvml-verification). If a new provider breaks consumers, disable it and retain the prior contract until a migration test covers both views.
