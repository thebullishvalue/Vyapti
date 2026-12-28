"""The archive's home in a private repository: restore on a fresh disk, save only what is new."""

import base64
import datetime as dt
import io

import pandas as pd
import pytest
from test_bhavcopy import udiff_csv

from breadth import bhavcopy as bc
from breadth import remote


class FakeGitHub:
    """The contents API over an in-memory repository: listing, raw reads, sha-checked writes."""

    def __init__(self):
        self.files: dict[str, bytes] = {}
        self.puts: list[str] = []
        self.gets = 0
        self.fail = False

    class R:
        def __init__(self, code, content=b"", body=None):
            self.status_code, self.content, self._body = code, content, body

        def json(self):
            return self._body

    @staticmethod
    def _path(url):
        return url.split("/contents/", 1)[1]

    def get(self, url, headers, params=None, timeout=None):
        if self.fail:
            raise remote.requests.ConnectionError("down")
        self.gets += 1
        path = self._path(url)
        if path in self.files:
            return self.R(200, self.files[path])
        kids = [p for p in self.files if p.startswith(path + "/") and "/" not in p[len(path) + 1:]]
        if not kids:
            return self.R(404)
        return self.R(200, body=[{"type": "file", "name": p.rsplit("/", 1)[1],
                                  "sha": remote.blob_sha(self.files[p])} for p in kids])

    def put(self, url, headers, json, timeout=None):
        if self.fail:
            raise remote.requests.ConnectionError("down")
        path = self._path(url)
        now = self.files.get(path)
        if now is not None and json.get("sha") != remote.blob_sha(now):
            return self.R(409 if json.get("sha") else 422)
        if now is None and json.get("sha"):
            return self.R(409)
        self.files[path] = base64.b64decode(json["content"])
        self.puts.append(path)
        return self.R(201, body={"content": {"sha": remote.blob_sha(self.files[path])}})


def fake_nse(calls):
    def fetch(day, session=None):
        calls.append(day)
        if day == dt.date(2026, 10, 2) or day.weekday() >= 5:
            return None                                   # a holiday, or a weekend
        return bc.parse(udiff_csv([("AAA", "INE000A01011", "EQ", 100 + day.day, 100),
                                   ("BBB", "INE000B01011", "EQ", 50, 50 + day.day % 3)]))
    return fetch


@pytest.fixture
def gh(monkeypatch):
    fake = FakeGitHub()
    remote.configure(repo="owner/vyapti-data", token="t", http=fake)
    yield fake
    remote.wait()
    remote.configure(repo=None, token=None)
    monkeypatch.delenv("VYAPTI_STORE_REPO", raising=False)


def fresh_disk(monkeypatch, path):
    """A new server: an empty cache, and a process that has not restored anything yet."""
    monkeypatch.setenv("VYAPTI_CACHE", str(path))
    remote._state.clear()


def test_a_fresh_disk_restores_from_the_repository_and_fetches_only_new_sessions(gh, tmp_path, monkeypatch):
    today = dt.date(2026, 11, 28)
    fresh_disk(monkeypatch, tmp_path / "a")
    calls = []
    first = bc.load_archive(dt.date(2026, 9, 21), dt.date(2026, 11, 20), fetch=fake_nse(calls), today=today)
    remote.wait()
    # the first save seeds the repository: one file per month, and the holiday
    assert sorted(p for p in gh.files) == ["archive/sessions_v2/2026-09.parquet", "archive/sessions_v2/2026-10.parquet",
                                         "archive/sessions_v2/2026-11.parquet", "archive/sessions_v2/holidays.txt"]
    assert gh.files["archive/sessions_v2/holidays.txt"].decode().split() == ["20261002", "20261107", "20261108",
                                                                         "20261114", "20261115"]

    # a restart: nothing on disk; only the sessions after the last save come from NSE
    fresh_disk(monkeypatch, tmp_path / "b")
    calls.clear()
    gh.puts.clear()
    second = bc.load_archive(dt.date(2026, 9, 21), dt.date(2026, 11, 27), fetch=fake_nse(calls), today=today)
    remote.wait()
    # the new weekdays, and the weekend before them (recent, so asked once in case NSE traded)
    assert sorted(calls) == [dt.date(2026, 11, 21), dt.date(2026, 11, 22),
                             *bc.weekdays(dt.date(2026, 11, 23), dt.date(2026, 11, 27))]
    # only the month that grew, and the holidays (the weekend just asked for)
    assert gh.puts == ["archive/sessions_v2/2026-11.parquet", "archive/sessions_v2/holidays.txt"]
    pd.testing.assert_frame_equal(second[second["date"] <= "2026-11-20"].reset_index(drop=True),
                                  first.reset_index(drop=True), check_categorical=False, check_dtype=False)
    stored = pd.read_parquet(io.BytesIO(gh.files["archive/sessions_v2/2026-11.parquet"]))
    assert stored["date"].nunique() == 20 and len(stored) == 40

    # the same process again: no re-download, no upload
    gets = gh.gets
    gh.puts.clear()
    bc.load_archive(dt.date(2026, 9, 21), dt.date(2026, 11, 27), fetch=fake_nse([]), today=today)
    remote.wait()
    assert gh.gets == gets and gh.puts == []
    assert remote.status()["kept"] and remote.status()["months"] == 3


def test_a_month_saved_meanwhile_by_another_server_is_merged_not_overwritten(gh, tmp_path, monkeypatch):
    today = dt.date(2026, 11, 28)
    fresh_disk(monkeypatch, tmp_path / "a")
    bc.load_archive(dt.date(2026, 11, 2), dt.date(2026, 11, 13), fetch=fake_nse([]), today=today)
    remote.wait()
    # another server adds a session the first does not have
    other = pd.read_parquet(io.BytesIO(gh.files["archive/sessions_v2/2026-11.parquet"]))
    extra = other[other["date"] == other["date"].max()].assign(date=pd.Timestamp("2026-11-20"))
    gh.files["archive/sessions_v2/2026-11.parquet"] = remote._to_bytes(pd.concat([other, extra]))
    # this server then fetches the next week and saves over a sha that has moved
    bc.load_archive(dt.date(2026, 11, 2), dt.date(2026, 11, 18), fetch=fake_nse([]), today=today)
    remote.wait()
    stored = pd.read_parquet(io.BytesIO(gh.files["archive/sessions_v2/2026-11.parquet"]))
    assert pd.Timestamp("2026-11-20") in set(stored["date"])          # theirs kept
    assert stored["date"].nunique() == 14                              # 13 of ours + 1 of theirs
    assert not stored.duplicated(["date", "isin"]).any()
    assert remote.status()["error"] is None


def test_an_unreachable_repository_falls_back_to_nse_and_saves_nothing_blind(gh, tmp_path, monkeypatch):
    gh.fail = True
    fresh_disk(monkeypatch, tmp_path)
    calls = []
    out = bc.load_archive(dt.date(2026, 11, 2), dt.date(2026, 11, 6), fetch=fake_nse(calls),
                          today=dt.date(2026, 11, 28))
    remote.wait()
    assert out["date"].nunique() == 5 and len(calls) == 5
    assert gh.files == {} and "could not reach GitHub" in remote.status()["error"]


def test_without_settings_nothing_is_kept_and_the_archive_works_as_before(tmp_path, monkeypatch):
    monkeypatch.delenv("VYAPTI_STORE_REPO", raising=False)
    monkeypatch.delenv("VYAPTI_STORE_TOKEN", raising=False)
    assert remote.configure() is None
    fresh_disk(monkeypatch, tmp_path)
    out = bc.load_archive(dt.date(2026, 11, 2), dt.date(2026, 11, 6), fetch=fake_nse([]), today=dt.date(2026, 11, 28))
    assert out["date"].nunique() == 5 and remote.status() == {"kept": False}


def test_settings_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("VYAPTI_STORE_REPO", "owner/data")
    monkeypatch.setenv("VYAPTI_STORE_TOKEN", "tok")
    monkeypatch.setenv("VYAPTI_STORE_PATH", "/nse/")
    try:
        s = remote.configure()
        assert (s.repo, s.path, s.branch) == ("owner/data", "nse", None)
        assert s._url("indices/2026-11.parquet").endswith("/repos/owner/data/contents/nse/indices/2026-11.parquet")
    finally:
        monkeypatch.delenv("VYAPTI_STORE_REPO")
        remote.configure()


def test_the_data_page_says_where_the_archive_is_kept_in_ist_and_in_months(gh, tmp_path, monkeypatch):
    from ui.tabs.tab_data import archive_home_note

    fresh_disk(monkeypatch, tmp_path / "a")
    bc.load_archive(dt.date(2026, 11, 2), dt.date(2026, 11, 13), fetch=fake_nse([]), today=dt.date(2026, 11, 28))
    remote.wait()
    s = remote.status()
    assert str(s["saved_at"].tz) == "Asia/Kolkata"                     # the app's clock, not the server's
    note = archive_home_note(s)
    assert "(1 month, last saved " in note and note.split("last saved ")[1].split(")")[0].endswith(" IST")

    base = {"kept": True, "repo": "owner/vyapti-data", "path": "archive", "error": None, "saved_at": None}
    assert "(62 months)" in archive_home_note({**base, "months": 62})
    first = archive_home_note({**base, "months": 0})                   # the first save still on its way
    assert "first time" in first and "0 month" not in first
    utc = pd.Timestamp("2026-12-14 14:11", tz="UTC")
    assert "last saved 14 Dec 19:41 IST" in archive_home_note({**base, "months": 3, "saved_at": utc})
    bad = archive_home_note({**base, "months": 3, "error": "GitHub said <b>403</b>"})
    assert "could not be reached" in bad and "403" not in bad          # GitHub's own words are in the log


def test_two_saves_of_one_month_in_turn_keep_the_longer(gh, tmp_path, monkeypatch):
    """Two runs that both compared themselves with the repository, then saved one after the other: the
    second named the sha the first had just written, and replaced its month with fewer sessions."""
    fresh_disk(monkeypatch, tmp_path)
    cols, text = ["date", "isin"], ("symbol", "isin", "series")
    day = fake_nse([])
    week = bc.weekdays(dt.date(2026, 11, 2), dt.date(2026, 11, 6))
    full = pd.concat([day(d).assign(date=pd.Timestamp(d)) for d in week])
    short = full[full["date"] < "2026-11-06"]
    remote._push_lock.acquire()                            # both compare first …
    try:
        for frame in (full, short):
            remote.save(tmp_path, bc.STORE, "holidays.txt", frame, cols, text)
    finally:
        remote._push_lock.release()                        # … then save in turn
    remote.wait()
    assert pd.read_parquet(io.BytesIO(gh.files["archive/sessions_v2/2026-11.parquet"]))["date"].nunique() == 5


def test_an_unreadable_month_is_reported_and_the_run_goes_on(gh, tmp_path, monkeypatch):
    gh.files["archive/sessions_v2/2026-11.parquet"] = b"not a parquet file"
    fresh_disk(monkeypatch, tmp_path)
    out = bc.load_archive(dt.date(2026, 11, 2), dt.date(2026, 11, 6), fetch=fake_nse([]), today=dt.date(2026, 11, 28))
    remote.wait()
    assert out["date"].nunique() == 5 and "could not be read" in remote.status()["error"]
    assert gh.files["archive/sessions_v2/2026-11.parquet"] == b"not a parquet file"     # nothing saved blind
