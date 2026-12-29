# Native NVML calls for study

ThermalWatch uses [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/) in production. This exercise shows what a binding does with a native pointer and a return code. It uses the Windows system driver and requires a 64-bit Windows Python installation. Run it separately from the recorder.

```python
import ctypes as c
from pathlib import Path
import os

# Use a specific system path. The driver may use another installation location.
path = Path(os.environ["SystemRoot"]) / "System32" / "nvml.dll"
nvml = c.CDLL(str(path))

# A native status code is separate from the output passed by address.
nvml.nvmlInit_v2.argtypes = []
nvml.nvmlDeviceGetCount_v2.argtypes = [c.POINTER(c.c_uint)]
nvml.nvmlShutdown.argtypes = []
for fn in (nvml.nvmlInit_v2, nvml.nvmlDeviceGetCount_v2, nvml.nvmlShutdown):
    fn.restype = c.c_int

def check(status):
    if status != 0:
        raise RuntimeError(f"NVML status {status}")

check(nvml.nvmlInit_v2())
try:
    count = c.c_uint()
    # NVML writes the result into the storage allocated above.
    check(nvml.nvmlDeviceGetCount_v2(c.byref(count)))
    print(count.value)
finally:
    check(nvml.nvmlShutdown())
```

Compare this with the single call to `nvmlDeviceGetCount()` in the provider after initialization. The binding handles pointer allocation and raises exceptions for failures. A device count establishes visibility only. For structure layouts and function signatures, consult the [NVML API reference](https://docs.nvidia.com/deploy/nvml-api/latest/nvml-api-reference.html) and the matching driver headers. This example has not been run on Windows.

## Why this remains an exercise

[ADR 0001](decisions/0001-nvidia-sensor-access.md) compares direct native calls, command output and Python bindings. The native exercise illustrates pointer ownership and status handling. The live provider uses the bindings.
