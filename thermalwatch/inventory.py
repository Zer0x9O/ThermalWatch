"""Read Windows CPU and display adapter names without collecting identifiers."""
import json
import subprocess
import sys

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
    if sys.platform != 'win32':
        raise OSError('Inventory requires Windows. Use the demo command on this system.')
    result = subprocess.run(
        ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', QUERY],
        capture_output=True, encoding='utf-8-sig', timeout=20, check=True
    )
    return json.loads(result.stdout)
