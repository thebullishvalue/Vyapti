"""Universe definitions and constituent resolution (tickers, sectors, names, benchmark)."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import requests

from logger_config import console

INDIA = "India Indexes"
US = "US Indexes"
COMMODITIES = "Commodities"
CURRENCY = "Currency (vs USD)"
INDIA_MARKET = "India Market"
#: In the rail's order; the first is the default the app opens on.
UNIVERSE_KINDS = [INDIA_MARKET, INDIA, US, COMMODITIES, CURRENCY]

#: Every company on NSE's main board, read session by session from the exchange's bhavcopy
#: archive (breadth/bhavcopy.py): point-in-time, delisted companies included.
NSE_ALL = "NSE ALL"
#: Industries for the whole-market universe: NIFTY Total Market is the broadest NSE index that
#: publishes one per constituent (~750 companies); the rest of the market has no free label.
TOTAL_MARKET_URL = "https://www.niftyindices.com/IndexConstituent/ind_niftytotalmarket_list.csv"

ETF_30 = "ETF 30"
INDIA_INDEX_LIST = [
    "NIFTY 50", "NIFTY NEXT 50", "NIFTY 100", "NIFTY 200", ETF_30, "NIFTY 500",
    "NIFTY MIDCAP 50", "NIFTY MIDCAP 100", "NIFTY SMLCAP 100", "NIFTY BANK",
    "NIFTY AUTO", "NIFTY FIN SERVICE", "NIFTY FMCG", "NIFTY IT",
    "NIFTY MEDIA", "NIFTY METAL", "NIFTY PHARMA",
]
US_INDEX_LIST = ["S&P 500", "DOW JONES", "NASDAQ 100"]

#: The ETF 30: thirty NSE-listed ETFs, from the portfolio sheet in thebullishvalue/Samhita
#: ("Summary Report.xlsx": ASSET NAME and SYMBOL only). ISIN → (symbol today, name, group).
#: Keyed by ISIN because twelve of the thirty have changed symbol (ICICINIFTY is NIFTYIETF,
#: KOTAKMNC is MNC…): read by ISIN from NSE's bhavcopy archive, each keeps its whole history,
#: where Yahoo starts a renamed ETF on its new symbol's first day. The groups are what the ETF
#: tracks; a group of fewer than five reads in the breadth but forms no sector of its own. There is
#: no published index of these thirty, so the record is measured on their equal-weighted basket.
ETF_30_META = {
    "INF109K012R6": ("NIFTYIETF", "ICICI Prudential Nifty 50 ETF", "Broad Market"),
    "INF247L01BU1": ("MONIFTY500", "Motilal Oswal Nifty 500 ETF", "Broad Market"),
    "INF109KC11W8": ("MIDCAPIETF", "ICICI Prudential Nifty Midcap 150 ETF", "Broad Market"),
    "INF247L01CH6": ("MOSMALL250", "Motilal Oswal Nifty Smallcap 250", "Broad Market"),
    "INF109KC17L8": ("FINIETF", "ICICI Prudential Nifty Financial Serv. Ex-Bank ETF", "Financials"),
    "INF109KC10S8": ("PSUBNKIETF", "ICICI Prudential Nifty PSU Bank ETF", "Financials"),
    "INF109KC18U7": ("PVTBANIETF", "ICICI Prudential Nifty Private Bank ETF", "Financials"),
    "INF754K01TX4": ("ECAPINSURE", "Edelweiss BSE Capital Markets & Insurance ETF", "Financials"),
    "INF109KC10V2": ("AUTOIETF", "ICICI Prudential Nifty Auto ETF", "Sectors"),
    "INF109KC19V3": ("FMCGIETF", "ICICI Prudential Nifty FMCG ETF", "Sectors"),
    "INF109KC1Q72": ("HEALTHIETF", "ICICI Prudential Nifty Healthcare ETF", "Sectors"),
    "INF109KC16I6": ("ITIETF", "ICICI Prudential Nifty IT ETF", "Sectors"),
    "INF109KC19W1": ("METALIETF", "ICICI Prudential Nifty Metal ETF", "Sectors"),
    "INF109KC18W3": ("OILIETF", "ICICI Prudential Nifty Oil & Gas ETF", "Sectors"),
    "INF247L01CI4": ("MOREALTY", "Motilal Oswal Nifty Realty ETF", "Sectors"),
    "INF174KA1XV0": ("CHEMICAL", "Kotak Nifty Chemicals ETF", "Sectors"),
    "INF666M01LM6": ("GROWWPOWER", "Groww BSE Power ETF", "Sectors"),
    "INF109KC19O8": ("COMMOIETF", "ICICI Prudential Nifty Commodities ETF", "Themes"),
    "INF109KC1V42": ("CONSUMIETF", "ICICI Prudential Nifty Consumption ETF", "Themes"),
    "INF457M01133": ("CPSEETF", "CPSE ETF", "Themes"),
    "INF769K01LQ3": ("EVINDIA", "Mirae Asset Nifty EV and New Age Automotive ETF", "Themes"),
    "INF109KC16E5": ("INFRAIETF", "ICICI Prudential Nifty Infrastructure ETF", "Themes"),
    "INF769K01IB1": ("MAKEINDIA", "Mirae Asset Nifty India Manufacturing ETF", "Themes"),
    "INF174KA1JF2": ("MNC", "Kotak Nifty MNC ETF", "Themes"),
    "INF247L01DJ0": ("MODEFENCE", "Motilal Oswal Nifty India Defence ETF", "Themes"),
    "INF277KA1364": ("TNIDETF", "Tata Nifty India Digital ETF", "Themes"),
    "INF109KC1NT3": ("GOLDIETF", "ICICI Prudential Gold ETF", "Precious Metals"),
    "INF109KC1Y56": ("SILVERIETF", "ICICI Prudential Silver ETF", "Precious Metals"),
    "INF769K01HP3": ("MASPTOP50", "Mirae Asset S&P 500 Top 50 ETF", "International"),
    "INF247L01AP3": ("MON100", "Motilal Oswal NASDAQ 100 ETF", "International"),
}

NSE_BASE_URL = "https://www.niftyindices.com/IndexConstituent/"
INDEX_URL_MAP = {
    "NIFTY 50": "ind_nifty50list.csv",
    "NIFTY NEXT 50": "ind_niftynext50list.csv",
    "NIFTY 100": "ind_nifty100list.csv",
    "NIFTY 200": "ind_nifty200list.csv",
    "NIFTY 500": "ind_nifty500list.csv",
    "NIFTY MIDCAP 50": "ind_niftymidcap50list.csv",
    "NIFTY MIDCAP 100": "ind_niftymidcap100list.csv",
    "NIFTY SMLCAP 100": "ind_niftysmallcap100list.csv",
    "NIFTY BANK": "ind_niftybanklist.csv",
    "NIFTY AUTO": "ind_niftyautolist.csv",
    "NIFTY FIN SERVICE": "ind_niftyfinancelist.csv",
    "NIFTY FMCG": "ind_niftyfmcglist.csv",
    "NIFTY IT": "ind_niftyitlist.csv",
    "NIFTY MEDIA": "ind_niftymedialist.csv",
    "NIFTY METAL": "ind_niftymetallist.csv",
    "NIFTY PHARMA": "ind_niftypharmalist.csv",
}
INDEX_URL_MAP = {k: NSE_BASE_URL + v for k, v in INDEX_URL_MAP.items()}

INDIA_INDEX_WIKI_MAP = {
    "NIFTY 50": "https://en.wikipedia.org/wiki/NIFTY_50",
    "NIFTY NEXT 50": "https://en.wikipedia.org/wiki/NIFTY_Next_50",
    "NIFTY 500": "https://en.wikipedia.org/wiki/NIFTY_500",
}

# Candidate pages in priority order (Wikipedia moved the Dow and Nasdaq-100
# component tables to dedicated list articles; the old pages are kept as backups).
US_INDEX_WIKI_MAP = {
    "S&P 500": ["https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"],
    "DOW JONES": [
        "https://en.wikipedia.org/wiki/List_of_Dow_Jones_Industrial_Average_companies",
        "https://en.wikipedia.org/wiki/Dow_Jones_Industrial_Average",
    ],
    "NASDAQ 100": [
        "https://en.wikipedia.org/wiki/List_of_NASDAQ-100_companies",
        "https://en.wikipedia.org/wiki/Nasdaq-100",
    ],
}
US_INDEX_SIZE_BOUNDS = {"S&P 500": (480, 520), "DOW JONES": (28, 32), "NASDAQ 100": (95, 110)}

# Yahoo Finance tickers for each index level (verified Nov 2026). The NIFTY indexes take their
# level from NSE's index archive (pipeline.ARCHIVE_INDEX); their ticker here serves a session NSE
# has not published yet, and the fallback when NSE cannot be reached. NIFTY MIDCAP 100, SMLCAP 100
# and MEDIA have no usable Yahoo history. A missing benchmark gives way to the equal-weight basket.
BENCHMARKS = {
    "NIFTY 50": "^NSEI", "NIFTY NEXT 50": "^NSMIDCP", "NIFTY 100": "^CNX100",
    "NIFTY 200": "^CNX200", "NIFTY 500": "^CRSLDX", "NIFTY MIDCAP 50": "^NSEMDCP50",
    "NIFTY BANK": "^NSEBANK", "NIFTY AUTO": "^CNXAUTO", "NIFTY FIN SERVICE": "NIFTY_FIN_SERVICE.NS",
    "NIFTY FMCG": "^CNXFMCG", "NIFTY IT": "^CNXIT",
    "NIFTY METAL": "^CNXMETAL", "NIFTY PHARMA": "^CNXPHARMA",
    "S&P 500": "^GSPC", "DOW JONES": "^DJI", "NASDAQ 100": "^NDX",
}

# Dow Jones Industrial Average components (synced with Wikipedia, Nov 2026).
DOW_JONES_TICKERS = [
    "AAPL", "AMGN", "AMZN", "AXP", "BA", "CAT", "CRM", "CSCO", "CVX", "DIS",
    "GS", "HD", "HON", "IBM", "JNJ", "JPM", "KO", "MCD", "MMM", "MRK",
    "MSFT", "NKE", "NVDA", "PG", "SHW", "TRV", "UNH", "V", "GOOGL", "WMT",
]

# Large-cap NSE names used only when both NSE and Wikipedia are unreachable.
FALLBACK_TICKERS = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "BHARTIARTL.NS", "INFY.NS",
    "ITC.NS", "SBIN.NS", "LT.NS", "BAJFINANCE.NS", "KOTAKBANK.NS", "HINDUNILVR.NS",
    "AXISBANK.NS", "MARUTI.NS", "SUNPHARMA.NS", "ULTRACEMCO.NS", "M&M.NS",
    "ADANIENT.NS", "ADANIPORTS.NS", "ASIANPAINT.NS", "BAJAJ-AUTO.NS", "BAJAJFINSV.NS",
    "NTPC.NS", "ONGC.NS", "POWERGRID.NS", "TITAN.NS",
]

# ticker -> (name, group)
COMMODITIES_META = {
    "GC=F": ("Gold", "Precious Metals"), "SI=F": ("Silver", "Precious Metals"),
    "PL=F": ("Platinum", "Precious Metals"), "PA=F": ("Palladium", "Precious Metals"),
    "HG=F": ("Copper", "Industrial Metals"),
    "CL=F": ("Crude Oil WTI", "Energy"), "BZ=F": ("Brent Crude", "Energy"),
    "NG=F": ("Natural Gas", "Energy"), "RB=F": ("Gasoline RBOB", "Energy"), "HO=F": ("Heating Oil", "Energy"),
    "ZC=F": ("Corn", "Grains & Oilseeds"), "ZW=F": ("Wheat", "Grains & Oilseeds"),
    "ZS=F": ("Soybeans", "Grains & Oilseeds"), "ZM=F": ("Soybean Meal", "Grains & Oilseeds"),
    "ZL=F": ("Soybean Oil", "Grains & Oilseeds"),
    "CT=F": ("Cotton", "Softs"), "KC=F": ("Coffee", "Softs"), "SB=F": ("Sugar", "Softs"),
    "CC=F": ("Cocoa", "Softs"), "OJ=F": ("Orange Juice", "Softs"), "LBR=F": ("Lumber", "Softs"),
    "LE=F": ("Live Cattle", "Livestock"), "HE=F": ("Lean Hogs", "Livestock"), "GF=F": ("Feeder Cattle", "Livestock"),
}

# Currency breadth is measured against the US dollar: every pair is oriented as
# the foreign currency priced in USD, so an advance always means that currency
# strengthened versus USD. USDxxx quotes are inverted after download. Crosses
# (EUR/GBP etc.) are excluded because their direction has no common reference.
# ticker -> (display name, group, invert)
CURRENCY_META = {
    "EURUSD=X": ("EUR", "G10", False), "GBPUSD=X": ("GBP", "G10", False),
    "AUDUSD=X": ("AUD", "G10", False), "NZDUSD=X": ("NZD", "G10", False),
    "USDJPY=X": ("JPY", "G10", True), "USDCHF=X": ("CHF", "G10", True),
    "USDCAD=X": ("CAD", "G10", True),
    "USDINR=X": ("INR", "Asia", True), "USDSGD=X": ("SGD", "Asia", True),
    "USDHKD=X": ("HKD", "Asia", True), "USDCNY=X": ("CNY", "Asia", True),
    "USDKRW=X": ("KRW", "Asia", True),
    "USDZAR=X": ("ZAR", "EM ex-Asia", True), "USDMXN=X": ("MXN", "EM ex-Asia", True),
    "USDTRY=X": ("TRY", "EM ex-Asia", True), "USDBRL=X": ("BRL", "EM ex-Asia", True),
}

HTTP_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
HTTP_TIMEOUT = 15

SYMBOL_COLS = ("Symbol", "Ticker", "Ticker symbol")
SECTOR_COLS = ("Industry", "Sector", "GICS Sector", "ICB Industry")
ISIN_COLS = ("ISIN Code", "ISIN")
NAME_COLS = ("Company Name", "Company name", "Company", "Security")


class ConstituentFetchError(RuntimeError):
    """Raised when a constituent list cannot be obtained from any live source."""


@dataclass
class Universe:
    kind: str
    name: str
    tickers: list[str]
    sectors: dict[str, str] = field(default_factory=dict)
    names: dict[str, str] = field(default_factory=dict)
    benchmark: str | None = None
    invert: list[str] = field(default_factory=list)
    source: str = ""
    is_fallback: bool = False
    loader: str = "yahoo"                     # "yahoo" (per ticker) or "nse_bhavcopy" (the exchange's daily files)
    point_in_time: bool = False               # each session counts the members of that day, delisted ones included
    benchmark_name: str | None = None         # what the benchmark is called, when it is not the universe itself
    symbols: dict[str, str] = field(default_factory=dict)   # column → the symbol a reader knows it by
    isins: dict[str, str] = field(default_factory=dict)     # ticker → ISIN, where the list gives one
    unit_name: str | None = None              # what one constituent is called, when not "Stocks"/"Assets"

    @property
    def unit(self) -> str:
        if self.unit_name:
            return self.unit_name
        return "Stocks" if self.kind in (INDIA, US, INDIA_MARKET) else "Assets"

    @property
    def units(self) -> str:
        """The unit inside a sentence: "stocks", "assets", and "ETFs", which had come out as "etfs"."""
        return self.unit if self.unit == "ETFs" else self.unit.lower()


def index_options(kind: str) -> list[str]:
    if kind == INDIA:
        return INDIA_INDEX_LIST
    if kind == US:
        return US_INDEX_LIST
    if kind == INDIA_MARKET:
        return [NSE_ALL]
    return [kind]


# ══════════════════════════════════════════════════════════════════════════════
# TABLE PARSING
# ══════════════════════════════════════════════════════════════════════════════

def _clean_header(c) -> str:
    return re.sub(r"\[.*?\]", "", str(c)).strip()


def _clean_symbol(v) -> str | None:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    s = str(v).strip()
    return s if s and s.lower() != "nan" and len(s) <= 20 else None


def _first_col(df: pd.DataFrame, candidates) -> str | None:
    for c in candidates:
        if c in df.columns:
            return c
    return None


def normalize_constituent_table(tbl: pd.DataFrame) -> pd.DataFrame | None:
    """Map a scraped table to columns ``symbol, sector, name``; None if no symbol column."""
    if len(tbl) and all(isinstance(c, int) for c in tbl.columns):
        # Rendered without <th>: promote first row to headers.
        tbl = tbl.iloc[1:].set_axis(tbl.iloc[0].astype(str), axis=1)
    tbl = tbl.rename(columns=_clean_header)
    tbl = tbl.loc[:, ~tbl.columns.duplicated()]
    sym = _first_col(tbl, SYMBOL_COLS)
    if sym is None:
        return None
    sec = _first_col(tbl, SECTOR_COLS)
    nam = _first_col(tbl, NAME_COLS)
    isi = _first_col(tbl, ISIN_COLS)
    out = pd.DataFrame({
        "symbol": tbl[sym].map(_clean_symbol),
        "sector": tbl[sec].astype(str).str.strip() if sec else "Unclassified",
        "name": tbl[nam].astype(str).str.strip() if nam else "",
        "isin": tbl[isi].astype(str).str.strip() if isi else "",
    })
    out = out.dropna(subset=["symbol"]).drop_duplicates("symbol")
    out = out[~out["symbol"].str.upper().str.startswith("DUMMY")]  # NSE placeholder rows
    return out.reset_index(drop=True)


def _read_html_tables(url: str) -> list[pd.DataFrame]:
    response = requests.get(url, headers=HTTP_HEADERS, timeout=HTTP_TIMEOUT)
    response.raise_for_status()
    return pd.read_html(io.StringIO(response.text))


def _wiki_constituents(url: str, lo: int, hi: int) -> pd.DataFrame | None:
    for tbl in _read_html_tables(url):
        norm = normalize_constituent_table(tbl)
        if norm is not None and lo <= len(norm) <= hi:
            return norm
    return None


def _to_universe(kind, name, table: pd.DataFrame, suffix: str, source: str, transform=None) -> Universe:
    syms = [transform(s) if transform else s for s in table["symbol"]]
    tickers = [s + suffix for s in syms]
    return Universe(
        kind=kind, name=name, tickers=tickers,
        sectors=dict(zip(tickers, table["sector"], strict=True)),
        names=dict(zip(tickers, table["name"], strict=True)),
        benchmark=BENCHMARKS.get(name), source=source,
        isins={t: i for t, i in zip(tickers, table["isin"], strict=True) if i.startswith("INE")},
        loader="nse_bhavcopy" if kind == INDIA else "yahoo",
    )


# ══════════════════════════════════════════════════════════════════════════════
# RESOLVERS
# ══════════════════════════════════════════════════════════════════════════════

def fetch_nse_constituents(index: str) -> pd.DataFrame:
    response = requests.get(INDEX_URL_MAP[index], headers=HTTP_HEADERS, timeout=HTTP_TIMEOUT)
    response.raise_for_status()
    norm = normalize_constituent_table(pd.read_csv(io.StringIO(response.text)))
    if norm is None or norm.empty:
        raise ConstituentFetchError(f"NSE CSV for {index} has no usable 'Symbol' column")
    return norm


def fetch_india_wiki_constituents(index: str) -> pd.DataFrame | None:
    """Wikipedia fallback. Only indexes with a faithful Wikipedia table are supported."""
    if index == "NIFTY 100":
        n50 = _wiki_constituents(INDIA_INDEX_WIKI_MAP["NIFTY 50"], 45, 55)
        nn50 = _wiki_constituents(INDIA_INDEX_WIKI_MAP["NIFTY NEXT 50"], 45, 55)
        if n50 is None or nn50 is None:
            return None
        return pd.concat([n50, nn50]).drop_duplicates("symbol").reset_index(drop=True)
    url = INDIA_INDEX_WIKI_MAP.get(index)
    if not url:
        return None
    lo, hi = {"NIFTY 50": (45, 55), "NIFTY NEXT 50": (45, 55), "NIFTY 500": (450, 520)}[index]
    return _wiki_constituents(url, lo, hi)


def get_etf30_universe() -> Universe:
    isins = list(ETF_30_META)
    return Universe(
        kind=INDIA, name=ETF_30, tickers=isins,
        sectors={i: g for i, (_, _, g) in ETF_30_META.items()},
        names={i: n for i, (_, n, _) in ETF_30_META.items()},
        symbols={i: sym for i, (sym, _, _) in ETF_30_META.items()},
        loader="nse_bhavcopy", unit_name="ETFs",
        source=f"{len(isins)} ETFs from the Samhita portfolio sheet, priced from NSE's daily files and followed "
               f"through changes of symbol",
    )


def get_india_universe(index: str) -> Universe:
    if index == ETF_30:
        return get_etf30_universe()
    if index not in INDEX_URL_MAP:
        raise ValueError(f"Unknown India index: {index}")
    try:
        table = fetch_nse_constituents(index)
        return _to_universe(INDIA, index, table, ".NS", f"NSE index file ({len(table)} constituents)")
    except Exception as e:
        console.event("source", "failed", "index members", index=index, why=_why(e), instead="Wikipedia's list")
    try:
        table = fetch_india_wiki_constituents(index)
        if table is not None:
            return _to_universe(INDIA, index, table, ".NS",
                                f"Wikipedia, NSE unreachable ({len(table)} constituents)")
    except Exception as e:
        console.event("source", "failed", "index members", index=index, why=_why(e), instead="the built-in list")
    return Universe(
        kind=INDIA, name=index, tickers=list(FALLBACK_TICKERS), benchmark=BENCHMARKS.get(index),
        loader="nse_bhavcopy",
        source=f"a built-in list of {len(FALLBACK_TICKERS)} large companies, not the index's own",
        is_fallback=True,
    )


def _why(e: Exception) -> str:
    return f"{type(e).__name__}: {e}"


def get_us_universe(index: str) -> Universe:
    if index not in US_INDEX_WIKI_MAP:
        raise ValueError(f"Unknown US index: {index}")
    lo, hi = US_INDEX_SIZE_BOUNDS[index]
    for url in US_INDEX_WIKI_MAP[index]:
        try:
            table = _wiki_constituents(url, lo, hi)
        except Exception as e:
            console.event("source", "failed", "index members", index=index, why=_why(e), instead="the next source")
            continue
        if table is not None:
            # Yahoo uses '-' for share classes (BRK.B -> BRK-B)
            return _to_universe(US, index, table, "", f"Wikipedia ({len(table)} constituents)",
                                transform=lambda s: s.replace(".", "-"))
    if index == "DOW JONES":
        return Universe(kind=US, name=index, tickers=list(DOW_JONES_TICKERS), benchmark=BENCHMARKS[index],
                        source=f"a built-in list of {len(DOW_JONES_TICKERS)} companies, as Wikipedia could not be read",
                        is_fallback=True)
    raise ConstituentFetchError(f"Could not fetch {index} constituents from Wikipedia")


def get_commodity_universe() -> Universe:
    tickers = list(COMMODITIES_META)
    return Universe(
        kind=COMMODITIES, name=COMMODITIES, tickers=tickers,
        sectors={t: g for t, (_, g) in COMMODITIES_META.items()},
        names={t: n for t, (n, _) in COMMODITIES_META.items()},
        source=f"{len(tickers)} futures contracts, a fixed list",
    )


def get_currency_universe() -> Universe:
    tickers = list(CURRENCY_META)
    return Universe(
        kind=CURRENCY, name=CURRENCY, tickers=tickers,
        sectors={t: g for t, (_, g, _) in CURRENCY_META.items()},
        names={t: n for t, (n, _, _) in CURRENCY_META.items()},
        invert=[t for t, (_, _, inv) in CURRENCY_META.items() if inv],
        source=f"{len(tickers)} currencies, a fixed list, each measured against the US dollar",
    )


def total_market_industries() -> dict[str, str]:
    """ISIN → NSE industry for NIFTY Total Market's constituents ({} if NSE's index file is unreachable)."""
    try:
        response = requests.get(TOTAL_MARKET_URL, headers=HTTP_HEADERS, timeout=HTTP_TIMEOUT)
        response.raise_for_status()
        df = pd.read_csv(io.StringIO(response.text))
        df.columns = [_clean_header(c) for c in df.columns]
        return {str(i).strip(): str(ind).strip() for i, ind in zip(df["ISIN Code"], df["Industry"], strict=True)
                if str(i).strip().startswith("INE")}
    except Exception as e:
        console.event("source", "failed", "NSE industries", why=_why(e), instead="the market without its sectors")
        return {}


def get_nse_all_universe() -> Universe:
    """The whole NSE main board. Members are not known until the archive is read, so ``tickers``
    is filled by the loader (``breadth.pipeline.load_data``)."""
    industries = total_market_industries()
    return Universe(
        kind=INDIA_MARKET, name=NSE_ALL, tickers=[], sectors=industries,
        # Judged against NIFTY TOTAL MARKET from NSE's index archive (set by the loader, which falls
        # back to NIFTY 500 for a record older than that index); Yahoo carries neither series in full.
        benchmark=None, benchmark_name="NIFTY TOTAL MARKET", loader="nse_bhavcopy", point_in_time=True,
        source="every main-board company, as NSE's daily files recorded it each session"
               + ("" if industries else " · industries unavailable (NSE index file unreachable)"),
    )


def resolve_universe(kind: str, index: str | None = None) -> Universe:
    if kind == INDIA:
        return get_india_universe(index)
    if kind == US:
        return get_us_universe(index)
    if kind == COMMODITIES:
        return get_commodity_universe()
    if kind == CURRENCY:
        return get_currency_universe()
    if kind == INDIA_MARKET:
        return get_nse_all_universe()
    raise ValueError(f"Unknown universe kind: {kind}")
