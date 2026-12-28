"""What the pages say, held against the code that makes it."""

import ast
import datetime
import re
from pathlib import Path

import pytest

from breadth import build_analysis, narrative
from breadth.indicators import DIRECTION_BAND
from synthetic import make_market
from ui.tabs import tab_record, tab_sectors
from ui.verdict import _ordinal, build_read

ROOT = Path(__file__).resolve().parents[1]
PAGES = [*sorted((ROOT / "ui" / "tabs").glob("tab_*.py")), ROOT / "app.py"]
LOOSE = {"render_note", "render_control_hint", "caption"}
INPUTS = {"selectbox", "date_input", "text_input", "number_input", "multiselect", "slider", "segmented_control"}


@pytest.fixture(scope="module")
def analysis():
    uni, data = make_market()
    return build_analysis(uni, data, datetime.date(2023, 11, 20), datetime.date(2026, 11, 20))


def _calls(source: str, names: set) -> list:
    return [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call)
            and (getattr(n.func, "id", "") in names or getattr(n.func, "attr", "") in names)]


def test_no_line_stands_loose_between_panels():
    assert _calls("render_note('x')", LOOSE)
    for page in PAGES:
        assert not _calls(page.read_text(encoding="utf-8"), LOOSE), page.name


def test_every_input_has_a_help_note():
    for page in PAGES:
        for c in _calls(page.read_text(encoding="utf-8"), INPUTS):
            assert any(k.arg == "help" for k in c.keywords), f"{page.name}:{c.lineno}"


def test_the_reading_is_true_of_every_session(analysis):
    """Each session of the history read as if it were the latest: what it says of the two lines holds."""
    p, zev = analysis.panel, analysis.zone_evidence
    held = 0
    for i in range(30, len(p)):
        view = p.iloc[:i + 1]
        last = view.iloc[-1]
        cb, rb = last["Custom_Breadth"], last["Relative_Breadth"]
        said = narrative.reading(view, view, zev, [], "Stocks")[1]
        if "is above Relative" in said:
            assert cb > rb
        elif "is below Relative" in said:
            assert cb < rb
        else:
            held += 1
            assert "too close to change the direction" in said and abs(cb - rb) <= DIRECTION_BAND + 1e-9
        mean = view["Rel_AD_Ratio"].tail(3).mean()
        assert f"Relative A/D Ratio is {'positive' if mean > 0 else 'negative'}" in said
    assert held                                      # the case that was said wrongly does occur


def test_what_would_change_it_has_not_happened_already(analysis):
    p, seen = analysis.panel, set()
    for i in range(30, len(p)):
        view = p.iloc[i:i + 1]
        last = view.iloc[0]
        first = narrative.watch(view, analysis.crossing_evidence, analysis.zone_evidence.loc["ALL"], "X")[0]
        if last["Zone"] == "NEUTRAL":
            continue
        seen.add(re.match(r"\*\*(.+?):", first)[1])
        assert ("falling" in first) == (last["Direction"] == "IMPROVING")
    assert len(seen) == 4


def test_a_basket_is_not_called_the_index():
    uni, data = make_market()
    data.benchmark = None
    a = build_analysis(uni, data, datetime.date(2023, 11, 20), datetime.date(2026, 11, 20))
    r = build_read(a)
    assert "the index" not in r["limit"].lower() and "the index" not in r["action"]["prose"]
    assert "{" not in r["action"]["prose"]


def test_no_place_in_a_history_is_the_0th_or_the_100th():
    assert _ordinal(0.001).startswith("1st") and _ordinal(0.999).startswith("99th")


def test_one_episode_is_not_one_episodes(analysis):
    assert tab_record._n(1, "episode") == "1 episode" and tab_record._n(1200, "session") == "1,200 sessions"
    assert "today's" in tab_record.members_note(analysis) and tab_sectors.industries_note(analysis) == ""


def test_a_failure_does_not_show_the_programs_own_words():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert app.count("str(exc)") == 1                # NSE's own refusal, written for a reader
    assert "if type(exc) is ConnectionError else" in app
