"""
Renders the daily wealth builder report to the terminal using Rich.
Falls back to plain text if Rich is not installed.
"""

from __future__ import annotations
from datetime import date

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich import box
    _RICH = True
except ImportError:
    _RICH = False


# ── Helpers ────────────────────────────────────────────────────────────────

def _colour(value: float | None, invert: bool = False) -> str:
    """Return Rich colour tag for a numeric change."""
    if value is None:
        return "dim"
    positive = value > 0
    if invert:
        positive = not positive
    return "green" if positive else "red"


def _fmt_change(value: float | None) -> str:
    if value is None:
        return "—"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.2f}%"


def _fmt_price(value: float | None, decimals: int = 2) -> str:
    if value is None:
        return "—"
    return f"{value:,.{decimals}f}"


# ── Rich renderer ──────────────────────────────────────────────────────────

def _market_table(console: "Console", title: str, group: dict,
                   price_decimals: int = 2, invert_colour: bool = False):
    t = Table(title=title, box=box.SIMPLE_HEAD, show_lines=False,
              title_style="bold cyan", min_width=48)
    t.add_column("Asset",  style="white",  no_wrap=True)
    t.add_column("Price",  style="white",  justify="right")
    t.add_column("1D Chg", justify="right")

    for label, d in group.items():
        price  = d.get("price")
        chg    = d.get("change_pct")
        colour = _colour(chg, invert=invert_colour)
        t.add_row(
            label,
            _fmt_price(price, price_decimals),
            Text(_fmt_change(chg), style=colour),
        )
    console.print(t)


def _insights_panel(console: "Console", insights: dict):
    mood = insights.get("market_mood", "—")
    vix  = insights.get("vix_comment", "—")
    aud  = insights.get("aud_comment", "—")

    console.print(Panel(
        f"[bold]{mood}[/bold]\n[dim]{vix}[/dim]\n[dim]{aud}[/dim]",
        title="[bold yellow]Market Mood[/bold yellow]",
        border_style="yellow",
    ))

    actions = insights.get("actionable_insights", [])
    if actions:
        t = Table(title="TODAY'S ACTIONABLE INSIGHTS", box=box.ROUNDED,
                  title_style="bold magenta", show_lines=True, min_width=88)
        t.add_column("#",         width=3,  justify="center")
        t.add_column("Action",    width=12, style="bold")
        t.add_column("Asset",     width=16)
        t.add_column("Rationale", width=52)
        t.add_column("Horizon",   width=12, style="dim")

        action_colours = {
            "Buy": "green", "Accumulate": "green",
            "Trim": "red",  "Avoid": "red",
            "Watch": "yellow", "Hedge": "cyan",
        }
        for item in actions:
            act    = item.get("action", "—")
            colour = action_colours.get(act, "white")
            t.add_row(
                str(item.get("rank", "")),
                Text(act, style=colour),
                item.get("asset", "—"),
                item.get("rationale", "—"),
                item.get("time_horizon", "—"),
            )
        console.print(t)

    sectors = insights.get("sectors_to_watch", [])
    if sectors:
        t = Table(title="SECTORS TO WATCH", box=box.SIMPLE_HEAD,
                  title_style="bold cyan", min_width=60)
        t.add_column("Sector", width=24)
        t.add_column("Bias",   width=10)
        t.add_column("Reason", width=48)
        bias_colours = {"Bullish": "green", "Bearish": "red", "Neutral": "yellow"}
        for s in sectors:
            bias = s.get("bias", "—")
            t.add_row(
                s.get("sector", "—"),
                Text(bias, style=bias_colours.get(bias, "white")),
                s.get("reason", "—"),
            )
        console.print(t)

    risks = insights.get("key_risks", [])
    if risks:
        risk_text = "\n".join(f"[red]▸[/red] {r}" for r in risks)
        console.print(Panel(risk_text, title="[bold red]Key Risks[/bold red]",
                             border_style="red"))

    au_focus = insights.get("australian_focus", "")
    if au_focus:
        console.print(Panel(au_focus,
                             title="[bold green]Australian Focus[/bold green]",
                             border_style="green"))

    if "error" in insights:
        console.print(f"[red]Insights error:[/red] {insights['error']}")


def render(market_data: dict, insights: dict):
    today = date.today().strftime("%A, %d %B %Y")

    if not _RICH:
        _render_plain(market_data, insights, today)
        return

    console = Console()
    console.rule(f"[bold blue]WEALTH BUILDER DAILY BRIEF — {today}[/bold blue]")
    console.print()

    _market_table(console, "GLOBAL INDICES",    market_data["indices"])
    _market_table(console, "COMMODITIES",       market_data["commodities"])
    _market_table(console, "FX  (AUD-centric)", market_data["fx"],   price_decimals=4)
    _market_table(console, "BONDS / YIELDS",    market_data["bonds"], price_decimals=3,
                   invert_colour=True)   # rising yields = tightening = often negative
    _market_table(console, "CRYPTO",            market_data["crypto"])
    _market_table(console, "SECTOR ETFs",       market_data["sectors"])
    _market_table(console, "ASX BLUE-CHIPS",    market_data["asx"])
    _market_table(console, "GLOBAL WATCHLIST",  market_data["global"])
    _market_table(console, "SENTIMENT",         market_data["sentiment"])

    console.print()
    console.rule("[bold yellow]AI-POWERED INSIGHTS[/bold yellow]")
    console.print()
    _insights_panel(console, insights)

    console.print()
    console.rule("[dim]End of daily brief[/dim]")


# ── Plain-text fallback ────────────────────────────────────────────────────

def _render_plain(market_data: dict, insights: dict, today: str):
    sep = "=" * 60
    print(f"\n{sep}")
    print(f"  WEALTH BUILDER DAILY BRIEF — {today}")
    print(sep)

    def _plain_group(title: str, group: dict, decimals: int = 2):
        print(f"\n{title}")
        print("-" * 40)
        for label, d in group.items():
            p = _fmt_price(d.get("price"), decimals)
            c = _fmt_change(d.get("change_pct"))
            print(f"  {label:<28} {p:>12}  {c:>8}")

    _plain_group("GLOBAL INDICES",    market_data["indices"])
    _plain_group("COMMODITIES",       market_data["commodities"])
    _plain_group("FX",                market_data["fx"],    decimals=4)
    _plain_group("BONDS / YIELDS",    market_data["bonds"], decimals=3)
    _plain_group("CRYPTO",            market_data["crypto"])
    _plain_group("SECTOR ETFs",       market_data["sectors"])
    _plain_group("ASX BLUE-CHIPS",    market_data["asx"])
    _plain_group("GLOBAL WATCHLIST",  market_data["global"])
    _plain_group("SENTIMENT",         market_data["sentiment"])

    print(f"\n{sep}")
    print("  AI-POWERED INSIGHTS")
    print(sep)

    if "error" in insights:
        print(f"  Error: {insights['error']}")
        return

    print(f"\nMarket Mood: {insights.get('market_mood', '—')}")
    print(f"VIX: {insights.get('vix_comment', '—')}")
    print(f"AUD: {insights.get('aud_comment', '—')}")

    print("\nACTIONABLE INSIGHTS:")
    for item in insights.get("actionable_insights", []):
        print(f"\n  {item['rank']}. [{item['action']}] {item['asset']}")
        print(f"     {item['rationale']}")
        print(f"     Horizon: {item['time_horizon']}")

    print("\nSECTORS TO WATCH:")
    for s in insights.get("sectors_to_watch", []):
        print(f"  {s['sector']}: {s['bias']} — {s['reason']}")

    print("\nKEY RISKS:")
    for r in insights.get("key_risks", []):
        print(f"  ▸ {r}")

    print(f"\nAUSTRALIAN FOCUS:")
    print(f"  {insights.get('australian_focus', '—')}")
    print(f"\n{sep}\n")
