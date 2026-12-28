"""
Vyāpti — Record: what each reading has meant for this index.

  1 TRUST   does any zone matter here?   Zone Record (one card per zone)
  2 ANCHOR  the full comparison          By Zone
  3 STATE   the moments of change        By Crossing
  4 EVENTS  the ledger                   Oversold Episodes

Every figure uses only what was known on its own date; samples are counted in
separate episodes; everything is compared with any session in the same history.
"""

from __future__ import annotations

import pandas as pd

from breadth.study import COOLDOWN, EPISODE_GAP, enough, judge
from ui import format as fmt
from ui.components import render_empty_state, render_kpi_strip, render_section_header, render_table_panel

VERSUS = {"FAVOURABLE": "Better", "NORMAL": "Normal", "UNFAVOURABLE": "Worse", "MIXED": "Mixed"}
VERSUS_LONG = {"FAVOURABLE": "Better than normal", "NORMAL": "About normal", "UNFAVOURABLE": "Worse than normal",
               "MIXED": "Mixed record"}
_TONE = {"FAVOURABLE": "success", "NORMAL": "neutral", "UNFAVOURABLE": "danger", "MIXED": "neutral"}
_ZONES = ("OVERSOLD", "NEUTRAL", "OVERBOUGHT")


def _n(n, word: str) -> str:
    return f"{int(n):,} {word}{'s' if int(n) != 1 else ''}"


def members_note(a) -> str:
    """Who the history counts, which decides how far it can be trusted."""
    if a.universe.point_in_time:
        return "Every session counts the companies listed that day, delisted ones included."
    return (f"The history counts today's {a.universe.units} in {a.universe.name}: any that have left since are missing, "
            f"which can flatter it.")


def zone_cards(a) -> list[dict]:
    zev, base = a.zone_evidence, a.zone_evidence.loc["ALL"]
    cards = []
    for z in _ZONES:
        r = zev.loc[z]
        ok = enough(r)
        verdict = judge(r, base) if ok else None
        cards.append({
            "label": z.title(),
            "value": f"{r['Up_1M_%']:.0f}%" if ok else "—",
            "subtext": (f"{VERSUS_LONG[verdict]} · avg {r['Avg_1M_%']:+.1f}% · "
                        f"{int(r['Episodes'])} episodes" if ok
                        else f"too few to judge · {_n(r['Episodes'], 'episode')} · {_n(r['N_1M'], 'session')}"),
            "color_class": _TONE[verdict] if verdict else "neutral",
            "tooltip": f"How often {a.index_name} was higher one month after a session in this zone. Avg is its average move.",
        })
    cards.append({"label": "Any session", "value": f"{base['Up_1M_%']:.0f}%",
                  "subtext": f"Every zone together · avg {base['Avg_1M_%']:+.1f}% · {int(base['N_1M']):,} sessions",
                  "tooltip": "What the zones are compared with: the month after every session in this history.",
                  "color_class": "accent"})
    return cards


def zone_table(a) -> pd.DataFrame:
    zev, base = a.zone_evidence, a.zone_evidence.loc["ALL"]
    rows = []
    for z in _ZONES:
        r = zev.loc[z]
        ok = enough(r)
        rows.append({"Zone": z.title(), "Share %": r["Time_%"], "Episodes": int(r["Episodes"]),
                     "Up 1M %": r["Up_1M_%"], "Avg 1M %": fmt.signed(r["Avg_1M_%"]),
                     "Up 3M %": r["Up_3M_%"], "Avg 3M %": fmt.signed(r["Avg_3M_%"]),
                     "Versus normal": VERSUS[judge(r, base)] if ok else "Too few"})
    rows.append({"Zone": "Any session", "Share %": 100.0, "Episodes": None,
                 "Up 1M %": base["Up_1M_%"], "Avg 1M %": fmt.signed(base["Avg_1M_%"]),
                 "Up 3M %": base["Up_3M_%"], "Avg 3M %": fmt.signed(base["Avg_3M_%"]), "Versus normal": "—"})
    return pd.DataFrame(rows)


def crossing_table(a) -> pd.DataFrame:
    base = a.zone_evidence.loc["ALL"]
    rows = []
    for _, r in a.crossing_evidence.iterrows():
        rows.append({"Crossing": r["What"], "Times": int(r["Times"]), "Per year": r["Per_Year"],
                     "Most recent": r["Last"].date() if pd.notna(r["Last"]) else None,
                     "Up 1M %": r["Up_1M_%"], "Avg 1M %": fmt.signed(r["Avg_1M_%"]),
                     "Up 3M %": r["Up_3M_%"], "Avg 3M %": fmt.signed(r["Avg_3M_%"]),
                     "Versus normal": VERSUS[judge(r, base)] if enough(r, "crossing") else "Too few"})
    return pd.DataFrame(rows)


def episode_table(a) -> pd.DataFrame:
    ep = a.oversold_episodes
    if ep.empty:
        return ep
    ref = a.index_name if a.uses_index else "Basket"
    return pd.DataFrame({
        "Began": ep["Start"].dt.date,
        "Ended": [("ongoing" if o else e.date()) for e, o in zip(ep["End"], ep["Ongoing"], strict=True)],
        "Sessions": ep["Sessions"],
        "Lowest Rel Breadth": ep["Extreme"],
        f"{ref} during %": [fmt.signed(v) for v in ep["Index_During_%"]],
        f"{ref} 1M after start %": [fmt.signed(v) for v in ep["Index_1M_%"]],
    }).iloc[::-1].reset_index(drop=True)


def render(a) -> None:
    since = fmt.when(a.panel.index[0], "%b %Y")
    ctx = f"{a.universe.name} · since {since} · {len(a.panel):,} sessions"

    # ── 1 · TRUST ─────────────────────────────────────────────────────────
    render_section_header(
        "Zone Record",
        f"How often {a.index_name} was higher one month after a session in each zone, and after any session. "
        f"A green zone has a better record than normal; a red one, worse.",
        icon="shield", accent="emerald",
    )
    render_kpi_strip(zone_cards(a), max_cols=4, key="record-zones")

    # ── 2 · ANCHOR ────────────────────────────────────────────────────────
    render_section_header(
        "By Zone",
        f"Share of sessions spent in each zone, the separate episodes behind it, and {a.index_name} one and three "
        f"months later: Up is how often it was higher, Avg its average move.",
        icon="bar-chart",
    )
    render_table_panel(
        zone_table(a), key="record-zone-table", context=ctx, label_col="Zone",
        sign_color_cols={"Avg 1M %", "Avg 3M %"},
        col_precision={"Share %": 0, "Episodes": 0, "Up 1M %": 0, "Up 3M %": 0},
        max_height=200,
        footer=f"Green and red are the sign of the average move; the last column is the comparison with any session, "
               f"on the one-month figures. {members_note(a)} Past patterns are evidence, not a guarantee.",
    )

    # ── 3 · STATE ─────────────────────────────────────────────────────────
    render_section_header(
        "By Crossing",
        f"Measured from the day Relative Breadth crossed a zone line. A repeat crossing within "
        f"{COOLDOWN} sessions of the last one counted is left out.",
        icon="crosshair", accent="cyan",
    )
    render_table_panel(
        crossing_table(a), key="record-crossings", context=ctx, label_col="Crossing",
        sign_color_cols={"Avg 1M %", "Avg 3M %"},
        col_precision={"Per year": 1, "Up 1M %": 0, "Up 3M %": 0},
        max_height=200,
    )

    # ── 4 · EVENTS ────────────────────────────────────────────────────────
    render_section_header(
        "Oversold Episodes",
        f"Every stretch of oversold breadth since {since}, newest first. Stretches with fewer "
        f"than {EPISODE_GAP} sessions between them are one episode.",
        icon="layers", accent="emerald",
    )
    ep = episode_table(a)
    if ep.empty:
        render_empty_state("No oversold episodes", f"Breadth has not been oversold since {since}.",
                           action_label="Choose more years under Judge against")
    else:
        render_table_panel(
            ep, key="record-episodes", context=f"{a.universe.name} · {_n(len(ep), 'episode')}", label_col="Began",
            sign_color_cols={c for c in ep.columns if c.endswith("%")},
            col_precision={"Lowest Rel Breadth": 3}, max_height=420,
            footer="Sessions runs from the first to the last, short breaks included; the move during is over the same "
                   "stretch, and the one a month after is from its first day.",
        )
