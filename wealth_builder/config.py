"""
Central configuration: tickers, watchlists, and display labels.
All market symbols use Yahoo Finance format.
"""

# ── Global Equity Indices ──────────────────────────────────────────────────
INDICES = {
    "ASX 200":       "^AXJO",
    "S&P 500":       "^GSPC",
    "NASDAQ":        "^IXIC",
    "Dow Jones":     "^DJI",
    "FTSE 100":      "^FTSE",
    "DAX":           "^GDAXI",
    "Nikkei 225":    "^N225",
    "Hang Seng":     "^HSI",
    "Shanghai Comp": "000001.SS",
    "ASX Small Ords": "^AXSO",
}

# ── Commodities ────────────────────────────────────────────────────────────
COMMODITIES = {
    "Gold":          "GC=F",
    "Silver":        "SI=F",
    "Crude Oil WTI": "CL=F",
    "Brent Oil":     "BZ=F",
    "Natural Gas":   "NG=F",
    "Copper":        "HG=F",
    "Iron Ore":      "TIO=F",
    "Wheat":         "ZW=F",
    "Lithium ETF":   "LIT",     # proxy for lithium
}

# ── FX Pairs (AUD-centric + majors) ──────────────────────────────────────
FX = {
    "AUD/USD": "AUDUSD=X",
    "AUD/JPY": "AUDJPY=X",
    "AUD/EUR": "AUDEUR=X",
    "AUD/CNY": "AUDCNY=X",
    "USD/JPY": "USDJPY=X",
    "EUR/USD": "EURUSD=X",
    "DXY (USD Index)": "DX-Y.NYB",
}

# ── Fixed Income / Rates ──────────────────────────────────────────────────
BONDS = {
    "US 10Y Yield":  "^TNX",
    "US 2Y Yield":   "^IRX",
    "AU 10Y Yield":  "^ATBA10Y",   # proxy — may fall back gracefully
    "US 30Y Yield":  "^TYX",
}

# ── Crypto ────────────────────────────────────────────────────────────────
CRYPTO = {
    "Bitcoin":   "BTC-USD",
    "Ethereum":  "ETH-USD",
    "Solana":    "SOL-USD",
}

# ── Key ASX Blue-Chips (by sector) ────────────────────────────────────────
ASX_WATCHLIST = {
    # Banks
    "CBA":  "CBA.AX",
    "WBC":  "WBC.AX",
    "ANZ":  "ANZ.AX",
    "NAB":  "NAB.AX",
    # Materials / Mining
    "BHP":  "BHP.AX",
    "RIO":  "RIO.AX",
    "FMG":  "FMG.AX",
    "MIN":  "MIN.AX",
    # Energy
    "WDS":  "WDS.AX",
    "STO":  "STO.AX",
    # Healthcare
    "CSL":  "CSL.AX",
    "RMD":  "RMD.AX",
    # Tech
    "WTC":  "WTC.AX",
    "XRO":  "XRO.AX",
    # REITs
    "GMG":  "GMG.AX",
    "SCG":  "SCG.AX",
    # Consumer
    "WOW":  "WOW.AX",
    "COL":  "COL.AX",
}

# ── Key Global Stocks to watch ────────────────────────────────────────────
GLOBAL_WATCHLIST = {
    "NVIDIA":    "NVDA",
    "Apple":     "AAPL",
    "Microsoft": "MSFT",
    "Meta":      "META",
    "Amazon":    "AMZN",
    "Tesla":     "TSLA",
    "Berkshire": "BRK-B",
    "JPMorgan":  "JPM",
    "TSMC":      "TSM",
}

# ── Sector ETFs (US-listed, as global sector proxies) ─────────────────────
SECTOR_ETFS = {
    "Tech (XLK)":        "XLK",
    "Financials (XLF)":  "XLF",
    "Energy (XLE)":      "XLE",
    "Healthcare (XLV)":  "XLV",
    "Materials (XLB)":   "XLB",
    "Industrials (XLI)": "XLI",
    "Utilities (XLU)":   "XLU",
    "Real Estate (XLRE)":"XLRE",
    "Consumer Disc (XLY)":"XLY",
    "Consumer Stap (XLP)":"XLP",
}

# ── Fear & Greed / Volatility proxies ─────────────────────────────────────
SENTIMENT = {
    "VIX (Fear Index)":  "^VIX",
    "Gold/Silver Ratio": None,   # computed from Gold & Silver prices
    "AU200 ETF (IOZ)":   "IOZ.AX",
}

# ── App settings ──────────────────────────────────────────────────────────
SETTINGS = {
    "investor_base":    "Australia",
    "base_currency":    "AUD",
    "report_top_n":     5,          # number of actionable insights
    "data_period":      "2d",       # yfinance history window for % change
    "claude_model":     "claude-sonnet-4-6",
    "max_tokens":       2000,
}
