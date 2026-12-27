"""Today is India's date, on a server whose own clock is a day behind until 05:30 IST."""

import datetime as dt
from pathlib import Path

import pandas as pd

from breadth import data as bd
from breadth.clock import today_ist


def test_after_midnight_in_india_it_is_already_the_next_day():
    assert today_ist(dt.datetime(2026, 12, 27, 18, 29, tzinfo=dt.timezone.utc)) == dt.date(2026, 12, 27)
    assert today_ist(dt.datetime(2026, 12, 27, 18, 31, tzinfo=dt.timezone.utc)) == dt.date(2026, 12, 28)


def test_nothing_takes_the_date_from_the_servers_clock():
    root = Path(__file__).resolve().parents[1]
    files = [root / "cli.py", root / "app.py", *(root / "breadth").glob("*.py"), *(root / "ui").rglob("*.py")]
    assert [f.name for f in files if "date.today()" in f.read_text(encoding="utf-8")] == []


def _live(monkeypatch, end, today, live_day):
    """A daily history one session short of ``live_day``, which only the live request has."""
    calls = []

    def fake(tickers, **kw):
        calls.append(kw)
        idx = [pd.Timestamp(live_day)] if kw.get("period") else pd.bdate_range("2026-12-01", "2026-12-22")
        return pd.DataFrame(2.0, index=idx, columns=pd.MultiIndex.from_product([["A"], ["Close"]]))

    monkeypatch.setattr(bd, "_yf_download", fake)
    md = bd.download_market_data(["A"], dt.date(2026, 12, 1), end, today=today)
    return md.close.index[-1].date(), len(calls)


def test_new_yorks_live_session_is_read_after_midnight_in_india(monkeypatch):
    day, after = dt.date(2026, 12, 23), dt.date(2026, 12, 24)
    assert _live(monkeypatch, after, after, day) == (day, 2)            # the date field at today
    assert _live(monkeypatch, day, after, day) == (day, 2)              # and at the session's own date
    assert _live(monkeypatch, day, after, after) == (dt.date(2026, 12, 22), 2)   # never past the date chosen
    assert _live(monkeypatch, dt.date(2026, 12, 22), after, after)[1] == 1       # an old date asks for nothing live
