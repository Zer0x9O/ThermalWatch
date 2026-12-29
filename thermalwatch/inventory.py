"""Discover Windows processors and display adapters without starting a recording."""
import json
import subprocess
import sys
from dataclasses import dataclass

# Run each class separately so a stalled graphics query cannot discard CPU results.
# Request only the fields used below. DeviceID is a local label, not a serial number.
QUERIES = {
    'CPU': ('Win32_Processor', 'DeviceID,Name,Manufacturer,NumberOfCores,NumberOfLogicalProcessors'),
    'Display adapter': ('Win32_VideoController', 'DeviceID,Name'),
}
TIMEOUT = 20


@dataclass(frozen=True)
class Device:
    """One component in this inventory snapshot."""
    kind: str
    key: str
    model: str
    manufacturer: str | None = None
    cores: int | None = None
    logical: int | None = None


def query(kind: str) -> list[dict]:
    # Only the fixed queries above are interpolated. Wrapping the pipeline in @()
    # keeps the JSON shape consistent when Windows returns zero or one device.
    class_name, fields = QUERIES[kind]
    script = f"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$devices = @(Get-CimInstance -ClassName {class_name} -Property {fields} | Select-Object -Property {fields})
ConvertTo-Json -InputObject $devices -Compress
"""
    result = subprocess.run(
        ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
        capture_output=True, encoding='utf-8-sig', timeout=TIMEOUT, check=True
    )
    rows = json.loads(result.stdout)
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError('Unexpected inventory format')
    return rows


def positive_count(value):
    # Treat zero or an absent count as unknown so the inventory never reports a processor with zero cores.
    return value if type(value) is int and value > 0 else None


# Convert vendor-specific Windows fields to the same device format used by both views.
def normalize(kind: str, rows: list[dict]) -> list[Device]:
    devices = []
    for number, row in enumerate(rows, 1):
        # The ordinal distinguishes even two unnamed adapters. Keys are local
        # to this scan because Windows can change enumeration order after reboot.
        prefix = 'cpu' if kind == 'CPU' else 'display'
        key = f'{prefix}-{number}'
        if row.get('DeviceID'):
            key += f" / {row['DeviceID']}"
        devices.append(Device(
            kind, key, str(row.get('Name') or '').strip() or 'Unavailable',
            row.get('Manufacturer') or None,
            positive_count(row.get('NumberOfCores')),
            positive_count(row.get('NumberOfLogicalProcessors')),
        ))
    return devices


# Return warnings alongside usable devices so callers can explain a partial scan.
def discover() -> tuple[list[Device], list[str]]:
    if sys.platform != 'win32':
        raise OSError('Inventory requires Windows. Use the demo command on this system.')

    devices, warnings = [], []
    for kind in QUERIES:
        try:
            rows = query(kind)
        except subprocess.TimeoutExpired:
            warnings.append(f'{kind} query timed out after {TIMEOUT} seconds.')
        except subprocess.CalledProcessError as error:
            warnings.append(f'{kind} query failed with exit code {error.returncode}.')
        except ValueError:
            warnings.append(f'{kind} query returned unreadable data.')
        else:
            if not rows:
                warnings.append(f'{kind} query returned no devices.')
            devices.extend(normalize(kind, rows))
    return devices, warnings


def describe(device: Device) -> str:
    # Core counts describe a processor package. They do not apply to an adapter.
    heading = f'{device.kind} [{device.key}]  {device.model}'
    if device.kind != 'CPU':
        return heading
    return (f"{heading}\n  Manufacturer: {device.manufacturer or 'Unavailable'}"
            f"\n  Physical cores: {device.cores or 'Unavailable'}"
            f"\n  Logical processors: {device.logical or 'Unavailable'}")
