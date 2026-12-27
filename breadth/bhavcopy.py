"""NSE's daily bhavcopy archive: every listed company, as the exchange recorded each session.

The bhavcopy is the exchange's own end-of-day file: one row per security traded, with that
day's close and the exchange's previous close. Reading it day by day gives a POINT-IN-TIME
universe — each session counts the companies that were listed and traded that day, delisted
ones included — which an index's current constituent list cannot.

What is kept (the main board's equities):
  * series EQ (rolling settlement) and BE (trade-for-trade); SME boards, bonds, government
    securities and the like are not equities of the main board;
  * company shares (``INE…`` ISINs) and exchange-traded funds (``INF…``, which also trade in
    series EQ). The whole-market universe takes the shares only; an ETF universe takes its own
    ISINs. An ISIN survives a change of symbol, so a renamed ETF keeps its whole history; a split
    or a change of face value brings a NEW ISIN, which ``one_identity`` joins to the old one;
  * no rights entitlements (``SYMBOL-RE``, ``SYMBOL-RE1``…), which trade as equities for a few
    weeks and track a right, not a company.

Corporate actions: the previous close in the file is NOT adjusted for splits and bonuses (a
10-for-1 split reads as −90%). A move beyond ``ACTION_MOVE`` is therefore set aside as a
corporate-action or listing day: not counted as an advance or decline, and not part of any
return. Genuine moves that large are rare on a main board with price bands; the number set
aside is reported.

Two file formats: NSE's UDiFF layout from July 2024, the legacy ``cmDDMMMYYYYbhav`` before.
Both are read into one shape. Fetched sessions are kept on disk in one columnar store, so the
archive is downloaded once, extended by one file a day, and read back in a single read. Where a
private repository is configured (``breadth.remote``), that store survives a fresh disk: it is
restored from the repository and each new month's sessions are saved back to it.
"""

from __future__ import annotations

import datetime as dt
import io
import os
import re
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import requests

from breadth import remote
from breadth.clock import today_ist
from logger_config import console

UDIFF_FROM = dt.date(2024, 7, 8)            # first session NSE published in the UDiFF layout
SERIES = ("EQ", "BE")
ACTION_MOVE = 0.35                          # |close / previous close − 1| beyond this is set aside
HOLIDAY_AFTER_DAYS = 5                      # a missing file older than this is a holiday, not a delay
WORKERS = 4
COLUMNS = ["symbol", "isin", "series", "close", "prev_close", "volume"]

_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/124 Safari/537.36",
            "Referer": "https://www.nseindia.com/"}
_RIGHTS = re.compile(r"-RE\d*$")
EQUITY_LIST_URL = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"


def udiff_url(day: dt.date) -> str:
    return f"https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{day:%Y%m%d}_F_0000.csv.zip"


def legacy_url(day: dt.date) -> str:
    mon = day.strftime("%b").upper()                  # e.g. JUN
    return (f"https://nsearchives.nseindia.com/content/historical/EQUITIES/{day:%Y}/{mon}/"
            f"cm{day:%d}{mon}{day:%Y}bhav.csv.zip")


# ══════════════════════════════════════════════════════════════════════════════
# ONE SESSION
# ══════════════════════════════════════════════════════════════════════════════

def parse(raw: bytes) -> pd.DataFrame:
    """A bhavcopy (zipped or plain CSV, either layout) → the kept rows in one shape."""
    if raw[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            raw = z.read(z.namelist()[0])
    df = pd.read_csv(io.BytesIO(raw))
    df.columns = [str(c).strip() for c in df.columns]
    if "TckrSymb" in df.columns:                      # UDiFF
        df = df.rename(columns={"TckrSymb": "symbol", "ISIN": "isin", "SctySrs": "series", "ClsPric": "close",
                                "PrvsClsgPric": "prev_close", "TtlTradgVol": "volume"})
    else:                                             # legacy
        df = df.rename(columns={"SYMBOL": "symbol", "ISIN": "isin", "SERIES": "series", "CLOSE": "close",
                                "PREVCLOSE": "prev_close", "TOTTRDQTY": "volume"})
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"unrecognised bhavcopy layout (missing {missing})")
    df = df[COLUMNS].copy()
    for c in ("symbol", "isin", "series"):
        df[c] = df[c].astype(str).str.strip()
    for c in ("close", "prev_close", "volume"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    keep = (df["series"].isin(SERIES) & df["isin"].str[:3].isin(("INE", "INF")) & ~df["symbol"].str.contains(_RIGHTS)
            & (df["close"] > 0) & (df["prev_close"] > 0))
    return df[keep].drop_duplicates("isin").reset_index(drop=True)


def fetch_day(day: dt.date, session: requests.Session | None = None, retries: int = 3) -> pd.DataFrame | None:
    """One session from NSE: the kept rows, or None when no file exists (a holiday, or not yet published)."""
    s = session or requests
    urls = [udiff_url(day), legacy_url(day)] if day >= UDIFF_FROM else [legacy_url(day), udiff_url(day)]
    for url in urls:
        for attempt in range(retries):
            try:
                r = s.get(url, headers=_HEADERS, timeout=30)
            except requests.RequestException:
                time.sleep(1.5 * (attempt + 1))
                continue
            if r.status_code == 404:
                break                                  # try the other layout
            if r.status_code == 200 and r.content:
                return parse(r.content)
            time.sleep(1.5 * (attempt + 1))
        else:
            raise ConnectionError(f"NSE did not serve {day:%d %b %Y} after {retries} attempts")
    return None


# ══════════════════════════════════════════════════════════════════════════════
# THE ARCHIVE (disk-cached)
# ══════════════════════════════════════════════════════════════════════════════

def cache_dir() -> Path:
    root = os.environ.get("VYAPTI_CACHE") or Path.home() / ".cache" / "vyapti"
    path = Path(root) / "nse_bhavcopy"
    path.mkdir(parents=True, exist_ok=True)
    return path


def weekdays(start: dt.date, end: dt.date) -> list[dt.date]:
    days, d = [], start
    while d <= end:
        if d.weekday() < 5:
            days.append(d)
        d += dt.timedelta(days=1)
    return days


#: Sessions NSE held on a Saturday or Sunday (Muhurat trading, a Budget day, disaster-recovery
#: drills), found by asking NSE for every weekend from January 2016 to December 2026. A weekend file
#: is otherwise asked for only while it is recent (``WEEKEND_PROBE_DAYS``), so a new one is found
#: as it happens without asking for every weekend of the past.
WEEKEND_SESSIONS = frozenset(dt.date.fromisoformat(d) for d in (
    "2016-10-30", "2019-10-27", "2020-02-01", "2020-11-14", "2023-11-12", "2024-01-20",
    "2024-03-02", "2024-05-18", "2025-02-01", "2026-02-01", "2026-11-08"))
WEEKEND_PROBE_DAYS = 21


def sessions(start: dt.date, end: dt.date, today: dt.date) -> list[dt.date]:
    """The days to ask NSE for: every weekday, the known weekend sessions, and recent weekends."""
    days = set(weekdays(start, end)) | {d for d in WEEKEND_SESSIONS if start <= d <= end}
    d = max(start, today - dt.timedelta(days=WEEKEND_PROBE_DAYS))
    while d <= end:
        if d.weekday() >= 5:
            days.add(d)
        d += dt.timedelta(days=1)
    return sorted(days)


def _holidays(root: Path, name: str = "holidays.txt") -> set[str]:
    f = root / name
    return set(f.read_text().split()) if f.exists() else set()


#: v2 keeps ETFs (INF ISINs) as well as company shares; a v1 store held shares only and is left
#: unread, so the archive rebuilds once into the new store.
STORE = "sessions_v2.parquet"
INDEX_STORE = "indices.parquet"


def _sync(start: dt.date, end: dt.date, *, store_name: str, holidays_name: str, fetch, sort_cols: list[str],
          text_cols: tuple[str, ...], progress=None, workers: int = WORKERS, today: dt.date | None = None
          ) -> pd.DataFrame:
    """One daily NSE archive kept as one columnar store: read what is stored, fetch what is not.

    ``fetch(day, session)`` returns that day's rows, or None when NSE has no file. Weekdays are asked
    for, and the weekends where NSE has traded or may just have (``sessions``). A missing file
    older than ``HOLIDAY_AFTER_DAYS`` is remembered as a holiday; a recent one is asked for again
    next time, since NSE publishes the day's files in the evening. ``progress(done, total,
    fetched)`` is called as sessions arrive. Returns the rows from ``start`` to ``end``.
    """
    today = today or today_ist()
    root = cache_dir()
    remote.restore(root, store_name, holidays_name, sort_cols, text_cols)   # once per process; no-op unless kept
    holidays = _holidays(root, holidays_name)
    f = root / store_name
    store = pd.read_parquet(f) if f.exists() else pd.DataFrame(columns=["date", *sort_cols[1:]])
    have = set(pd.DatetimeIndex(store["date"].unique()).date) if len(store) else set()
    wanted = [d for d in sessions(start, end, today) if f"{d:%Y%m%d}" not in holidays]
    todo = [d for d in wanted if d not in have]
    total, done = len(wanted), len(wanted) - len(todo)
    if progress:
        progress(done, total, 0)
    new_holidays, fetched, refused = [], [], []
    if todo:
        with requests.Session() as sess, ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = {pool.submit(fetch, d, sess): d for d in todo}
            for fut in as_completed(futures):
                d = futures[fut]
                try:
                    df = fut.result()
                except Exception as e:                 # noqa: BLE001 — raised below, once the rest is kept
                    refused.append((d, e))
                    continue
                if df is None:
                    if (today - d).days > HOLIDAY_AFTER_DAYS:
                        new_holidays.append(f"{d:%Y%m%d}")
                else:
                    fetched.append(df.assign(date=pd.Timestamp(d)))
                done += 1
                if progress:
                    progress(done, total, len(fetched))
    if fetched:
        store = pd.concat([store, *fetched], ignore_index=True) if len(store) else pd.concat(fetched, ignore_index=True)
        store["date"] = pd.to_datetime(store["date"])
        store = store.sort_values(sort_cols).reset_index(drop=True)
        for c in text_cols:                            # dictionary-encoded: a fraction of the size and read time
            store[c] = store[c].astype(str).astype("category")
        # The writer's OWN temporary file: two runs filling the store at once (two viewers, or the
        # whole market and the ETF 30 together) shared one ".tmp", and the second replace found it
        # already moved (FileNotFoundError), failing that run. The replace stays atomic; the last
        # writer's store stands, and a session only the other run fetched is fetched again next time.
        tmp = root / f"{store_name}.{os.getpid()}-{threading.get_ident()}.tmp"
        store.to_parquet(tmp, index=False)
        tmp.replace(f)                                 # atomic: a reader never sees half a store
    if new_holidays:
        with open(root / holidays_name, "a") as fh:
            fh.write("\n".join(new_holidays) + "\n")
    if len(store):
        remote.save(root, store_name, holidays_name, store, sort_cols, text_cols)   # in the background
    if refused:
        # A day NSE would not serve fails the load, loudly — but only after every session that did
        # arrive is stored, so the next attempt asks for the missing days and not for all of them.
        day, error = min(refused, key=lambda t: t[0])
        more = f" (and {len(refused) - 1} other days)" if len(refused) > 1 else ""
        raise ConnectionError(f"{error}{more}. The {len(fetched):,} sessions that did arrive are kept: "
                              f"run again to fetch the rest.") from error
    if not len(store):
        return store
    dates = store["date"]
    return store[(dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))].reset_index(drop=True)


def load_archive(start: dt.date, end: dt.date, *, progress=None, fetch=None, workers: int = WORKERS,
                 today: dt.date | None = None) -> pd.DataFrame:
    """Every equity session from ``start`` to ``end`` as one long frame (``date`` + the kept rows)."""
    return _sync(start, end, store_name=STORE, holidays_name="holidays.txt", fetch=fetch or fetch_day,
                 sort_cols=["date", "isin"], text_cols=("symbol", "isin", "series"), progress=progress,
                 workers=workers, today=today)


# ══════════════════════════════════════════════════════════════════════════════
# NSE'S INDEX ARCHIVE (every index's daily close)
# ══════════════════════════════════════════════════════════════════════════════

#: The whole-market reference: the broadest index NSE computes. Its history starts in late 2021;
#: a record reaching further back uses NIFTY 500 (``REFERENCE_FALLBACK``) and says so.
WHOLE_MARKET_INDEX = "NIFTY TOTAL MARKET"
REFERENCE_FALLBACK = "NIFTY 500"


def index_url(day: dt.date) -> str:
    return f"https://nsearchives.nseindia.com/content/indices/ind_close_all_{day:%d%m%Y}.csv"


def parse_indices(raw: bytes) -> pd.DataFrame:
    """NSE's daily all-index file → ``index`` (upper-cased name), ``close``."""
    df = pd.read_csv(io.BytesIO(raw))
    df.columns = [str(c).strip() for c in df.columns]
    if "Index Name" not in df.columns or "Closing Index Value" not in df.columns:
        raise ValueError("unrecognised index-file layout")
    out = pd.DataFrame({"index": df["Index Name"].astype(str).str.strip().str.upper(),
                        "close": pd.to_numeric(df["Closing Index Value"], errors="coerce")})
    return out[out["close"] > 0].drop_duplicates("index").reset_index(drop=True)


def fetch_index_day(day: dt.date, session: requests.Session | None = None, retries: int = 3) -> pd.DataFrame | None:
    """One session's closes for every NSE index, or None when no file exists."""
    s = session or requests
    for attempt in range(retries):
        try:
            r = s.get(index_url(day), headers=_HEADERS, timeout=30)
        except requests.RequestException:
            time.sleep(1.5 * (attempt + 1))
            continue
        if r.status_code == 404:
            return None
        if r.status_code == 200 and r.content:
            return parse_indices(r.content)
        time.sleep(1.5 * (attempt + 1))
    raise ConnectionError(f"NSE did not serve the index file for {day:%d %b %Y} after {retries} attempts")


def load_index_archive(start: dt.date, end: dt.date, *, progress=None, fetch=None, workers: int = WORKERS,
                       today: dt.date | None = None) -> pd.DataFrame:
    """Every index's close, every session from ``start`` to ``end`` (``date``, ``index``, ``close``)."""
    return _sync(start, end, store_name=INDEX_STORE, holidays_name="index_holidays.txt",
                 fetch=fetch or fetch_index_day, sort_cols=["date", "index"], text_cols=("index",),
                 progress=progress, workers=workers, today=today)


def index_series(long: pd.DataFrame, name: str) -> pd.Series | None:
    """One index's closes as a date-indexed series (None if the archive never carried it)."""
    if long is None or not len(long):
        return None
    rows = long[long["index"].astype(str) == name.upper()]
    if not len(rows):
        return None
    s = pd.Series(rows["close"].to_numpy(dtype=float), index=pd.to_datetime(rows["date"]), name=name).sort_index()
    s.index.name = "Date"
    return s


# ══════════════════════════════════════════════════════════════════════════════
# SESSIONS → MATRICES
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class ArchiveMatrices:
    returns: pd.DataFrame          # date × ISIN, the exchange's close / previous close − 1 (set-aside days NaN)
    index: pd.DataFrame            # date × ISIN, a return-chained level (adjusted for the set-aside days)
    price: pd.DataFrame            # date × ISIN, the actual closing price
    symbols: dict = field(default_factory=dict)   # ISIN → latest symbol
    set_aside: int = 0             # corporate-action / listing days excluded


#: A fund's new ISIN must follow the old one within this many calendar days under the same symbol.
#: (A share's ISIN names its issuer, so a company is recognised after any gap.)
FUND_HANDOVER_DAYS = 15


def one_identity(long: pd.DataFrame) -> dict[str, str]:
    """Superseded ISIN → the ISIN that security carries now.

    NSE issues a new ISIN at a split or change of face value (IRCTC: INE335Y01012, then
    INE335Y01020). Read as two securities, the company's history breaks in two on that day: the
    first half has no industry (NSE's list names today's ISIN), the second no month-ago price, and
    an ETF's record starts at its last split. A successor starts after its predecessor's last
    session and has the same issuer and security type (the ISIN's first nine characters), or, for a
    fund, whose ISIN does not name it, the same symbol with no more than a short gap. Securities
    that trade side by side (a share and its DVR) are never joined.
    """
    cols = long[["date", "isin", "symbol"]]
    first = cols.drop_duplicates("isin", keep="first").set_index("isin")      # rows are in date order
    last = cols.drop_duplicates("isin", keep="last").set_index("isin")
    chains: dict[str, list[dict]] = {}
    for isin, row in first.sort_values("date", kind="stable").iterrows():
        isin, symbol = str(isin), str(row["symbol"])
        end, end_symbol = last.at[isin, "date"], str(last.at[isin, "symbol"])
        share = isin.startswith("INE")
        group = chains.setdefault(isin[:9] if share else symbol, [])
        ended = [c for c in group if c["end"] < row["date"]
                 and (share or (row["date"] - c["end"]).days <= FUND_HANDOVER_DAYS)]
        # The same symbol first; without one, only when the issuer has a single line it can be.
        match = next((c for c in ended if c["symbol"] == symbol), None) or (
            ended[0] if share and len(group) == 1 and ended else None)
        if match is None:
            match = {"isins": []}
            group.append(match)
        match["isins"].append(isin)
        match["end"], match["symbol"] = end, end_symbol
        if not share and end_symbol != symbol:              # a fund is looked up by the symbol it ended on
            group.remove(match)
            chains.setdefault(end_symbol, []).append(match)
    return {old: c["isins"][-1] for g in chains.values() for c in g for old in c["isins"][:-1]}


def to_matrices(long: pd.DataFrame, isins=None, shares_only: bool = False) -> ArchiveMatrices:
    """Stack the sessions (one long frame, as ``load_archive`` returns) into date × ISIN matrices.

    ``isins`` keeps only those securities; ``shares_only`` keeps company shares (``INE…``) and drops ETFs.
    A security whose ISIN changed is one column throughout (``one_identity``): under its current ISIN,
    or under the one ``isins`` names it by.
    """
    empty = pd.DataFrame()
    if long is None or not len(long):
        return ArchiveMatrices(empty, empty, empty)
    long = long.assign(date=pd.to_datetime(long["date"]), isin=long["isin"].astype(str))
    if shares_only:
        long = long[long["isin"].str.startswith("INE")]
    now = one_identity(long)
    if isins is not None:
        named = {now[i]: i for i in isins if i in now}     # a listed ISIN since superseded keeps its name
        now = {**{old: named.get(new, new) for old, new in now.items()}, **named}
        now = {old: new for old, new in now.items() if old != new}
        long = long[long["isin"].isin({*isins, *(old for old, new in now.items() if new in set(isins))})]
    if now:
        long = long.assign(isin=long["isin"].map(now).fillna(long["isin"]))
    if isins is not None:
        long = long[long["isin"].isin(set(isins))]
    if not len(long):
        return ArchiveMatrices(empty, empty, empty)
    price = long.pivot(index="date", columns="isin", values="close").sort_index()
    prev = long.pivot(index="date", columns="isin", values="prev_close").reindex_like(price)
    ret = price / prev - 1
    action = ret.abs() > ACTION_MOVE
    set_aside = int(action.sum().sum())
    ret = ret.mask(action)
    # A level built from the exchange's own daily returns: continuous through a split (that
    # day contributes no move), and present only on the sessions the company actually traded.
    level = 100.0 * (1 + ret.fillna(0)).cumprod()
    level = level.where(ret.notna())
    latest = long.drop_duplicates("isin", keep="last")           # rows are in date order
    symbols = dict(zip(latest["isin"], latest["symbol"].astype(str), strict=True))
    price.index.name = ret.index.name = level.index.name = "Date"
    return ArchiveMatrices(returns=ret, index=level, price=price, symbols=symbols, set_aside=set_aside)


def equity_names(session: requests.Session | None = None) -> dict[str, str]:
    """ISIN → company name, from NSE's list of listed equities (best effort: {} if unreachable)."""
    try:
        r = (session or requests).get(EQUITY_LIST_URL, headers=_HEADERS, timeout=30)
        r.raise_for_status()
        df = pd.read_csv(io.BytesIO(r.content))
        df.columns = [str(c).strip() for c in df.columns]
        return dict(zip(df["ISIN NUMBER"].astype(str).str.strip(), df["NAME OF COMPANY"].astype(str).str.strip(),
                        strict=True))
    except Exception as e:
        console.event("source", "failed", "company names", why=f"{type(e).__name__}: {e}", instead="symbols only")
        return {}


def summary(long: pd.DataFrame, shares_only: bool = True) -> dict:
    """Counts the exchange itself would publish for the latest session (a cross-check for the engine).

    ``shares_only`` counts company shares alone, as the whole-market universe does; the store also
    holds ETFs, which would otherwise make the check disagree with the engine by a few hundred."""
    if long is None or not len(long):
        return {}
    if shares_only:
        long = long[long["isin"].astype(str).str.startswith("INE")]
    dates = pd.to_datetime(long["date"])
    df = long[dates == dates.max()]
    r = df["close"] / df["prev_close"] - 1
    r = r.mask(r.abs() > ACTION_MOVE)
    return {"date": dates.max().date(), "traded": int(r.notna().sum()), "advances": int((r > 0).sum()),
            "declines": int((r < 0).sum()), "unchanged": int((r == 0).sum()), "set_aside": int(r.isna().sum())}
