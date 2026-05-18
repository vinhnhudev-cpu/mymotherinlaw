"""
Fetches and normalises market data from Yahoo Finance via yfinance.
Returns plain dicts so the rest of the app has no yfinance dependency.
"""

from __future__ import annotations
import yfinance as yf
from typing import Optional
from .config import (
    INDICES, COMMODITIES, FX, BONDS, CRYPTO,
    ASX_WATCHLIST, GLOBAL_WATCHLIST, SECTOR_ETFS, SENTIMENT, SETTINGS
)


def _pct_change(ticker_data) -> Optional[float]:
    """Return the 1-day % change from a yfinance Ticker history DataFrame."""
    hist = ticker_data.history(period=SETTINGS["data_period"])
    if hist.empty or len(hist) < 2:
        return None
    closes = hist["Close"].dropna()
    if len(closes) < 2:
        return None
    return round((closes.iloc[-1] / closes.iloc[-2] - 1) * 100, 2)


def _latest_price(ticker_data) -> Optional[float]:
    hist = ticker_data.history(period="1d")
    if hist.empty:
        return None
    closes = hist["Close"].dropna()
    if closes.empty:
        return None
    return round(float(closes.iloc[-1]), 4)


def _fetch_group(symbol_map: dict[str, str]) -> dict[str, dict]:
    """Batch-fetch a symbol map, return {label: {price, change_pct}}."""
    results: dict[str, dict] = {}
    tickers = yf.Tickers(" ".join(symbol_map.values()))
    for label, symbol in symbol_map.items():
        try:
            t = tickers.tickers[symbol]
            price = _latest_price(t)
            change = _pct_change(t)
            results[label] = {"symbol": symbol, "price": price, "change_pct": change}
        except Exception:
            results[label] = {"symbol": symbol, "price": None, "change_pct": None}
    return results


def _compute_gold_silver_ratio(commodities: dict) -> Optional[float]:
    gold = commodities.get("Gold", {}).get("price")
    silver = commodities.get("Silver", {}).get("price")
    if gold and silver and silver > 0:
        return round(gold / silver, 1)
    return None


def fetch_all() -> dict:
    """
    Fetch all market data in parallel groups.
    Returns a structured dict ready for the insights engine and reporter.
    """
    print("  Fetching indices…", flush=True)
    indices    = _fetch_group(INDICES)

    print("  Fetching commodities…", flush=True)
    commodities = _fetch_group(COMMODITIES)

    print("  Fetching FX…", flush=True)
    fx         = _fetch_group(FX)

    print("  Fetching bonds…", flush=True)
    bonds      = _fetch_group(BONDS)

    print("  Fetching crypto…", flush=True)
    crypto     = _fetch_group(CRYPTO)

    print("  Fetching ASX watchlist…", flush=True)
    asx        = _fetch_group(ASX_WATCHLIST)

    print("  Fetching global watchlist…", flush=True)
    global_wl  = _fetch_group(GLOBAL_WATCHLIST)

    print("  Fetching sector ETFs…", flush=True)
    sectors    = _fetch_group(SECTOR_ETFS)

    print("  Fetching sentiment…", flush=True)
    sentiment_symbols = {k: v for k, v in SENTIMENT.items() if v}
    sentiment  = _fetch_group(sentiment_symbols)
    sentiment["Gold/Silver Ratio"] = {
        "symbol": "computed",
        "price": _compute_gold_silver_ratio(commodities),
        "change_pct": None,
    }

    return {
        "indices":    indices,
        "commodities": commodities,
        "fx":         fx,
        "bonds":      bonds,
        "crypto":     crypto,
        "asx":        asx,
        "global":     global_wl,
        "sectors":    sectors,
        "sentiment":  sentiment,
    }


def top_movers(group_data: dict, n: int = 3) -> tuple[list, list]:
    """Return (top_n_gainers, top_n_losers) sorted by change_pct."""
    valid = [
        (label, d["change_pct"])
        for label, d in group_data.items()
        if d.get("change_pct") is not None
    ]
    valid.sort(key=lambda x: x[1], reverse=True)
    return valid[:n], valid[-n:][::-1]
