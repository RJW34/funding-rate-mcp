# Agent Notes

This repository is a public, read-only MCP server for Hyperliquid funding-rate intelligence.

## Scope

- Keep the server informational only. Do not add account, order, position, wallet, signing, or execution behavior.
- Default tests must be offline and deterministic.
- Live Hyperliquid checks are manual owner-gated diagnostics, not default CI.
- Do not commit `.env`, local Claude configs, credentials, private endpoints, generated reports, build artifacts, or runtime caches.

## Verification

```powershell
py -3 -m compileall -q src tests
$env:PYTHONPATH='src'; py -3 -m unittest discover -s tests -v
py -3 -m build --wheel --no-isolation
```

