"""Read-only environment checks. Optional sensor probes run in separate processes."""
import ctypes
import json
import math
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
from importlib import metadata
from pathlib import Path

from . import inventory

ROOT = Path(__file__).resolve().parents[1]
DLL = ROOT / "helpers/ThermalWatch.CpuProbe/bin/Release/net10.0/ThermalWatch.CpuProbe.dll"
GUIDE = """PawnIO is optional. Skip it to keep the current setup.
It can provide low-level CPU sensor access. It also permits hardware control.
A registered driver does not guarantee readable temperatures.
1. Check the driver result first. Do not reinstall a registered driver by default.
2. If you choose to proceed, review https://pawnio.eu/ and the installer signature.
3. Use only the official signed edition. Keep default access controls.
   Installation is a system-wide change and may require administrator consent.
   Cancel if the publisher or prompt is unexpected. Never weaken Windows protections.
4. Return to a standard terminal. Run python -m thermalwatch doctor --sensors.
ThermalWatch does not download, launch or install the driver."""


def run_child(args, timeout=10):
    # Use argument lists and capture output. Never display raw paths or command errors.
    return subprocess.run(args, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True,
                          encoding="utf-8-sig", errors="replace", timeout=timeout)


def versions(exe, sdk):
    """Strip installation paths and distinguish the compiler from the runtime."""
    if not exe:
        return "dotnet not on PATH"
    result = run_child([exe, "--list-sdks" if sdk else "--list-runtimes"])
    if result.returncode:
        return f"query failed ({result.returncode})"
    prefix = "" if sdk else r"Microsoft\.NETCore\.App\s+"
    found = re.findall("^" + prefix + r"(\d+\.\d+\.\d+[^\s]*)\s+\[", result.stdout, re.M)
    return ", ".join(found) if found else "none reported"


def pawnio():
    # ADR 0008: query only the exact service. Numeric codes avoid localized error strings.
    sc = Path(os.environ["SystemRoot"]) / "System32/sc.exe"
    reply = run_child([str(sc), "query", "PawnIO"])
    if reply.returncode == 1060:
        return "not registered (1060), optional. See doctor --driver-guide"
    if reply.returncode == 5:
        return "access denied, registration unknown"
    if reply.returncode:
        return f"query failed ({reply.returncode}), registration unknown"
    # A successful query establishes registration even on localized Windows systems.
    state = re.search(r"(?im)^\s*STATE\s*:\s*(\d+)\b", reply.stdout)
    return "registered, " + {"1": "stopped", "4": "running"}.get(
        state[1] if state else "", "state unconfirmed")


def cpu_summary(result):
    """Interpret B4 exit codes and independently count finite observations."""
    if result.returncode == 1:
        return "probe refused or failed. Check platform and standard permissions"
    if result.returncode not in (0, 2, 3):
        return f"helper failed ({result.returncode}). Check .NET 10 and the Release build"
    data = json.loads(result.stdout)
    if data["ExitCode"] != result.returncode or not isinstance(data["Devices"], list):
        raise ValueError("inconsistent helper report")
    if result.returncode == 3:
        return "CPU discovery or cleanup failed (3)"
    summaries = []
    for index, cpu in enumerate(data["Devices"]):
        rows = cpu["Temperatures"]
        if not isinstance(rows, list):
            raise ValueError("invalid sensor list")
        good, missing, package = [], [], []
        for row in rows:
            # Do not let JSON booleans, nulls or non-finite values become temperatures.
            value, label = row["Value"], row["Label"]
            if not isinstance(label, str):
                raise ValueError("invalid label")
            if (type(value) in (float, int) and math.isfinite(value) and
                    not row.get("Error") and row["Unit"] == "°C"):
                good.append(label)
                if label.strip().casefold() == "cpu package":
                    package.append(f"{value} C")
            else:
                missing.append(label)
        detail = ", ".join(package) or "unavailable"
        summaries.append(f"CPU {index}, {len(good)}/{len(rows)} finite, package candidate {detail}")
        if cpu.get("Error"):
            summaries.append("device error: " + str(cpu["Error"])[:100])
        if good:
            summaries.append("readable: " + ", ".join(good))
        if missing:
            summaries.append("unavailable: " + ", ".join(missing))
    return " | ".join(summaries) or "no CPU returned"


def cpu_check(exe):
    # Execute only the expected local build. Never trigger a restore, build or elevation.
    if not DLL.is_file():
        return "Release helper missing. See docs/cpu-probe.md"
    if not exe:
        return "dotnet not on PATH"
    return cpu_summary(run_child([exe, str(DLL), "--once"], 20))


def gpu_report():
    """Use the existing provider, keeping driver initialization in the child."""
    try:
        import pynvml as api
    except ImportError:
        return "NVIDIA bindings unavailable"
    from .sensors.nvidia import Nvidia
    api.nvmlInit()
    try:
        version = api.nvmlSystemGetDriverVersion()
        snapshot = Nvidia(api).sample()
        summary = [f"driver {version}"]
        if snapshot.error or not snapshot.devices:
            summary.append("no usable GPU inventory")
        for device in snapshot.devices:
            readable = [r.label for r in device.readings if r.value is not None and not r.error]
            missing = [r.label for r in device.readings if r.value is None or r.error]
            summary.append(f"{device.label} {device.name} {len(readable)}/{len(device.readings)} readable")
            if device.error:
                summary.append("device query failed")
            if readable:
                summary.append("readable: " + ", ".join(readable))
            if missing:
                summary.append("unavailable: " + ", ".join(missing))
        return " | ".join(summary)
    finally:
        api.nvmlShutdown()


def gpu_check():
    # Bounding this separate process keeps a slow driver from blocking CPU diagnostics.
    result = run_child([sys.executable, "-m", "thermalwatch.doctor", "--gpu-worker"], 20)
    if result.returncode:
        return f"NVML check failed ({result.returncode})"
    return json.loads(result.stdout)["report"]


def check(label, query):
    """Preserve the rest of the report after one optional check fails."""
    try:
        value = query()
    except subprocess.TimeoutExpired:
        value = "timed out"
    except metadata.PackageNotFoundError:
        value = "optional package missing"
    except PermissionError:
        value = "permission denied"
    except (ValueError, KeyError, TypeError, OverflowError):
        value = "invalid response"
    except (OSError, subprocess.SubprocessError, AttributeError) as error:
        value = "check unavailable (" + type(error).__name__ + ")"
    # Keep control characters from device names out of the terminal.
    clean = "".join(c if c.isprintable() else " " for c in str(value))
    print(f"{label}: " + clean.replace(" | ", "\n  "), flush=True)


def devices():
    # The inventory function keeps partial results and per-query warnings.
    hardware, warnings = inventory.discover()
    return " | ".join([f"{d.kind} {d.key} {d.model}" for d in hardware] + warnings) or "none"


def main(sensors=False, guide=False):
    """Report optional limitations without failing a usable core installation."""
    if guide:
        print(GUIDE)
        return 0
    # Refuse elevated sampling before launching even a dependency query.
    if sensors and sys.platform == "win32" and ctypes.windll.shell32.IsUserAnAdmin():
        print("Run sensor checks from a standard terminal.")
        return 1
    print(f"ThermalWatch doctor | {platform.system()} {platform.release()} | "
          f"Python {platform.python_version()} ({struct.calcsize('P') * 8}-bit)")
    exe = shutil.which("dotnet")
    check(".NET SDKs", lambda: versions(exe, True))
    check(".NET runtimes", lambda: versions(exe, False))
    check("nvidia-ml-py", lambda: metadata.version("nvidia-ml-py"))
    if sys.platform == "win32":
        check("Inventory", devices)
        check("PawnIO", pawnio)
        check("CPU helper", lambda: "Release DLL present" if DLL.is_file() else "Release DLL missing")
    else:
        print("Windows inventory, PawnIO and CPU helper: skipped on this platform")
    if not sensors:
        print("Hardware sampling skipped. Add --sensors for a single CPU and NVIDIA check.")
        return 0
    if sys.platform == "win32":
        check("CPU", lambda: cpu_check(exe))
    check("NVIDIA", gpu_check)
    return 0


if __name__ == "__main__":
    # Direct module invocation should also default to the passive checks.
    if sys.argv[1:] != ["--gpu-worker"]:
        sys.exit(main())
    # Private worker output is always JSON. Suppress vendor exceptions with local paths.
    try:
        report = gpu_report()
    except Exception as error:
        report = "NVML unavailable (" + type(error).__name__ + ")"
    print(json.dumps({"report": report}))
