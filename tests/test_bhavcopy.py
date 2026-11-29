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
    ("GOLDETF", "INF000D01011", "EQ", 60, 59),    # ETF under an INF ISIN: dropped
    ("AAA-RE1", "INE000E01011", "EQ", 2, 3),      # rights entitlement: dropped
    ("GSEC", "IN0020230010", "GS", 99, 98),       # government security: dropped
    ("ZERO", "INE000F01011", "EQ", 0, 10),        # no close: dropped
]


@pytest.mark.parametrize("raw", [udiff_csv(ROWS), legacy_zip(ROWS)])
def test_parse_keeps_main_board_equities_in_both_layouts(raw):
    df = bc.parse(raw)
    assert list(df.columns) == bc.COLUMNS
    assert sorted(df["symbol"]) == ["AAA", "BBB"]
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
    assert len(df) == 2 and "BhavCopy_NSE_CM" in sess.urls[0] and "cm01AUG2024bhav" in sess.urls[1]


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
        if day in (holiday, unpublished):
            return None
        return bc.parse(udiff_csv([("AAA", "INE000A01011", "EQ", 100 + day.day, 100)]))

    start, end, today = dt.date(2026, 9, 28), unpublished, dt.date(2026, 11, 28)
    first = bc.load_archive(start, end, fetch=fake, today=today, workers=2)
    assert len(calls) == len(bc.weekdays(start, end))
    assert first["date"].nunique() == len(calls) - 2
    calls.clear()
    second = bc.load_archive(start, end, fetch=fake, today=today)
    assert calls == [unpublished]                      # the holiday is remembered; the recent gap is asked again
    assert len(second) == len(first)
    assert bc.load_archive(dt.date(2026, 10, 5), dt.date(2026, 10, 9), fetch=fake, today=today)["date"].nunique() == 5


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
    s = bc.summary(_long(close, close.shift(1).fillna(close.iloc[0])))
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
    monkeypatch.setattr(pipeline, "fetch_benchmark", lambda t, s, e: bench)

    u = uv.resolve_universe(uv.INDIA_MARKET)
    assert (u.name, u.loader, u.point_in_time, u.benchmark_name) == ("NSE ALL", "nse_bhavcopy", True, "NIFTY 500")
    assert uv.index_options(uv.INDIA_MARKET) == ["NSE ALL"]
    data = pipeline.load_data(u, dt.date(2025, 6, 1), dt.date(2026, 11, 27))
    assert len(u.tickers) == 40 and u.symbols["INET001"] == "SINET001" and u.names["INET001"] == "Company One Ltd"
    assert data.set_aside == 1 and data.returns is not None and data.price is not None

    a = build_analysis(u, data, dt.date(2026, 5, 1), dt.date(2026, 11, 27))
    assert a.index_name == "NIFTY 500" and a.uses_index and "NIFTY 500" in a.verdict.sentence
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
    monkeypatch.setattr(pipeline, "fetch_benchmark", lambda t, s, e: bench)
    u = uv.resolve_universe(uv.INDIA_MARKET)
    a = build_analysis(u, pipeline.load_data(u, dt.date(2025, 6, 1), dt.date(2026, 11, 27)),
                       dt.date(2026, 5, 1), dt.date(2026, 11, 27))
    line = app.universe_line(a)
    assert line.startswith("NSE ALL · 40 stocks traded on 27 Nov 2026") and "40 listed over the history" in line
    assert "industries unavailable" in u.source
