"""
test_gold_pullback_fib.py — studies/pullbacks_and_fibs/gold_pullback_fib_study.py
(docs/specs/gold_pullback_fib_spec.md §9). Synthetic bars only; no real gold
statistic is computed here.
"""
import os
import random
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
sys.path.insert(0, os.path.join(_ROOT, "foundation", "tools"))
import gold_pullback_fib_study as G  # noqa: E402
import history_study_convert as C  # noqa: E402
from gold_rule_costs import held_nights  # noqa: E402

F = G.F
UTC = timezone.utc
T0 = datetime(2007, 3, 5, 22, 0, tzinfo=UTC)          # a session open (17:00 New York, EST)
Q = timedelta(minutes=15)
RATES = [(datetime(2000, 1, 1).date(), 5.0)]
FAR = datetime(2030, 1, 1, tzinfo=UTC)


def qbars(rows, start=T0):
    """15-minute bars from (o, h, l, c) rows."""
    return [(start + i * Q, *r) for i, r in enumerate(rows)]


def rw_q(n, seed, start=T0, px=1000.0, vol=0.8, drift=0.0):
    rng = random.Random(seed)
    out, c = [], px
    for i in range(n):
        o = c
        c = o + drift + rng.gauss(0, vol)
        h = max(o, c) + abs(rng.gauss(0, vol / 2))
        lo = min(o, c) - abs(rng.gauss(0, vol / 2))
        out.append((start + i * Q, o, h, lo, c))
    return out


def agg(bars, key):
    groups = {}
    for b in bars:
        groups.setdefault(key(b[0]), []).append(b)
    return [(g[0][0], g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4])
            for g in (groups[k] for k in sorted(groups))]


def era_of(q):
    """H1, H4 (on T0's 4-hour grid) and D (sessions) aggregated from 15-minute bars."""
    return {"M15": q, "H1": agg(q, lambda t: t.replace(minute=0)),
            "H4": agg(q, lambda t: T0 + ((t - T0) // timedelta(hours=4)) * timedelta(hours=4)),
            "D": agg(q, C.session_day)}


def mirror_era(ed):
    return {k: F.mirror(v) for k, v in ed.items()}


@pytest.fixture(scope="module")
def walks():
    """Three 70-day random walks (one trending up, one down, one flat)."""
    n = 70 * 96
    return [era_of(rw_q(n, s, drift=d)) for s, d in ((1, 0.02), (2, -0.02), (3, 0.0))]


@pytest.fixture(scope="module")
def walk_trades(walks):
    out = {}
    for w_i, ed in enumerate(walks):
        for cell in G.CELLS:
            out[(w_i, cell)] = G.run_cell(ed, cell, RATES)
    return out


# ── levels (§3.3) ────────────────────────────────────────────────────────────

def test_levels_pinned():
    Z, stop, target, stretch = G.levels(80.0, 110.0, 10.0)
    assert Z == pytest.approx(110 - 0.382 * 30)
    assert stop == pytest.approx(110 - 15 - 0.5)
    assert target == pytest.approx(110 + 0.27 * 30 - 0.2)
    assert stretch == pytest.approx(110 + 0.618 * 30 - 0.2)
    assert G.target_of(80.0, 110.0, 10.0) == pytest.approx(target)


def test_constants_pinned():
    assert (G.ZONE, G.HALF, G.STOP_BUF_ATR, G.TP_OFF_ATR, G.MIN_STOP_ATR) == (0.382, 0.5, 0.05, 0.02, 0.10)
    assert (G.K4, G.K15, G.WINDOW_H4, G.HOLD_H1) == (4, 4, 30, 120)
    assert (G.SPREAD, G.MIN_RR, F.TP1, F.TP2, F.MAX_STOP_ATR) == (0.50, 3.0, 0.27, 0.618, 1.5)


# ── the setup (§3.2–3.3) ─────────────────────────────────────────────────────

def path_h4(waypoints, legs=6):
    closes = [waypoints[0]]
    for a, b in zip(waypoints, waypoints[1:]):
        closes += [a + (b - a) * (i + 1) / legs for i in range(legs)]
    bars, prev = [], closes[0]
    for i, c in enumerate(closes):
        o = prev
        h = c + 0.1 if c >= o else o + 0.05
        lo = c - 0.1 if c <= o else o - 0.05
        bars.append((T0 + i * timedelta(hours=4), o, h, lo, c))
        prev = c
    return bars


def sess_flat(atr, h4):
    """A session table whose ATR is `atr` for every session of the H4 bars."""
    days = sorted({C.session_day(b[0]) for b in h4} | {C.session_day(h4[0][0]) - timedelta(days=i) for i in range(1, 20)})
    return days, [100.0] * len(days), [None] + [atr] * (len(days) - 1)


def test_a_is_the_bottom_of_the_move_not_the_low_before_the_break():
    # down to 90 (swing low), up to 110 (swing high = level), down to 100, up through 110
    h4 = path_h4([120, 90, 110, 100, 118])
    h4 += [(h4[-1][0] + (i + 1) * timedelta(hours=4), 118 + 0.5 * i, 118.6 + 0.5 * i, 117.9 + 0.5 * i,
            118.5 + 0.5 * i) for i in range(40)]           # a steady rise: no new swing, no new break
    setups = [s for s in G.build_setups(h4, sess_flat(10.0, h4)) if s["side"] == "long"]
    assert len(setups) == 1
    s = setups[0]
    assert s["level"] == pytest.approx(110.1)
    assert s["A"] == pytest.approx(89.9)              # the 90 swing low, not the 100 pullback low
    assert s["order_t"] == h4[s["break_i"]][0] + timedelta(hours=4)
    assert s["touch_deadline"] == h4[s["break_i"] + 30][0] + timedelta(hours=4)
    short = path_h4([120, 90, 110, 100, 118])
    assert [x for x in G.build_setups(short, sess_flat(10.0, short)) if x["side"] == "long"][0]["touch_deadline"] == G.NEVER


def test_no_swing_low_before_the_level_gives_no_a():
    h4 = path_h4([90, 110, 100, 118])                  # the first bar can never be a swing
    s = [s for s in G.build_setups(h4, sess_flat(10.0, h4)) if s["side"] == "long"][0]
    assert s["A"] is None


def test_lower_low_after_the_swing_low_becomes_a():
    # swing low 95, swing high 110 (level), a dip to 92 that is not a confirmed swing before the break
    h4 = path_h4([120, 95, 110, 104, 118])
    s = [s for s in G.build_setups(h4, sess_flat(10.0, h4)) if s["side"] == "long"][0]
    assert s["A"] == pytest.approx(94.9)
    h4b = h4[:20] + [(h4[20][0], h4[20][1], h4[20][2], 91.0, h4[20][4])] + h4[21:]
    sb = [s for s in G.build_setups(h4b, sess_flat(10.0, h4b)) if s["side"] == "long"]
    assert any(x["A"] == pytest.approx(91.0) for x in sb)


# ── waiting for the touch (§3.4) ─────────────────────────────────────────────

def setup(A=80.0, B0=105.0, atr=10.0, deadline=FAR):
    return {"A": A, "B0": B0, "atr": atr, "touch_deadline": deadline}


def test_touch_uses_running_b_frozen_from_earlier_bars():
    q = qbars([(105, 110, 104, 109), (109, 109.5, 98.0, 99.5)])
    st, i, B = G.wait_touch(q, 0, setup())
    assert (st, i, B) == ("touch", 1, 110)             # Z from B 110 is 98.54; from B0 105 it would be 95.45
    q2 = qbars([(105, 106, 104, 105), (105, 105.5, 96.5, 97)])
    assert G.wait_touch(q2, 0, setup())[0] == "end_of_data"     # Z from B 106 = 96.07 < 96.5
    q3 = qbars([(105, 106, 104, 105), (105, 105.5, 96.0, 97)])
    assert G.wait_touch(q3, 0, setup())[:2] == ("touch", 1)


def test_left_without_pullback_and_window():
    q = qbars([(105, 106, 104, 105.5), (105.5, 118, 105, 117)])
    assert G.wait_touch(q, 0, setup())[:2] == ("cancel_tp", 1)  # target from B 106: 106 + 0.27*26 - 0.2 = 112.82
    q2 = qbars([(105, 106, 104, 105.5)] * 5)
    st, i, _ = G.wait_touch(q2, 0, setup(deadline=q2[3][0]))
    assert (st, i) == ("cancel_window", 3)


def test_touch_waits_start_at_the_order_time():
    q = qbars([(100, 101, 90, 95), (105, 106, 104, 105)])
    assert G.wait_touch(q, 1, setup())[0] == "end_of_data"


# ── L: the order waiting at Z (§3.5) ─────────────────────────────────────────

def test_l_fills_at_z_or_gap_open():
    lv = G.levels(80.0, 110.0, 10.0)
    q = qbars([(100, 100.5, 98.0, 99)])
    st, w = G.enter_l(q, 0, lv)
    assert st == "entered" and w["entry"] == pytest.approx(lv[0]) and w["on_bar"]
    assert w["risk"] == pytest.approx(lv[0] - lv[1])
    q2 = qbars([(97.0, 98.0, 96.0, 97.5)])
    st, w = G.enter_l(q2, 0, lv)
    assert st == "entered" and w["entry"] == 97.0 and w["risk"] == pytest.approx(lv[0] - lv[1])
    q3 = qbars([(94.0, 95.0, 93.0, 94.5)])
    assert G.enter_l(q3, 0, lv)[0] == "gap_through_stop"


def test_l_below_1to3_skipped():
    lv = G.levels(108.0, 110.0, 10.0)                  # a tiny move: 1:3 impossible
    assert G.enter_l(qbars([(110, 110, 109, 109.5)]), 0, lv)[0] == "below_1to3"


# ── A and C signals (§3.5) ───────────────────────────────────────────────────

A_ROWS = [(100, 100.5, 99.5, 99.8),    # 0 before the touch
          (99.8, 100.0, 98.0, 98.5),   # 1 touch (Z 98.54): low bar, line max(100.0, 100.5)
          (98.5, 99.0, 97.0, 97.5),    # 2 new low: line max(99.0, 100.0) = 100.0
          (97.5, 99.5, 97.2, 99.4),    # 3 no
          (99.4, 100.3, 99.0, 100.2),  # 4 signal 100.2: 1:3 fails (2.77), passed
          (98.0, 98.2, 97.1, 97.5),    # 5 not a new low (97.1 > 97.0)
          (97.5, 97.8, 96.5, 96.8),    # 6 new low: line max(97.8, 98.2) = 98.2
          (96.8, 98.6, 96.7, 98.5),    # 7 signal 98.5: taken (4.2)
          (98.5, 99, 98, 98.8)]


def test_a_signal_pass_then_take():
    lv = G.levels(80.0, 110.0, 10.0)
    q = qbars(A_ROWS)
    cnt = Counter()
    st, w = G.wait_signal(q, 1, FAR, lv, 10.0, "A", [], cnt=cnt)
    assert st == "entered" and w["i"] == 7 and w["entry"] == 98.5
    assert w["stop"] == pytest.approx(lv[1]) and w["risk"] == pytest.approx(98.5 - lv[1])
    assert w["rr"] == pytest.approx((lv[2] - 98.5 - 0.5) / (98.5 - lv[1] + 0.5))
    assert cnt["signal_passed_1to3"] == 1 and not w["on_bar"]


def test_a_tight_stop_enters_on_the_first_signal():
    lv = G.levels(80.0, 110.0, 10.0)
    st, w = G.wait_signal(qbars(A_ROWS), 1, FAR, lv, 10.0, "A", [], tight=True)
    assert st == "entered" and w["i"] == 4
    assert w["stop"] == pytest.approx(97.0 - 0.5)       # lowest low since the touch - 0.05 ATR


def test_stop_floor_and_too_wide():
    lv = (100.0, 99.9, 200.0, 250.0)                   # stop 0.1 under the zone
    rows = [(100, 100.5, 99.95, 100.2), (100.2, 100.6, 99.95, 100.1), (100.1, 100.8, 100.0, 100.7)]
    st, w = G.wait_signal(qbars(rows), 0, FAR, lv, 10.0, "A", [])
    assert st == "entered" and w["stop"] == pytest.approx(100.7 - 1.0)   # floor 0.10 ATR
    lv2 = (100.0, 80.0, 400.0, 450.0)
    cnt = Counter()
    st, _ = G.wait_signal(qbars(rows), 0, FAR, lv2, 10.0, "A", [], cnt=cnt)
    assert st == "end_of_data" and cnt["signal_passed_too_wide"] == 1   # 20.7 > 1.5 ATR: passed


def test_too_wide_signal_is_passed_and_a_later_one_taken():
    lv = (100.0, 85.5, 200.0, 250.0)                   # 1.5 ATR = 15: entries above 100.5 are too wide
    rows = [(101, 101.5, 100.5, 101),
            (101, 101.2, 99.8, 100.0),                 # touch: line max(101.2, 101.5)
            (100.0, 102.0, 99.9, 101.8),               # close 101.8: risk 16.3, passed
            (100.0, 100.3, 99.85, 100.1), (100.1, 100.25, 99.85, 100.0),
            (100.0, 100.2, 99.0, 99.2),                # new low: line max(100.2, 100.25)
            (99.2, 100.4, 99.1, 100.3)]                # close 100.3: risk 14.8, taken
    cnt = Counter()
    st, w = G.wait_signal(qbars(rows), 1, FAR, lv, 10.0, "A", [], cnt=cnt)
    assert st == "entered" and w["i"] == 6 and cnt["signal_passed_too_wide"] == 1


def test_c_swing_closed_above_before_the_touch_is_spent():
    rows = [(h - 0.5, h, h - 1.5, h - 0.5) for h in [101, 102, 103, 104, 106, 104, 103, 102, 101]]
    rows += [(100.5, 107, 100.4, 106.5), (106.5, 109, 106.4, 108.5), (108.5, 111, 108.4, 110.5),
             (110.5, 112, 110.4, 111.5), (111.5, 111.6, 107.0, 108.0)]          # touch at bar 13
    q = qbars(rows)
    sh = F.swing_highs([b[2] for b in q], 4)
    assert sh == [4]
    lv = (107.5, 95.0, 300.0, 350.0)
    assert G.wait_signal(q, 13, FAR, lv, 20.0, "C", sh)[0] == "end_of_data"   # 106 was spent by bar 9
    q2 = qbars(rows[:9] + [(100.5, 101, 100.4, 100.6)] * 4 + [(100.6, 107, 100.0, 106.5)])
    assert G.wait_signal(q2, 13, FAR, lv, 20.0, "C", sh)[1]["i"] == 13       # unspent: fires


def test_touch_and_target_on_one_bar():
    s = setup(A=80.0, B0=110.0)
    lv = G.levels(80.0, 110.0, 10.0)
    q = qbars([(105, 106, 104, 105), (105, 119, 98.0, 100)])       # reaches Z and the target
    st, ti, B = G.wait_touch(q, 0, s)
    assert (st, ti, B) == ("touch", 1, 110)
    assert G.enter_l(q, ti, lv)[0] == "entered"
    assert G.wait_signal(q, ti, FAR, lv, 10.0, "A", [])[0] == "cancel_tp"


def test_killed_at_stop_line_even_if_the_bar_closes_above_the_line():
    lv = G.levels(80.0, 110.0, 10.0)
    rows = A_ROWS[:2] + [(98.5, 101.0, 94.0, 100.9)]
    assert G.wait_signal(qbars(rows), 1, FAR, lv, 10.0, "A", [])[0] == "killed_stop_line"


def test_target_before_signal_and_window():
    lv = G.levels(80.0, 110.0, 10.0)
    rows = A_ROWS[:3] + [(97.5, 119.0, 97.2, 99.0)]
    assert G.wait_signal(qbars(rows), 1, FAR, lv, 10.0, "A", [])[0] == "cancel_tp"
    q = qbars(A_ROWS)
    st, w = G.wait_signal(q, 1, q[5][0], lv, 10.0, "A", [])
    assert (st, w["i"]) == ("cancel_window", 5)


C_HIGHS = [101, 102, 103, 104, 106, 104, 103, 102, 101, 100, 99, 101, 107, 105]


def c_bars(closes=None):
    rows = []
    for i, h in enumerate(C_HIGHS):
        c = (closes or {}).get(i, h - 0.5)
        rows.append((h - 0.5, h, h - 1.5, c))
    return qbars(rows)


def test_c_swing_high_confirmed_k_bars_later():
    q = c_bars({12: 106.5})
    sh = F.swing_highs([b[2] for b in q], 4)
    assert sh == [4]
    lv = (100.0, 90.0, 300.0, 350.0)
    st, w = G.wait_signal(q, 9, FAR, lv, 20.0, "C", sh)
    assert st == "entered" and w["i"] == 12 and w["entry"] == 106.5
    st, w = G.wait_signal(c_bars({12: 105.9}), 9, FAR, lv, 20.0, "C", sh)
    assert st == "end_of_data"


def test_c_line_unknown_before_confirmation():
    # touch at bar 5: the swing at 4 is not confirmed until bar 8 closes, so no line before bar 9
    q = c_bars()
    sh = [4]
    seen = []
    lv = (100.0, 90.0, 300.0, 350.0)
    for ti in (5, 6, 7, 8):
        q2 = list(q)
        q2[ti] = (q[ti][0], q[ti][1], 107.0, q[ti][3], 106.8)    # a close above 106 at bar ti
        seen.append(G.wait_signal(q2, ti, q2[ti][0] + Q, lv, 20.0, "C", sh)[0])
    assert seen == ["cancel_window"] * 4
    q2 = list(q)
    q2[9] = (q[9][0], q[9][1], 107.0, q[9][3], 106.8)
    assert G.wait_signal(q2, 9, FAR, lv, 20.0, "C", sh)[1]["i"] == 9


def test_c_newer_swing_replaces_and_each_arms_once():
    lv = (100.0, 90.0, 300.0, 350.0)
    rows = [(0, h, h - 1.5, h - 0.5) for h in [101, 102, 103, 104, 110, 104, 103, 102, 101,
                                              100, 101, 102, 105, 102, 101, 100, 99, 98, 106]]
    q = qbars(rows)
    sh = F.swing_highs([b[2] for b in q], 4)
    assert sh == [4, 12]
    q[18] = (q[18][0], 0, 106, 104, 105.5)            # above the newer swing (105), below the older (110)
    st, w = G.wait_signal(q, 9, FAR, lv, 20.0, "C", sh)
    assert st == "entered" and w["i"] == 18
    cnt = Counter()
    lv_bad = (100.0, 90.0, 107.5, 150.0)              # every signal fails 1:3
    q[17] = (q[17][0], 0, 106.5, 97, 105.6)
    G.wait_signal(q, 9, FAR, lv_bad, 20.0, "C", sh, cnt=cnt)
    assert cnt["signal_passed_1to3"] == 1             # bar 17 used the 105 line; bar 18 had none left


# ── exits (§3.6) ─────────────────────────────────────────────────────────────

def test_time_exit_index_is_120_hours():
    q = rw_q(130 * 4, 5)
    h1 = agg(q, lambda t: t.replace(minute=0))
    qt, ht = [b[0] for b in q], [b[0] for b in h1]
    assert G.time_exit_index(qt, ht, 0) == 121 * 4 - 1
    assert G.time_exit_index(qt, ht, 3) == 121 * 4 - 1        # same hour
    assert G.time_exit_index(qt, ht, 4) == 122 * 4 - 1
    assert G.time_exit_index(qt, ht, 9 * 4 + 1) == len(qt) - 1  # the 120th hour is the archive's last
    assert G.time_exit_index(qt, ht, 10 * 4 + 1) == len(qt)     # archive ends first


def test_both_touch_counts_the_stop_and_gaps():
    q = qbars([(100, 100, 100, 100), (100, 130, 80, 100)])
    assert F.manage(q, 0, 100, 90, 120, 50, False)[2] == "stop"
    q = qbars([(100, 100, 100, 100), (85, 86, 84, 85)])
    assert F.manage(q, 0, 100, 90, 120, 50, False)[1:3] == (85, "stop_gap")


# ── whole cells on random walks ──────────────────────────────────────────────

def test_walks_produce_trades_in_every_cell(walk_trades):
    for cell in G.CELLS:
        assert sum(len(walk_trades[(w, cell)][0]) for w in range(3)) >= 5, cell


def test_one_slot_trades_never_overlap(walk_trades):
    for (w, cell), (trades, _) in walk_trades.items():
        for a, b in zip(trades, trades[1:]):
            assert b["t_in"] >= a["t_out"]


def test_every_trade_meets_1to3_and_its_stop_rule(walk_trades):
    for (w, cell), (trades, _) in walk_trades.items():
        for t in trades:
            Z, stop, target, _ = G.levels(t["A"], t["B"], t["atr"])
            assert t["target"] == pytest.approx(target)
            assert t["rr"] >= 3.0
            if cell == "L":
                assert t["stop"] == pytest.approx(stop) and t["risk"] == pytest.approx(Z - stop)
            else:
                assert t["stop"] == pytest.approx(min(stop, t["entry"] - 0.1 * t["atr"]))
                assert t["risk"] == pytest.approx(t["entry"] - t["stop"])
                assert (target - t["entry"] - 0.5) / (t["risk"] + 0.5) == pytest.approx(t["rr"])


def own_manage(bars, start, entry, stop, target, xi):
    """Independent exit loop for a close entry (management from the next bar)."""
    for j in range(start + 1, len(bars)):
        _, o, h, lo, c = bars[j]
        if o <= stop:
            return j, o
        if lo <= stop:
            return j, stop
        if o >= target:
            return j, o
        if h >= target:
            return j, target
        if j >= xi:
            return j, c
    return None


def own_fin(side, entry, t_in, t_out):
    pct = 5.0 + 2.5 if side == "long" else 2.5
    return abs(entry) * pct / 100 / 365 * held_nights(t_in, t_out)


def test_trades_match_an_independent_reimplementation(walks, walk_trades):
    n = 0
    for w, ed in enumerate(walks):
        q = ed["M15"]
        qt = [b[0] for b in q]
        spaces = {"long": q, "short": F.mirror(q)}
        for cell in ("A", "C"):
            for t in walk_trades[(w, cell)][0]:
                hour = qt[t["fi"]].replace(minute=0)
                end = hour + timedelta(hours=121)
                xi = max(k for k, x in enumerate(qt) if x + Q <= end)
                res = own_manage(spaces[t["side"]], t["fi"], t["entry"], t["stop"], t["target"], xi)
                assert res is not None
                assert t["exit"] == pytest.approx(res[1])
                fin = own_fin(t["side"], t["entry"], t["t_in"], qt[res[0]] + Q)
                assert t["r"] == pytest.approx((res[1] - t["entry"] - 0.5 - fin) / t["risk"])
                n += 1
    assert n >= 5


def test_controls_match_an_independent_reimplementation(walks, walk_trades):
    n = 0
    for w, ed in enumerate(walks):
        q = ed["M15"]
        qt = [b[0] for b in q]
        spaces = {"long": q, "short": F.mirror(q)}
        for cell in G.CELLS:
            for t in walk_trades[(w, cell)][0]:
                if t["r_control"] is None:
                    continue
                ci = t["control_i"]
                assert ci != t["fi"] and (qt[ci].year, qt[ci].month) == (t["t_in"].year, t["t_in"].month)
                bars = spaces[t["side"]]
                entry = bars[ci][4]
                hour = qt[ci].replace(minute=0)
                xi = max(k for k, x in enumerate(qt) if x + Q <= hour + timedelta(hours=121))
                res = own_manage(bars, ci, entry, entry - t["risk"], entry + t["target"] - t["entry"], xi)
                fin = own_fin(t["side"], entry, qt[ci] + Q, qt[res[0]] + Q)
                assert t["r_control"] == pytest.approx((res[1] - entry - 0.5 - fin) / t["risk"])
                n += 1
    assert n >= 5


def test_mirror_longs_equal_mirrored_shorts(walks):
    ed = walks[0]
    me = mirror_era(ed)
    for cell in G.CELLS:
        a, _ = G.run_cell(ed, cell, RATES)
        b, _ = G.run_cell(me, cell, RATES)
        flip = {"long": "short", "short": "long"}
        ka = [(t["t_in"], flip[t["side"]], round(t["entry"], 6), round(t["exit"], 6), t["how"],
               round(t["risk"], 6)) for t in a]
        kb = [(t["t_in"], t["side"], round(t["entry"], 6), round(t["exit"], 6), t["how"],
               round(t["risk"], 6)) for t in b]
        assert ka == kb and ka, cell


def test_short_in_real_prices():
    """A hand-built SELL: break below a swing low, rally into 38.2%, 15-minute A signal down."""
    lv_long = G.levels(-120.0, -90.0, 10.0)          # long space of a fall from 120 to 90
    Z, stop, target, _ = lv_long
    assert -Z == pytest.approx(90 + 0.382 * 30)       # 101.46 in real prices
    assert -stop == pytest.approx(90 + 15 + 0.5)       # 105.5
    assert -target == pytest.approx(90 - 0.27 * 30 + 0.2)
    real = [(101, 101.5, 100.5, 101.2), (101.2, 102.0, 101.0, 101.8),   # touch at 101.46
            (101.8, 103.0, 101.7, 102.8),                                # new high (the short's "low")
            (102.8, 102.9, 101.5, 101.6),                                # close below min(101.7, 101.0)? no
            (101.6, 101.7, 100.6, 100.7)]                                # close below 101.0: signal
    q = F.mirror(qbars(real))
    st, w = G.wait_signal(q, 1, FAR, lv_long, 10.0, "A", [])
    assert st == "entered" and w["i"] == 4 and -w["entry"] == pytest.approx(100.7)


# ── look-ahead ───────────────────────────────────────────────────────────────

def peeking_wait_signal(q, ti, deadline, lv, atr, kind, sh, tight=False, cnt=None):
    """A planted look-ahead: enters one bar early when the next bar closes higher."""
    st, w = G.wait_signal(q, ti, deadline, lv, atr, kind, sh, tight, cnt)
    if st == "entered" and w["i"] > ti and w["i"] < len(q):
        w = dict(w, i=w["i"] - 1)
    return st, w


def truncation_mismatches(walk, waiter):
    """Re-decide every entry from bars up to the entry bar only; count mismatches."""
    q = walk["M15"]
    qt = [b[0] for b in q]
    sess = F.session_table(walk["D"])
    h4t = [b[0] for b in walk["H4"]]
    sh_full = F.swing_highs([b[2] for b in q], 4)
    bad = tried = 0
    for s in G.build_setups(walk["H4"], sess):
        if s["side"] != "long" or s["A"] is None or s["atr"] is None or s["order_t"] < qt[0]:
            continue
        st, ti, B = G.wait_touch(q, G.bisect.bisect_left(qt, s["order_t"]), s)
        if st != "touch":
            continue
        lv = G.levels(s["A"], B, s["atr"])
        dl = G.signal_deadline(h4t, qt[ti])
        for kind in ("A", "C"):
            st2, w = waiter(q, ti, dl, lv, s["atr"], kind, sh_full)
            if st2 != "entered":
                continue
            tried += 1
            cut = q[:w["i"] + 1]
            sh_cut = F.swing_highs([b[2] for b in cut], 4)
            st3, w3 = G.wait_signal(cut, ti, dl, lv, s["atr"], kind, sh_cut)
            if (st3, w3.get("i"), w3.get("entry")) != (st2, w["i"], w.get("entry")):
                bad += 1
    return tried, bad


def test_entries_read_nothing_after_the_entry_bar(walks):
    tried = 0
    for walk in walks:
        t, bad = truncation_mismatches(walk, G.wait_signal)
        assert bad == 0
        tried += t
    assert tried >= 5


def test_truncation_positive_control(walks):
    bad = sum(truncation_mismatches(w, peeking_wait_signal)[1] for w in walks)
    assert bad > 0


def test_setups_read_nothing_after_the_break_bar(walks):
    for walk in walks:
        h4 = walk["H4"]
        sess = F.session_table(walk["D"])
        full = {(s["side"], s["break_i"]): s["A"] for s in G.build_setups(h4, sess)}
        for (side, bi), A in list(full.items())[:15]:
            cut = {(s["side"], s["break_i"]): s["A"] for s in G.build_setups(h4[:bi + 1], sess)}
            assert cut[(side, bi)] == A


# ── data and run discipline ──────────────────────────────────────────────────

def test_sealed_span_row_refused(tmp_path):
    p = tmp_path / "m.csv"
    p.write_text("time_utc,o,h,l,c\n2015-01-05T00:00:00+00:00,1,1,1,1\n")
    with pytest.raises(SystemExit):
        G.load_m15(str(p), None, "USED")


def test_study_file_past_2013_refused(tmp_path):
    p = tmp_path / "m.csv"
    p.write_text("time_utc,o,h,l,c\n2007-01-05T00:00:00+00:00,1,1,1,1\n2022-01-05T00:00:00+00:00,1,1,1,1\n")
    with pytest.raises(SystemExit):
        G.load_m15(str(p), None, "STUDY")
    assert len(G.load_m15(str(p), None, "USED")) == 2


def test_pinned_hashes():
    assert G.M15["STUDY"][1] == "0af8f2e7e0b68695168ce7e617c15dfecdeddf80e6cc29e8c8076c605f13bb59"
    assert G.M15["USED"][1] == "ccc62418068d6f80fde399643b756638750fdd33c05a78bb9f1d882761ddc7f3"


def test_full_refuses_while_unfrozen(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "SPEC_SHA", None)
    with pytest.raises(SystemExit, match="not frozen"):
        G.full("x", {"STUDY": "x", "USED": "x"}, "x", str(tmp_path / "r.md"))


def test_pinned_spec_hash_matches_the_frozen_spec():
    assert G.SPEC_SHA is not None and F.sha(G.SPEC) == G.SPEC_SHA


def test_full_refuses_if_spec_bytes_differ(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "SPEC_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not frozen"):
        G.full("x", {"STUDY": "x", "USED": "x"}, "x", str(tmp_path / "r.md"))


def test_full_runs_once(tmp_path):
    r = tmp_path / "r.md"
    r.write_text("done")
    with pytest.raises(SystemExit, match="runs once"):
        G.full("x", {"STUDY": "x", "USED": "x"}, "x", str(r))


# ── crafted paths for rules random walks rarely reach ────────────────────────

def expand(h4):
    """Sixteen 15-minute bars per 4-hour bar, moving linearly from open to
    close; the first carries the 4-hour low, the last its high."""
    out = []
    for t, o, h, lo, c in h4:
        prev = o
        for i in range(16):
            ci = o + (c - o) * (i + 1) / 16
            hi, li = max(prev, ci), min(prev, ci)
            if i == 0:
                li = min(li, lo)
            if i == 15:
                hi = max(hi, h)
            out.append((t + i * Q, prev, hi, li, ci))
            prev = ci
    return out


def crafted(post_rows):
    """20 flat days, then down to 90 (swing low), up to 110 (the level), down
    to 100, up through 110 to 118 (break; B 118.1, A 89.9), then post_rows as
    15-minute (o, h, l, c) bars."""
    lead = [(T0 + i * timedelta(hours=4), 120.0, 120.5, 119.5, 120.0) for i in range(120)]
    pat = path_h4([120, 90, 110, 100, 118])
    pat = [(lead[-1][0] + (i + 1) * timedelta(hours=4), *b[1:]) for i, b in enumerate(pat)]
    q = expand(lead + pat)
    q += [(q[-1][0] + (i + 1) * Q, *r) for i, r in enumerate(post_rows)]
    return era_of(q)


def first_long(cell, ed):
    trades, cnt = G.run_cell(ed, cell, RATES)
    longs = [t for t in trades if t["side"] == "long"]
    return (longs[0] if longs else None), cnt


RISE = [(108 + i, 109.5 + i, 107.9 + i, 109 + i) for i in range(25)]   # climbs through any target


def test_b_is_frozen_before_a_touch_bar_that_spikes_above_it():
    ed = crafted([(117.0, 121.0, 107.0, 108.0)] + RISE)
    t, _ = first_long("L", ed)
    assert t is not None and t["B"] == pytest.approx(118.1) and t["A"] == pytest.approx(89.9)
    Z, stop, target, _ = G.levels(89.9, 118.1, t["atr"])
    assert (t["Z"], t["stop"], t["target"]) == pytest.approx((Z, stop, target))
    assert t["entry"] == pytest.approx(Z) and t["how"].startswith("target")


def test_signal_window_runs_30_bars_from_the_touch_not_the_break():
    rows = ([(113, 113.5, 112.5, 113)] * 416             # sideways: no touch for 26 four-hour bars
            + [(113, 113, 107.0, 107.2),                  # touch (Z 107.33)
               (107.2, 107.4, 106.8, 107.0), (107.0, 107.2, 106.5, 106.7)]   # lows: line 107.4
            + [(106.8, 107.1, 106.6, 106.9)] * 32         # two four-hour bars, no signal
            + [(106.9, 107.8, 106.8, 107.7)] + RISE)      # signal 107.7
    t, _ = first_long("A", crafted(rows))
    assert t is not None and t["entry"] == pytest.approx(107.7)
    assert t["touch_t"] < t["touch_deadline"] < t["t_in"]  # after the break's window, inside the touch's


def test_signal_deadline_unit():
    h4t = [T0 + i * timedelta(hours=4) for i in range(40)]
    assert G.signal_deadline(h4t, h4t[3] + 5 * Q) == h4t[33] + timedelta(hours=4)
    assert G.signal_deadline(h4t, h4t[10]) == G.NEVER


def test_a_equal_low_does_not_rearm():
    lv = G.levels(80.0, 110.0, 10.0)
    rows = [(100, 100.5, 99.5, 99.8), (99.8, 100.0, 98.0, 98.5),
            (98.5, 99.0, 97.0, 97.5),                     # low 97.0: line 100.0
            (97.5, 100.3, 97.2, 100.2),                   # signal 100.2 fails 1:3: passed
            (99.0, 99.2, 98.5, 98.6),
            (98.6, 98.7, 97.0, 97.4),                     # an EQUAL low: does not arm
            (97.4, 99.5, 97.3, 99.4)]                     # would be a 1:3 signal at 99.4 if armed
    assert G.wait_signal(qbars(rows), 1, FAR, lv, 10.0, "A", [])[0] == "end_of_data"


def test_control_never_reuses_the_entry_bar():
    q = qbars([(100, 101, 99, 100)]) + [(datetime(2007, 4, 2, 0, 0, tzinfo=UTC) + i * Q, 100, 101, 99, 100)
                                        for i in range(8)]
    qt = [b[0] for b in q]
    h1t = sorted({t.replace(minute=0) for t in qt})
    tr = {"side": "long", "t_in": qt[0] + Q, "fi": 0, "risk": 1.0, "target": 105.0, "entry": 100.0}
    G.add_controls([tr], {"long": q, "short": F.mirror(q)}, qt, h1t, RATES, 7)
    assert tr["r_control"] is None                        # the month's only bar is the trade's own


def test_exit_index_and_time_recorded(walks, walk_trades):
    for w, ed in enumerate(walks):
        qt = [b[0] for b in ed["M15"]]
        for cell in G.CELLS:
            for t in walk_trades[(w, cell)][0]:
                assert t["t_out"] == qt[t["ei"]] + Q and t["ei"] >= t["fi"]
