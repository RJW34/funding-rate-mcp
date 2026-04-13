"""Funding Rate MCP Server — self-contained.

Scans all Hyperliquid perpetual markets for extreme funding rates.
Funding is paid hourly — when very negative, longs collect; when
very positive, shorts collect. This is a known, measurable edge.
"""

from __future__ import annotations

from datetime import datetime, timezone

from hyperliquid.info import Info
from hyperliquid.utils import constants
from mcp.server.fastmcp import FastMCP

TAKER_FEE = 0.00045
MAKER_FEE = 0.00015

mcp = FastMCP(
    name="funding-rate",
    instructions=(
        "Hyperliquid Funding Rate Scanner. Scans 229 perpetual markets for "
        "extreme funding rates — a known, published-in-advance edge. When "
        "funding is very negative, going long collects hourly payments. "
        "When very positive, going short collects. Use scan_funding_rates() "
        "to find opportunities and get_rate() for a specific asset."
    ),
)

_info = None

def _get_info() -> Info:
    global _info
    if _info is None:
        _info = Info(constants.MAINNET_API_URL, skip_ws=True)
    return _info


@mcp.tool()
def scan_funding_rates(min_rate_pct: float = 0.03, equity: float = 100.0, leverage: int = 5) -> str:
    """Scan all 229 Hyperliquid perps for extreme funding rates.

    Returns opportunities sorted by absolute rate, with income projections
    and risk assessment.

    Args:
        min_rate_pct: Minimum hourly funding rate % to flag (default 0.03 = 0.03%/hr)
        equity: Account equity in USD for income calculation (default $100)
        leverage: Leverage multiplier (default 5x)
    """
    info = _get_info()
    data = info.meta_and_asset_ctxs()
    meta, ctxs = data[0], data[1]
    notional = equity * leverage

    opps = []
    for i, ctx in enumerate(ctxs):
        name = meta["universe"][i]["name"]
        funding = float(ctx.get("funding", "0"))
        mark = float(ctx.get("markPx", "0"))
        volume = float(ctx.get("dayNtlVlm", "0"))
        oi = float(ctx.get("openInterest", "0"))

        if mark <= 0 or abs(funding) * 100 < min_rate_pct:
            continue

        direction = "LONG" if funding < 0 else "SHORT"
        ann = funding * 24 * 365 * 100
        hourly = abs(funding) * notional
        daily = hourly * 24
        fee_cost = 2 * TAKER_FEE * notional
        hrs_recover = fee_cost / hourly if hourly > 0 else 999

        risk = "HIGH" if volume < 50_000 or abs(funding) > 0.002 else ("LOW" if hrs_recover < 2 else "MEDIUM")

        opps.append((name, funding, ann, direction, mark, hourly, daily, fee_cost, hrs_recover, volume, oi, risk))

    opps.sort(key=lambda o: abs(o[1]), reverse=True)

    lines = [
        f"# Funding Rate Scan — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"Equity: ${equity:.0f} | Leverage: {leverage}x | Notional: ${notional:.0f}",
        f"Threshold: {min_rate_pct}%/hr | Markets scanned: {len(ctxs)}",
        "",
    ]

    if not opps:
        lines.append("No opportunities above threshold.")
        return "\n".join(lines)

    for risk_label in ["LOW", "MEDIUM", "HIGH"]:
        group = [o for o in opps if o[11] == risk_label]
        if not group:
            continue
        lines.append(f"## {risk_label} Risk")
        for name, funding, ann, direction, mark, hourly, daily, fee, hrs, vol, oi, _ in group:
            lines.append(
                f"- **{direction} {name}** | rate: {funding*100:+.3f}%/hr ({ann:+.0f}% ann) | "
                f"${hourly:.4f}/hr = ${daily:.2f}/day | fee recovery: {hrs:.1f}h | "
                f"mark: ${mark:.4f} | 24h vol: ${vol:,.0f}"
            )
        lines.append("")

    viable = sum(1 for o in opps if o[8] < 6)
    lines.append(f"**{len(opps)} opportunities found, {viable} recover fees in <6 hours**")
    return "\n".join(lines)


@mcp.tool()
def get_rate(asset: str) -> str:
    """Get the current funding rate for a specific asset.

    Args:
        asset: Asset symbol (e.g., BTC, ETH, SOL, 0G, MAVIA)
    """
    info = _get_info()
    data = info.meta_and_asset_ctxs()
    meta, ctxs = data[0], data[1]

    asset = asset.upper().strip()
    for i, a in enumerate(meta["universe"]):
        if a["name"] == asset:
            ctx = ctxs[i]
            funding = float(ctx.get("funding", "0"))
            mark = float(ctx.get("markPx", "0"))
            vol = float(ctx.get("dayNtlVlm", "0"))
            oi = float(ctx.get("openInterest", "0"))
            ann = funding * 24 * 365 * 100
            direction = "LONG collects" if funding < 0 else "SHORT collects"

            return (
                f"# {asset} Funding Rate\n\n"
                f"- **Rate:** {funding*100:+.4f}%/hr ({ann:+.0f}% annualized)\n"
                f"- **Direction:** {direction}\n"
                f"- **Mark price:** ${mark:.4f}\n"
                f"- **24h volume:** ${vol:,.0f}\n"
                f"- **Open interest:** {oi:,.0f}\n"
                f"- **Max leverage:** {a.get('maxLeverage', '?')}x"
            )

    return f"Asset '{asset}' not found. Use list_assets() to see available markets."


@mcp.tool()
def list_assets() -> str:
    """List all available Hyperliquid perpetual markets with current funding rates."""
    info = _get_info()
    data = info.meta_and_asset_ctxs()
    meta, ctxs = data[0], data[1]

    lines = [f"# Hyperliquid Markets — {len(meta['universe'])} perpetuals", ""]
    extreme = []
    for i, ctx in enumerate(ctxs):
        name = meta["universe"][i]["name"]
        funding = float(ctx.get("funding", "0"))
        if abs(funding) > 0.0003:
            ann = funding * 24 * 365 * 100
            extreme.append((name, funding, ann))

    if extreme:
        extreme.sort(key=lambda x: abs(x[1]), reverse=True)
        lines.append(f"## Extreme Rates ({len(extreme)} assets)")
        for name, funding, ann in extreme[:20]:
            d = "SHORT collects" if funding > 0 else "LONG collects"
            lines.append(f"- **{name}**: {funding*100:+.3f}%/hr ({ann:+.0f}% ann) — {d}")
    else:
        lines.append("No extreme funding rates at this time.")

    return "\n".join(lines)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Funding Rate MCP Server")
    parser.add_argument("--transport", choices=["stdio", "sse", "streamable-http"], default="stdio")
    parser.add_argument("--port", type=int, default=8051)
    args = parser.parse_args()
    mcp.run(transport=args.transport, **({"port": args.port} if args.transport != "stdio" else {}))

if __name__ == "__main__":
    main()
