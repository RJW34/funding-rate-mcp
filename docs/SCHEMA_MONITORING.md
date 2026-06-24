# Schema Monitoring

Default mode: `mocked-offline`.

Live network policy: `owner-gated/manual-only`.

CI policy: mocked fixtures only; no live network calls.

## Monitored Contracts

- Hyperliquid `meta_and_asset_ctxs()` returns metadata and per-asset context arrays.
- Metadata rows contain a `universe` list with asset names and leverage metadata.
- Context rows contain funding, mark price, daily notional volume, and open-interest fields.

The tests in `tests/test_hyperliquid_contract.py` exercise representative payloads without contacting Hyperliquid.

