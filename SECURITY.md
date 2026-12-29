# Security policy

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

## Planned privileged CPU helper

The [CPU helper](docs/decisions/0002-windows-cpu-sensors.md) is a design under development. Before privileged access is enabled, the implementation must meet these requirements.

- Try standard access first. Explain which readings are restricted and why access is needed before requesting consent. Never install a driver silently.
- Request elevation for the sensor helper alone. Leave Python and the browser at standard privilege. Cancellation must leave available GPU data usable.
- Restrict communication to the intended local caller and read-only sensor requests. Reject arbitrary commands, paths and device writes.
- Bound request time, stop the helper at session end and clear stale results on disconnection. Test denial, cancellation, timeouts and unexpected termination before release.
