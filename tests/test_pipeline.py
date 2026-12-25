import datetime

import numpy as np
import pandas as pd

from breadth import build_analysis, history_start
from breadth import data as bd
from synthetic import make_market


def test_build_analysis_end_to_end():
    uni, data = make_market()
    a = build_analysis(uni, data, datetime.date(2026, 6, 1), datetime.date(2026, 11, 20))
    assert a is not None and a.uses_index and a.index_name == "TEST"
    assert a.view.index[0] >= pd.Timestamp("2026-06-01") and a.asof == pd.Timestamp("2026-11-20")
    assert a.zone in {"OVERSOLD", "NEUTRAL", "OVERBOUGHT"}
    assert a.verdict.label in {"FAVOURABLE", "NORMAL", "UNFAVOURABLE", "MIXED", "TOO FEW CASES"}
    assert len(a.reading) == 3 and len(a.watch) == 2
    assert set(a.zone_evidence.index) == {"OVERSOLD", "NEUTRAL", "OVERBOUGHT", "ALL"}
    assert set(a.crossing_evidence.index) == {"OS_IN", "OS_OUT", "OB_IN", "OB_OUT"}
    assert len(a.stocks) == 60 and a.sectors["Stocks"].sum() == 60


def test_equal_weight_fallback_names_the_basket():
    uni, data = make_market(n_days=500)
    data.benchmark = None
    a = build_analysis(uni, data, datetime.date(2026, 9, 1), datetime.date(2026, 11, 20))
    assert not a.uses_index and a.index_name == "the equal-weighted TEST basket"
    assert "the equal-weighted TEST basket" in a.verdict.sentence


def test_as_of_date_ignores_later_data():
    uni, data = make_market()
    a = build_analysis(uni, data, datetime.date(2026, 3, 1), datetime.date(2026, 6, 30))
    assert a.asof <= pd.Timestamp("2026-06-30") and a.panel.index[-1] == a.asof


def test_window_outside_data_returns_none():
    uni, data = make_market(n_days=400)
    assert build_analysis(uni, data, datetime.date(2030, 1, 1), datetime.date(2030, 2, 1)) is None


def test_history_start():
    assert history_start(datetime.date(2026, 6, 1), datetime.date(2026, 11, 20), 3) == datetime.date(2023, 11, 20)
    assert history_start(datetime.date(2020, 1, 1), datetime.date(2026, 11, 20), 1) == datetime.date(2020, 1, 1)
    assert history_start(datetime.date(2028, 2, 29), datetime.date(2028, 2, 29), 1) == datetime.date(2027, 2, 28)


def test_extract_field_multiindex_and_single():
    idx = pd.bdate_range("2026-01-01", periods=3)
    cols = pd.MultiIndex.from_product([["A", "B"], ["Close", "Volume"]])
    raw = pd.DataFrame(np.arange(12.0).reshape(3, 4), index=idx, columns=cols)
    assert list(bd.extract_field(raw, "Close", ["A", "B"]).columns) == ["A", "B"]
    single = pd.DataFrame({"Close": [1.0, 2, 3]}, index=idx)
    assert list(bd.extract_field(single, "Close", ["X"]).columns) == ["X"]


def test_download_splits_benchmark_inverts_and_warms_up(monkeypatch):
    calls = []

    def fake(tickers, **kw):
        calls.append((tickers, kw))
        idx = pd.bdate_range(kw["start"], kw["end"] - datetime.timedelta(days=1))
        cols = pd.MultiIndex.from_product([[t for t in tickers if t != "DEAD"], ["Close"]])
        return pd.DataFrame(2.0, index=idx, columns=cols)

    monkeypatch.setattr(bd, "_yf_download", fake)
    start, end = datetime.date(2026, 3, 2), datetime.date(2026, 3, 31)
    md = bd.download_market_data(["A", "USDX", "DEAD"], start, end, benchmark="^B", invert=["USDX"],
                                 today=datetime.date(2026, 6, 1))
    tickers, kw = calls[0]
    assert tickers == ["A", "USDX", "DEAD", "^B"] and len(calls) == 1
    assert kw["start"] == start - datetime.timedelta(days=bd.WARMUP_CALENDAR_DAYS)
    assert list(md.close.columns) == ["A", "USDX"] and md.missing == ["DEAD"]
    assert (md.close["USDX"] == 0.5).all() and md.benchmark_ticker == "^B"


def test_progress_hook_reports_each_stage_in_order():
    """The app's progress card and run log listen to build_analysis: every stage, once, rising."""
    import datetime

    from breadth import build_analysis
    from synthetic import make_market

    seen = []
    uni, data = make_market()
    a = build_analysis(uni, data, datetime.date(2023, 11, 20), datetime.date(2026, 11, 20),
                       progress=lambda pct, key: seen.append((pct, key)))
    assert a is not None
    assert [k for _, k in seen] == ["computing the oscillators", "measuring the record", "reading the sectors"]
    assert [p for p, _ in seen] == sorted(p for p, _ in seen)


def test_india_market_leads_the_universe_list_and_the_cli_default_is_unchanged(monkeypatch):
    import cli
    from breadth import universe as uv
    assert uv.UNIVERSE_KINDS[0] == uv.INDIA_MARKET            # the rail opens on it
    seen = {}
    monkeypatch.setattr(cli, "run", lambda kind, index, s, e, y: seen.update(kind=kind, index=index))
    cli.main([])
    assert seen == {"kind": uv.INDIA, "index": "NIFTY 500"}  # the CLI's default is unchanged
    cli.main(["--universe", uv.INDIA_MARKET])
    assert seen == {"kind": uv.INDIA_MARKET, "index": uv.NSE_ALL}
    cli.main(["--universe", uv.US, "--index", "DOW JONES"])
    assert seen == {"kind": uv.US, "index": "DOW JONES"}


def test_a_trailing_session_still_being_published_is_held_back():
    """Yahoo publishes a day's bars unevenly: a last session priced for 60% of the index is held
    back (and said), not read as the index's breadth."""
    from breadth.data import hold_back_incomplete
    idx = pd.bdate_range("2026-10-01", periods=40)
    close = pd.DataFrame(np.random.default_rng(0).uniform(90, 110, (40, 50)), index=idx)
    close.iloc[-1, 30:] = np.nan                       # 30 of 50 priced on the last day
    kept, held = hold_back_incomplete(close)
    assert kept.index[-1] == idx[-2] and held == [(idx[-1], 30, 50)]
    close.iloc[20, 5:] = np.nan                        # a gap inside the history is left alone
    assert hold_back_incomplete(close.iloc[:-1])[1] == []


def _nifty(monkeypatch, name="NIFTY SMLCAP 100", n=20):
    """A NIFTY index over a synthetic NSE archive: (universe, long equities)."""
    from breadth import bhavcopy
    from breadth.universe import INDIA, Universe
    _, data = make_market(n_days=300, n_assets=n)
    close, isin = data.close, {t: f"INE{i:03d}A01010" for i, t in enumerate(data.close.columns)}
    prev = close.shift(1).fillna(close.iloc[0])
    long = pd.concat([pd.DataFrame({"date": close.index, "symbol": t, "isin": isin[t], "series": "EQ",
                                    "close": close[t], "prev_close": prev[t], "volume": 1}) for t in close.columns])
    long = long.sort_values(["date", "isin"])
    old = pd.DataFrame({"date": close.index[:100], "index": "NIFTY FREE FLOAT SMALLCAP 100", "close": 100.0})
    new = pd.DataFrame({"date": close.index[100:], "index": "NIFTY SMALLCAP 100", "close": 101.0})
    monkeypatch.setattr(bhavcopy, "load_archive", lambda s, e, progress=None: long)
    monkeypatch.setattr(bhavcopy, "load_index_archive", lambda s, e, progress=None: pd.concat([old, new]))
    tickers = [f"{t}.NS" for t in close.columns]
    u = Universe(kind=INDIA, name=name, tickers=tickers, loader="nse_bhavcopy", benchmark="^X",
                 isins={f"{t}.NS": isin[t] for t in close.columns})
    return u, close.add_suffix(".NS")


def test_a_nifty_index_is_read_from_nse_archives(monkeypatch):
    from breadth.pipeline import load_data
    u, close = _nifty(monkeypatch)
    u.isins.pop("T000.NS")                                 # a list without that ISIN finds it by symbol
    out = load_data(u, datetime.date(2025, 9, 30), datetime.date(2026, 11, 20))
    assert out.benchmark_source == "NSE index archive" and not out.missing and not out.provisional
    assert out.benchmark.iloc[0] == 100.0 and out.benchmark.iloc[-1] == 101.0   # the renamed series, joined
    pd.testing.assert_frame_equal(out.price, close, check_names=False, check_freq=False)


def test_nse_unreachable_falls_back_to_yahoo_and_says_so(monkeypatch):
    from breadth import bhavcopy
    from breadth.data import MarketData
    from breadth.pipeline import load_data
    u, close = _nifty(monkeypatch)

    def down(*a, **k):
        raise ConnectionError("NSE did not serve 20 Nov 2026")
    monkeypatch.setattr(bhavcopy, "load_archive", down)
    out = load_data(u, datetime.date(2025, 9, 30), datetime.date(2026, 11, 20),
                    download=lambda *a, **k: MarketData(close=close))
    assert u.loader == "yahoo" and out.notes[0][0] == "Read from Yahoo"


def test_a_session_nse_has_not_published_is_read_from_yahoo_provisionally(monkeypatch):
    from breadth.data import MarketData
    from breadth.pipeline import _add_unpublished, load_data
    u, close = _nifty(monkeypatch)
    day = pd.Timestamp("2026-11-23")

    def attempt(today_prices):
        data = load_data(u, datetime.date(2025, 9, 30), datetime.date(2026, 11, 20))
        recent = close.iloc[-4:].copy()
        recent.loc[day] = today_prices
        _add_unpublished(u, data, day.date(), lambda *a, **k: MarketData(
            close=recent, benchmark=pd.Series([102.0], index=[day])), today=day.date())
        return data

    up = attempt(close.iloc[-1] * 1.01)
    assert up.provisional == [day] and np.allclose(up.returns.loc[day], 0.01) and up.benchmark[day] == 102.0
    partial = close.iloc[-1] * 1.01
    partial.iloc[:5] = np.nan                              # 15 of 20 priced: held back
    held = attempt(partial)
    assert not held.provisional and held.held_back == [(day, 15, 20)] and day not in held.close.index
    assert not attempt(close.iloc[-1]).provisional         # an exchange holiday: yesterday's prices repeated


def test_an_index_that_stopped_is_not_carried_to_the_end():
    """A benchmark whose last close is months old read as a market that never moved again."""
    uni, data = make_market()
    data.benchmark = data.benchmark.iloc[:-40]             # still over 90% of the record
    a = build_analysis(uni, data, datetime.date(2025, 11, 20), datetime.date(2026, 11, 20))
    assert not a.uses_index and a.price.notna().all()


def test_a_lasting_shortfall_is_read_not_held_back():
    from breadth.data import MAX_HELD_BACK, hold_back_incomplete
    close = pd.DataFrame(100.0, index=pd.bdate_range("2026-10-01", periods=40), columns=range(10))
    close.iloc[-MAX_HELD_BACK - 1:, :2] = np.nan           # two of ten suspended, for good
    kept, held = hold_back_incomplete(close)
    assert len(kept) == 40 and held == []


def test_a_session_read_before_its_close_is_called_live():
    from breadth.notices import still_trading
    from breadth.universe import INDIA, INDIA_MARKET, Universe
    utc = datetime.timezone.utc
    day = pd.Timestamp("2026-12-24")
    india = Universe(kind=INDIA, name="NIFTY 500", tickers=[])
    assert still_trading(india, day, datetime.datetime(2026, 12, 24, 6, 0, tzinfo=utc))         # 11:30 IST
    assert not still_trading(india, day, datetime.datetime(2026, 12, 24, 10, 30, tzinfo=utc))   # 16:00 IST
    assert not still_trading(india, day, datetime.datetime(2026, 12, 25, 6, 0, tzinfo=utc))
    nse = Universe(kind=INDIA_MARKET, name="NSE ALL", tickers=[], loader="nse_bhavcopy")
    assert not still_trading(nse, day, datetime.datetime(2026, 12, 24, 6, 0, tzinfo=utc))       # a final file
