"""
test_gold_structure_entry.py — studies/pullbacks_and_fibs/gold_structure_entry_study.py
(docs/specs/gold_structure_entry_spec.md §8). Synthetic bars only.
"""
import os
import random
import re
import sys
from collections import Counter
from datetime import timedelta

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gold_structure_entry_study as S  # noqa: E402
import test_gold_pullback_fib as P  # noqa: E402
import test_gold_pullback_tf as X  # noqa: E402

T, G, F = S.T, S.G, S.F
RATES = P.RATES
FAR = P.FAR
LV = (100.0, 90.0, 200.0, 250.0)                  # (Z, 50% stop line, target, stretch)
ATR = 10.0                                        # buffer 0.5, floor 1.0, too wide 15


@pytest.fixture(autouse=True)
def restore_bar_length():
    yield
    G.Q = timedelta(minutes=15)


def bars_from_lows(lows, closes=None, highs=None):
    """Bars whose high = low + 1 and close = low + 0.5 unless given."""
    rows = []
    for i, lo in enumerate(lows):
        h = (highs or {}).get(i, lo + 1.0)
        c = (closes or {}).get(i, lo + 0.5)
        rows.append((lo + 0.5, h, lo, c))
    return P.qbars(rows)


def run(q, ti, lv=LV, deadline=FAR, cnt=None, buf=S.STRUCT_BUF_ATR):
    sh, sl = S.swings(q)
    return S.wait_structure(q, ti, deadline, lv, ATR, sh, sl, cnt, buf)


# touch at bar 4; bottom 95 at bar 6 (a swing low, not higher); higher low 97 at
# bar 11, confirmed at the close of bar 15; a swing high at bar 10 (100.5)
HL_LOWS = [101, 101, 101, 101, 97, 96, 95, 97.5, 98, 99, 99.5, 97, 98, 98.5, 99, 99.5]


@pytest.fixture(scope="module")
def walks():
    n = 70 * 96
    return [P.era_of(P.rw_q(n, s, drift=d)) for s, d in ((1, 0.02), (2, -0.02), (3, 0.0))]


@pytest.fixture(scope="module")
def walk_trades(walks):
    return [S.run_cell_s(ed, RATES)[0] for ed in walks]


# ── constants ────────────────────────────────────────────────────────────────

def test_constants_pinned():
    assert S.ALPHA2 == pytest.approx(0.025321, abs=1e-6)
    assert (S.CONF_UPPER, S.REFUTE_LINE, S.MIN_N) == (0.90, 0.05, 20)
    assert S.TFS == ("M5", "M30") and S.K == 4 and S.STRUCT_BUF_ATR == 0.05
    assert S.SIDE_BUFFERS == (0.0, 0.10)
    assert (G.MIN_STOP_ATR, F.MAX_STOP_ATR, G.MIN_RR, G.SPREAD) == (0.10, 1.5, 3.0, 0.5)


# ── the higher-low trigger (§3.2) ────────────────────────────────────────────

def test_higher_low_fires_at_its_confirmation_with_the_stop_under_it():
    q = bars_from_lows(HL_LOWS)
    sh, sl = S.swings(q)
    assert sl == [6, 11] and sh == [10]
    st, w = run(q, 4)
    assert st == "entered" and w["i"] == 15 and w["trigger"] == "higher_low"
    assert w["entry"] == 100.0 and w["struct"] == 97.0
    assert w["stop"] == pytest.approx(97.0 - 0.5)            # under the higher low, not the bottom (95)
    assert w["risk"] == pytest.approx(3.5) and not w["on_bar"]


def test_higher_low_not_known_before_its_confirmation():
    q = bars_from_lows(HL_LOWS)
    for cut in range(12, 15):
        assert run(q[:cut + 1], 4)[0] == "end_of_data"
    assert run(q, 4, deadline=q[15][0])[0] == "cancel_window"


def test_the_bottom_itself_is_not_a_higher_low():
    q = bars_from_lows(HL_LOWS[:11])                         # bottom 95 confirmed at bar 10, nothing higher
    assert S.swings(q)[1] == [6]
    assert run(q, 4)[0] == "end_of_data"


def test_a_swing_low_from_before_the_touch_is_ignored():
    lows = [101, 100, 99, 98, 97, 98, 99, 100, 101, 100.5, 101, 102, 103, 104]
    q = bars_from_lows(lows)
    assert S.swings(q)[1] == [4]
    st, w = run(q, 5)                                         # touch after the swing low
    assert st == "end_of_data"


def test_an_equal_low_is_not_a_higher_low():
    lows = list(HL_LOWS)
    lows[11] = 95                                             # a double bottom, not a higher low
    q = bars_from_lows(lows)
    assert S.swings(q)[1] == [6, 11]
    assert run(q, 4)[0] == "end_of_data"


def test_a_pre_touch_swing_low_confirmed_after_the_touch_is_not_the_structure():
    highs = [101, 102, 103, 104, 106, 104, 103, 102, 101]
    rows = [(h - 0.5, h, h - 1.5, h - 0.5) for h in highs]    # swing high 106 at bar 4, unspent
    rows += [(99.5, 99.8, 97.0, 98.0),                        # 9: swing low 97, before the touch
             (98.0, 99.5, 98.5, 99.0), (99.0, 100.0, 99.0, 99.5), (99.5, 100.5, 99.5, 100.0),
             (100.0, 101.0, 100.0, 100.5),                    # 13: confirms the swing low at 9
             (100.5, 107.0, 101.0, 106.5)]                    # 14: break of 106
    q = P.qbars(rows)
    assert S.swings(q)[1] == [9]
    st, w = run(q, 10, lv=(99.0, 90.0, 300.0, 350.0))          # touch at bar 10
    assert st == "entered" and w["i"] == 14 and w["trigger"] == "break"
    assert w["struct"] == 98.5 and w["stop"] == pytest.approx(98.0)    # from the touch, not 97


def test_a_passed_break_uses_its_swing_high():
    lv = (99.0, 90.0, 137.5, 350.0)                           # 106.5: 1:3 is 2.90, passed; 106.1 would be 3.06
    q = break_bars([(103.5, 107, 103, 106.5), (106.5, 106.8, 105.9, 106.1)])
    cnt = Counter()
    st, w = run(q, 9, lv=lv, cnt=cnt)
    assert cnt["signal_passed_1to3"] == 1 and st == "end_of_data"


def test_trades_are_managed_from_the_bar_after_the_signal(walks):
    """A stop at the signal bar's own low must not exit on that bar: the entry
    is at its close, so management starts on the next bar."""
    n = 0
    for ed in walks:
        sw = {k: S.swings(v) for k, v in (("long", ed["M15"]), ("short", F.mirror(ed["M15"])))}
        def at_bar_low(bars, ti, deadline, lv, atr, side, cnt):
            st, w = S.wait_structure(bars, ti, deadline, lv, atr, sw[side][0], sw[side][1], cnt)
            if st == "entered":
                w = dict(w, stop=bars[w["i"]][3], risk=w["entry"] - bars[w["i"]][3])
            return st, w
        for t in S.run_cell_s(ed, RATES, signal=at_bar_low, controls=False)[0]:
            if t["risk"] > 0:
                assert t["ei"] > t["fi"]
                n += 1
    assert n >= 10


def test_both_triggers_on_one_bar():
    q = bars_from_lows(HL_LOWS, closes={15: 101.0}, highs={15: 101.5})
    st, w = run(q, 4)
    assert st == "entered" and w["i"] == 15 and w["trigger"] == "both" and w["stop"] == pytest.approx(96.5)


def test_a_passed_higher_low_leaves_the_break_line_armed():
    """A higher low passed on 1:3 does not use up the swing-high line: the
    later break is still tried (and passed: a later break at a higher price
    on the same structure can never pass where the higher low failed)."""
    lows = HL_LOWS + [100, 100.5, 101]
    q = bars_from_lows(lows, closes={18: 103.0}, highs={18: 103.5})
    cnt = Counter()
    lv = (100.0, 90.0, 112.0, 150.0)                          # 1:3 fails at 100 (risk 3.5): passed
    st, w = run(q, 4, lv=lv, cnt=cnt)
    assert st == "end_of_data" and cnt["signal_passed_1to3"] == 2    # bar 15 higher low, bar 17 break
    lv2 = (100.0, 90.0, 121.0, 150.0)                          # at 100: (121-100-.5)/4 = 5.1 taken
    assert run(q, 4, lv=lv2)[1]["i"] == 15


def test_each_higher_low_arms_once_and_a_later_higher_low_is_taken():
    # higher low 97 (bar 11) passed at bar 15; a second higher low 97.8 (bar 16) confirmed at bar 20
    lows = HL_LOWS + [97.8, 98.5, 99, 99.5, 99.8]
    q = bars_from_lows(lows)
    assert S.swings(q)[1] == [6, 11, 16]
    cnt = Counter()
    st, w = run(q, 4, lv=(100.0, 90.0, 112.0, 150.0), cnt=cnt)   # bar 15: 11.5/4 = 2.88 passed
    assert cnt["signal_passed_1to3"] == 1
    assert st == "entered" and w["i"] == 20 and w["trigger"] == "higher_low"
    assert w["struct"] == 97.8 and w["stop"] == pytest.approx(97.3)        # 11.2/3.5 = 3.2 taken


# ── the break trigger and the structure stop (§3.2-3.3) ──────────────────────

def break_bars(extra=()):
    highs = [101, 102, 103, 104, 106, 104, 103, 102, 101, 100]
    rows = [(h - 0.5, h, h - 1.5, h - 0.5) for h in highs]   # swing high 106 at bar 4, unspent
    rows += [(98.5, 100, 97, 99), (99, 104, 98, 103.5)] + list(extra)
    return P.qbars(rows)


def test_break_with_no_swing_low_since_the_touch_uses_the_lowest_low_since_the_touch():
    q = break_bars([(103.5, 107, 103, 106.5)])                # bar 12 closes above 106
    st, w = run(q, 9, lv=(99.0, 90.0, 300.0, 350.0))
    assert st == "entered" and w["i"] == 12 and w["trigger"] == "break"
    assert w["struct"] == 97.0 and w["stop"] == pytest.approx(96.5)


def test_break_stop_runs_from_the_latest_swing_low_and_takes_lower_lows_after_it():
    # bottom 97 at bar 10, confirmed at 14; then a dip to 96.8 at 15; break at 16
    extra = [(99, 100.5, 98.5, 100), (100, 101, 99, 100.5), (100.5, 101.5, 99.5, 101),
             (101, 101, 96.8, 97.5), (97.5, 107, 97.4, 106.5)]
    q = break_bars(extra)
    st, w = run(q, 9, lv=(99.0, 90.0, 300.0, 350.0))
    assert st == "entered" and w["i"] == 16 and w["trigger"] == "break"
    assert w["struct"] == 96.8 and w["stop"] == pytest.approx(96.3)


def test_a_newer_swing_high_replaces_the_line_only_after_its_confirming_bar():
    """Review 2026-12-08 (S13): the bar that confirms a newer, higher swing
    high still breaks the older line if it closes above it."""
    highs = [101, 102, 103, 104, 106, 104, 103, 102, 101]
    rows = [(h - .5, h, h - 1.5, h - .5) for h in highs]
    rows += [(100.5, 101, 99, 100), (100, 104, 102, 103.5), (103.5, 105, 103, 104.5), (104.5, 107, 104, 105.5),
             (105.5, 106, 104.5, 105.5), (105.5, 105.5, 104, 104.5), (104.5, 105, 103.5, 104.5),
             (104.5, 106.8, 104.5, 106.5)]                       # bar 16 confirms 107 and closes above 106
    q = P.qbars(rows)
    assert S.swings(q)[0] == [4, 12]
    st, w = run(q, 9, lv=(99.0, 90.0, 300.0, 350.0))
    assert st == "entered" and w["i"] == 16 and w["trigger"] == "break" and w["entry"] == 106.5


def test_the_entry_bars_own_low_is_in_the_structure():
    q = break_bars([(97, 107, 96.5, 106.5)])                  # the break bar makes the lowest low
    st, w = run(q, 9, lv=(99.0, 90.0, 300.0, 350.0))
    assert st == "entered" and w["struct"] == 96.5 and w["stop"] == pytest.approx(96.0)


def test_a_close_equal_to_the_line_is_not_a_break():
    q = break_bars([(103.5, 106.5, 103, 106.0)])
    assert run(q, 9, lv=(99.0, 90.0, 300.0, 350.0))[0] == "end_of_data"


def test_deaths_at_exact_equality():
    q = bars_from_lows(HL_LOWS)
    assert run(q, 4, lv=(100.0, 95.0, 200.0, 250.0))[0] == "killed_stop_line"   # bar 6 low = 95 exactly
    assert run(q, 4, lv=(100.0, 90.0, 100.5, 250.0))[0] == "cancel_tp"          # bar 10 high = 100.5 exactly


def test_spent_swing_high_arms_nothing():
    rows = [(h - 0.5, h, h - 1.5, h - 0.5) for h in [101, 102, 103, 104, 106, 104, 103, 102, 101]]
    rows += [(100.5, 107, 100.4, 106.5), (106.5, 109, 106.4, 108.5), (108.5, 111, 108.4, 110.5),
             (110.5, 112, 110.4, 111.5), (111.5, 111.6, 107.0, 108.0)]
    q = P.qbars(rows)
    assert run(q, 13, lv=(107.5, 95.0, 300.0, 350.0))[0] == "end_of_data"


def test_stop_floor_too_wide_and_buffer():
    q = bars_from_lows(HL_LOWS)
    st, w = run(q, 4, buf=0.0)
    assert w["stop"] == pytest.approx(97.0)                  # exactly on the structure
    q2 = bars_from_lows(HL_LOWS[:15] + [97.2], closes={15: 97.4}, highs={15: 98.0})
    st, w = run(q2, 4)
    assert st == "entered" and w["i"] == 15 and w["stop"] == pytest.approx(97.4 - 1.0)   # floor 96.4 beats 96.5
    lv = (100.0, 80.0, 400.0, 450.0)
    cnt = Counter()
    lows = [101, 101, 101, 101, 97, 96, 82, 97.5, 98, 99, 99.5, 97, 98, 98.5, 99, 99.5]
    st, w = run(bars_from_lows(lows), 4, lv=lv, cnt=cnt)
    assert st == "entered" and w["stop"] == pytest.approx(96.5)          # under the higher low (97):
    assert cnt["signal_passed_too_wide"] == 0                            # under the bottom (82) is 18.5 > 15
    lows2 = [101, 101, 101, 101, 85, 84, 83, 85.5, 86, 87, 87.5, 85, 86, 86.5, 87, 99.5]
    st, w = run(bars_from_lows(lows2, closes={15: 101.0}, highs={15: 101.5}), 4, lv=lv, cnt=cnt)
    assert cnt["signal_passed_too_wide"] == 1                # entry 101 - (85 - 0.5) = 16.5 > 15


# ── deaths before entry (§3.4) ───────────────────────────────────────────────

def test_deaths_before_entry():
    q = bars_from_lows(HL_LOWS)
    assert run(q, 4, lv=(100.0, 95.5, 200.0, 250.0))[0] == "killed_stop_line"   # bar 6 trades 95
    assert run(q, 4, lv=(100.0, 90.0, 99.0, 250.0))[0] == "cancel_tp"          # bar 9's high 100
    assert run(q, 4, deadline=q[8][0])[1]["i"] == 8


# ── one cell: GPF-1's code path, the slot, mirror, look-ahead ────────────────

@pytest.fixture(scope="module")
def eras30():
    return [X.era(X.rw(70 * 48, sd, 30, vol=1.1, drift=d)) for sd, d in ((41, 0.03), (42, -0.03), (43, 0.0))]


def test_run_cell_reproduces_gpf1_when_given_its_signals(walks, eras30):
    """run_cell_s is GPF-1's run_cell with the signal swapped: given GPF-1's
    own A and C (plain and precise stop), it reproduces every trade, on 15-
    and 30-minute bars, through stop, target and time exits."""
    n, hows = 0, Counter()
    for minutes, eds in ((15, walks), (30, eras30)):
        T.use_tf(minutes)
        for ed in eds:
            sh = {k: F.swing_highs([b[2] for b in v], 4) for k, v in (("long", ed["M15"]), ("short", F.mirror(ed["M15"])))}
            for kind in ("A", "C"):
                for tight in (False, True):
                    def sig(bars, ti, deadline, lv, atr, side, cnt):
                        return G.wait_signal(bars, ti, deadline, lv, atr, kind, sh[side], tight, cnt)
                    mine = S.run_cell_s(ed, RATES, signal=sig)[0]
                    theirs = G.run_cell(ed, kind, RATES, tight=tight)[0]
                    key = lambda t: (t["key"], t["fi"], t["ei"], t["t_in"], t["t_out"], t["entry"], t["stop"],
                                     t["how"], t["r"], t["r_control"])
                    assert [key(t) for t in mine] == [key(t) for t in theirs]
                    n += len(mine)
                    hows.update(t["how"].split("_")[0] for t in mine)
    assert n >= 20 and hows["target"] >= 1 and hows["time"] >= 1 and hows["stop"] >= 1


def test_walks_trade_and_every_trade_keeps_its_rules(walks, walk_trades):
    n = Counter()
    for ed, trades in zip(walks, walk_trades):
        last_out = None
        for t in trades:
            n[t["trigger"]] += 1
            assert t["entry"] - t["stop"] == pytest.approx(t["risk"]) and t["risk"] >= 0.10 * t["atr"] - 1e-9
            assert t["risk"] <= 1.5 * t["atr"] + 1e-9 and t["rr"] >= 3.0
            assert t["t_in"] == ed["M15"][t["fi"]][0] + timedelta(minutes=15)
            assert last_out is None or t["t_in"] >= last_out    # one slot
            if t["how"] == "time":                               # 120 archive hours from the entry bar
                qt, ht = [b[0] for b in ed["M15"]], [b[0] for b in ed["H1"]]
                assert t["ei"] == G.time_exit_index(qt, ht, t["fi"])
                n["time"] += 1
            last_out = t["t_out"]
    assert n["higher_low"] >= 3 and n["break"] >= 3 and n["time"] >= 1


def test_mirror_longs_equal_mirrored_shorts(walks):
    ed = walks[0]
    a = S.run_cell_s(ed, RATES, controls=False)[0]
    b = S.run_cell_s(P.mirror_era(ed), RATES, controls=False)[0]
    flip = {"long": "short", "short": "long"}
    ka = sorted((t["side"], t["fi"], t["ei"], round(t["entry"], 9), round(t["stop"], 9), round(t["exit"], 9),
                 t["how"], t["trigger"]) for t in a)                 # R differs by side: financing
    kb = sorted((flip[t["side"]], t["fi"], t["ei"], round(t["entry"], 9), round(t["stop"], 9), round(t["exit"], 9),
                 t["how"], t["trigger"]) for t in b)
    assert ka == kb and ka


def peeking(q, ti, deadline, lv, atr, sh, sl, cnt=None, buf=S.STRUCT_BUF_ATR):
    """A planted look-ahead: the structure low also reads the bar after the entry."""
    st, w = S.wait_structure(q, ti, deadline, lv, atr, sh, sl, cnt, buf)
    if st == "entered" and w["i"] + 1 < len(q):
        struct = min(w["struct"], q[w["i"] + 1][3])
        stop = min(struct - buf * atr, w["entry"] - G.MIN_STOP_ATR * atr)
        w = dict(w, struct=struct, stop=stop)
    return st, w


def truncation_mismatches(walk, waiter):
    """Re-decide every S entry, both sides, from the bars up to the entry bar
    only; count entries whose bar, price or stop changes."""
    sess = F.session_table(walk["D"])
    h4t = [b[0] for b in walk["H4"]]
    tried = bad = 0
    for side, q in (("long", walk["M15"]), ("short", F.mirror(walk["M15"]))):
        qt = [b[0] for b in q]
        sh, sl = S.swings(q)
        for s in G.build_setups(walk["H4"], sess):
            if s["side"] != side or s["A"] is None or s["atr"] is None or s["order_t"] < qt[0]:
                continue
            st, ti, B = G.wait_touch(q, G.bisect.bisect_left(qt, s["order_t"]), s)
            if st != "touch":
                continue
            lv = G.levels(s["A"], B, s["atr"])
            dl = G.signal_deadline(h4t, qt[ti])
            st2, w = waiter(q, ti, dl, lv, s["atr"], sh, sl)
            if st2 != "entered":
                continue
            tried += 1
            cut = q[:w["i"] + 1]
            sh2, sl2 = S.swings(cut)
            st3, w3 = S.wait_structure(cut, ti, dl, lv, s["atr"], sh2, sl2)
            if (st3, w3.get("i"), w3.get("entry"), w3.get("stop")) != (st2, w["i"], w.get("entry"), w.get("stop")):
                bad += 1
    return tried, bad


def test_entries_read_nothing_after_the_entry_bar(walks, eras30):
    tried = 0
    for walk in walks + eras30:
        t, bad = truncation_mismatches(walk, S.wait_structure)
        assert bad == 0
        tried += t
    assert tried >= 40


def test_truncation_positive_control(walks, eras30):
    assert sum(truncation_mismatches(w, peeking)[1] for w in walks + eras30) > 0


# ── other timeframes and the pairing ─────────────────────────────────────────

@pytest.mark.parametrize("minutes,n", [(5, 70 * 288), (30, 70 * 48)])
def test_five_and_thirty_minute_cells_end_to_end(minutes, n):
    T.use_tf(minutes)
    got = 0
    for sd, d in ((31, 0.05), (32, -0.05), (33, 0.0)):
        ed = X.era(X.rw(n, sd, minutes, vol=0.5 * (minutes / 15) ** 0.5, drift=d * (minutes / 15)))
        qt = [b[0] for b in ed["M15"]]
        trades = S.run_cell_s(ed, RATES)[0]
        for t in trades:
            assert t["t_in"] == qt[t["fi"]] + timedelta(minutes=minutes)
            assert t["t_out"] == qt[t["ei"]] + timedelta(minutes=minutes)
        pairs, why, split = T.paired(ed, trades, RATES)
        assert len(pairs) + sum(why.values()) == len(trades) and sum(split.values()) == len(pairs)
        got += len(pairs)
    assert got >= 3


# ── statistics, verdict, report, run discipline ──────────────────────────────

def test_verdict_rules_and_two_cell_alpha():
    assert S.verdict(S.diff_stats([0.5] * 19)) == "INSUFFICIENT"
    rng = random.Random(1)
    assert S.verdict(S.diff_stats([0.6 + rng.gauss(0, 0.5) for _ in range(60)])) == "SUPPORTED"
    assert S.verdict(S.diff_stats([-0.4 + rng.gauss(0, 0.5) for _ in range(60)])) == "REFUTED"
    assert S.verdict(S.diff_stats([1.0, -0.8] * 20)) == "INCONCLUSIVE"
    assert S.verdict({"n": 30, "lower": 0.1, "no_best": -0.1, "upper": 1.0}) == "INCONCLUSIVE"
    assert S.verdict({"n": 30, "lower": -0.1, "no_best": 0.2, "upper": 0.049}) == "REFUTED"
    d = [0.15 + rng.gauss(0, 1.0) for _ in range(80)]
    s = S.diff_stats(d)
    assert s["lower"] == pytest.approx(F.bootstrap_lower_bound(d, conf=1 - S.ALPHA2, iters=F.RESAMPLES, seed=F.SEED))
    assert s["upper"] == pytest.approx(F.bootstrap_upper_bound(d, conf=0.90, iters=F.RESAMPLES, seed=F.SEED))


def test_report_labels():
    T.use_tf(30)
    ed = X.era(X.rw(70 * 48, 1, 30, vol=1.1, drift=0.03))
    by_tf = {tf: ed for tf in S.TFS}
    study = "\n".join(S.report_era(by_tf, "STUDY", RATES, []))
    used = "\n".join(S.report_era(by_tf, "USED", RATES, []))
    assert sorted(re.findall(r"VERDICT (\w+-S)", study)) == ["M30-S", "M5-S"]
    assert "VERDICT" not in used and "(learning only, no verdict)" in used
    for label in ("trigger higher_low", "trigger break", "side, buffer 0.00", "side, buffer 0.10", "exits on the pairs"):
        assert study.count(label) == 2


def long30(sd, d, days=140):
    return X.era(X.rw(days * 48, sd, 30, vol=1.1, drift=d))


def test_side_lines_match_an_independent_computation():
    T.use_tf(30)
    ed = long30(46, -0.02)                                   # pairs from both triggers
    text = "\n".join(S.report_era({tf: ed for tf in S.TFS}, "STUDY", RATES, []))
    trades = S.run_cell_s(ed, RATES)[0]
    pairs, _, _ = T.paired(ed, trades, RATES)
    assert len(pairs) >= 5
    for trig in ("higher_low", "break"):
        dt = [t["r"] - r for t, r in pairs if t["trigger"] == trig]
        assert dt
        want = f"trigger {trig}: {len(dt)} pairs" + (f", mean D {sum(dt) / len(dt):+.3f}R" if dt else "")
        assert text.count(want) == 2
    ra = [t["risk_atr"] for t in trades]
    assert text.count(f"floor-bound {sum(x <= 0.10 + 1e-9 for x in ra)} of {len(ra)}") == 2
    for b in (0.0, 0.10):
        tb = S.run_cell_s(ed, RATES, buf=b, controls=False)[0]
        assert any(abs(x["stop"] - y["stop"]) > 1e-9 for x, y in zip(tb, trades) if x["fi"] == y["fi"])
        want = S.fmt_d(S.diff_stats(T.diffs(T.paired(ed, tb, RATES)[0])))
        assert text.count(f"side, buffer {b:.2f} ATR: {want}") == 2


def test_costs_in_r_add_back_to_the_move_over_the_risk():
    T.use_tf(30)
    n = 0
    for ed in (long30(44, 0.02), long30(46, -0.02), long30(47, 0.03, 200)):
        trades = S.run_cell_s(ed, RATES)[0]
        pairs, _, _ = T.paired(ed, trades, RATES)
        sess = F.session_table(ed["D"])
        setups = {(s["side"], s["order_t"]): s for s in G.build_setups(ed["H4"], sess)}
        for (t, r_l), (c_s, c_l) in zip(pairs, S.costs_in_r(ed, pairs, RATES)):
            assert t["r"] + c_s == pytest.approx((t["exit"] - t["entry"]) / t["risk"])
            det = T.l_on_setup(ed, setups[t["key"]], RATES)[2]
            z, stop = G.levels(t["A"], t["B"], t["atr"])[:2]
            assert r_l + c_l == pytest.approx((det["exit"] - det["entry"]) / (z - stop))
            assert c_s == pytest.approx((0.5 + t["fin"]) / t["risk"])
            n += 1
    assert n >= 15


@pytest.mark.parametrize("mode", ["counts", "full"])
def test_bar_length_restored_after_a_failed_run(mode, monkeypatch, tmp_path):
    ed = {"M15": [], "H1": [], "H4": [], "D": []}
    monkeypatch.setattr(T, "load_all", lambda arch, dirs: {e: {tf: ed for tf in ("M5", "M15", "M30", "H1")} for e in F.ERAS})
    monkeypatch.setattr(F, "load_rates", lambda fred: RATES)
    monkeypatch.setattr(F, "load_events", lambda: [])
    monkeypatch.setattr(S, "SPEC_SHA", F.sha(S.SPEC))
    seen = []
    def boom(*a, **k):
        seen.append(G.Q)
        raise RuntimeError("planted")
    monkeypatch.setattr(S, "run_cell_s", boom)
    with pytest.raises(RuntimeError, match="planted"):
        S.counts("x", {}, "x") if mode == "counts" else S.full("x", {}, "x", str(tmp_path / "r.md"))
    assert seen == [timedelta(minutes=5)] and G.Q == timedelta(minutes=15)


def test_full_refuses_while_unfrozen(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "SPEC_SHA", None)
    with pytest.raises(SystemExit, match="not frozen"):
        S.full("x", {}, "x", str(tmp_path / "r.md"))


def test_pinned_spec_hash_matches_the_frozen_spec():
    assert S.SPEC_SHA is not None and F.sha(S.SPEC) == S.SPEC_SHA


def test_full_refuses_if_spec_bytes_differ(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "SPEC_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not frozen"):
        S.full("x", {}, "x", str(tmp_path / "r.md"))


def test_full_runs_once(tmp_path):
    r = tmp_path / "r.md"
    r.write_text("done")
    with pytest.raises(SystemExit, match="runs once"):
        S.full("x", {}, "x", str(r))
