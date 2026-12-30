# Credits

[Back to ThermalWatch](README.md) · [Dependencies](docs/dependencies.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

[Zer0x9O](https://github.com/Zer0x9O) is the sole developer and maintainer of ThermalWatch. The following acknowledgments recognize the people and organizations behind the software the project uses.

## Monitoring and storage

| Project | Credit | Role in ThermalWatch |
| --- | --- | --- |
| [Python](https://docs.python.org/3/license.html) | Guido van Rossum and Python contributors | Command-line tools, sampling, local HTTP server and automated tests |
| [SQLite](https://sqlite.org/crew.html) | D. Richard Hipp and SQLite contributors | Storage for simulated recording sessions through Python’s `sqlite3` module |
| [NVML](https://developer.nvidia.com/management-library-nvml) and [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/) | NVIDIA Corporation | Live GPU measurements and the Python bindings used to read them |
| [PowerShell](https://github.com/PowerShell/PowerShell) and [Windows CIM](https://learn.microsoft.com/en-us/powershell/module/cimcmdlets/get-ciminstance) | Microsoft and PowerShell contributors | Windows processor and graphics adapter discovery |

## Documentation and testing

- [Mermaid](https://github.com/mermaid-js/mermaid), created by Knut Sveidqvist, makes the architecture and recording flowcharts readable directly on GitHub.
- [GitHub Actions](https://github.com/features/actions) and the maintainers of [checkout](https://github.com/actions/checkout) and [setup-python](https://github.com/actions/setup-python) provide the environment for the [Windows and Linux tests](.github/workflows/tests.yml).

## Experimental CPU probe

The Windows driver investigation references [PawnIO](https://github.com/namazso/PawnIO) by namazso. The probe does not distribute the driver.

The [Windows CPU design](docs/decisions/0002-windows-cpu-sensors.md) draws on [LibreHardwareMonitorLib](https://www.nuget.org/packages/LibreHardwareMonitorLib/) by the [LibreHardwareMonitor contributors](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/graphs/contributors) and [C# and .NET](https://github.com/dotnet/runtime) by Microsoft and the .NET community. The standalone probe identified the laptop CPU channels. Numeric temperature access remains unverified.

## HWiNFO

[HWiNFO®](https://www.hwinfo.com/) by Martin Malík and REALiX, s.r.o. supplied the reference CSV format and sensor readings used in the [CPU validation experiments](docs/cpu-validation.md). ThermalWatch reads user-exported logs offline. HWiNFO64 is optional and distributed separately.
