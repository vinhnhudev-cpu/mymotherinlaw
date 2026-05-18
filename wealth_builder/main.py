"""
Entry point.

Usage:
  python -m wealth_builder            # live data + AI insights (requires ANTHROPIC_API_KEY)
  python -m wealth_builder --demo     # mock data + AI insights
  python -m wealth_builder --no-ai    # live data, skip AI (useful for quick checks)
"""

from __future__ import annotations
import sys
from datetime import datetime


def run(demo: bool = False, no_ai: bool = False):
    print(f"\nWealth Builder — {datetime.now().strftime('%H:%M:%S')}")

    if demo:
        print("Running in DEMO mode with mock market data.\n")
        from .mock_data import MOCK_MARKET_DATA as market_data
    else:
        print("Fetching live market data…\n")
        try:
            from .market_data import fetch_all
            market_data = fetch_all()
        except ImportError as e:
            sys.exit(f"Missing dependency: {e}\n  Run: pip install yfinance")

    if no_ai:
        insights: dict = {"error": "AI insights skipped (--no-ai flag)."}
    else:
        print("\nGenerating AI insights…\n")
        try:
            from .insights import generate_insights
            insights = generate_insights(market_data)
        except ImportError as e:
            sys.exit(f"Missing dependency: {e}\n  Run: pip install anthropic")
        except Exception as e:
            insights = {"error": str(e)}

    from .report import render
    render(market_data, insights)


def _parse_args() -> tuple[bool, bool]:
    args = set(sys.argv[1:])
    return "--demo" in args, "--no-ai" in args


if __name__ == "__main__":
    demo, no_ai = _parse_args()
    run(demo=demo, no_ai=no_ai)
