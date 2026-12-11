"""
test_gold_detectors.py — the three detectors the gold studies reuse, moved
verbatim on 2026-12-10 into studies/shared_tools/gold_pullback_detector.py (R37/R38/R39/R48
first pullback), studies/shared_tools/gold_hourly_break_detector.py (R43 hourly two-close
breakout) and studies/shared_tools/gold_level_break_detector.py (R44 daily/weekly level
breaks). The checks are the detector checks of the original studies' own
self-tests, unchanged, as assertions. Synthetic bars only; no files, no network.
"""
import os
import statistics
import sys
from datetime import date, datetime, timedelta, timezone

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
import gold_pullback_detector as FP  # noqa: E402
import gold_hourly_break_detector as B1  # noqa: E402
import gold_level_break_detector as B2  # noqa: E402
import history_study_convert as C  # noqa: E402

UTC = timezone.utc


# ── first pullback (gold_pullback_detector) ──────────────────────────────────

def _leg():
    """Synthetic H4 bars: range low 1.8873, rally to 1.9257, D1 ATR 0.0120
    (2 ATR = 0.0240; the impulse is 0.0384 = 3.2 ATR)."""
    O, H, L, Cl = [], [], [], []

    def bar(o, h, l, c):
        O.append(o), H.append(h), L.append(l), Cl.append(c)
    for _ in range(125):                      # bars 0-124: a range with lows at 1.8950
        bar(1.9000, 1.9020, 1.8950, 1.9000)
    bar(1.8960, 1.8980, 1.8873, 1.8900)       # 125: the anchor, a new 120-bar low
    for h, l in ((1.8990, 1.8890), (1.9040, 1.8960), (1.9100, 1.9030), (1.9200, 1.9100), (1.9257, 1.9180)):
        bar(l + 0.0010, h, l, h - 0.0010)     # 126-130: the impulse; qualified at 129's close
    bar(1.9240, 1.9250, 1.9105, 1.9150)       # 131: first pullback; 38.2% level 1.9110312
    for _ in range(69):                       # 132-200: drift at 1.9200
        bar(1.9200, 1.9220, 1.9150, 1.9200)
    n = len(O)
    return {"O": O, "H": H, "L": L, "C": Cl}, [0.0120] * n, [1] * n


def _run(b, atr, tr, level=0.382, **kw):
    return FP.find_entries(b["O"], b["H"], b["L"], atr, tr, level, **kw)


def _copy(b):
    return {k: list(v) for k, v in b.items()}


def test_planted_leg_enters_once_at_38_and_never_reaches_50():
    b, atr, tr = _leg()
    lvl = 1.9257 - 0.382 * (1.9257 - 1.8873)
    en, _ = _run(b, atr, tr)
    assert len(en) == 1 and en[0]["bar"] == 131 and abs(en[0]["fill"] - lvl) < 1e-12
    assert en[0]["A"] == 1.8873 and en[0]["B"] == 1.9257 and en[0]["anchor_bar"] == 125
    en50, legs50 = _run(b, atr, tr, level=0.5)
    assert en50 == [] and legs50["expired qualified"] == 1


def test_impulse_and_anchor_rules():
    b, atr, tr = _leg()
    en_s, legs_s = _run(b, [0.0200] * len(atr), tr)        # 2 ATR = 0.0400 > the 0.0384 impulse
    assert en_s == [] and legs_s["qualified impulses"] == 0 and legs_s["anchors"] == 1
    b2 = _copy(b)
    b2["L"][10] = 1.8860                                   # a lower low 115 bars before the anchor
    assert _run(b2, atr, tr)[0] == []
    b2 = _copy(b)
    b2["L"][125] = 1.8950                                  # equal to the range lows: not strictly lower
    b2["L"][126] = 1.8960
    assert _run(b2, atr, tr)[0] == []
    b2 = _copy(b)
    b2["H"][125] = 1.9400                                  # the anchor bar's own high is not the impulse
    en2, _ = _run(b2, atr, tr)
    assert len(en2) == 1 and en2[0]["bar"] == 131 and en2[0]["B"] == 1.9257


def test_resting_order_fill_and_gap():
    b, atr, tr = _leg()
    lvl = 1.9257 - 0.382 * (1.9257 - 1.8873)
    b2 = _copy(b)
    b2["H"][131] = 1.9300                                  # a new high on the fill bar does not move the order
    en2, _ = _run(b2, atr, tr)
    assert len(en2) == 1 and abs(en2[0]["fill"] - lvl) < 1e-12
    b2 = _copy(b)
    b2["O"][131] = 1.9100                                  # opens below the level: filled at the open
    en2, _ = _run(b2, atr, tr)
    assert len(en2) == 1 and en2[0]["fill"] == 1.9100 and en2[0]["gap_open"]
    b2 = _copy(b)
    lvl50 = 1.9257 - 0.5 * (1.9257 - 1.8873)
    b2["L"][131] = lvl50                                   # a low exactly at the level is a touch
    en2, _ = _run(b2, atr, tr, level=0.5)
    assert len(en2) == 1 and en2[0]["bar"] == 131 and en2[0]["fill"] == lvl50
    b2 = _copy(b)
    b2["L"][129] = 1.9070                                  # a dip before the leg qualifies is not an entry
    en2, _ = _run(b2, atr, tr)
    assert len(en2) == 1 and en2[0]["bar"] == 131


def test_trend_filter_window_replacement_and_warm_up():
    b, atr, tr = _leg()
    b2 = _copy(b)
    b2["L"][140] = 1.9100
    tr2 = list(tr)
    tr2[131] = -1                                          # the first touch comes against the 13-week direction
    en2, lg2 = _run(b2, atr, tr2)
    assert en2 == [] and lg2["touches against the 13-week direction (no trade)"] == 1
    assert len(_run(b2, atr, tr2, use_trend=False)[0]) == 1
    tr3 = list(tr)
    tr3[131] = 0
    assert _run(b, atr, tr3)[0] == []
    assert _run(b, atr, tr, window=5)[0] == [] and len(_run(b, atr, tr, window=6)[0]) == 1
    b2 = _copy(b)
    b2["L"][127] = 1.8800                                  # a lower low before qualification replaces the leg
    _, lg2 = _run(b2, atr, tr)
    assert lg2["replaced by a lower low before a touch"] == 1 and lg2["anchors"] == 2
    atr_w = list(atr)
    atr_w[125] = None
    assert _run(b, atr_w, tr)[0] == []


def test_mirror_negates_and_swaps_high_low_and_trend():
    bars = {"O": [1.0, 2.0], "H": [1.5, 2.5], "L": [0.5, 1.5], "C": [1.2, 2.2]}
    assert FP.mirrored(bars, [1, None]) == ([-1.0, -2.0], [-0.5, -1.5], [-1.5, -2.5], [-1.2, -2.2], [-1, None])


def test_context_uses_completed_sessions_only():
    d1, start = {}, date(2006, 1, 2)
    days = [start + timedelta(days=k) for k in range(200) if (start + timedelta(days=k)).weekday() < 5][:90]
    for k, d in enumerate(days):
        t = datetime(d.year, d.month, d.day, 17, 0, tzinfo=C.NY) - timedelta(days=1)
        c = 1.0 + 0.001 * k if k < 89 else 0.5            # rising closes; the last session collapses
        h, l = (c + 0.005, c - 0.005) if k < 89 else (1.2, 0.4)
        d1[t.astimezone(UTC)] = (c, h, l, c)
    sess = FP.session_table(d1)
    t_last = sorted(d1)[89]
    a, trn = FP.bar_context([t_last, t_last + timedelta(days=1)], sess)
    assert abs(a[0] - 0.010) < 1e-9 and trn[0] == 1
    assert a[1] > 0.05 and trn[1] == -1
    a, trn = FP.bar_context([sorted(d1)[14], sorted(d1)[65]], sess)
    assert a[0] is None and trn[1] is None


# ── hourly two-close breakout (gold_hourly_break_detector) ───────────────────

def _bars(rows, start=datetime(2008, 1, 7, 10, tzinfo=UTC)):
    return {"opens": [start + timedelta(hours=i) for i in range(len(rows))],
            "O": [r[0] for r in rows], "H": [r[1] for r in rows], "L": [r[2] for r in rows],
            "C": [r[3] for r in rows]}


def _four_fakes_rows():
    """One level: swing high 1.0050 at bar 10 (confirmed at 15, usable from 16),
    four fakes, then a confirmation at bars 28-29."""
    flat = (1.0000, 1.0010, 0.9990, 1.0000)
    rows = [flat] * 10 + [(1.0000, 1.0050, 0.9995, 1.0040)] + [flat] * 9
    closes = (1.0055, 1.0045, 1.0052, 1.0049, 1.0053, 1.0048, 1.0054, 1.0047)   # bars 20-27
    rows += [(1.0045, 1.0060, 1.0042, c) for c in closes]                     # equal highs: no swing
    rows += [(1.0050, 1.0062, 1.0045, 1.0060), (1.0058, 1.0062, 1.0052, 1.0058)]   # 28 event, 29 confirms
    rows += [(1.0050, 1.0055, 1.0035, 1.0040), (1.0040, 1.0066, 1.0040, 1.0065)]   # 30-31: level ended
    rows += [(1.0060, 1.0062, 1.0055, 1.0060)] * 30
    return rows


def test_hourly_swings_are_strict_with_a_k_bar_delay():
    H = [1.0010] * 30
    H[10] = 1.0050
    assert B1.confirmed_swings(H) == [(15, 10, 1.0050)]
    H2 = list(H)
    H2[12] = 1.0050
    assert B1.confirmed_swings(H2) == []
    H3 = list(H)
    H3[15] = 1.0051
    assert (15, 10, 1.0050) not in B1.confirmed_swings(H3)
    H4 = list(H)
    H4[16] = 1.0051
    assert (15, 10, 1.0050) in B1.confirmed_swings(H4)


def test_hourly_events_fresh_close_fake_and_replacement():
    flat = (1.0000, 1.0010, 0.9990, 1.0000)
    rows = [flat] * 10 + [(1.0000, 1.0050, 0.9995, 1.0040)] + [flat] * 4
    rows += [(1.0040, 1.0049, 1.0030, 1.0045), (1.0045, 1.0060, 1.0040, 1.0055)] + [flat] * 10
    b = _bars(rows)
    ev, _ = B1.find_events(b["C"], b["H"])
    assert [e["bar"] for e in ev] == [16] and ev[0]["level"] == 1.0050
    rows_eq = list(rows)
    rows_eq[17] = (1.0055, 1.0056, 1.0049, 1.0050)
    b = _bars(rows_eq)
    assert B1.find_events(b["C"], b["H"])[0][0]["fake"] is True
    rows_pre = list(rows)
    rows_pre[15] = (1.0045, 1.0049, 1.0040, 1.0049)
    rows_pre[16] = (1.0049, 1.0049, 1.0040, 1.0048)
    b = _bars(rows_pre)
    assert B1.find_events(b["C"], b["H"])[0] == []
    rows_c = [flat] * 10 + [(1.0000, 1.0050, 0.9995, 1.0040)] + [flat] * 9
    rows_c += [(1.0000, 1.0030, 0.9995, 1.0020)] + [flat] * 9          # swing 1.0030 at 20, conf 25
    rows_c += [(1.0030, 1.0040, 1.0025, 1.0035)] + [flat] * 3 + [(1.0040, 1.0055, 1.0040, 1.0052)] + [flat] * 5
    b = _bars(rows_c)
    ev, cnt = B1.find_events(b["C"], b["H"])
    assert ev[0]["bar"] == 30 and ev[0]["level"] == 1.0030 and cnt["levels replaced unbroken"] == 1


def test_four_fakes_then_a_confirmation():
    b = _bars(_four_fakes_rows())
    ev, cnt = B1.find_events(b["C"], b["H"])
    assert [e["bar"] for e in ev] == [20, 22, 24, 26, 28]
    assert [e["fake"] for e in ev] == [True] * 4 + [False]
    assert cnt["levels broken (confirmed)"] == 1 and all(e["bar"] != 31 for e in ev)


def test_retest_limit_window():
    O = [1.0060] * 40
    L = [1.0055] * 40
    L[13] = 1.0048
    assert B1.retest_fill(O, L, 10, 1.0050) == (13, 1.0050)
    O2 = list(O)
    O2[13] = 1.0045
    assert B1.retest_fill(O2, L, 10, 1.0050) == (13, 1.0045)
    L3 = [1.0055] * 40
    L3[22] = 1.0049
    assert B1.retest_fill(O, L3, 10, 1.0050) == (22, 1.0050)
    L4 = [1.0055] * 40
    L4[23] = 1.0049
    assert B1.retest_fill(O, L4, 10, 1.0050) == (None, "expired")
    assert B1.retest_fill(O[:15], L[:15], 10, 1.0040) == (None, "end of data")


def test_hourly_atr_uses_completed_sessions_only():
    d1 = {}
    t0 = datetime(2008, 1, 6, 22, tzinfo=UTC)              # Monday 2008-01-07 session
    day, k = t0, 0
    while k < 16:
        if C.session_day(day).weekday() < 5:
            d1[day] = (1.0, 1.0 + 0.0010 * (k + 1), 1.0, 1.0)
            k += 1
        day += timedelta(days=1)
    ts = sorted(d1)
    sess = B1.session_table(d1)
    a = B1.bar_atr([ts[15] + timedelta(hours=3)], sess)[0]
    assert abs(a - statistics.fmean([0.0010 * (k + 1) for k in range(1, 15)])) < 1e-12
    assert B1.bar_atr([ts[14] + timedelta(hours=3)], sess)[0] is None
    d1b = dict(d1)
    d1b[ts[15]] = (1.0, 1.5, 1.0, 1.0)
    assert B1.bar_atr([ts[15] + timedelta(hours=3)], B1.session_table(d1b))[0] == a


# ── daily/weekly level breaks (gold_level_break_detector) ────────────────────

def _sess(highs, lows, start=date(2008, 1, 7)):
    days, d = [], start
    while len(days) < len(highs):
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    return {"days": days, "H": list(highs), "L": list(lows)}


def test_weekly_bars_and_levels():
    wk = B2.weeks(_sess([1.0] * 20, [0.9] * 20))
    assert len(wk) == 4 and wk[0][2] == 4 and wk[1][2] == 9
    H = [1.00] * 30
    H[10] = 1.05
    lv = [x for x in B2.htf_levels(_sess(H, [0.9] * 30)) if x["src"] == "D"]
    assert [(x["price"], x["usable_k"], x["expire_k"]) for x in lv] == [(1.05, 14, 130)]
    H2 = [1.00] * 30
    H2[10] = H2[13] = 1.05
    assert [x for x in B2.htf_levels(_sess(H2, [0.9] * 30)) if x["src"] == "D"] == []
    Hw = [1.00] * 40
    Hw[12] = 1.08                                          # week 2 (sessions 10-14)
    lvw = [x for x in B2.htf_levels(_sess(Hw, [0.9] * 40)) if x["src"] == "W"]
    assert [(x["price"], x["usable_k"], x["expire_k"]) for x in lvw] == [(1.08, 25, 534)]


def test_daily_trend_and_mirror():
    Hs = [1.0] * 40
    Ls = [0.9] * 40
    Hs[5], Hs[15] = 1.10, 1.20
    Ls[10], Ls[20] = 0.80, 0.85
    st = _sess(Hs, Ls)
    tr = B2.trend_by_k(st, 40)
    assert tr[23] == 0 and tr[24] == 1
    Ls2 = list(Ls)
    Ls2[20] = 0.75
    assert B2.trend_by_k(_sess(Hs, Ls2), 40)[30] == 0
    Hs3 = list(Hs)
    Hs3[15] = 1.05
    assert B2.trend_by_k(_sess(Hs3, Ls2), 40)[30] == -1
    assert B2.trend_by_k(B2.mirror_sess(st), 40)[30] == -1


def test_level_break_events():
    lv = [{"price": 1.0050, "src": "D", "usable_k": 2, "expire_k": 50, "consumed_bar": None},
          {"price": 1.0080, "src": "W", "usable_k": 2, "expire_k": 50, "consumed_bar": None},
          {"price": 1.0200, "src": "D", "usable_k": 2, "expire_k": 50, "consumed_bar": None}]
    kk = [0, 0, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]
    Cl = [1.0000, 1.0000, 1.0000, 1.0060, 1.0040, 1.0090, 1.0095, 1.0100, 1.0100, 1.0100, 1.0100, 1.0100]
    ev, cnt = B2.find_events(Cl, kk, [dict(x) for x in lv])
    assert all(e["bar"] >= 2 for e in ev)
    assert ev[0]["bar"] == 3 and ev[0]["fake"]
    assert ev[1]["bar"] == 5 and ev[1]["level"] == 1.0080 and not ev[1]["fake"]
    assert cnt["levels consumed by confirmations"] == 2 and len(ev) == 2
    ev_eq, _ = B2.find_events([1.0, 1.0, 1.006, 1.005, 1.0], [0, 2, 2, 2, 2],
                              [{"price": 1.0050, "src": "D", "usable_k": 2, "expire_k": 50, "consumed_bar": None}])
    assert ev_eq and ev_eq[0]["fake"] is True
    lv2 = [{"price": 1.0050, "src": "D", "usable_k": 3, "expire_k": 50, "consumed_bar": None}]
    ev2, cnt2 = B2.find_events([1.0, 1.0, 1.006, 1.007, 1.0, 1.006, 1.007], [0, 0, 0, 3, 3, 3, 3], lv2)
    assert ev2 == [] and cnt2["levels already exceeded when usable"] == 1
    lv3 = [{"price": 1.0050, "src": "D", "usable_k": 1, "expire_k": 4, "consumed_bar": None}]
    ev3, cnt3 = B2.find_events([1.0, 1.0, 1.0, 1.0, 1.006, 1.007], [1, 1, 2, 3, 4, 4], lv3)
    assert ev3 == [] and cnt3["levels expired unbroken"] == 1


def test_prepare_counts_completed_sessions_per_hour():
    day = date(2008, 1, 8)
    d1, h1 = {}, {}
    for i in range(3):
        t0 = datetime(day.year, day.month, day.day, 0, tzinfo=UTC) + timedelta(days=i) - timedelta(hours=2)
        d1[t0] = (1.0, 1.1, 0.9, 1.0)
        for h in range(24):
            h1[t0 + timedelta(hours=h)] = (1.0, 1.01, 0.99, 1.0)
    bars, sess = B2.prepare(h1, d1)
    assert bars["k"][:24] == [0] * 24 and bars["k"][24:48] == [1] * 24 and bars["k"][48:] == [2] * 24
    assert len(sess["days"]) == 3 and bars["atr"] == [None] * 72
