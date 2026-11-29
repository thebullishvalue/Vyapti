"""End-to-end: universe + prices -> oscillators, zone reading, evidence, sectors."""

from __future__ import annotations

import datetime
from dataclasses import dataclass

import pandas as pd

from . import bhavcopy, narrative, study
from . import indicators as ind
from .data import WARMUP_CALENDAR_DAYS, MarketData, download_market_data, fetch_benchmark
from .universe import COMMODITIES, CURRENCY, Universe, resolve_universe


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
        s = b.reindex(panel.index.union(b.index)).ffill().reindex(panel.index)
        if s.notna().mean() > 0.9:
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
                                  symbols=universe.symbols),
    )


def load_data(universe: Universe, start_date, end_date, progress=None) -> MarketData:
    """Prices for ``universe`` from ``start_date`` (less the warm-up) to ``end_date``.

    A bhavcopy universe reads NSE's archive (``progress(done, total, fetched)`` follows it) and
    fills in ``universe.tickers``, ``symbols`` and ``names`` from what the sessions contained.
    Every other universe downloads its listed tickers from Yahoo.
    """
    if universe.loader != "nse_bhavcopy":
        return download_market_data(universe.tickers, start_date, end_date, benchmark=universe.benchmark,
                                    invert=universe.invert)
    from_day = start_date - datetime.timedelta(days=WARMUP_CALENDAR_DAYS)
    days = bhavcopy.load_archive(from_day, end_date, progress=progress)
    m = bhavcopy.to_matrices(days)
    if m.index.empty:
        raise RuntimeError("NSE's bhavcopy archive returned no sessions for this period")
    names = bhavcopy.equity_names()
    universe.tickers = list(m.index.columns)
    universe.symbols = m.symbols
    universe.names = {i: names.get(i, "") for i in universe.tickers}
    bench = fetch_benchmark(universe.benchmark, start_date, end_date)
    return MarketData(close=m.index, returns=m.returns, price=m.price, benchmark=bench,
                      benchmark_ticker=universe.benchmark if bench is not None else None, set_aside=m.set_aside)


def run(kind: str, index: str | None, start_date, end_date, years: int = 5) -> Analysis | None:
    """Fetch everything and analyse. Convenience entry point for scripts/CLI."""
    universe = resolve_universe(kind, index)
    data = load_data(universe, history_start(start_date, end_date, years), end_date)
    return build_analysis(universe, data, start_date, end_date)
