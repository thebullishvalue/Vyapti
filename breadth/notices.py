"""What a reader must know before leaning on a reading: its caveats, for the app's notice rail and the CLI."""

from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd

from .universe import COMMODITIES, CURRENCY, INDIA, US

#: Days between the date asked for and the latest usable session before the reading is called old.
STALE_DATA_DAYS = 4

#: When a Yahoo day is final: the market's close, and fifteen minutes for Yahoo's delay. Futures and
#: currencies trade around the clock; their day turns at 17:00 in New York.
DAY_ENDS = {
    INDIA: ("Asia/Kolkata", dt.time(15, 45)),
    US: ("America/New_York", dt.time(16, 15)),
    COMMODITIES: ("America/New_York", dt.time(17, 15)),
    CURRENCY: ("America/New_York", dt.time(17, 15)),
}


def still_trading(universe, day: pd.Timestamp, now: dt.datetime | None = None) -> bool:
    """Whether ``day`` is a session Yahoo was still quoting at ``now``. NSE's own files are final."""
    if universe.loader != "yahoo" or universe.kind not in DAY_ENDS:
        return False
    zone, ends = DAY_ENDS[universe.kind]
    local = (now or dt.datetime.now(dt.timezone.utc)).astimezone(ZoneInfo(zone))
    return day.date() > local.date() or (day.date() == local.date() and local.time() < ends)


def notices_for(a, asof_requested: dt.date) -> list[dict]:
    """``[{kind, title, body}]`` for an ``Analysis``, the gravest first."""
    def when(d) -> str:
        return f"{pd.Timestamp(d):%d %b %Y}"

    out = []
    if a.universe.is_fallback:
        out.append({"kind": "warning", "title": "Substitute constituents",
                    "body": f"The live {a.universe.name} list could not be fetched, so a built-in list of large "
                            f"caps stands in. Every reading describes that list, not the index."})
    for title, body in a.data.notes:
        out.append({"kind": "info", "title": title, "body": body})
    if a.data.provisional and a.data.provisional[-1] == a.asof:
        out.append({"kind": "warning", "title": "Provisional session",
                    "body": f"NSE publishes a session's file in the evening. Until then {when(a.asof)} is read from "
                            f"Yahoo's prices of the moment, so its counts, and the zone if it is near a line, can "
                            f"still change."})
    if a.live:
        out.append({"kind": "warning", "title": "Session still trading",
                    "body": f"Prices for {when(a.asof)} were taken before the close, so its counts, and the zone if "
                            f"it is near a line, can still change. Run again after the close for the final reading."})
    if a.data.benchmark_note:
        out.append({"kind": "info", "title": f"Judged against {a.index_name}", "body": a.data.benchmark_note})
    if a.expects_index and not a.uses_index:
        out.append({"kind": "info", "title": "No index price",
                    "body": f"No usable history came back for the {a.universe.name} index, so the record is "
                            f"measured on {a.index_name}."})
    if a.data.missing:
        out.append({"kind": "info", "title": f"{len(a.data.missing)} without prices",
                    "body": f"{len(a.data.missing)} of {len(a.universe.tickers)} constituents returned no price "
                            f"data and are not counted. The Data page lists them."})
    for day, priced, usual in a.data.held_back:
        out.append({"kind": "info", "title": f"{when(day)} held back",
                    "body": f"Yahoo had prices for {priced:,} of the usual {usual:,} constituents on {when(day)}, "
                            f"so that session is not read yet: the reading is from {when(a.asof)}. It is "
                            f"read once the day's prices are in."})
    age = (pd.Timestamp(asof_requested) - a.asof).days
    if age > STALE_DATA_DAYS:
        out.append({"kind": "warning", "title": "Older session",
                    "body": f"The latest session with enough data is {when(a.asof)}, {age} days before "
                            f"the requested date. Every reading describes that session."})
    return out
