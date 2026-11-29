"""NSE's daily bhavcopy archive: every listed company, as the exchange recorded each session.

The bhavcopy is the exchange's own end-of-day file: one row per security traded, with that
day's close and the exchange's previous close. Reading it day by day gives a POINT-IN-TIME
universe — each session counts the companies that were listed and traded that day, delisted
ones included — which an index's current constituent list cannot.

What is kept (the main board's equities):
  * series EQ (rolling settlement) and BE (trade-for-trade); SME boards, bonds, government
    securities and the like are not equities of the main board;
  * Indian equity ISINs only (``INE…``) — ETFs and mutual-fund units also trade in series EQ,
    under ``INF…`` ISINs;
  * no rights entitlements (``SYMBOL-RE``, ``SYMBOL-RE1``…), which trade as equities for a few
    weeks and track a right, not a company.

Corporate actions: the previous close in the file is NOT adjusted for splits and bonuses (a
10-for-1 split reads as −90%). A move beyond ``ACTION_MOVE`` is therefore set aside as a
corporate-action or listing day: not counted as an advance or decline, and not part of any
return. Genuine moves that large are rare on a main board with price bands; the number set
aside is reported.

Two file formats: NSE's UDiFF layout from July 2024, the legacy ``cmDDMMMYYYYbhav`` before.
Both are read into one shape. Fetched sessions are kept on disk in one columnar store, so the
archive is downloaded once, extended by one file a day, and read back in a single read.
"""

from __future__ import annotations

import datetime as dt
import io
import os
import re
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import requests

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
    keep = (df["series"].isin(SERIES) & df["isin"].str.startswith("INE") & ~df["symbol"].str.contains(_RIGHTS)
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


def _holidays(root: Path) -> set[str]:
    f = root / "holidays.txt"
    return set(f.read_text().split()) if f.exists() else set()


STORE = "sessions.parquet"


def _read_store(root: Path) -> pd.DataFrame:
    """Every session cached so far, as one long frame with a ``date`` column (one columnar file:
    reading it is a single read however many sessions it holds)."""
    f = root / STORE
    if f.exists():
        return pd.read_parquet(f)
    return pd.DataFrame(columns=["date", *COLUMNS])


def load_archive(start: dt.date, end: dt.date, *, progress=None, fetch=fetch_day, workers: int = WORKERS,
                 today: dt.date | None = None) -> pd.DataFrame:
    """Every session from ``start`` to ``end`` as one long frame (``date`` + the kept rows): from the
    disk store where present, else fetched from NSE and added to it.

    ``progress(done, total, fetched)`` is called as sessions arrive. A missing file older than
    ``HOLIDAY_AFTER_DAYS`` is remembered as a holiday; a recent one is asked for again next time,
    since NSE publishes the day's file in the evening.
    """
    today = today or dt.date.today()
    root = cache_dir()
    holidays = _holidays(root)
    store = _read_store(root)
    have = set(pd.DatetimeIndex(store["date"].unique()).date) if len(store) else set()
    wanted = [d for d in weekdays(start, end) if f"{d:%Y%m%d}" not in holidays]
    todo = [d for d in wanted if d not in have]
    total, done = len(wanted), len(wanted) - len(todo)
    if progress:
        progress(done, total, 0)
    new_holidays, fetched = [], []
    if todo:
        with requests.Session() as sess, ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = {pool.submit(fetch, d, sess): d for d in todo}
            for fut in as_completed(futures):
                d = futures[fut]
                df = fut.result()                      # a day NSE would not serve fails the load, loudly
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
        store = store.sort_values(["date", "isin"]).reset_index(drop=True)
        for c in ("symbol", "isin", "series"):        # dictionary-encoded: a fraction of the size and read time
            store[c] = store[c].astype(str).astype("category")
        tmp = root / (STORE + ".tmp")
        store.to_parquet(tmp, index=False)
        tmp.replace(root / STORE)                      # atomic: a reader never sees half a store
    if new_holidays:
        with open(root / "holidays.txt", "a") as fh:
            fh.write("\n".join(new_holidays) + "\n")
    if not len(store):
        return store
    dates = store["date"]
    return store[(dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))].reset_index(drop=True)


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


def to_matrices(long: pd.DataFrame) -> ArchiveMatrices:
    """Stack the sessions (one long frame, as ``load_archive`` returns) into date × ISIN matrices."""
    if long is None or not len(long):
        empty = pd.DataFrame()
        return ArchiveMatrices(empty, empty, empty)
    long = long.assign(date=pd.to_datetime(long["date"]), isin=long["isin"].astype(str))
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
    except Exception:
        return {}


def summary(long: pd.DataFrame) -> dict:
    """Counts the exchange itself would publish for the latest session (a cross-check for the engine)."""
    if long is None or not len(long):
        return {}
    dates = pd.to_datetime(long["date"])
    df = long[dates == dates.max()]
    r = df["close"] / df["prev_close"] - 1
    r = r.mask(r.abs() > ACTION_MOVE)
    return {"date": dates.max().date(), "traded": int(r.notna().sum()), "advances": int((r > 0).sum()),
            "declines": int((r < 0).sum()), "unchanged": int((r == 0).sum()), "set_aside": int(r.isna().sum())}
