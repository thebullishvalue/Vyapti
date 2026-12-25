import datetime as dt
import io
import zipfile

import numpy as np
import pandas as pd
import pytest

from breadth import bhavcopy as bc
from breadth import build_analysis, pipeline
from breadth import indicators as ind
from breadth import universe as uv
from synthetic import make_market

UDIFF_HEAD = ("TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,FininstrmActlXpryDt,"
              "StrkPric,OptnTp,FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,PrvsClsgPric,UndrlygPric,"
              "SttlmPric,OpnIntrst,ChngInOpnIntrst,TtlTradgVol,TtlTrfVal,TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks")


def udiff_csv(rows) -> bytes:
    """rows: (symbol, isin, series, close, prev_close)."""
    lines = [UDIFF_HEAD]
    for sym, isin, ser, close, prev in rows:
        lines.append(f"2026-11-27,2026-11-27,CM,NSE,STK,1,{isin},{sym},{ser},,,,,{sym} LTD,1,1,1,{close},{close},"
                     f"{prev},,{close},,,1000,1,1,F1,1,")
    return "\n".join(lines).encode()


def legacy_zip(rows) -> bytes:
    lines = ["SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,TOTALTRADES,ISIN,"]
    for sym, isin, ser, close, prev in rows:
        lines.append(f"{sym},{ser},1,1,1,{close},{close},{prev},500,1,01-JUN-2023,1,{isin},")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("cm01JUN2023bhav.csv", "\n".join(lines))
    return buf.getvalue()


ROWS = [
    ("AAA", "INE000A01011", "EQ", 110, 100),      # kept
    ("BBB", "INE000B01011", "BE", 90, 100),       # kept (trade-for-trade)
    ("CCC", "INE000C01011", "SM", 50, 40),        # SME board: dropped
    ("GOLDETF", "INF000D01011", "EQ", 60, 59),    # ETF under an INF ISIN: kept (the ETF 30 reads them)
    ("AAA-RE1", "INE000E01011", "EQ", 2, 3),      # rights entitlement: dropped
    ("GSEC", "IN0020230010", "GS", 99, 98),       # government security: dropped
    ("ZERO", "INE000F01011", "EQ", 0, 10),        # no close: dropped
]


@pytest.mark.parametrize("raw", [udiff_csv(ROWS), legacy_zip(ROWS)])
def test_parse_keeps_main_board_shares_and_etfs_in_both_layouts(raw):
    df = bc.parse(raw)
    assert list(df.columns) == bc.COLUMNS
    assert sorted(df["symbol"]) == ["AAA", "BBB", "GOLDETF"]
    assert df.set_index("symbol").loc["AAA", "prev_close"] == 100


def test_parse_rejects_an_unknown_layout():
    with pytest.raises(ValueError, match="unrecognised"):
        bc.parse(b"a,b,c\n1,2,3")


class FakeResponse:
    def __init__(self, status, content=b""):
        self.status_code, self.content = status, content


class FakeSession:
    def __init__(self, answers):
        self.answers, self.urls = answers, []

    def get(self, url, **_):
        self.urls.append(url)
        return self.answers(url)


def test_fetch_day_falls_back_to_the_other_layout(monkeypatch):
    sess = FakeSession(lambda url: FakeResponse(404) if "BhavCopy_NSE_CM" in url
                       else FakeResponse(200, legacy_zip(ROWS)))
    df = bc.fetch_day(dt.date(2024, 8, 1), sess)         # UDiFF era: tried first, then legacy
    assert len(df) == 3 and "BhavCopy_NSE_CM" in sess.urls[0] and "cm01AUG2024bhav" in sess.urls[1]


def test_fetch_day_none_when_no_file_and_error_when_unserved(monkeypatch):
    monkeypatch.setattr(bc.time, "sleep", lambda s: None)
    assert bc.fetch_day(dt.date(2026, 11, 28), FakeSession(lambda url: FakeResponse(404))) is None
    with pytest.raises(ConnectionError):
        bc.fetch_day(dt.date(2026, 11, 27), FakeSession(lambda url: FakeResponse(503)))


def test_load_archive_stores_once_remembers_holidays_and_retries_recent_gaps(tmp_path, monkeypatch):
    monkeypatch.setenv("VYAPTI_CACHE", str(tmp_path))
    holiday, unpublished = dt.date(2026, 10, 2), dt.date(2026, 11, 27)
    calls = []

    def fake(day, session=None):
        calls.append(day)
        if day in (holiday, unpublished) or day.weekday() >= 5:
            return None
        return bc.parse(udiff_csv([("AAA", "INE000A01011", "EQ", 100 + day.day, 100)]))

    start, end, today = dt.date(2026, 9, 28), unpublished, dt.date(2026, 11, 28)
    first = bc.load_archive(start, end, fetch=fake, today=today, workers=2)
    assert sorted(calls) == bc.sessions(start, end, today)    # weekdays, and the recent weekends
    assert first["date"].nunique() == len(bc.weekdays(start, end)) - 2
    calls.clear()
    second = bc.load_archive(start, end, fetch=fake, today=today)
    assert calls == [unpublished]                      # the holiday is remembered; the recent gap is asked again
    assert len(second) == len(first)
    assert bc.load_archive(dt.date(2026, 10, 5), dt.date(2026, 10, 9), fetch=fake, today=today)["date"].nunique() == 5


def test_two_runs_filling_the_store_at_once_both_finish(tmp_path, monkeypatch):
    """Two runs writing the store together (two viewers, or the whole market and the ETF 30 at
    once) shared one temporary file, and the second replace found it gone: FileNotFoundError."""
    import threading
    monkeypatch.setenv("VYAPTI_CACHE", str(tmp_path))
    gate = threading.Barrier(2, timeout=10)
    real = pd.DataFrame.to_parquet

    def to_parquet(self, path, *a, **k):
        out = real(self, path, *a, **k)
        if str(path).endswith(".tmp"):
            gate.wait()                               # both writers hold a temporary file before either moves it
        return out

    monkeypatch.setattr(pd.DataFrame, "to_parquet", to_parquet)

    def fake(day, session=None):
        return bc.parse(udiff_csv([("AAA", "INE000A01011", "EQ", 100 + day.day, 100)]))

    start, end, today = dt.date(2026, 10, 5), dt.date(2026, 10, 9), dt.date(2026, 11, 28)
    errors, results = [], []

    def run():
        try:
            results.append(bc.load_archive(start, end, fetch=fake, today=today, workers=1))
        except Exception as e:                        # noqa: BLE001 — the test reports it
            errors.append(e)

    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert not errors, errors
    assert [r["date"].nunique() for r in results] == [5, 5]
    assert not list(tmp_path.rglob("*.tmp"))          # no temporary file is left behind


def _long(close: pd.DataFrame, prev: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for d in close.index:
        for c in close.columns:
            if pd.notna(close.at[d, c]):
                rows.append({"date": d, "symbol": f"S{c}", "isin": c, "series": "EQ", "close": close.at[d, c],
                             "prev_close": prev.at[d, c], "volume": 1000})
    return pd.DataFrame(rows)


def test_to_matrices_sets_aside_a_split_and_keeps_the_level_continuous():
    idx = pd.bdate_range("2026-01-01", periods=5)
    close = pd.DataFrame({"INE1": [100, 102, 51, 52, 53.04], "INE2": [10, 11, 12, 11, 12.1]}, index=idx)
    prev = close.shift(1).fillna(close.iloc[0])     # the exchange's previous close, NOT split-adjusted
    m = bc.to_matrices(_long(close, prev))
    assert m.set_aside == 1                            # the 2-for-1 split read as −50%
    assert np.isnan(m.returns.loc[idx[2], "INE1"])
    assert m.returns.loc[idx[3], "INE1"] == pytest.approx(52 / 51 - 1)
    assert m.index.loc[idx[3], "INE1"] == pytest.approx(m.index.loc[idx[1], "INE1"] * 52 / 51)
    assert m.price.loc[idx[3], "INE1"] == 52           # the actual price is kept for display
    assert m.symbols == {"INE1": "SINE1", "INE2": "SINE2"}


def test_summary_counts_the_latest_session():
    idx = pd.bdate_range("2026-01-01", periods=2)
    close = pd.DataFrame({"A": [10, 11], "B": [10, 9], "C": [10, 10], "D": [10, 2]}, index=idx)
    s = bc.summary(_long(close, close.shift(1).fillna(close.iloc[0])), shares_only=False)
    assert (s["advances"], s["declines"], s["unchanged"], s["set_aside"]) == (1, 1, 1, 1)


def test_listed_and_coverage_judge_each_day_against_the_companies_listed_then():
    idx = pd.bdate_range("2026-01-01", periods=40)
    rng = np.random.default_rng(0)
    old = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.01, (40, 12)), 0)), index=idx).add_prefix("O")
    new = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.01, (40, 30)), 0)), index=idx).add_prefix("N")
    new.iloc[:30] = np.nan                             # thirty companies list on day 31
    close = pd.concat([old, new], axis=1)
    alive = ind.listed(close)
    assert not alive["N0"].iloc[:30].any() and alive["N0"].iloc[30:].all()
    p = ind.compute_panel(close)
    # Before the listings only 12 of 42 traded; judged against the union they would be dropped as thin.
    assert idx[10] in p.index and p.loc[idx[10], "Coverage"] == 100


def test_returns_path_counts_what_the_exchange_recorded():
    idx = pd.bdate_range("2026-01-01", periods=3)
    level = pd.DataFrame({f"A{i}": [100.0, 101.0, 102.0] for i in range(12)}, index=idx)
    rets = pd.DataFrame(np.nan, index=idx, columns=level.columns)
    rets.iloc[1:, :8], rets.iloc[1:, 8:] = 0.01, -0.01
    p = ind.compute_panel(level, returns=rets)
    assert list(p["Advances"]) == [8, 8] and list(p["Declines"]) == [4, 4]


def _fake_indices(bench: pd.Series, total_market_from=None) -> pd.DataFrame:
    tm = bench if total_market_from is None else bench.loc[pd.Timestamp(total_market_from):]
    return pd.concat([pd.DataFrame({"date": tm.index, "index": "NIFTY TOTAL MARKET", "close": tm.to_numpy()}),
                      pd.DataFrame({"date": bench.index, "index": "NIFTY 500", "close": bench.to_numpy() * 2})])


def _fake_archive(n_days=600):
    uni, data = make_market(n_days=n_days, n_assets=40, end="2026-11-27")
    close = data.close.copy()
    close.columns = [f"INE{c}" for c in close.columns]
    close.iloc[:200, 30:] = np.nan                     # ten companies list later
    split = close.index[400]
    close.loc[split:, "INET000"] /= 5                  # a 5-for-1 split, unadjusted in the files
    prev = close.ffill().shift(1)
    prev.iloc[0] = close.iloc[0]
    return _long(close, prev), data.benchmark


def test_nse_all_end_to_end(monkeypatch):
    long, bench = _fake_archive()
    monkeypatch.setattr(uv, "total_market_industries", lambda: {f"INET{i:03d}": f"Sector {i % 3}" for i in range(15)})
    monkeypatch.setattr(pipeline.bhavcopy, "load_archive", lambda s, e, progress=None: long)
    monkeypatch.setattr(pipeline.bhavcopy, "equity_names", lambda: {"INET001": "Company One Ltd"})
    monkeypatch.setattr(pipeline.bhavcopy, "load_index_archive", lambda s, e, progress=None: _fake_indices(bench))

    u = uv.resolve_universe(uv.INDIA_MARKET)
    assert (u.name, u.loader, u.point_in_time) == ("NSE ALL", "nse_bhavcopy", True) and u.benchmark is None
    assert uv.index_options(uv.INDIA_MARKET) == ["NSE ALL"]
    data = pipeline.load_data(u, dt.date(2025, 6, 1), dt.date(2026, 11, 27))
    assert len(u.tickers) == 40 and u.symbols["INET001"] == "SINET001" and u.names["INET001"] == "Company One Ltd"
    assert data.set_aside == 1 and data.returns is not None and data.price is not None

    assert (data.benchmark_ticker, data.benchmark_source, data.benchmark_note) == \
        ("NIFTY TOTAL MARKET", "NSE index archive", "")
    a = build_analysis(u, data, dt.date(2026, 5, 1), dt.date(2026, 11, 27))
    assert a.index_name == "NIFTY TOTAL MARKET" and a.uses_index and "NIFTY TOTAL MARKET" in a.verdict.sentence
    assert a.panel["Coverage"].min() >= 95            # each day against the companies listed that day
    assert set(a.sectors["Sector"]) <= {"Sector 0", "Sector 1", "Sector 2"}    # no "Unclassified" sector
    row = a.stocks.set_index("Symbol").loc["SINET000"]
    assert row["Price"] == pytest.approx(long.loc[long["isin"] == "INET000", "close"].iloc[-1])   # actual price


def test_universe_line_for_a_point_in_time_universe(monkeypatch):
    import app
    long, bench = _fake_archive()
    monkeypatch.setattr(uv, "total_market_industries", lambda: {})
    monkeypatch.setattr(pipeline.bhavcopy, "load_archive", lambda s, e, progress=None: long)
    monkeypatch.setattr(pipeline.bhavcopy, "equity_names", lambda: {})
    monkeypatch.setattr(pipeline.bhavcopy, "load_index_archive", lambda s, e, progress=None: _fake_indices(bench))
    u = uv.resolve_universe(uv.INDIA_MARKET)
    a = build_analysis(u, pipeline.load_data(u, dt.date(2025, 6, 1), dt.date(2026, 11, 27)),
                       dt.date(2026, 5, 1), dt.date(2026, 11, 27))
    line = app.universe_line(a)
    assert line.startswith("NSE ALL · 40 stocks traded on 27 Nov 2026") and "40 listed over the history" in line
    assert "industries unavailable" in u.source


def test_store_is_versioned_now_that_it_keeps_etfs():
    assert bc.STORE == "sessions_v2.parquet"


def test_to_matrices_selects_shares_or_a_list():
    idx = pd.bdate_range("2026-01-01", periods=3)
    close = pd.DataFrame({"INE1": [10, 11, 12], "INF1": [5, 5.5, 6], "INF2": [1, 1.1, 1.2]}, index=idx)
    long = _long(close, close.shift(1).fillna(close.iloc[0]))
    assert list(bc.to_matrices(long, shares_only=True).index.columns) == ["INE1"]
    assert list(bc.to_matrices(long, isins=["INF2"]).index.columns) == ["INF2"]
    assert bc.to_matrices(long, isins=["NOPE"]).index.empty


def test_parse_indices_and_index_series():
    raw = (b"Index Name,Index Date,Open Index Value,High Index Value,Low Index Value,Closing Index Value\n"
           b"Nifty Total Market,27-11-2026,1,1,1,13494.00\nNifty 500,27-11-2026,1,1,1,23949.35\n")
    df = bc.parse_indices(raw)
    assert dict(zip(df["index"], df["close"], strict=True)) == {"NIFTY TOTAL MARKET": 13494.0, "NIFTY 500": 23949.35}
    long = df.assign(date=pd.Timestamp("2026-11-27"))
    s = bc.index_series(long, "Nifty Total Market")
    assert s.iloc[0] == 13494.0 and s.index[0] == pd.Timestamp("2026-11-27")
    assert bc.index_series(long, "NIFTY BANK") is None
    with pytest.raises(ValueError):
        bc.parse_indices(b"a,b\n1,2")


def test_index_archive_store(tmp_path, monkeypatch):
    monkeypatch.setenv("VYAPTI_CACHE", str(tmp_path))
    calls = []

    def fake(day, session=None):
        calls.append(day)
        return pd.DataFrame({"index": ["NIFTY TOTAL MARKET"], "close": [100.0 + day.day]})

    start, end = dt.date(2026, 11, 2), dt.date(2026, 11, 6)
    first = bc.load_index_archive(start, end, fetch=fake, today=dt.date(2026, 12, 1))
    assert len(calls) == 5 and len(first) == 5
    calls.clear()
    assert len(bc.load_index_archive(start, end, fetch=fake, today=dt.date(2026, 12, 1))) == 5 and calls == []


def test_whole_market_reference_falls_back_before_total_market_began():
    idx = pd.bdate_range("2021-01-01", periods=600)
    bench = pd.Series(np.linspace(100, 200, 600), index=idx)
    indices = _fake_indices(bench, total_market_from="2022-01-03")
    s, name, note = pipeline._whole_market_reference(indices, dt.date(2023, 1, 2))
    assert name == "NIFTY TOTAL MARKET" and note == ""
    s, name, note = pipeline._whole_market_reference(indices, dt.date(2021, 6, 1))
    assert name == "NIFTY 500" and s.iloc[0] == pytest.approx(200)
    assert "NIFTY TOTAL MARKET began in Jan 2022" in note and "judged against NIFTY 500" in note


def test_etf30_universe_reads_its_isins_from_the_archive(monkeypatch):
    u = uv.resolve_universe(uv.INDIA, uv.ETF_30)
    assert uv.INDIA_INDEX_LIST.index(uv.ETF_30) == uv.INDIA_INDEX_LIST.index("NIFTY 500") - 1
    assert len(u.tickers) == 30 and all(t.startswith("INF") for t in u.tickers)
    assert (u.loader, u.point_in_time, u.unit, u.benchmark) == ("nse_bhavcopy", False, "ETFs", None)
    assert u.symbols["INF109K012R6"] == "NIFTYIETF" and u.names["INF109K012R6"].startswith("ICICI Prudential Nifty 50")

    # Thirty ETFs with the real ISINs; one of them renamed mid-history, one never traded.
    idx = pd.bdate_range(end="2026-11-27", periods=500)
    rng = np.random.default_rng(3)
    close = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.01, (500, 30)), 0)), index=idx, columns=u.tickers)
    close["INF247L01AP3"] = np.nan
    long = _long(close, close.shift(1).fillna(close.iloc[0]))
    renamed = (long["isin"] == "INF109K012R6") & (long["date"] < idx[250])
    long.loc[renamed, "symbol"] = "ICICINIFTY"
    long = pd.concat([long, long[long["isin"] == "INF109K012R6"].assign(isin="INE999Z01011", symbol="SHARE")])
    monkeypatch.setattr(pipeline.bhavcopy, "load_archive", lambda s, e, progress=None: long)
    monkeypatch.setattr(pipeline.bhavcopy, "load_index_archive", lambda *a, **k: pytest.fail("no index needed"))

    data = pipeline.load_data(u, dt.date(2026, 1, 1), dt.date(2026, 11, 27))
    assert data.close.shape[1] == 29 and "INE999Z01011" not in data.close.columns     # its list, nothing else
    assert data.close["INF109K012R6"].first_valid_index() == idx[0]                   # history through the rename
    assert data.missing == ["MON100"] and data.benchmark is None
    a = build_analysis(u, data, dt.date(2026, 6, 1), dt.date(2026, 11, 27))
    assert not a.uses_index and a.index_name == "the equal-weighted ETF 30 basket"
    assert "NIFTYIETF" in set(a.stocks["Symbol"])                                     # today's symbol shown


def test_a_session_needs_ten_trading_unless_the_universe_is_smaller():
    idx = pd.bdate_range("2026-01-01", periods=60)
    rng = np.random.default_rng(4)
    close = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.01, (60, 30)), 0)), index=idx)
    close.iloc[:30, 6:] = np.nan                       # only six of thirty listed for the first half
    p = ind.compute_panel(close)
    assert p.index[0] >= idx[30]                       # six is not enough to read breadth
    small = ind.compute_panel(close.iloc[:, :6])       # a universe of six is read in full
    assert small.index[0] == idx[1]


def test_weekend_sessions_are_asked_for_known_ones_and_recent_ones_only():
    """NSE has traded on weekends (Muhurat, a Budget day, recovery drills): those sessions are read,
    and a weekend is asked for while recent, so a new one is found; old weekends are not asked."""
    days = bc.sessions(dt.date(2025, 1, 27), dt.date(2025, 2, 7), today=dt.date(2026, 12, 1))
    assert dt.date(2025, 2, 1) in days                         # the Budget-day Saturday
    assert dt.date(2025, 2, 2) not in days                     # an ordinary Sunday long past
    assert len(days) == len(bc.weekdays(dt.date(2025, 1, 27), dt.date(2025, 2, 7))) + 1
    recent = bc.sessions(dt.date(2026, 11, 23), dt.date(2026, 12, 1), today=dt.date(2026, 12, 1))
    assert {dt.date(2026, 11, 28), dt.date(2026, 11, 29)} <= set(recent)


def test_the_record_starts_where_its_reference_index_does():
    """A reference index that begins after the oscillators are ready (NIFTY TOTAL MARKET in late
    2021) must not leave sessions in the record with no index move to measure."""
    uni, data = make_market()
    late = data.benchmark.index[80]                       # after the warm-up, within the 90% rule
    data.benchmark = data.benchmark.loc[late:]
    a = build_analysis(uni, data, dt.date(2025, 11, 20), dt.date(2026, 11, 20))
    assert a.panel.index[0] == late and a.price.notna().all()
    assert a.zone_evidence.loc["ALL", "Sessions"] == len(a.panel)


def _rows(isin, symbol, days, close=100.0):
    return pd.DataFrame({"date": days, "symbol": symbol, "isin": isin, "series": "EQ", "close": close,
                         "prev_close": 99.0, "volume": 1})


def test_a_split_brings_a_new_isin_and_the_security_stays_one():
    days = pd.bdate_range("2026-01-01", periods=60)
    long = pd.concat([
        _rows("INE335Y01012", "IRCTC", days[:30]), _rows("INE335Y01020", "IRCTC", days[30:]),
        _rows("INE224E01028", "GATECH", days[:20]), _rows("INE224E01044", "GATECH", days[20:]),
        _rows("INE224E01036", "GATECHDVR", days),                                 # trades beside it throughout
        _rows("INF109KC1N67", "ICICITECH", days[:25]), _rows("INF109KC16I6", "ICICITECH", days[25:]),
        _rows("INF000A01AA1", "REUSED", days[:5]), _rows("INF000B01BB2", "REUSED", days[40:]),   # another fund
    ]).sort_values(["date", "isin"])
    assert bc.one_identity(long) == {"INE335Y01012": "INE335Y01020", "INE224E01028": "INE224E01044",
                                     "INF109KC1N67": "INF109KC16I6"}
    m = bc.to_matrices(long, shares_only=True)
    assert sorted(m.price.columns) == ["INE224E01036", "INE224E01044", "INE335Y01020"]
    assert m.price.notna().all().all()
    # a list keeps the ISIN it names, whether that is the current one or one since superseded
    for named in ("INF109KC16I6", "INF109KC1N67"):
        assert bc.to_matrices(long, isins=[named]).price[named].notna().all()


def test_a_day_nse_refuses_does_not_throw_away_the_days_it_served(tmp_path, monkeypatch):
    monkeypatch.setenv("VYAPTI_CACHE", str(tmp_path))
    bad, calls = dt.date(2026, 9, 9), []

    def fetch(day, session=None):
        calls.append(day)
        if day == bad and len(calls) < 20:
            raise ConnectionError("NSE did not serve 09 Sep 2026 after 3 attempts")
        return bc.parse(udiff_csv([("AAA", "INE000A01011", "EQ", 100 + day.day, 100)]))

    span = dt.date(2026, 9, 1), dt.date(2026, 9, 14)
    with pytest.raises(ConnectionError, match="9 sessions that did arrive are kept"):
        bc.load_archive(*span, fetch=fetch, today=dt.date(2026, 11, 28))
    calls[:] = [None] * 20
    assert bc.load_archive(*span, fetch=fetch, today=dt.date(2026, 11, 28))["date"].nunique() == 10
    assert calls[20:] == [bad]
