# Security policy

## Manual CPU privilege comparison

Only the standalone Windows CPU helper accepts explicit administrator diagnostics. Standard commands still refuse administrator sampling. ThermalWatch never requests elevation automatically. CPU discovery uses the same explicit consent check and prints device identifiers. Review output before sharing. Administrator rights extend to the helper and its loaded dependencies. Review the build and dependencies before running. Keep development tools, Python and the browser at standard privileges. Close the separate administrator terminal immediately after testing. The flag records intent and grants no rights. The laptop check confirmed that both mismatched token and flag combinations exited with code 1 before sampling.


## Report a vulnerability privately

Open the [ThermalWatch Security tab](https://github.com/Zer0x9O/ThermalWatch/security) and choose **Report a vulnerability** if available. [GitHub’s reporting guide](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately) explains the form.

If the button is missing, open a [public issue](https://github.com/Zer0x9O/ThermalWatch/issues/new) titled “Private reporting channel requested” with only a request for a private contact method. Wait for [Zer0x9O](https://github.com/Zer0x9O) to provide one before sending details. Keep vulnerability details out of public issues, pull requests and screenshots.

In the private report, include the affected release or commit, OS, feature, expected behavior, observed impact and the smallest safe reproduction. Use synthetic examples wherever possible. Remove local dashboard URLs, session tokens, account names, paths, serial numbers and unrelated logs.

For ordinary bugs such as a missing sensor, follow the [issue reporting instructions](.github/CONTRIBUTING.md).

## Scope and handling

Reports are welcome for published releases and active development branches. Identify the exact revision so the maintainer can check whether it also affects the current release. The maintainer reviews impact, tests a fix and coordinates disclosure with the reporter. No response deadline or backport schedule is guaranteed.

## Current protections and limitations

- Run the Python application and browser as a standard user. The live dashboard listens on loopback and uses a session-specific URL. Keep the URL private and avoid forwarding the port.
- Stop monitoring with Ctrl+C and close shared browser windows. The dashboard displays the latest live sample. Screenshots and exported files can still reveal device information.
- Inspect generated inventory pages, CSV files and recording databases before sharing. Keep personal output outside commits.

## External driver access

[PawnIO](https://pawnio.eu/) is a system-wide kernel driver that can support hardware control as well as readings. Installing it is a separate, explicit user decision. Keep the official signed edition and its normal access restrictions if evaluating it. Do not grant broad device access, disable signature checks or elevate the IDE to obtain a reading. A missing service must leave the other providers usable.

The [laptop comparison](docs/doctor.md#pawnio-comparison) found no usable CPU values with the service running. This result does not establish a permission denial. Do not use a missing reading alone as a trigger for elevation. Require a separate review of executable provenance, dependencies, consent and caller isolation before any privileged experiment.

## CPU probe and planned privileged helper

The [CPU helper](docs/decisions/0002-windows-cpu-sensors.md) has a [standalone experiment](docs/cpu-probe.md) that rejects elevated execution. It does not install drivers or launch a privileged service. Before privileged access is enabled, the implementation must meet these requirements.

- Try standard access first. Explain which readings are restricted and why access is needed before requesting consent. Never install a driver silently.
- Request elevation for the sensor helper alone. Leave Python and the browser at standard privilege. Cancellation must leave available GPU data usable.
- Restrict communication to the intended local caller and read-only sensor requests. Reject arbitrary commands, paths and device writes.
- Bound request time, stop the helper at session end and clear stale results on disconnection. Test denial, cancellation, timeouts and unexpected termination before release.

## Threat model

[Doctor usage](docs/doctor.md) · [Driver decision](docs/decisions/0008-optional-drivers.md) · [Architecture](docs/architecture.md)

### Assets and assumptions

Protect the integrity of the operating system and driver configuration, the accuracy and freshness of readings, the privacy of hardware identifiers and reports, and the availability of independent monitoring paths. Run from a trusted checkout with a trusted Python environment, PATH, .NET host and locally built helper. A compromised administrator, kernel or firmware can falsify readings or alter the process. ThermalWatch cannot attest to platform integrity or replace hardware protection mechanisms.

Potential sources of harm include an untrusted web page, another local process, a modified package or executable, unexpected device metadata, a failing driver and an accidental disclosure by the operator. A local process running as the same user may be able to read process output or files. Loopback alone does not provide identity verification.

### Trust boundaries

```mermaid
flowchart TD
    U[Standard user] --> P[Python CLI]
    P --> D[Doctor]
    D --> Q[Inventory and service queries]
    D -->|Explicit sensor check| C[Standard CPU helper]
    D -->|Explicit sensor check| G[NVIDIA worker]
    C --> L[Hardware library]
    L -->|If available and permitted| K[Kernel driver]
    G --> N[NVML driver interface]
    P -->|Separate live command| S[Loopback server]
    S --> B[Local browser]
    D -->|Guidance only| T[Terminal instructions]
```

The diagram shows current process boundaries. The diagnostic command has no installer path. The operator decides independently whether to obtain software from the vendor. The planned privileged broker is outside this diagram.

### Risks and controls

| Boundary and failure | Current behavior | Residual risk and required checks |
| --- | --- | --- |
| Driver installation or excessive privileges | Guidance is text only. The experimental CPU reader refuses an administrator token. | Kernel access has system-wide impact. Review signed releases and permissions independently. Test cancellation before enabling any automated setup. |
| Replacement of a helper or interpreter | Doctor calls the expected Release path and passes fixed arguments. | File presence does not verify authenticity. Use trusted build directories and PATH. Verify packaged binaries and provenance before distribution. |
| Untrusted command output or sensor labels | Doctor parses structured data, filters terminal control characters and suppresses raw subprocess error output. The live browser inserts labels as text. | Captured output can still be large. Test malformed payloads and add response size limits before accepting untrusted providers. |
| Missing, stale or misleading readings | The CPU reader preserves missing values. The live GPU display clears stale data. Independent checks distinguish availability from registration. | Labels may be ambiguous and hardware may misreport. Compare against independently identified sensors. Never use missing data to declare a component safe. |
| Slow driver, failed helper or resource exhaustion | Diagnostic workers use per-command timeouts. A failed probe leaves the next check available. | Timeouts cannot recover a hung kernel or guarantee child cleanup after a system failure. Test termination and resource release. |
| Untrusted page or local client | The live server binds to loopback, uses a random session URL, limits routes and checks request host and supplied origin. | A disclosed URL can expose readings. Avoid forwarding the port, redact URLs, and stop the server after use. Review authentication before any remote access. |
| Sensitive hardware or report data | Doctor prints locally and requests no persistent recording. Demo exports and inventory snapshots are separate commands. | Console logs, screenshots, exports and backed-up folders can persist. Review and redact before sharing. Treat spreadsheet imports as untrusted text. |
| Dependency or build compromise | Direct package versions are declared in the project. Build outputs are ignored by Git. | Direct pins do not freeze transitives or authenticate binaries. Review feeds, indirect dependencies, notices, generated artifacts and workflow action revisions. |
| Future privilege boundary | There is no elevated CPU endpoint in the current implementation. | Before implementation, restrict client identity, allow only sensor reads, validate messages, reject replay, cap sizes and timeouts, and terminate the helper on disconnect. |

### Verification and response

Run the [doctor tests](tests/test_doctor.py), [live endpoint tests](tests/test_live.py) and the [CPU self-checks](docs/cpu-probe.md). Exercise the missing service, denied query, malformed output and timeout paths without changing host protections. Check that a stopped collector clears browser values and that no report, token, driver or build artifact is staged. Automated tests cover only part of this model. A physical review remains necessary for real privileges and sensor accuracy.

If the dashboard URL leaks, stop the process and start a fresh session. For unexpected privilege requests, cancel and stop the affected component. For a suspect package or driver, stop using the affected build, preserve sanitized versions and timestamps, and report privately using the instructions above. Review this model when adding a provider, persistent recording, an installer, a new network interface or a privileged process.
