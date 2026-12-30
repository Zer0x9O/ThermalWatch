# Dependencies

[Project overview](../README.md) · [Credits](../credits.md) · [Third-party notices](../THIRD_PARTY_NOTICES.md) · [Security policy](../SECURITY.md)

## CPU validation dependencies (B7)

[HWiNFO®](https://www.hwinfo.com/) by Martin Malík and REALiX, s.r.o. is the optional source of reference CSV exports. See [credits](../credits.md) and [third-party notices](../THIRD_PARTY_NOTICES.md).

The validator reads saved local CSV and JSON files. HWiNFO polling and the helper schedule run independently. The Python validator uses only the standard library. The C# helper uses LibreHardwareMonitorLib 0.9.6. PawnIO 2.2.0 was installed during the laptop experiment. HWiNFO64 is an optional external CSV source. It is distributed separately under its own license. See [CPU validation](cpu-validation.md).

## Running from source

The demo and inventory use Python’s standard library. Only live NVIDIA monitoring needs the optional Python package. The separate [CPU probe](cpu-probe.md) uses the .NET SDK. Hardware discovery on Windows and access to individual temperature sensors are separate checks.

| Component | Version policy | Purpose | License or source |
| --- | --- | --- | --- |
| CPython | Development on 3.14. CI matrix in [tests.yml](../.github/workflows/tests.yml) | CLI, dashboard, JSON settings and tests | [PSF License 2.0 and included terms](https://docs.python.org/3/license.html) |
| SQLite | Version supplied by the Python environment | Demo database and CSV export through Python | [Public domain](https://sqlite.org/copyright.html) |
| Windows PowerShell and CIM | Supplied by Windows | Processor and display adapter inventory | [Windows platform](https://learn.microsoft.com/en-us/powershell/module/cimcmdlets/get-ciminstance) |
| nvidia-ml-py | 13.620.70, pinned in [requirements-nvidia.txt](../requirements-nvidia.txt) | Provides the `pynvml` import | [BSD three-clause terms](https://pypi.org/project/nvidia-ml-py/13.620.70/) |
| NVML | Supplied by the installed NVIDIA driver | Read supported GPU counters | [NVIDIA driver interface](https://developer.nvidia.com/management-library-nvml) |

The offline dashboard uses local HTML, CSS and JavaScript. The live dashboard uses the Python HTTP server. Neither dashboard requires a JavaScript package manager.

### Check the local environment

```powershell
# Display the interpreter and the linked SQLite engine versions.
python -c "import sys, sqlite3; print(sys.version); print(sqlite3.sqlite_version)"

# Inspect the optional binding. An absent package is expected on demo-only setups.
python -m pip show nvidia-ml-py

# Check the Python environment for conflicting package requirements.
python -m pip check
```

## Documentation and automation

GitHub renders [Mermaid](https://github.com/mermaid-js/mermaid/blob/develop/LICENSE) diagrams under the renderer version available on the platform. The [workflow](../.github/workflows/tests.yml) selects `actions/checkout@v4` and `actions/setup-python@v5`. These major-version tags can move. Review upstream changes when updating the workflow. Neither action is required to run the application locally.

## Experimental CPU helper

| Component | Candidate | Review before adoption |
| --- | --- | --- |
| [LibreHardwareMonitorLib](https://www.nuget.org/packages/LibreHardwareMonitorLib/0.9.6) | [0.9.6, direct pin](../helpers/ThermalWatch.CpuProbe/ThermalWatch.CpuProbe.csproj) | MPL 2.0, indirect dependencies, driver terms and hardware results |
| [.NET](https://github.com/dotnet/runtime/blob/main/LICENSE.TXT) | .NET 10 target, isolated build verified | SDK for compilation, runtime packaging, MIT and included component notices |

The [CPU design](decisions/0002-windows-cpu-sensors.md) calls for direct library access. The application should work without a separate hardware monitor running. Follow the [privilege policy](../SECURITY.md) when testing restricted sensors.

## Windows hardware access

[PawnIO](https://pawnio.eu/) is a separate kernel driver relevant to the experimental CPU reader. The laptop had no registered PawnIO service during the [first investigation](cpu-probe.md#driver-registration-check). The [follow-up](doctor.md#pawnio-comparison) used the PawnIO 2.2.0 installer and confirmed a running service. The NuGet version does not establish the driver version. ThermalWatch neither bundles nor installs this driver. Record the edition and version separately if tested. Preserve default access controls.

## Changing a dependency

1. Record the reason for the change, the old and new versions, applicable license and release notes.
2. Update the dependency declaration, this page, [credits](../credits.md) and [notices](../THIRD_PARTY_NOTICES.md) together. Add a changelog entry when behavior or installation changes.
3. Run `python -m unittest discover -s tests -v`. Check the demo without optional packages and the live path on supported hardware. Verify missing counters and disconnection separately.
4. Before packaging, compare each artifact with the [release checklist](../THIRD_PARTY_NOTICES.md#before-distributing-a-zip-or-installer). Keep the previous working pin available for recovery.

## Diagnostic checks

[Doctor](doctor.md) uses the Python standard library for environment checks. Its optional hardware mode reuses the existing providers. [ADR 0008](decisions/0008-optional-drivers.md) keeps driver installation separate and leaves alternative CPU providers open for later evaluation.
