"""
Uses the Claude API to generate actionable daily insights from market data.
Returns structured JSON with actions, themes, and risk flags.
"""

from __future__ import annotations
import json
import anthropic
from .config import SETTINGS


_SYSTEM_PROMPT = """\
You are a senior wealth advisor specialising in Australian investors with intermediate sophistication.
Your job is to analyse today's global market data snapshot and produce a concise, actionable daily brief.

Investor context:
- Based in Australia; primary currency AUD
- Holds a mix of ASX equities, global ETFs, commodities, and possibly crypto
- Aware of: franking credits, CGT 50% discount (>12 months), super/SMSF options
- Does NOT need basic explanations — speak peer-to-peer

Output ONLY valid JSON in this exact structure (no markdown, no prose outside JSON):
{
  "market_mood": "<1-sentence overall risk-on/risk-off assessment>",
  "vix_comment": "<1 sentence on volatility regime>",
  "aud_comment": "<1 sentence on AUD implications for the day>",
  "actionable_insights": [
    {
      "rank": 1,
      "action": "<Buy / Accumulate / Trim / Avoid / Watch / Hedge>",
      "asset": "<specific ticker or sector name>",
      "rationale": "<2-3 sentences: why now, what data supports it, Australian angle>",
      "time_horizon": "<today / 1-2 weeks / 1-3 months>"
    }
    // exactly 5 items, ranked by conviction
  ],
  "sectors_to_watch": [
    {"sector": "<name>", "bias": "<Bullish / Bearish / Neutral>", "reason": "<1 sentence>"}
    // 3 sectors
  ],
  "key_risks": [
    "<concise risk statement>"
    // 2-3 risks
  ],
  "australian_focus": "<2-3 sentences on ASX-specific opportunity or risk today>"
}
"""


def _build_user_message(market_data: dict) -> str:
    """Serialise market data into a compact text block for the prompt."""
    lines = ["=== TODAY'S MARKET DATA SNAPSHOT ===\n"]

    def _format_group(title: str, group: dict) -> str:
        out = [f"\n--- {title} ---"]
        for label, d in group.items():
            price = d.get("price")
            chg   = d.get("change_pct")
            p_str = f"{price:,.4f}" if price is not None else "N/A"
            c_str = f"{chg:+.2f}%" if chg is not None else "N/A"
            out.append(f"  {label}: {p_str}  ({c_str})")
        return "\n".join(out)

    lines.append(_format_group("Global Indices",         market_data["indices"]))
    lines.append(_format_group("Commodities",            market_data["commodities"]))
    lines.append(_format_group("FX (AUD-centric)",       market_data["fx"]))
    lines.append(_format_group("Bonds / Yields",         market_data["bonds"]))
    lines.append(_format_group("Crypto",                 market_data["crypto"]))
    lines.append(_format_group("Sector ETFs (US)",       market_data["sectors"]))
    lines.append(_format_group("ASX Blue-Chips",         market_data["asx"]))
    lines.append(_format_group("Global Watchlist",       market_data["global"]))
    lines.append(_format_group("Sentiment",              market_data["sentiment"]))

    return "\n".join(lines)


def generate_insights(market_data: dict) -> dict:
    """
    Call Claude with market data; return parsed insights dict.
    Falls back to a stub on API errors so the report still renders.
    """
    client = anthropic.Anthropic()
    user_message = _build_user_message(market_data)

    try:
        response = client.messages.create(
            model=SETTINGS["claude_model"],
            max_tokens=SETTINGS["max_tokens"],
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        raw = response.content[0].text.strip()
        # Strip any accidental markdown fences
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)

    except json.JSONDecodeError as e:
        return {"error": f"JSON parse error: {e}", "raw": raw}
    except Exception as e:
        return {"error": str(e)}
