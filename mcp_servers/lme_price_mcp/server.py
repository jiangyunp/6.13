"""MCP Server 3: LME / commodity price quotes and trends."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("lme-price-mcp")

COMMODITY_MAP = {
    "copper": "HG=F",
    "cu": "HG=F",
    "zinc": "ZN=F",
    "zn": "ZN=F",
    "nickel": "NI=F",
    "ni": "NI=F",
    "lithium": "LIT",
    "li": "LIT",
    "iron_ore": "VALE",
    "iron": "VALE",
    "fe": "VALE",
    "gold": "GC=F",
    "au": "GC=F",
}

COMMODITY_UNITS = {
    "copper": "USD/lb (COMEX proxy)",
    "zinc": "USD/lb (COMEX proxy)",
    "nickel": "USD/lb (proxy)",
    "lithium": "USD (LIT ETF proxy)",
    "iron_ore": "USD (VALE proxy, sector)",
    "gold": "USD/oz",
}


def _resolve_symbol(commodity: str) -> str:
    key = commodity.lower().strip().replace(" ", "_")
    if key not in COMMODITY_MAP:
        raise ValueError(f"Unknown commodity: {commodity}. Supported: {list(set(COMMODITY_MAP.keys()))}")
    return COMMODITY_MAP[key]


def _fetch_chart(symbol: str, days: int = 30) -> list[dict[str, Any]]:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range={days}d"
    with httpx.Client(timeout=15) as client:
        resp = client.get(url, headers={"User-Agent": "LmePriceMCP/1.0"})
        resp.raise_for_status()
        data = resp.json()
    result = data["chart"]["result"][0]
    timestamps = result["timestamp"]
    quotes = result["indicators"]["quote"][0]
    records = []
    for i, ts in enumerate(timestamps):
        close = quotes["close"][i]
        if close is None:
            continue
        records.append({
            "date": datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d"),
            "open": quotes["open"][i],
            "high": quotes["high"][i],
            "low": quotes["low"][i],
            "close": close,
            "volume": quotes["volume"][i],
        })
    return records


@mcp.tool()
def get_price(commodity: str, date: str) -> str:
    """Get closing price for a commodity on a specific date (YYYY-MM-DD)."""
    symbol = _resolve_symbol(commodity)
    records = _fetch_chart(symbol, days=60)
    target = None
    for rec in records:
        if rec["date"] == date:
            target = rec
            break
    if not target and records:
        target = records[-1]
        date = target["date"]

    unit = COMMODITY_UNITS.get(commodity.lower(), "USD")
    payload = {
        "commodity": commodity,
        "symbol": symbol,
        "date": date,
        "price": target["close"] if target else None,
        "unit": unit,
        "exchange": "LME/COMEX proxy via Yahoo Finance",
        "ohlc": target,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


@mcp.tool()
def get_trend(commodity: str, days: int = 7) -> str:
    """Get price trend for a commodity over the last N days."""
    symbol = _resolve_symbol(commodity)
    days = max(1, min(days, 90))
    records = _fetch_chart(symbol, days=days + 5)
    records = records[-days:]

    if len(records) >= 2:
        first_close = records[0]["close"]
        last_close = records[-1]["close"]
        change_pct = round((last_close - first_close) / first_close * 100, 2)
    else:
        change_pct = 0.0

    highs = [r["high"] for r in records if r["high"]]
    lows = [r["low"] for r in records if r["low"]]

    unit = COMMODITY_UNITS.get(commodity.lower(), "USD")
    payload = {
        "commodity": commodity,
        "symbol": symbol,
        "days": days,
        "unit": unit,
        "start_date": records[0]["date"] if records else None,
        "end_date": records[-1]["date"] if records else None,
        "start_price": records[0]["close"] if records else None,
        "end_price": records[-1]["close"] if records else None,
        "change_pct": change_pct,
        "period_high": max(highs) if highs else None,
        "period_low": min(lows) if lows else None,
        "daily": records,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    import sys

    transport = "stdio"
    port = 8003
    args = sys.argv[1:]
    if "--transport" in args:
        transport = args[args.index("--transport") + 1]
    if "--port" in args:
        port = int(args[args.index("--port") + 1])
    if transport == "streamable-http":
        mcp.settings.host = "0.0.0.0"
        mcp.settings.port = port
    mcp.run(transport=transport)
