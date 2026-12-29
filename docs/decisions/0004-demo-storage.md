# 0004 · Store demo sessions in SQLite and export CSV

[Decision index](README.md) · [Schema](../../thermalwatch/schema.sql) · [Recorder](../../thermalwatch/demo.py)

| Field | Value |
| --- | --- |
| Status | Accepted |
| Record type | Retrospective |
| Scope | Synthetic recording demo from v0.1.0 |

## Context and choice

Investigating an interrupted session requires the timestamp, device, sensor, unit and quality of each observation. A CSV-only recorder would be easy to inspect but would need its own checks for duplicate keys, invalid samples and partial writes. A separate database service would complicate local setup.

Use SQLite for the demo. Group readings from one timestamp in a transaction and export a joined CSV for analysis. Preserve missing observations as SQL NULL with a quality flag. Keep earlier exports intact by using a fresh output directory.

## Trade-offs and verification

Frequent commits have a cost. The demo knows the gap length in advance. Its eight missing seconds do not demonstrate recovery from a real freeze. Live samples currently stay in memory.

Use [recording tests](../../tests/test_recording.py) and the [SQL exercise](../algorithms.md) to check integrity. Before extending this choice to live sessions, measure write overhead and interruption behavior. Test schema changes on a copy and preserve the original database for rollback.
