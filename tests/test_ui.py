import datetime

import pandas as pd
import pytest

from breadth import build_analysis
from synthetic import make_market
from ui import charts
from ui.tabs import tab_engine, tab_record, tab_sectors
from ui.verdict import build_read, position


@pytest.fixture(scope="module")
def analysis():
    uni, data = make_market()
    return build_analysis(uni, data, datetime.date(2023, 11, 20), datetime.date(2026, 11, 20))


def test_position():
    assert position(pd.Series([1, 2, 3, 4])) == 1.0
    assert position(pd.Series([1, 3, 4, 2])) == pytest.approx(1 / 3)
    assert position(pd.Series([4, 3, 2, 1])) == 0.0
    assert position(pd.Series([1.0])) == 0.5


def test_read_card_content(analysis):
    r = build_read(analysis)
    assert r["signal"] == analysis.zone
    assert r["trust"]["tier"] in {"favourable", "normal", "unfavourable", "norecord"}
    assert r["signal_class"] in {"buy", "sell", "hold"}
    assert [e["title"] for e in r["evidence"]] == ["Relative Breadth", "Direction", "Momentum",
                                                   "Latest session", "Breadth trend"]
    assert all(0 <= e["value"] <= 1 and e["tone"] in {"supports", "against", "neutral"} for e in r["evidence"])
    assert r["limit"] == analysis.verdict.sentence
    assert "not added into a score" in r["foot"]


def test_record_class_follows_verdict(analysis):
    r = build_read(analysis)
    expected = {"FAVOURABLE": "buy", "UNFAVOURABLE": "sell"}.get(analysis.verdict.label, "hold")
    assert r["signal_class"] == expected


def test_engine_stack_and_heatmap(analysis):
    from breadth.study import events
    view = analysis.panel.tail(130)
    fig = charts.engine_stack(view, analysis.price, "TEST", events(analysis.panel))
    names = {t.name for t in fig.data}
    assert {"Relative Breadth", "Custom Breadth", "TEST", "A/D Ratio"} <= names
    assert not {"A/D Line", "A/D Line 50-session avg"} & names              # the A/D line is not drawn
    assert any(s.y1 == 0.42 and s.type == "rect" for s in fig.layout.shapes)  # the oversold shade
    frame = tab_sectors.heatmap_frame(analysis, view.index[0], view.index[-1])
    assert list(frame.columns) and charts.sector_heatmap(frame).data



def test_engine_stack_hovers_read_as_the_tables_do(analysis):
    """Every Home hover is "Name: value": breadth to three decimals, the A/D ratio itself (not the log it
    is drawn on) without Plotly's "Name : value"."""
    from breadth.study import events
    from ui.theme import apply_default_hover
    view = analysis.panel.tail(130)
    fig = charts.engine_stack(view, analysis.price, "TEST", events(analysis.panel))
    apply_default_hover(fig)                                   # as the page does: it must leave these alone
    by = {t.name: t for t in fig.data}
    for name in ("Relative Breadth", "Custom Breadth", "A/D Ratio", "A/D Ratio 10-session avg"):
        assert by[name].hovertemplate == "%{fullData.name}: %{customdata[0]}<extra></extra>", name
    last = view.iloc[-1]
    assert by["Relative Breadth"].customdata[-1][0] == f"{last['Relative_Breadth']:.3f}"
    assert by["A/D Ratio"].customdata[-1][0] == f"{last['AD_Ratio']:.2f}"

def test_page_tables(analysis):
    view = analysis.panel.tail(130)
    stats = tab_engine.window_stats(view)
    assert list(stats["Series"]) == ["Relative Breadth", "Custom Breadth", "Relative A/D Ratio", "A/D Ratio"]
    assert len(tab_record.zone_cards(analysis)) == 4
    assert list(tab_record.zone_table(analysis)["Zone"]) == ["Oversold", "Neutral", "Overbought", "Any session"]
    assert len(tab_record.crossing_table(analysis)) == 4
    log = tab_engine.crossing_log(analysis, view)
    assert log.empty or log["Date"].is_monotonic_decreasing


def test_tape_symbols_are_unique_and_short():
    import app
    names = ["Consumer Discretionary", "Consumer Staples", "Information Technology", "Some New Long Sector Name"]
    syms = [app.tape_symbol(n) for n in names]
    assert len(set(syms)) == len(syms) and all(len(s) <= 12 for s in syms)


def test_window_view(analysis):
    import app
    v = app.window_view(analysis, "3M")
    assert v.index[-1] == analysis.asof and (analysis.asof - v.index[0]).days <= 92
    assert app.window_view(analysis, "MAX").index[0] == analysis.panel.index[0]
    assert app.window_view(analysis, "YTD").index[0].year == analysis.asof.year


def test_overbought_note_is_not_a_risk(analysis):
    """'Overbought is common here' is a neutral note; only a real risk takes the short colour."""
    r = build_read(analysis)
    assert not (r.get("risk") or "").startswith("Overbought is common")
    if r.get("note"):
        assert r["note"].startswith("Overbought is common") and analysis.zone == "OVERBOUGHT"


def test_run_log_record_line(analysis):
    import app
    line = app._record_line(analysis)
    assert line and line[0].isupper() and "\n" not in line
    card = app._result_card(analysis)
    assert {"As of", "Universe", "History", "Zone", "Direction", "Record", "Sectors"} <= set(card)


def test_signed_format():
    from ui import format as fmt
    assert fmt.signed(1.234) == "+1.23" and fmt.signed(-0.641) == "−0.64"
    assert fmt.signed(0.001) == "0.00" and fmt.signed(float("nan")) == fmt.DASH
    assert fmt.signed(1234.5, 1) == "+1,234.5"


def test_daily_table_screen_and_csv(analysis):
    from ui.tabs import tab_data
    raw = tab_data.daily_table(analysis.panel.tail(30))
    shown = tab_data.display_table(raw)
    assert "Rel Breadth" in shown and "Rel A/D" in shown and "Coverage" in shown
    assert raw["Rel A/D Ratio"].dtype.kind == "f"                       # the CSV stays numeric
    assert all(v[0] in "+−0—" for v in shown["Rel A/D"])                 # the screen signs momentum
    assert all(v.endswith("%") or v == "—" for v in shown["Coverage"])


def test_method_panels_are_prose_rows():
    from ui.tabs import tab_method
    html = tab_method.method_html(tab_method.OSCILLATORS)
    assert html.count('class="lookback-row prose"') == len(tab_method.OSCILLATORS)
    assert html.count('class="role"') == len(tab_method.OSCILLATORS)    # every oscillator names its role
    assert 'class="role"' not in tab_method.method_html(tab_method.COUNTING)


def test_pages_registered_before_and_after_a_run():
    """One page table serves both navigations, so every address a browser can hold resolves
    in a fresh session (before Run) as well as after one."""
    import app
    paths = [p[3] for p in app.PAGES]
    assert len(set(paths)) == len(paths) == 5
    assert [p[1] for p in app.PAGES] == ["Breadth Engine", "Record", "Sectors", "Data", "Method"]
    assert callable(app._hidden_pages)


def test_sector_heatmap_hover_is_a_finished_label(analysis):
    """The hover prints labels made in Python; a %{customdata} placeholder printed itself under unified hover."""
    frame = tab_sectors.heatmap_frame(analysis, analysis.panel.index[-130], analysis.panel.index[-1])
    tr = charts.sector_heatmap(frame).data[0]
    assert "customdata" not in tr.hovertemplate and "%{text}" in tr.hovertemplate
    cells = [c for row in tr.text for c in row if c]
    assert cells and all(c.split(" · ")[1] in {"oversold", "neutral", "overbought"} for c in cells)


def test_stale_project_modules_are_dropped_only_when_their_code_changed(tmp_path):
    import types

    import app
    fake = {"breadth": types.SimpleNamespace(_code_stamp=1.0), "breadth.pipeline": object(), "ui.theme": object(),
            "config": object(), "logger_config": object(), "pandas": object()}
    assert app.drop_stale_modules(1.0, fake) == [] and len(fake) == 6        # same code: nothing dropped
    dropped = app.drop_stale_modules(2.0, fake)                               # newer files on disk
    assert sorted(dropped) == ["breadth", "breadth.pipeline", "config", "ui.theme"]
    assert set(fake) == {"logger_config", "pandas"}                           # the console and libraries stay
    assert app.drop_stale_modules(3.0, {"pandas": object()}) == []            # nothing loaded yet

    (tmp_path / "breadth").mkdir()
    (tmp_path / "ui").mkdir()
    for f in ("breadth/a.py", "ui/b.py", "config.py"):
        (tmp_path / f).write_text("")
    before = app.code_stamp(tmp_path)
    import os
    os.utime(tmp_path / "ui" / "b.py", (before + 10, before + 10))
    assert app.code_stamp(tmp_path) == before + 10


def test_two_sessions_opening_at_once_share_one_import():
    """A second session arriving while the first is still importing the package must wait for it, not
    take the half-imported package (no stamp yet) for stale code and drop it from under the first."""
    import threading
    import time
    import types

    import app
    modules = {"breadth": types.SimpleNamespace(_code_stamp=1.0), "breadth.pipeline": object()}
    made = []

    def importer():                                   # a slow first import, as on a cold start after an update
        if "breadth" not in modules:
            pkg = types.SimpleNamespace()
            modules["breadth"] = pkg
            made.append(pkg)
            time.sleep(0.3)
        return modules["breadth"]

    lock = threading.Lock()
    got = []
    first = threading.Thread(target=lambda: got.append(app.import_project(2.0, modules, importer, lock)))
    first.start()
    time.sleep(0.1)                                   # the second session opens mid-import
    second = threading.Thread(target=lambda: got.append(app.import_project(2.0, modules, importer, lock)))
    second.start()
    first.join(5)
    second.join(5)
    assert len(made) == 1 and got[0] is got[1] is made[0]      # one import, shared; nothing dropped mid-way
    assert made[0]._code_stamp == 2.0 and "breadth.pipeline" not in modules   # the stale code did go, once


def test_no_index_notice_only_where_an_index_was_expected(analysis):
    """The commodity and currency lists and the ETF 30 are measured on their basket by design; only
    a universe with an index of its own, and no usable history for it, gets the notice."""
    import copy

    import app
    basket = copy.copy(analysis)
    basket.universe = copy.copy(analysis.universe)
    basket.universe.kind, basket.universe.benchmark, basket.uses_index = "Commodities", None, False
    assert not basket.expects_index
    assert "No index price" not in {n["title"] for n in app.notices_for(basket, basket.asof.date())}
    assert build_read(basket)["caveat"] is None
    missing = copy.copy(basket)
    missing.universe = copy.copy(analysis.universe)        # has an index (benchmark set), none came back
    assert missing.expects_index
    assert "No index price" in {n["title"] for n in app.notices_for(missing, missing.asof.date())}
