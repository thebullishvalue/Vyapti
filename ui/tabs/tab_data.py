"""
Vyāpti — Data: the full daily record behind the read.

  1 TRUST   what is it based on?        Coverage
  2 ANCHOR  every session               Daily Breadth
"""

from __future__ import annotations

import re
from html import escape

import pandas as pd
import streamlit as st

from breadth import remote
from breadth.bhavcopy import ACTION_MOVE
from ui import format as fmt
from ui import usage
from ui.components import render_interpretation_card, render_kpi_strip, render_section_header, render_table_panel

COLUMNS = {"Advances": "Advances", "Declines": "Declines", "Unchanged": "Unchanged", "Coverage": "Coverage %",
           "AD_Ratio": "A/D Ratio", "Custom_Breadth": "Custom Breadth", "Relative_Breadth": "Relative Breadth",
           "Rel_AD_Ratio": "Rel A/D Ratio", "AD_Line": "A/D Line", "Zone": "Zone", "Direction": "Direction"}


def daily_table(view: pd.DataFrame) -> pd.DataFrame:
    out = view[list(COLUMNS)].rename(columns=COLUMNS)
    out["Zone"] = out["Zone"].str.title()
    out["Direction"] = out["Direction"].str.title()
    out.index = out.index.date
    out.index.name = "Date"
    return out.iloc[::-1]


def display_table(table: pd.DataFrame) -> pd.DataFrame:
    """The daily table as the page shows it; the CSV keeps every column raw.

    Twelve columns at the names above needed 1,190px in a 1,134px panel at 1440, so the last
    column was cut. The screen uses the app's own short names (Rel Breadth and Rel A/D, as on
    the command bar and the chart axes), states coverage as a percentage, shows every breadth
    value to three places as everywhere else in the app, and signs the one column that is a
    change: momentum."""
    out = table.rename(columns={"Relative Breadth": "Rel Breadth", "Rel A/D Ratio": "Rel A/D",
                                "Coverage %": "Coverage"})
    out["Coverage"] = [f"{v:.0f}%" if pd.notna(v) else fmt.DASH for v in out["Coverage"]]
    out["Rel A/D"] = [fmt.signed(v, 3) for v in out["Rel A/D"]]
    # A level, not a change: no plus, but the same minus as the column beside it.
    out["A/D Line"] = [f"{v:,.0f}".replace("-", "−") if pd.notna(v) else fmt.DASH for v in out["A/D Line"]]
    return out


def archive_home_note(state: dict) -> str:
    """Where NSE's archive is kept, so a slow first run after a restart is explained."""
    if not state.get("kept"):
        return ("NSE's archive is kept on this server's disk only, so a fresh server downloads it again. "
                "To keep it through a restart, name a private repository under [storage] in the app's secrets.")
    where = escape(f"{state['repo']}/{state['path']}")          # the note is HTML; these are the user's text
    if state.get("error"):
        return (f"NSE's archive is kept in {where}, but it could not be reached or saved to last time. This "
                f"run used the server's own copy; the next run tries again.")
    months = int(state.get("months") or 0)
    if not months:          # an empty repository: this run's sessions are on their way there in the background
        return (f"NSE's archive is kept in {where}, and this server's copy is being saved there for the first "
                f"time: after that, a restart restores it from there and fetches only the sessions published since.")
    saved = ""
    if state.get("saved_at") is not None:
        at = pd.Timestamp(state["saved_at"])
        at = at.tz_convert("Asia/Kolkata") if at.tzinfo is not None else at
        saved = f", last saved {at:%d %b %H:%M} IST"
    return (f"NSE's archive is kept in {where} ({months:,} month{'' if months == 1 else 's'}{saved}): a restart "
            f"restores it from there and fetches only the sessions published since.")


def render(a, view: pd.DataFrame, tf: str) -> None:
    u, d = a.universe, a.data
    render_section_header(
        "Coverage",
        f"What every reading in the app is based on. Members: {u.source}.",
        icon="database", accent="cyan",
    )
    if u.point_in_time:
        first = {"label": "Counted", "value": f"{int(a.last['Total']):,}",
                 "subtext": f"companies on {fmt.when(a.asof)} · {d.close.shape[1]:,} listed over the history",
                 "color_class": "neutral"}
    else:
        first = {"label": "Priced", "value": f"{d.close.shape[1]} of {len(u.tickers)}",
                 "subtext": f"{u.unit} with price data", "color_class": "warning" if d.missing else "neutral"}
    render_kpi_strip([
        first,
        {"label": "Sessions", "value": f"{len(a.panel):,}",
         "subtext": f"since {fmt.when(a.panel.index[0])}", "color_class": "neutral"},
        {"label": "Average coverage", "value": f"{a.panel['Coverage'].mean():.0f}%",
         "subtext": f"of the {u.units} listed on a session were counted in it", "color_class": "neutral"},
        {"label": "Index", "value": (a.index_name if a.uses_index else "Basket"),
         "subtext": (d.benchmark_source or "the index level") if a.uses_index else f"the average of the {u.units}, each weighted equally",
         "color_class": "accent"},
    ], max_cols=4, key="data-coverage")
    said = []
    if u.loader == "nse_bhavcopy":
        said.append(archive_home_note(remote.status()))
    if d.set_aside:
        said.append(f"{d.set_aside:,} time{'s' * (d.set_aside != 1)} in this history a price moved more than {ACTION_MOVE:.0%} in one "
                    f"session. Those are taken as split, bonus or listing days: not counted, and not in any return.")
    if d.missing:
        more = len(d.missing) - 40
        said.append(f"No prices for {len(d.missing)} of the {u.units}: " + escape(", ".join(t.removesuffix(".NS") for t in d.missing[:40]))
                    + (f" and {more} more" if more > 0 else "") + ".")
    if said:
        render_interpretation_card("How the prices were read", "<br><br>".join(said))

    render_section_header(
        "Daily Breadth",
        "Every session in the window, newest first: how many rose and fell, and every reading taken from them.",
        icon="layers",
    )
    table = daily_table(view)
    safe = re.sub(r"[^A-Za-z0-9]+", "_", u.name).strip("_")

    def _download() -> None:
        st.download_button("Download CSV", table.to_csv().encode("utf-8"),
                           f"{safe}_breadth_{view.index[0]:%Y%m%d}_{view.index[-1]:%Y%m%d}.csv", "text/csv",
                           type="secondary",
                           on_click=lambda: usage.event("export", "ok", "daily table as CSV", rows=len(table)))

    render_table_panel(display_table(table), key="data-daily", window=True, index_label="Date",
                       context=f"{u.name} · {tf} · {len(table):,} sessions · newest first",
                       col_precision={"A/D Ratio": 2, "Custom Breadth": 3, "Rel Breadth": 3},
                       sign_color_cols={"Rel A/D"}, max_height=560,
                       footer="The A/D line is counted from the window's first session, so it changes with the window; the other "
                              "columns do not. The download holds the same sessions, unrounded.", actions=_download)
