"""
Vyāpti — Method: how every number in the app is made.

One table per layer, in pipeline order: counting → oscillators → reads →
record. Nothing here is computed; it is the specification, rendered from the
same constants the engine uses so the two cannot drift apart.
"""

from __future__ import annotations

import html as html_mod

import streamlit as st

from breadth.bhavcopy import ACTION_MOVE
from breadth.data import COMPLETE_SHARE
from breadth.indicators import (
    DIRECTION_BAND,
    FIB_PERIODS,
    MAX_GAP,
    MIN_ASSETS_PER_DAY,
    MIN_COVERAGE,
    MIN_SECTOR_MEMBERS,
    OVERBOUGHT,
    OVERSOLD,
    TREND_MA,
)
from breadth.study import (
    BIG_EDGE_PTS,
    BIG_HIT_PTS,
    COOLDOWN,
    EDGE_PTS,
    EPISODE_GAP,
    HIT_PTS,
    HORIZONS,
    MIN_EPISODES,
    MIN_EVENTS,
    MIN_SESSIONS,
)
from ui.components import _glue, panel, render_section_header

_fib = ", ".join(str(p) for p in FIB_PERIODS)


def method_html(rows) -> str:
    """Specification rows as the family's method panel (Nishkarsh's System page): the term on the
    left, the rule as wrapping prose on the right, stacked on a phone. A grid of words is read down,
    not scanned across, so it is not a table: a table cuts a sentence at its column edge."""
    out = []
    for row in rows:
        term, rule, role = (*row, "")[:3]
        tag = f'<span class="role">{html_mod.escape(role)}</span>' if role else ""
        out.append(f'<div class="lookback-row prose"><span class="lbl">{html_mod.escape(term)}{tag}</span>'
                   f'<span class="val">{_glue(html_mod.escape(rule))}</span></div>')
    return f'<div class="panel-specs method-specs">{"".join(out)}</div>'


def _section(key: str, context: str, rows) -> None:
    with panel(key, context=context):
        st.markdown(method_html(rows), unsafe_allow_html=True)


COUNTING = (
    ("Advancer / decliner", "A constituent whose close is above / below its previous close"),
    ("Who counts", "Only constituents with a price that session and a previous close to compare it with"),
    ("Gaps", f"The previous close is carried across gaps of up to {MAX_GAP} sessions"),
    ("Thin sessions", f"Dropped when fewer than {MIN_ASSETS_PER_DAY} constituents, or fewer than {MIN_COVERAGE:.0%} of "
                      f"those listed that day, were counted; a list smaller than {MIN_ASSETS_PER_DAY} needs all of it"),
    ("Unfinished sessions", f"Yahoo publishes a day unevenly: a latest session priced for fewer than "
                            f"{COMPLETE_SHARE:.0%} of the usual constituents is not read until the rest arrive"),
    ("NIFTY indexes", "Today's constituents and the index's own level, read from NSE's archives. Each stock counts "
                      "against the exchange's own previous close, as NSE's published advances and declines do. Until "
                      "NSE publishes a session, in the evening, it is read from Yahoo and marked provisional"),
    ("Whole market", f"NSE ALL is read from NSE's daily price files (bhavcopies): main-board company shares (series EQ and BE), "
                     f"no ETFs or rights entitlements. Each company's close is counted against the exchange's "
                     f"own previous close, and a move beyond {ACTION_MOVE:.0%} is set aside as a split, bonus or "
                     f"listing day. It is judged against NIFTY TOTAL MARKET from NSE's index archive (NIFTY 500 "
                     f"for a record older than that index)"),
    ("ETF 30", "Thirty ETFs from the Samhita portfolio sheet, read from the same archive by ISIN, so an ETF "
               "that changed symbol, or ISIN at a split, keeps its whole history; measured on their equal-weighted basket"),
)

OSCILLATORS = (
    ("A/D Ratio", "Advancers ÷ decliners (advancers when none declined)", "The session"),
    ("Custom Breadth", "10-session exponential average of advancers ÷ (advancers + decliners), seeded with the first "
                       "10-session average", "Fast breadth line"),
    ("Relative Breadth", f"(Z + Custom Breadth) ÷ 2, Z = mean of Custom Breadth's {_fib}-session "
                         f"averages", "Sets the zone"),
    ("Relative A/D Ratio", "Daily change in the A/D ratio blended with its 2, 3 and 5-session averages",
     "Momentum"),
    ("A/D Line", f"Running total of advancers − decliners, against its {TREND_MA}-session average",
     "Longer trend"),
)

READS = (
    ("Zone", f"Oversold below {OVERSOLD:.2f} · Overbought above {OVERBOUGHT:.2f} · Neutral between"),
    ("Direction", f"Improving when Custom Breadth is above Relative Breadth, deteriorating when below; "
                  f"a gap of more than {DIRECTION_BAND} is needed to flip it, and a smaller one keeps the last direction"),
    ("Momentum", "Sign of the Relative A/D Ratio's 3-session average"),
    ("Breadth trend", f"Rising when the A/D line is above its {TREND_MA}-session average"),
    ("Sectors", f"The same lines, worked out for each sector with at least {MIN_SECTOR_MEMBERS} members"),
)

RECORD = (
    ("Horizons", " and ".join(f"{k} ({v} sessions)" for k, v in HORIZONS.items())),
    ("Zones", "Every session grouped by its zone; the index's move is measured forward from that session"),
    ("Crossings", f"Measured from the crossing day; a repeat within {COOLDOWN} sessions of the last one counted is left out"),
    ("Episodes", f"Zone stretches with fewer than {EPISODE_GAP} sessions between them count as one"),
    ("Enough evidence", f"A zone needs {MIN_EPISODES} episodes and {MIN_SESSIONS} sessions with a month of "
                        f"follow-through; a crossing needs {MIN_EVENTS} with a month of follow-through. "
                        f"Otherwise: too few"),
    ("Better / worse", f"One-month figures, against any session. The average move leans once it differs by {EDGE_PTS} points, "
                       f"how often it rose once it differs by {HIT_PTS:.0f}. Both leaning the same way decides it; one alone decides it only if "
                       f"large ({BIG_EDGE_PTS} and {BIG_HIT_PTS:.0f} points)"),
    ("Mixed", "The average move and how often it rose lean opposite ways"),
    ("No look-ahead", "Every figure uses only information available on its own date"),
    ("Members that left", "An index's history uses its current constituents, so names that left it are missing. "
                     "NSE ALL has no such gap: every session counts the companies listed that day, delisted "
                     "ones included"),
)


def render(a) -> None:  # noqa: ARG001 — the specification does not depend on the run
    render_section_header("Counting", "How each session's advances and declines are counted.", icon="database",
                          accent="cyan")
    _section("method-counting", f"{len(COUNTING)} rules · every session, every constituent", COUNTING)

    render_section_header("The Oscillators", "The lines every reading is taken from.",
                          icon="activity")
    _section("method-osc", f"{len(OSCILLATORS)} oscillators · definition and role", OSCILLATORS)

    render_section_header("Reads", "How the lines become the words on screen.", icon="target",
                          accent="violet")
    _section("method-reads", f"{len(READS)} reads · the words on every page", READS)

    render_section_header("The Record", "How what each reading has meant is measured.", icon="shield",
                          accent="emerald")
    _section("method-record", f"{len(RECORD)} rules · zones, crossings and the verdict", RECORD)
