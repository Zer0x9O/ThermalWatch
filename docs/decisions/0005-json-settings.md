# 0005 · Store live sampling settings in JSON

[Decision index](README.md) · [Configuration](../../live.json) · [Live command](../../thermalwatch/live.py)

| Field | Value |
| --- | --- |
| Status | Accepted |
| Record type | Retrospective |
| Implementation | e3c6208 |

## Context and choice

The sampling interval changes between experiments. Hardcoding it would require source edits. A command-line flag alone would require repeating the choice. JSON supports a reusable settings file through the Python standard library.

The live command reads a JSON object containing only `interval_seconds`. The shipped value is 2. An explicit `--interval` overrides the value for that run. The file must still parse and have the expected key. Accept numbers between 0.5 and 60 inclusive. Reject Boolean values even though Python treats them as integers.

## Trade-offs and verification

Strict keys catch spelling mistakes and require a deliberate migration when settings expand. Keep explanations outside the JSON file. [Live tests](../../tests/test_live.py) cover precedence and invalid values. Restore the original file to undo a local configuration change. Revisit the format only if configuration complexity justifies another dependency.
