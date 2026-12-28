import pandas as pd

from breadth import narrative, study


def view(rb, cb, rel=0.1, zone=None, days=3, trend="RISING", adv=300, dec=200):
    n = 30
    idx = pd.bdate_range("2026-01-01", periods=n)
    z = zone or ("OVERSOLD" if rb < 0.42 else "OVERBOUGHT" if rb > 0.50 else "NEUTRAL")
    return pd.DataFrame({
        "Relative_Breadth": [0.45] * (n - days) + [rb] * days, "Custom_Breadth": cb, "Rel_AD_Ratio": rel,
        "Zone": z, "Days_In_Zone": days, "Direction": "IMPROVING" if cb > rb else "DETERIORATING",
        "Momentum": "POSITIVE" if rel > 0 else "NEGATIVE", "Breadth_Trend": trend,
        "Advances": adv, "Declines": dec, "AD_Ratio": adv / dec,
    }, index=idx)


ZEV = pd.DataFrame({"Time_%": [5, 45, 50]}, index=["OVERSOLD", "NEUTRAL", "OVERBOUGHT"])
CEV = pd.DataFrame({"Times": [21, 21, 61, 5],
                    "N_1M": [20, 20, 60, 4], "Up_1M_%": [70, 65, 62, 60], "Avg_1M_%": [2.5, 1.8, 1.0, 0.5]},
                   index=["OS_IN", "OS_OUT", "OB_IN", "OB_OUT"])
BASE = pd.Series({"Up_1M_%": 62.0, "Avg_1M_%": 1.0})


def text(paras):
    return " ".join(paras)


def test_oversold_no_turn():
    v = view(0.37, 0.35, rel=-0.2)
    t = text(narrative.reading(v, v, ZEV, [("OS_IN", 2)], "Stocks"))
    assert "below the 0.42 oversold line for 3 sessions" in t
    assert "so participation is **deteriorating**. Daily momentum agrees" in t
    assert "no sign of a turn yet" in t
    assert "breadth turned oversold (2 sessions ago)" in t
    w = narrative.watch(v, CEV, BASE, "IDX")
    assert "rising 0.050 to get back above 0.42" in w[1] and "Of the 20 past times" in w[1]


def test_overbought_common_note_and_fade():
    v = view(0.52, 0.51, rel=0.3)
    t = text(narrative.reading(v, v, ZEV, [], "Stocks"))
    assert "overbought readings are common" in t and "starting to fade" in t
    assert "does not agree: the 3-session average" in t
    assert narrative.watch(v, CEV, BASE, "IDX")[1].startswith("**The exit:** Relative Breadth falling 0.020")


def test_neutral_after_oversold_exit():
    v = view(0.44, 0.46, rel=0.2, trend="FALLING")
    t = text(narrative.reading(v, v, ZEV, [("OS_OUT", 0), ("OS_IN", 6)], "Stocks"))
    assert "turned oversold (6 sessions ago), then climbed out of oversold (in the latest session)" in t
    assert "move out of oversold is holding" in t and "trend is **falling**" in t
    w = narrative.watch(v, CEV, BASE, "IDX")
    assert "a fall of 0.020" in w[0] and "a rise of 0.060" in w[1]


def test_percentile_wording():
    v = view(0.37, 0.35)
    t = text(narrative.reading(v, v, ZEV, [], "Stocks"))
    assert "lower than" in t
    assert study.CROSSING_VERB["OS_OUT"] in narrative.reading(v, v, ZEV, [("OS_OUT", 1)], "Stocks")[0]


def test_watch_says_when_a_crossing_is_too_rare_to_read():
    v = view(0.52, 0.51, rel=0.3)
    exit_item = narrative.watch(v, CEV, BASE, "IDX")[1]
    assert "It has happened 5 times before here" in exit_item and "%" not in exit_item.split("0.50.")[1]


def test_a_crossing_too_recent_to_measure_is_not_said_never_to_have_happened():
    from breadth.narrative import _evidence
    cev = CEV.copy()
    key = cev.index[0]
    cev.loc[key, ["Times", "N_1M"]] = [1, 0]
    said = _evidence(cev, BASE, key, "X")
    assert "not happened" not in said and "happened 1 time before" in said
    cev.loc[key, "Times"] = 0
    assert "has not happened before" in _evidence(cev, BASE, key, "X")


def test_neutral_is_read_from_the_zone_it_left_last():
    """Out of oversold nine sessions ago, up through overbought and out of that yesterday: breadth is
    cooling off from overbought, not 'holding its move out of oversold'."""
    v = view(0.48, 0.47, zone="NEUTRAL")
    recent = [("OB_OUT", 1), ("OB_IN", 4), ("OS_OUT", 9)]
    said = text(narrative.reading(v, v, ZEV, recent, "Stocks"))
    assert "from overbought" in said and "move out of oversold" not in said
