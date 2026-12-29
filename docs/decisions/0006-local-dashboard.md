# 0006 — Share the latest sample over a local browser connection

[Decision index](README.md) · [Server](../../thermalwatch/live.py) · [Browser client](../../prototype/live/live.js)

| Field | Value |
| --- | --- |
| Status | Accepted |
| Record type | Retrospective |
| Implementation | e3c6208 |

## Context and choice

The offline inventory snapshot works without a server but cannot refresh hardware readings by itself. Launching a collector for each tab would multiply driver queries. Use one foreground sampling loop and publish its latest complete snapshot to a loopback-only HTTP server. The browser polls that snapshot independently of hardware collection.

## Boundaries and trade-offs

The server exposes selected assets and a sample endpoint at a random session path. Keep the address private. Host and origin checks reduce exposure. Local processes with the address may still access readings. Closing a tab leaves collection running. Ctrl+C stops the foreground process. Older samples are discarded. Browser polling can skip intermediate samples.

## Verification and rollback

[Endpoint tests](../../tests/test_live.py) check allowed and rejected requests. The [laptop check](../development-guide.md#laptop-nvml-verification) confirmed that disconnection cleared the displayed values. Verify stale sample handling separately when modifying timestamps. Fall back to terminal monitoring with `--watch` if browser delivery fails. Revisit authorization and service lifetime before adding remote access, recording controls or a persistent background service.
