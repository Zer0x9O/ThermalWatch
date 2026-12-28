"""Read Windows CPU and display adapter names without collecting identifiers."""
import json
import subprocess
import sys

# PowerShell collects only device type and name. The array keeps the JSON shape consistent even for a single device.
QUERY = """
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$devices = @(
    Get-CimInstance Win32_Processor | ForEach-Object {
        [pscustomobject]@{kind='CPU'; model=$_.Name}
    }
    Get-CimInstance Win32_VideoController | ForEach-Object {
        [pscustomobject]@{kind='Display adapter'; model=$_.Name}
    }
)
ConvertTo-Json -InputObject $devices -Compress
"""


def discover():
    # Stop before launching PowerShell on systems that lack Windows CIM.
    if sys.platform != 'win32':
        raise OSError('Inventory requires Windows. Use the demo command on this system.')
    # Skip user profiles to keep stdout clean for JSON parsing. Bound the wait if a hardware query stalls.
    result = subprocess.run(
        ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', QUERY],
        capture_output=True, encoding='utf-8-sig', timeout=20, check=True
    )
    # Decode the complete array so two adapters with the same model name remain separate records.
    return json.loads(result.stdout)
