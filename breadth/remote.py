"""The archive's home: a private GitHub repository holding NSE's sessions, month by month.

Streamlit Community Cloud keeps no files: every redeploy and every wake from sleep starts on a
fresh disk, and the local store (``bhavcopy.cache_dir()``) would be rebuilt from NSE — some five
years of daily files, minutes of downloading. So, as in Nivesa, the local store is a working copy
and its real home is a private repository:

  * ``restore`` — once per server process, before a store is first read: list the repository's
    shards, download the ones this server has not seen, and merge them into the local store. A
    cold start then fetches from NSE only the sessions published since the last save.
  * ``save`` — after a run that added sessions: upload every month the repository holds fewer
    sessions of than this server does (normally one: the current month), plus the holiday list.
    It runs in the background, so a run never waits on GitHub.
  * Shards are months (``<path>/<store>/YYYY-MM.parquet``, about a megabyte each), so a daily
    save rewrites one small file, not the whole archive. A month's past sessions never change.
  * Every upload names the sha it last saw. If the stored file moved meanwhile (another server
    saved first), GitHub refuses; the two are merged — sessions are only ever added — and the
    merge is uploaded. Nothing stored is ever replaced by less.

Without settings (no repository or token) nothing here runs and the local store is all there is.
Nothing here imports Streamlit; ``app.py`` reads the settings from its secrets.
"""

from __future__ import annotations

import base64
import hashlib
import io
import logging
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import requests

log = logging.getLogger("vyapti.remote")

API = "https://api.github.com"
_TIMEOUT = 60
DOWNLOADERS = 8
DEFAULT_PATH = "archive"


class StoreError(Exception):
    """The repository could not be read or written."""


class StoreConflict(StoreError):
    """The stored file changed since this server last read it; the upload was refused."""


def blob_sha(data: bytes) -> str:
    """Git's blob id for ``data`` — what the contents API calls a file's ``sha``."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


@dataclass
class GitHubStore:
    """Files in one GitHub repository, through the REST contents API."""
    repo: str                       # "owner/name" — a PRIVATE repository
    token: str                      # fine-grained: this repository only, Contents read and write
    path: str = DEFAULT_PATH        # the folder in the repository that holds the archive
    branch: str | None = None       # None = the repository's default branch
    http: object = field(default=None, repr=False)

    def __post_init__(self):
        self.http = self.http or requests.Session()
        self.path = self.path.strip("/")

    def _url(self, rel: str) -> str:
        return f"{API}/repos/{self.repo}/contents/" + "/".join(p for p in (self.path, rel) if p)

    def _headers(self, accept: str) -> dict:
        return {"Authorization": f"Bearer {self.token}", "Accept": accept,
                "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "vyapti"}

    def _get(self, rel: str, accept: str):
        params = {"ref": self.branch} if self.branch else None
        try:
            return self.http.get(self._url(rel), headers=self._headers(accept), params=params, timeout=_TIMEOUT)
        except requests.RequestException as e:
            raise StoreError(f"could not reach GitHub: {type(e).__name__}") from e

    def listing(self, folder: str) -> dict[str, str]:
        """``{file name: sha}`` in ``folder``; empty when the folder does not exist yet."""
        r = self._get(folder, "application/vnd.github+json")
        if r.status_code == 404:
            return {}
        if r.status_code != 200:
            raise StoreError(f"GitHub answered {r.status_code} listing {self.repo}/{self.path}/{folder}")
        body = r.json()
        if not isinstance(body, list):
            raise StoreError(f"{self.repo}/{self.path}/{folder} is a file, not a folder")
        return {e["name"]: e["sha"] for e in body if e.get("type") == "file"}

    def fetch(self, rel: str) -> tuple[bytes | None, str | None]:
        """``(content, sha)``, or ``(None, None)`` when the file does not exist."""
        r = self._get(rel, "application/vnd.github.raw")
        if r.status_code == 404:
            return None, None
        if r.status_code != 200:
            raise StoreError(f"GitHub answered {r.status_code} reading {self.repo}/{self.path}/{rel}")
        return r.content, blob_sha(r.content)

    def put(self, rel: str, data: bytes, sha: str | None, message: str) -> str:
        """Commit ``data`` over the file whose sha is ``sha`` (None: create it). Returns the new sha."""
        body = {"message": message, "content": base64.b64encode(data).decode("ascii")}
        if sha:
            body["sha"] = sha
        if self.branch:
            body["branch"] = self.branch
        try:
            r = self.http.put(self._url(rel), headers=self._headers("application/vnd.github+json"),
                              json=body, timeout=_TIMEOUT)
        except requests.RequestException as e:
            raise StoreError(f"could not reach GitHub: {type(e).__name__}") from e
        if r.status_code == 409 or (r.status_code == 422 and not sha):
            raise StoreConflict(f"{rel} changed in the repository (GitHub {r.status_code})")
        if r.status_code not in (200, 201):
            raise StoreError(f"GitHub answered {r.status_code} saving {self.repo}/{self.path}/{rel}")
        return r.json()["content"]["sha"]


# ══════════════════════════════════════════════════════════════════════════════
# SETTINGS
# ══════════════════════════════════════════════════════════════════════════════

_store: GitHubStore | None = None


def configure(repo: str | None = None, token: str | None = None, path: str | None = None,
              branch: str | None = None, http=None) -> GitHubStore | None:
    """Point the archive at its repository (or, with no repository or token, at none).

    Unset values fall back to ``VYAPTI_STORE_REPO`` / ``_TOKEN`` / ``_PATH`` / ``_BRANCH``.
    """
    global _store
    repo = repo or os.environ.get("VYAPTI_STORE_REPO")
    token = token or os.environ.get("VYAPTI_STORE_TOKEN")
    path = path or os.environ.get("VYAPTI_STORE_PATH") or DEFAULT_PATH
    branch = branch or os.environ.get("VYAPTI_STORE_BRANCH") or None
    new = GitHubStore(repo=repo, token=token, path=path, branch=branch, http=http) if repo and token else None
    same = (new is None and _store is None) or (
        new is not None and _store is not None and http is None
        and (new.repo, new.path, new.branch, new.token) == (_store.repo, _store.path, _store.branch, _store.token))
    if not same:
        _store = new
        _state.clear()
    return _store


def store() -> GitHubStore | None:
    return _store


# ══════════════════════════════════════════════════════════════════════════════
# SHARDS
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class _State:
    restored: bool = False
    shas: dict = field(default_factory=dict)      # shard name → sha, as last seen in the repository
    held: dict = field(default_factory=dict)      # month "YYYY-MM" → sessions the repository holds
    holidays: set = field(default_factory=set)    # holidays the repository holds
    error: str | None = None                      # the last failure, until a later success
    saved_at: pd.Timestamp | None = None
    lock: threading.Lock = field(default_factory=threading.Lock)


_state: dict[str, _State] = {}
_state_lock = threading.Lock()
_push_lock = threading.Lock()                     # one commit at a time: concurrent ones race the branch
_pushers: list[threading.Thread] = []

HOLIDAYS_FILE = "holidays.txt"


def _kind(store_name: str) -> str:
    return Path(store_name).stem


def _state_for(store_name: str) -> _State:
    with _state_lock:
        return _state.setdefault(_kind(store_name), _State())


def _month(name: str) -> str | None:
    stem = name.removesuffix(".parquet")
    return stem if name.endswith(".parquet") and len(stem) == 7 and stem[4] == "-" else None


def _to_bytes(frame: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    frame.to_parquet(buf, index=False)
    return buf.getvalue()


def _read(rel: str, data: bytes) -> pd.DataFrame:
    """A stored month; a file that is not one (cut short, or put there by hand) is a store error, so
    it is reported on the Data page and the run goes on, rather than ending every run."""
    try:
        return pd.read_parquet(io.BytesIO(data))
    except Exception as e:
        raise StoreError(f"{rel} in the repository could not be read ({type(e).__name__})") from e


def _tidy(frame: pd.DataFrame, sort_cols: list[str], text_cols: tuple[str, ...]) -> pd.DataFrame:
    """One session per (date, identity) — the local copy wins — sorted and dictionary-encoded."""
    frame = frame.copy()
    frame["date"] = pd.to_datetime(frame["date"]).astype("datetime64[ns]")
    for c in text_cols:
        frame[c] = frame[c].astype(str)
    frame = frame.drop_duplicates(subset=["date", *text_cols], keep="first")
    frame = frame.sort_values(sort_cols).reset_index(drop=True)
    for c in text_cols:
        frame[c] = frame[c].astype("category")
    return frame


def _sessions_by_month(frame: pd.DataFrame) -> dict[str, int]:
    if not len(frame):
        return {}
    days = pd.DatetimeIndex(frame["date"].unique())
    return days.strftime("%Y-%m").value_counts().to_dict()


def restore(root: Path, store_name: str, holidays_name: str, sort_cols: list[str],
            text_cols: tuple[str, ...]) -> None:
    """Once per process: merge the repository's shards this server has not seen into the local store."""
    st = _store
    if st is None:
        return
    state = _state_for(store_name)
    with state.lock:
        if state.restored:
            return
        kind = _kind(store_name)
        try:
            listing = st.listing(kind)
            months = {n: s for n, s in listing.items() if _month(n)}
            todo = [n for n, s in months.items() if state.shas.get(n) != s]
            with ThreadPoolExecutor(max_workers=DOWNLOADERS) as pool:
                got = list(pool.map(lambda n: (n, *st.fetch(f"{kind}/{n}")), todo))
            hol_raw = st.fetch(f"{kind}/{HOLIDAYS_FILE}")[0] if HOLIDAYS_FILE in listing else None
            shards = [(n, _read(f"{kind}/{n}", data), sha) for n, data, sha in got if data is not None]
        except StoreError as e:
            state.error = str(e)
            log.error(f"Archive restore failed ({kind}): {e}")
            return                                   # carry on with the local store and NSE
        frames = []
        for name, shard, sha in shards:
            frames.append(shard)
            state.shas[name] = sha
            state.held[_month(name)] = int(pd.to_datetime(shard["date"]).nunique())
        f = root / store_name
        if frames:
            local = pd.read_parquet(f) if f.exists() else None
            merged = _tidy(pd.concat(([local] if local is not None and len(local) else []) + frames,
                                     ignore_index=True), sort_cols, text_cols)
            tmp = root / f"{store_name}.{os.getpid()}-{threading.get_ident()}.restore"
            merged.to_parquet(tmp, index=False)
            tmp.replace(f)
        if hol_raw:
            state.holidays = set(hol_raw.decode().split())
            hf = root / holidays_name
            mine = set(hf.read_text().split()) if hf.exists() else set()
            if state.holidays - mine:
                hf.write_text("\n".join(sorted(mine | state.holidays)) + "\n")
        state.restored, state.error = True, None
        log.info(f"Archive restored ({kind}): {len(frames)} of {len(months)} months downloaded from {st.repo}.")


def save(root: Path, store_name: str, holidays_name: str, frame: pd.DataFrame, sort_cols: list[str],
         text_cols: tuple[str, ...], *, background: bool = True) -> None:
    """Upload every month the repository holds fewer sessions of than ``frame``, and the holidays."""
    st = _store
    if st is None:
        return
    state = _state_for(store_name)
    if not state.restored:
        restore(root, store_name, holidays_name, sort_cols, text_cols)
        if not state.restored:
            return                                   # the repository is unreachable: save nothing blind
    ours = _sessions_by_month(frame)
    stale = sorted(m for m, n in ours.items() if n > state.held.get(m, 0))
    hf = root / holidays_name
    holidays = set(hf.read_text().split()) if hf.exists() else set()
    if not stale and holidays <= state.holidays:
        return
    dates = frame["date"]
    shards = {}
    for m in stale:
        first = pd.Timestamp(f"{m}-01")
        # With the sha this frame was compared against. Two runs can save the same month in turn; the
        # second used to name the sha the first had just written and replace its sessions with fewer.
        shards[m] = (frame[(dates >= first) & (dates < first + pd.offsets.MonthBegin(1))],
                     state.shas.get(f"{m}.parquet"))

    def push():
        with _push_lock:
            _push(st, state, store_name, shards, holidays, sort_cols, text_cols)

    if background:
        t = threading.Thread(target=push, name=f"vyapti-save-{_kind(store_name)}", daemon=True)
        _pushers.append(t)
        t.start()
    else:
        push()


def _push(st: GitHubStore, state: _State, store_name: str, shards: dict, holidays: set,
          sort_cols: list[str], text_cols: tuple[str, ...]) -> None:
    kind = _kind(store_name)
    try:
        for m, (shard, seen) in shards.items():
            name = f"{m}.parquet"
            shard = _tidy(shard, sort_cols, text_cols)
            for _ in range(3):
                try:
                    sha = st.put(f"{kind}/{name}", _to_bytes(shard), seen,
                                 f"Vyapti: {kind} {m} ({shard['date'].nunique()} sessions)")
                    break
                except StoreConflict:
                    # Another server saved this month first: keep both — sessions are only added.
                    data, sha = st.fetch(f"{kind}/{name}")
                    if data is not None:
                        shard = _tidy(pd.concat([shard, _read(f"{kind}/{name}", data)], ignore_index=True),
                                      sort_cols, text_cols)
                    seen = sha
            else:
                raise StoreError(f"{kind}/{name} kept changing in the repository")
            state.shas[name], state.held[m] = sha, int(shard["date"].nunique())
        if not holidays <= state.holidays:
            for _ in range(3):
                data, sha = st.fetch(f"{kind}/{HOLIDAYS_FILE}")
                theirs = set(data.decode().split()) if data else set()
                both = holidays | theirs
                try:
                    st.put(f"{kind}/{HOLIDAYS_FILE}", ("\n".join(sorted(both)) + "\n").encode(), sha,
                           f"Vyapti: {kind} holidays")
                    state.holidays = both
                    break
                except StoreConflict:
                    continue
        state.error, state.saved_at = None, pd.Timestamp.now(tz="Asia/Kolkata")   # read in IST, as the app's clock
        if shards:
            log.info(f"Archive saved ({kind}): {', '.join(shards)} to {st.repo}.")
    except Exception as e:                            # noqa: BLE001 — a thread's exception is seen by no one
        # The next run tries again: those months are still short.
        state.error = str(e) if isinstance(e, StoreError) else f"{type(e).__name__} while saving"
        log.error(f"Archive save failed ({kind}): {e}")


def wait(timeout: float | None = None) -> None:
    """Let background saves finish (tests, the CLI)."""
    while _pushers:
        _pushers.pop(0).join(timeout)


def status() -> dict:
    """What the Data page says about the archive's home."""
    if _store is None:
        return {"kept": False}
    errors = [s.error for s in _state.values() if s.error]
    saved = [s.saved_at for s in _state.values() if s.saved_at is not None]
    return {"kept": True, "repo": _store.repo, "path": _store.path, "error": errors[0] if errors else None,
            "months": max((len(s.held) for s in _state.values()), default=0),
            "saved_at": max(saved) if saved else None}

