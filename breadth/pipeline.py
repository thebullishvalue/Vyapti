"""End-to-end: universe + prices -> oscillators, zone reading, evidence, sectors."""

from __future__ import annotations

import datetime
from dataclasses import dataclass

import pandas as pd

from logger_config import console

from . import bhavcopy, narrative, study
from . import indicators as ind
from .clock import today_ist
from .data import COMPLETE_SHARE, WARMUP_CALENDAR_DAYS, MarketData, download_market_data
from .notices import still_trading
from .universe import COMMODITIES, CURRENCY, ETF_30, INDIA, US, Universe, resolve_universe

#: The names NSE's index archive has carried an index under, oldest first, where they are not simply its
#: name here. The MIDCAP and SMALLCAP 100 were "FREE FLOAT" until March 2018: the same series renamed.
ARCHIVE_INDEX = {
    "NIFTY MIDCAP 100": ("NIFTY FREE FLOAT MIDCAP 100", "NIFTY MIDCAP 100"),
    "NIFTY SMLCAP 100": ("NIFTY FREE FLOAT SMALLCAP 100", "NIFTY SMALLCAP 100"),
    "NIFTY FIN SERVICE": ("NIFTY FINANCIAL SERVICES",),
}
MAX_INDEX_GAP = 5           # sessions an index's last close is carried over days it did not print


@dataclass
class Analysis:
    universe: Universe
    data: MarketData
    panel: pd.DataFrame          # full usable history (the evidence period)
    view: pd.DataFrame           # display window
    price: pd.Series             # index (or equal-weight basket) on panel sessions
    index_name: str              # how the price series is named in sentences
    uses_index: bool             # False when the equal-weight basket stands in for the index
    zone_evidence: pd.DataFrame
    crossing_evidence: pd.DataFrame
    verdict: study.Verdict
    recent: list                 # [(crossing key, sessions ago)]
    reading: list[str]
    watch: list[str]
    oversold_episodes: pd.DataFrame
    sector_osc: dict
    sectors: pd.DataFrame
    stocks: pd.DataFrame
    live: bool = False           # the latest session was still trading when its prices were taken

    @property
    def last(self) -> pd.Series:
        return self.view.iloc[-1]

    @property
    def asof(self) -> pd.Timestamp:
        return self.view.index[-1]

    @property
    def zone(self) -> str:
        return self.last["Zone"]

    @property
    def expects_index(self) -> bool:
        """Whether this universe has an index of its own to be judged against. The commodity and
        currency lists and the ETF 30 have none by design: their basket is the reference."""
        u = self.universe
        return u.point_in_time or (u.kind in (INDIA, US) and u.name != ETF_30)

    @property
    def years(self) -> float:
        return len(self.panel) / 252


def history_start(start_date: datetime.date, end_date: datetime.date, years: int) -> datetime.date:
    """Earliest date the analysis needs (before indicator warm-up)."""
    try:
        back = end_date.replace(year=end_date.year - years)
    except ValueError:  # 29 Feb
        back = end_date.replace(year=end_date.year - years, day=28)
    return min(start_date, back)


def _reference(universe: Universe, data: MarketData, panel: pd.DataFrame) -> tuple[pd.Series, str, bool]:
    b = data.benchmark
    if b is not None and len(b.dropna()):
        # Carried over a short gap only: an index that stopped would otherwise stand still to the end
        # of the record and read as a market that never moved again.
        s = b.dropna().reindex(panel.index.union(b.index)).ffill(limit=MAX_INDEX_GAP).reindex(panel.index)
        if s.notna().mean() > 0.9 and pd.notna(s.iloc[-1]):
            return s, universe.benchmark_name or universe.name, True
    if universe.kind == COMMODITIES:
        name = "the equal-weighted commodity basket"
    elif universe.kind == CURRENCY:
        name = "the equal-weighted currency basket (vs USD)"
    else:
        name = f"the equal-weighted {universe.name} basket"
    return panel["EW_Index"], name, False


def build_analysis(universe: Universe, data: MarketData, start_date, end_date, progress=None) -> Analysis | None:
    """The whole reading from one universe's prices.

    ``progress(pct, key)``, when given, is called as each stage starts (the app's progress card
    and run log listen to it); the engine itself stays free of any UI.
    """
    say = progress or (lambda pct, key: None)
    say(70, "computing the oscillators")
    panel = ind.compute_panel(data.close, returns=data.returns)
    if panel.empty:
        return None
    ready = panel["AD_Line_MA50"].first_valid_index()
    if ready is None:
        return None
    hist = panel.loc[ready:pd.Timestamp(end_date)]
    view = ind.window(hist, start_date, end_date)
    if view.empty:
        return None

    say(90, "measuring the record")
    price, name, uses_index = _reference(universe, data, hist)
    if uses_index and price.first_valid_index() > hist.index[0]:
        # The record starts where its reference does: sessions before the index's first close
        # would count in every zone's share and episodes with no index move to measure.
        hist = hist.loc[price.first_valid_index():]
        price = price.loc[hist.index[0]:]
        view = ind.window(hist, start_date, end_date)
        if view.empty:
            return None
    zev = study.zone_evidence(hist, price)
    cev = study.crossing_evidence(hist, price)
    recent = study.recent_crossings(hist)
    say(95, "reading the sectors")
    sector_osc = ind.sector_oscillators(data.close, universe.sectors, returns=data.returns)

    return Analysis(
        universe=universe, data=data, panel=hist, view=view, price=price, index_name=name, uses_index=uses_index,
        zone_evidence=zev, crossing_evidence=cev,
        verdict=study.verdict(zev, view["Zone"].iloc[-1], name, hist.index[0]),
        recent=recent, reading=narrative.reading(view, hist, zev, recent, universe.unit),
        watch=narrative.watch(view, cev, zev.loc["ALL"], name),
        oversold_episodes=study.episodes(hist, "OVERSOLD", price),
        sector_osc=sector_osc, sectors=ind.sector_snapshot(sector_osc, view.index[-1]),
        stocks=ind.stock_snapshot(data.close, view.index[-1], universe.names, universe.sectors, prices=data.price,
                                  symbols=universe.symbols, returns=data.returns),
        live=still_trading(universe, view.index[-1]),
    )


def load_data(universe: Universe, start_date, end_date, progress=None, download=None) -> MarketData:
    """Prices for ``universe`` from ``start_date`` (less the warm-up) to ``end_date``.

    Everything Indian is read from NSE's own archives (``progress(stage, done, total, fetched)``
    follows them, ``stage`` being "equities" or "indices"): the whole market, the ETF 30, and the
    NIFTY indexes, whose latest session comes from Yahoo until NSE has published it. The whole
    market fills in ``universe.tickers``, ``symbols`` and ``names`` from what the sessions contained,
    and is judged against NIFTY TOTAL MARKET, or NIFTY 500 when the record reaches back before that
    index began. Every other universe downloads its tickers from Yahoo (``download``, with
    ``download_market_data``'s signature: the app passes its cached copy), as does a NIFTY index
    when NSE cannot be reached.
    """
    download = download or download_market_data
    if universe.loader == "nse_bhavcopy" and universe.kind == INDIA and universe.name != ETF_30:
        try:
            return _nifty_index(universe, start_date, end_date, progress, download)
        except (OSError, RuntimeError) as e:           # NSE unreachable, or it served nothing usable
            universe.loader = "yahoo"
            why = str(e)
    else:
        why = ""
    if universe.loader != "nse_bhavcopy":
        data = download(universe.tickers, start_date, end_date, benchmark=universe.benchmark,
                        invert=universe.invert)
        if data.benchmark_ticker:
            data.benchmark_source = f"Yahoo Finance · {data.benchmark_ticker}"
        if why:
            data.notes = [("Read from Yahoo", "NSE's archive could not be read, so prices come from Yahoo Finance "
                                              "this time.")]
            console.event("source", "failed", "NSE archive", why=why, instead="Yahoo Finance")
        return data
    from_day = start_date - datetime.timedelta(days=WARMUP_CALENDAR_DAYS)
    stage = (lambda name: (lambda done, total, fetched: progress(name, done, total, fetched))) if progress \
        else (lambda name: None)
    days = bhavcopy.load_archive(from_day, end_date, progress=stage("equities"))
    whole_market = universe.point_in_time
    m = bhavcopy.to_matrices(days, isins=None if whole_market else universe.tickers, shares_only=whole_market)
    if m.index.empty:
        raise RuntimeError("NSE's bhavcopy archive returned no sessions for this period")
    if not whole_market:
        # A fixed list (the ETF 30): its own names and today's symbols; no index of its own, so the
        # record is measured on its equal-weighted basket.
        return MarketData(close=m.index, returns=m.returns, price=m.price, set_aside=m.set_aside,
                          missing=[universe.symbols.get(i, i) for i in universe.tickers if i not in m.index.columns])
    names = bhavcopy.equity_names()
    universe.tickers = list(m.index.columns)
    universe.symbols = m.symbols
    universe.names = {i: names.get(i, "") for i in universe.tickers}
    indices = bhavcopy.load_index_archive(from_day, end_date, progress=stage("indices"))
    bench, name, note = _whole_market_reference(indices, start_date)
    universe.benchmark_name = name
    return MarketData(close=m.index, returns=m.returns, price=m.price, benchmark=bench,
                      benchmark_ticker=name if bench is not None else None, set_aside=m.set_aside,
                      benchmark_source="NSE index archive" if bench is not None else "", benchmark_note=note)


def _nifty_index(universe: Universe, start_date, end_date, progress, download) -> MarketData:
    """A NIFTY index's constituents and level from NSE's archives, in the index's own tickers.

    Each stock counts against the exchange's own previous close, as NSE's published advances and
    declines do, so an ex-dividend day counts as the move it was on the screen.
    """
    from_day = start_date - datetime.timedelta(days=WARMUP_CALENDAR_DAYS)
    stage = (lambda name: (lambda done, total, fetched: progress(name, done, total, fetched))) if progress \
        else (lambda name: None)
    days = bhavcopy.load_archive(from_day, end_date, progress=stage("equities"))
    if not len(days):
        raise RuntimeError("no sessions for this period")
    isins = dict(universe.isins)
    unknown = [t for t in universe.tickers if t not in isins]
    if unknown:                                         # a list without ISINs (Wikipedia, the built-in one)
        latest = days.drop_duplicates("isin", keep="last")
        by_symbol = dict(zip(latest["symbol"].astype(str), latest["isin"].astype(str), strict=True))
        isins.update({t: by_symbol[s] for t in unknown if (s := t.removesuffix(".NS")) in by_symbol})
    m = bhavcopy.to_matrices(days, isins=list(isins.values()))
    if m.index.empty:
        raise RuntimeError("none of the constituents is in the archive")
    ticker = {i: t for t, i in isins.items()}
    indices = bhavcopy.load_index_archive(from_day, end_date, progress=stage("indices"))
    parts = [x for x in (bhavcopy.index_series(indices, n) for n in ARCHIVE_INDEX.get(universe.name, (universe.name,)))
             if x is not None]
    level = pd.concat(parts) if parts else None
    if level is not None:
        level = level[~level.index.duplicated(keep="last")].sort_index()
    data = MarketData(
        close=m.index.rename(columns=ticker), returns=m.returns.rename(columns=ticker),
        price=m.price.rename(columns=ticker), set_aside=m.set_aside, benchmark=level,
        benchmark_ticker=universe.name if level is not None else None,
        benchmark_source="NSE index archive" if level is not None else "")
    data.missing = [t for t in universe.tickers if t not in data.close.columns]
    try:
        _add_unpublished(universe, data, end_date, download)
    except Exception as e:                              # best effort: the published sessions stand on their own
        console.event("source", "skipped", "sessions NSE has not published", why=f"{type(e).__name__}: {e}",
                      instead="the published ones")
    return data


def _add_unpublished(universe: Universe, data: MarketData, end_date, download, today=None) -> None:
    """Sessions after NSE's last file (it is published in the evening), from Yahoo, marked provisional.

    The first is measured against NSE's last close. A session Yahoo has fewer than ``COMPLETE_SHARE`` of
    the constituents for is held back instead, and one on which most did not move is not a session:
    Yahoo repeats the last prices on some exchange holidays.
    """
    today = today or today_ist()
    last = data.close.index[-1]
    until = min(end_date, today)
    if until < today - datetime.timedelta(days=bhavcopy.HOLIDAY_AFTER_DAYS) or not bhavcopy.weekdays(
            last.date() + datetime.timedelta(days=1), until):
        return
    # ``download`` starts its warm-up before the date it is given; this needs only the last few days.
    recent = download(list(data.close.columns), last.date() + datetime.timedelta(days=WARMUP_CALENDAR_DAYS - 7),
                      until, benchmark=universe.benchmark, invert=[])
    usual = int(data.returns.iloc[-20:].notna().sum(axis=1).median())
    held = {day: (n, u) for day, n, u in recent.held_back}
    prev = data.price.ffill(limit=2).iloc[-1]
    level = data.close.ffill(limit=2).iloc[-1]
    for day in recent.close.index[recent.close.index > last].union(pd.DatetimeIndex(list(held))):
        if day <= last:
            continue
        now = recent.close.loc[day].reindex(data.close.columns) if day in recent.close.index else None
        if now is None or now.notna().sum() < COMPLETE_SHARE * usual:
            data.held_back.append((day, held[day][0] if now is None else int(now.notna().sum()), usual))
            break                                       # a later session would be measured across the gap
        r = now / prev - 1
        r = r.mask(r.abs() > bhavcopy.ACTION_MOVE)
        if (r == 0).sum() > 0.5 * r.notna().sum():
            continue
        level = (level * (1 + r)).where(r.notna(), level)
        for name, row in (("close", level.where(r.notna())), ("returns", r), ("price", now)):
            frame = getattr(data, name)
            frame.loc[day] = row
        prev = now.where(now.notna(), prev)
        data.provisional.append(day)
        if data.benchmark is not None and recent.benchmark is not None and day in recent.benchmark.index:
            data.benchmark.loc[day] = float(recent.benchmark.loc[day])


def _whole_market_reference(indices: pd.DataFrame, start_date) -> tuple[pd.Series | None, str, str]:
    """NIFTY TOTAL MARKET when its history covers the record, else NIFTY 500, with the reason."""
    tm = bhavcopy.index_series(indices, bhavcopy.WHOLE_MARKET_INDEX)
    if tm is not None and tm.index[0] <= pd.Timestamp(start_date):
        return tm, bhavcopy.WHOLE_MARKET_INDEX, ""
    fallback = bhavcopy.index_series(indices, bhavcopy.REFERENCE_FALLBACK)
    began = f"began in {tm.index[0]:%b %Y}" if tm is not None else "is not in NSE's index files"
    note = (f"NIFTY TOTAL MARKET {began}, after this record starts ({pd.Timestamp(start_date):%b %Y}), so the "
            f"record is judged against {bhavcopy.REFERENCE_FALLBACK}.")
    return fallback, bhavcopy.REFERENCE_FALLBACK, note


def run(kind: str, index: str | None, start_date, end_date, years: int = 5) -> Analysis | None:
    """Fetch everything and analyse. Convenience entry point for scripts/CLI."""
    universe = resolve_universe(kind, index)
    data = load_data(universe, history_start(start_date, end_date, years), end_date)
    return build_analysis(universe, data, start_date, end_date)
