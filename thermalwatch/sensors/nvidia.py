"""Read-only NVIDIA Management Library adapter. No device settings are changed."""
from datetime import datetime, timezone
from .models import Device, Reading, Snapshot


# ADR 0001: keep vendor calls here so other providers need no NVIDIA imports.
class Nvidia:
    def __init__(self, api):
        # Inject the library so tests can run without a GPU or driver.
        self.api = api

    def sample(self):
        api = self.api
        result = Snapshot("NVIDIA NVML", datetime.now(timezone.utc).isoformat(timespec="seconds"), [])
        try:
            count = api.nvmlDeviceGetCount()
        except api.NVMLError as exc:
            result.error = str(exc)
            return result
        if not count:
            result.error = "NVML found no visible GPUs."
        for index in range(count):
            # Only this scan uses the ordinal. Never pair it with a Windows adapter index.
            gpu = Device(f"GPU {index}", "NVIDIA")
            result.devices.append(gpu)
            try:
                handle = api.nvmlDeviceGetHandleByIndex(index)
                try:
                    gpu.name = api.nvmlDeviceGetName(handle)
                except api.NVMLError as exc:
                    gpu.name = f"Name unavailable ({exc})"
                gpu.readings = self.read(handle)
            except api.NVMLError as exc:
                gpu.error = str(exc)
        return result

    def read(self, handle):
        a = self.api
        rows = []
        # Discard cached results after this device to avoid reusing readings across GPUs or polls.
        cache = {}

        def get(fn, *args):
            # Paired fields such as used and total memory share a single driver call.
            key = (fn, args)
            if key not in cache:
                cache[key] = fn(handle, *args)
            return cache[key]

        def add(label, unit, query):
            # Unsupported counters should never erase a successful temperature.
            try:
                value = query()
                if value is None:
                    raise ValueError("No value returned")
                rows.append(Reading(label, value, unit))
            except (a.NVMLError, ValueError) as exc:
                rows.append(Reading(label, None, unit, str(exc)))

        def core():
            try:
                return get(a.nvmlDeviceGetTemperatureV, a.NVML_TEMPERATURE_GPU)
            except a.NVMLError_FunctionNotFound:
                # Older drivers may expose only the original whole-degree call.
                return get(a.nvmlDeviceGetTemperature, a.NVML_TEMPERATURE_GPU)

        def memory_temp():
            # NVML field queries have a separate status and data type for each field.
            f = a.nvmlDeviceGetFieldValues(handle, [a.NVML_FI_DEV_MEMORY_TEMP])[0]
            if f.nvmlReturn != a.NVML_SUCCESS:
                raise a.NVMLError(f.nvmlReturn)
            member = {0:"dVal", 1:"uiVal", 2:"ulVal", 3:"ullVal",
                      4:"sllVal", 5:"siVal", 6:"usVal"}.get(f.valueType)
            if not member:
                raise ValueError("Unknown NVML field type")
            return getattr(f.value, member)

        # Check support first. An unsupported event bit cannot establish that throttling is inactive.
        def flag(bit):
            if not get(a.nvmlDeviceGetSupportedClocksEventReasons) & bit:
                raise ValueError("Unsupported flag")
            return "Active" if get(a.nvmlDeviceGetCurrentClocksEventReasons) & bit else "Inactive"

        add("GPU temperature", "°C", core)
        add("Thermal margin", "°C", lambda: get(a.nvmlDeviceGetMarginTemperature))
        add("GPU hottest point", "°C", lambda: get(a.nvmlDeviceGetTemperatureV, a.NVML_TEMPERATURE_GPU_MAX))
        add("Memory temperature", "°C", memory_temp)
        add("Hardware thermal slowdown", "", lambda: flag(a.nvmlClocksEventReasonHwThermalSlowdown))
        add("Software thermal slowdown", "", lambda: flag(a.nvmlClocksEventReasonSwThermalSlowdown))
        add("Software power cap", "", lambda: flag(a.nvmlClocksEventReasonSwPowerCap))
        # Convert milliwatts to watts and binary memory sizes to MiB at the boundary.
        add("Power draw", "W", lambda: round(get(a.nvmlDeviceGetPowerUsage) / 1000, 3))
        add("Enforced power limit", "W", lambda: round(get(a.nvmlDeviceGetEnforcedPowerLimit) / 1000, 3))
        add("GPU utilization", "%", lambda: get(a.nvmlDeviceGetUtilizationRates).gpu)
        add("Memory utilization", "%", lambda: get(a.nvmlDeviceGetUtilizationRates).memory)
        for key in ("used", "free", "total"):
            add("VRAM " + key, "MiB", lambda: round(getattr(get(a.nvmlDeviceGetMemoryInfo), key) / 1048576, 1))
        add("Graphics clock", "MHz", lambda: get(a.nvmlDeviceGetClockInfo, a.NVML_CLOCK_GRAPHICS))
        add("Memory clock", "MHz", lambda: get(a.nvmlDeviceGetClockInfo, a.NVML_CLOCK_MEM))
        add("Performance state", "", lambda: f"P{get(a.nvmlDeviceGetPerformanceState)}")
        add("Fan speed", "%", lambda: get(a.nvmlDeviceGetFanSpeed))
        # Report the negotiated link at sample time. It can change as the workload changes.
        add("PCIe generation", "", lambda: get(a.nvmlDeviceGetCurrPcieLinkGeneration))
        add("PCIe width", "lanes", lambda: get(a.nvmlDeviceGetCurrPcieLinkWidth))
        add("PCIe receive", "KB/s", lambda: get(a.nvmlDeviceGetPcieThroughput, a.NVML_PCIE_UTIL_RX_BYTES))
        add("PCIe transmit", "KB/s", lambda: get(a.nvmlDeviceGetPcieThroughput, a.NVML_PCIE_UTIL_TX_BYTES))
        add("PCIe replay counter", "", lambda: get(a.nvmlDeviceGetPcieReplayCounter))
        return rows
