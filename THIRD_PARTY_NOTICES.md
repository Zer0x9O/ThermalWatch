# Third-party notices

[Credits](credits.md) · [Dependency inventory](docs/dependencies.md) · [ThermalWatch license](LICENSE)

This inventory covers the source checkout. The ThermalWatch license applies to the project's own code. Each external component retains its own terms. The links below identify upstream notices. A packaged release needs the notices for the exact files it ships.

## Software used by the application

### NVIDIA Python bindings

**nvidia-ml-py 13.620.70** (imported as `pynvml`)

Copyright (c) 2011-2025, NVIDIA Corporation. All rights reserved.

[Published license, conditions and disclaimer](https://pypi.org/project/nvidia-ml-py/13.620.70/#license) · [Package metadata](https://pypi.org/project/nvidia-ml-py/13.620.70/)

The optional bindings use the three-clause BSD terms. The source checkout specifies the package in [requirements-nvidia.txt](requirements-nvidia.txt). If the bindings are redistributed, include the complete upstream copyright, conditions and disclaimer in the appropriate release materials. Do not imply NVIDIA endorsement.

The [NVML driver interface](https://developer.nvidia.com/management-library-nvml) is supplied separately by NVIDIA. The binding license does not cover the driver.

### Python and SQLite

- **CPython**. Copyright holders include the Python Software Foundation and the predecessors named in the [Python license history and full terms](https://docs.python.org/3/license.html). Review the PSF License Version 2 and included software notices for the interpreter version being distributed.
- **SQLite**. The SQLite authors dedicate the database engine to the [public domain](https://sqlite.org/copyright.html). Python’s wrapper is part of the Python distribution.
- **Windows PowerShell and CIM**. ThermalWatch calls host-provided Windows components for inventory. This checkout does not distribute Windows binaries.

## Documentation and build services

[Mermaid](https://github.com/mermaid-js/mermaid/blob/develop/LICENSE) is an MIT-licensed project created by Knut Sveidqvist. GitHub renders the diagram source. The test workflow references GitHub’s [checkout](https://github.com/actions/checkout/blob/v4/LICENSE) and [setup-python](https://github.com/actions/setup-python/blob/v5/LICENSE) actions. They run in CI and are separate from application dependencies.

## Experimental Windows CPU helper

[LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) publishes its library under the [Mozilla Public License 2.0](https://www.mozilla.org/MPL/2.0/). The [repository](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor#license) also identifies third-party components. Before shipping the helper, check the selected package, covered source files, any modifications, the [.NET runtime notices](https://github.com/dotnet/runtime/blob/main/THIRD-PARTY-NOTICES.TXT) and any drivers independently. The [project](helpers/ThermalWatch.CpuProbe/ThermalWatch.CpuProbe.csproj) restores LibreHardwareMonitorLib 0.9.6 through NuGet. This source update includes no compiled dependency or driver.

### External driver under investigation

[PawnIO](https://pawnio.eu/) by namazso is referenced for troubleshooting only. No driver or installer is included. The [source project](https://github.com/namazso/PawnIO) and official signed distribution have separate licensing considerations. Verify the terms of the exact artifact before considering redistribution.

## Before distributing a ZIP or installer

1. Inventory the actual files in each build, including runtimes, native components and indirect dependencies.
2. Match each file to its version and upstream copyright, license, attribution and disclaimer. Include required texts and source access information with each artifact.
3. Record changes to covered files and verify source availability where applicable.
4. Compare the shipped notices against the final archive and installer contents.

## HWiNFO

[HWiNFO®](https://www.hwinfo.com/) © 1995–2026 Martin Malik, REALiX s.r.o. HWiNFO64 is a separate reference application. ThermalWatch does not distribute its binaries or SDK. See the publisher’s [license agreement](https://www.hwinfo.com/files/license.pdf).
