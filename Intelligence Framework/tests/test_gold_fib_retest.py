"""
test_gold_fib_retest.py — studies/pullbacks_and_fibs/gold_fib_retest_study.py
(docs/specs/gold_fib_retest_spec.md §9). Synthetic bars only; no real gold
statistic is computed here.
"""
import csv
import os
import random
import statistics
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
sys.path.insert(0, os.path.join(_ROOT, "foundation", "tools"))
import gold_fib_retest_study as F  # noqa: E402
import history_study_convert as C  # noqa: E402
from power_check import bootstrap_lower_bound  # noqa: E402

UTC, NY = timezone.utc, ZoneInfo("America/New_York")
T0 = datetime(2007, 3, 5, 22, 0, tzinfo=UTC)          # a session open (17:00 New York, EST)
RATES = [(datetime(2000, 1, 1).date(), 5.0)]
FAR = datetime(2030, 1, 1, tzinfo=UTC)


def path_bars(waypoints, legs, start=T0, step=timedelta(hours=4)):
    """Piecewise-linear closes through the waypoints, `legs` bars per leg. A
    bar's high is 0.1 above a rising close but only 0.05 above a falling open
    (lows mirror), so each waypoint bar is a strict swing."""
    closes = [waypoints[0]]
    for a, b in zip(waypoints, waypoints[1:]):
        closes += [a + (b - a) * (i + 1) / legs for i in range(legs)]
    bars, prev = [], closes[0]
    for i, c in enumerate(closes):
        o = prev
        h = c + 0.1 if c >= o else o + 0.05
        lo = c - 0.1 if c <= o else o - 0.05
        bars.append((start + i * step, o, h, lo, c))
        prev = c
    return bars


def rw_h1(n, seed, start=T0, px=1000.0, vol=2.0):
    rng = random.Random(seed)
    out, c = [], px
    for i in range(n):
        o = c
        c = o + rng.gauss(0, vol)
        h = max(o, c) + abs(rng.gauss(0, vol / 2))
        lo = min(o, c) - abs(rng.gauss(0, vol / 2))
        out.append((start + i * timedelta(hours=1), o, h, lo, c))
    return out


def agg(bars, key):
    groups = {}
    for b in bars:
        groups.setdefault(key(b[0]), []).append(b)
    return [(g[0][0], g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4])
            for g in (groups[k] for k in sorted(groups))]


def h4_of(h1):
    return agg(h1, lambda t: T0 + ((t - T0) // timedelta(hours=4)) * timedelta(hours=4))


def d_of(h1):
    return agg(h1, C.session_day)


def flat_daily(atr, first_session, n=30, px=100.0):
    """D bars whose every true range is `atr`, ending the day before first_session."""
    out = []
    for i in range(n, 0, -1):
        d = first_session - timedelta(days=i)
        t = datetime(d.year, d.month, d.day, 17, 0, tzinfo=NY).astimezone(UTC) - timedelta(days=1)
        out.append((t, px, px + atr / 2, px - atr / 2, px))
    return out


def h1(rows, start=T0):
    return [(start + i * timedelta(hours=1), *r) for i, r in enumerate(rows)]


SETUP = {"level": 100.0, "A": 90.0, "B0": 110.0}    # TP1 from B0 = 110 + 0.27 x 20 = 115.4


# ── structure ────────────────────────────────────────────────────────────────

def test_swing_highs_strict():
    assert F.swing_highs([1, 2, 3, 5, 3, 2, 1, 2, 5, 5, 2, 1], 2) == [3]


LONG = [100, 110, 104, 130, 120, 125]                 # level ~110.1, origin ~103.9


def test_long_setup_geometry():
    bars = path_bars(LONG, 6)
    s = F.find_setups(bars, 4)[0]
    assert s["level"] == pytest.approx(110.1)
    assert s["A"] == pytest.approx(103.9)
    j = s["break_i"]
    assert bars[j][4] > s["level"] >= bars[j - 1][4]
    assert s["B0"] == bars[j][2]
    assert F.tp(130.1, 103.9, F.TP1) == pytest.approx(130.1 + 0.27 * 26.2)
    assert F.tp(130.1, 103.9, F.TP2) == pytest.approx(130.1 + 0.618 * 26.2)


def test_wick_through_level_is_not_a_break():
    bars = path_bars(LONG[:3] + [109, 104], 6)        # never closes above the level
    lv = max(b[2] for b in bars[:8])                  # swing at bar 6, confirmed at bar 10
    t, o, h, lo, c = bars[15]
    bars[15] = (t, o, lv + 5, lo, c)                  # a wick far above, close below
    assert [s for s in F.find_setups(bars, 4) if s["level"] == pytest.approx(lv)] == []


def test_level_is_unknown_until_confirmed():
    """Old level 110 (bar 4, confirmed at bar 8). Bar 12 spikes to 115 but closes
    109; bar 13 closes 111. The 115 swing is unconfirmed until bar 16, so bar 13
    breaks the 110 level."""
    rows = [(100, 101, 99, 100), (100, 103, 99.5, 102), (102, 105, 101, 104), (104, 107, 103, 106),
            (106, 110, 105, 108),
            (108, 108.5, 106, 107), (107, 107.5, 105, 106), (106, 106.5, 104, 105), (105, 105.5, 103, 104),
            (104, 106, 103.5, 105.5), (105.5, 107, 105, 106.5), (106.5, 108, 106, 107.5),
            (107.5, 115, 107, 109),
            (109, 111.5, 108.5, 111), (111, 112.5, 110.5, 112), (112, 112.4, 110.6, 111), (111, 111.6, 110.4, 111),
            (111, 111.5, 110.2, 110.5)]
    bars = [(T0 + i * timedelta(hours=4), *r) for i, r in enumerate(rows)]
    s = [x for x in F.find_setups(bars, 4) if x["level"] == 110][0]
    assert s["break_i"] == 13 and s["A"] == 103 and s["B0"] == 111.5
    crash = list(bars)
    t, o, h, lo, c = crash[14]
    crash[14] = (t, o, h, 50.0, c)                    # the bar after the break plunges below A
    s2 = [x for x in F.find_setups(crash, 4) if x["break_i"] == 13][0]
    assert s2["A"] == 103                             # the origin is fixed at the break close


def _view(s):
    return {k: s[k] for k in ("level", "level_i", "break_i", "A", "B0")}


@pytest.mark.parametrize("seed", range(10))
def test_setups_read_nothing_after_the_break_bar(seed):
    bars = rw_h1(700, seed)
    full = F.find_setups(bars, 4)
    assert len(full) > 10
    for s in full:
        part = {x["break_i"]: x for x in F.find_setups(bars[:s["break_i"] + 1], 4)}
        assert _view(part[s["break_i"]]) == _view(s)


def test_setup_truncation_positive_control():
    for seed in range(5):
        bars = rw_h1(700, seed)
        for s in F.find_setups(bars, 4):
            assert s["break_i"] not in {x["break_i"] for x in F.find_setups(bars[:s["break_i"]], 4)}


# ── ATR and trend: completed sessions only ───────────────────────────────────

def _sess():
    days = [datetime(2007, 1, 1).date() + timedelta(days=i) for i in range(80)]
    closes = [100.0 + i for i in range(80)]
    trs = [None] + [float(i) for i in range(1, 80)]
    return days, closes, trs


def test_atr_uses_only_the_14_sessions_before():
    sess = _sess()
    sday = sess[0][40]
    assert F.atr_before(sess, sday) == pytest.approx(statistics.fmean(range(26, 40)))
    assert F.atr_before(sess, sess[0][10]) is None


def test_trend_uses_the_last_completed_session():
    days, closes, trs = _sess()
    closes = list(closes)
    closes[70] = -1e9                                 # the order's own session: must not be read
    assert F.trend_before((days, closes, trs), days[70]) == 1
    closes[69] = 0.0                                  # the last completed session: is read
    assert F.trend_before((days, closes, trs), days[70]) == -1


def test_order_time_atr_and_deadline():
    bars = path_bars(LONG, 6)
    first = C.session_day(bars[0][0]) + timedelta(days=12)
    sess = F.session_table(flat_daily(10.0, first, n=40))
    s = [x for x in F.build_setups(bars, "S", sess) if x["side"] == "long"][0]
    assert s["order_t"] == bars[s["break_i"]][0] + timedelta(hours=4)
    assert s["atr"] == pytest.approx(10.0)
    sd = [x for x in F.build_setups(bars, "D", sess) if x["side"] == "long"][0]
    assert sd["deadline"] == sd["order_t"] + timedelta(hours=24)


# ── S: limit at the level ────────────────────────────────────────────────────

def test_s_touch_under_1to3_waits_then_dies_at_stop_line():
    # atr 10: stop 97; TP1 115.4 -> rr (15.4 - 0.5) / 3.5 = 4.26: enters. Use atr 20: stop 94, rr 14.9/6.5 = 2.29
    bars = h1([(104, 105, 99.5, 101), (101, 101, 93.5, 95)])
    st, w = F.wait_s(bars, 0, FAR, SETUP, 20.0)
    assert (st, w["i"]) == ("killed_stop_line", 1)


def test_s_enters_after_the_extreme_grows():
    rows = [(104, 105, 99.5, 101)]                    # touch, rr 2.29: no entry (atr 20)
    px = 101
    for _ in range(20):                               # gradual climb: never reaches the moving TP1
        rows.append((px, px + 2.1, px - 0.1, px + 2))
        px += 2
    rows.append((px, px, 99.0, 100.5))                # back to the level
    st, w = F.wait_s(h1(rows), 0, FAR, SETUP, 20.0)
    assert st == "entered" and w["i"] == len(rows) - 1
    assert w["B"] == pytest.approx(px + 0.1)          # highest high before the entry bar
    assert w["rr"] >= 3.0 and w["stop"] == 94.0 and w["risk"] == 6.0


def test_s_cancel_on_tp1_and_window():
    bars = h1([(104, 105, 101, 104), (104, 116, 103, 115)])
    assert F.wait_s(bars, 0, FAR, SETUP, 10.0)[0] == "cancel_tp"
    bars = h1([(104, 105, 101, 104), (104, 105, 99, 101)])
    assert F.wait_s(bars, 0, T0 + timedelta(hours=1), SETUP, 10.0)[0] == "cancel_window"


def test_s_gap_fill_at_open_and_gap_through_stop():
    st, w = F.wait_s(h1([(104, 105, 101, 104), (98.5, 99, 98, 98.6)]), 0, FAR, SETUP, 10.0)
    assert st == "entered" and w["entry"] == 98.5 and w["risk"] == 3.0
    st, _ = F.wait_s(h1([(104, 105, 101, 104), (96, 97, 95, 96)]), 0, FAR, SETUP, 10.0)
    assert st == "gap_through_stop"


@pytest.mark.parametrize("seed", range(6))
def test_waits_read_nothing_after_the_entry_bar(seed):
    hb = rw_h1(24 * 120, seed, vol=3.0)
    h4, dd = h4_of(hb), d_of(hb)
    sess = F.session_table(dd)
    times = [b[0] for b in hb]
    checked = 0
    for cell, sb, waiter in (("S", h4, F.wait_s), ("D", hb, F.wait_d)):
        for s in F.build_setups(sb, cell, sess):
            if s["atr"] is None or s["side"] != "long":
                continue
            start = __import__("bisect").bisect_left(times, s["order_t"])
            st, w = waiter(hb, start, s["deadline"], s, s["atr"])
            if st != "entered":
                continue
            st2, w2 = waiter(hb[:w["i"] + 1], start, s["deadline"], s, s["atr"])
            assert (st2, w2) == (st, w)
            st3, _ = waiter(hb[:w["i"]], start, s["deadline"], s, s["atr"])
            assert st3 != "entered"                   # positive control: the entry bar is needed
            checked += 1
    assert checked > 3


def test_s_order_starts_after_the_break_bar_closes():
    bars = path_bars(LONG, 6)
    sess = F.session_table(flat_daily(10.0, C.session_day(bars[0][0]) + timedelta(days=12), n=40))
    s = [x for x in F.build_setups(bars, "S", sess) if x["side"] == "long"][0]
    hb = [(bars[s["break_i"]][0] + timedelta(hours=i), 111, 112, 109.5, 111) for i in range(8)]
    times = [b[0] for b in hb]
    start = __import__("bisect").bisect_left(times, s["order_t"])
    assert start == 4                                 # bars inside the break bar are not searched


# ── D: entry on the close back above, stop beyond the retest low ─────────────

def test_d_entry_at_close_back_above_with_retest_low_stop():
    # atr 10. Touch bar low 99.2, closes 99.6 (inside: tolerated); next bar closes 101.
    bars = h1([(103, 104, 101, 103), (102, 112, 99.2, 99.6), (99.6, 101.5, 99.4, 101)])
    st, w = F.wait_d(bars, 0, FAR, SETUP, 10.0)
    assert st == "entered" and w["i"] == 2 and w["entry"] == 101
    assert w["stop"] == pytest.approx(99.2 - 0.5)     # retest low - 0.05 ATR
    assert w["B"] == 110.0                            # frozen at the touch: the touch bar's 112 not used
    assert w["risk"] == pytest.approx(101 - 98.7) and w["on_bar"] is False


def test_d_stop_floor_and_too_wide():
    bars = h1([(103, 104, 101, 103), (102, 102, 99.99, 100.6)])
    st, w = F.wait_d(bars, 0, FAR, SETUP, 10.0)       # retest stop 99.49 is 1.11 away; floor 1.0 not binding
    assert st == "entered" and w["stop"] == pytest.approx(99.49)
    bars = h1([(103, 104, 101, 103), (101, 101.4, 99.99, 101.3)])
    st, w = F.wait_d(bars, 0, FAR, SETUP, 10.0)       # entry 101.3: retest stop 99.49 (1.81) vs floor 100.3
    assert w["stop"] == pytest.approx(99.49)
    bars = h1([(100.4, 100.5, 100.0, 100.3)])
    st, w = F.wait_d(bars, 0, FAR, {"level": 100.0, "A": 60.0, "B0": 120.0}, 10.0)
    assert st == "entered" and w["stop"] == pytest.approx(100.3 - 1.0)   # 0.10 ATR floor binds
    st, _ = F.wait_d(h1([(100, 100.5, 84, 100.5)]), 0, FAR, {"level": 100.0, "A": 60.0, "B0": 150.0}, 10.0)
    assert st == "stop_too_wide"


def test_d_killed_at_origin_and_below_1to3_and_cancel_tp():
    bars = h1([(103, 104, 101, 103), (101, 101, 89.9, 92)])
    assert F.wait_d(bars, 0, FAR, SETUP, 10.0)[0] == "killed_origin"
    bars = h1([(103, 104, 101, 103), (101, 101, 95, 96), (96, 101, 96, 100.5)])
    assert F.wait_d(bars, 0, FAR, SETUP, 10.0)[0] == "below_1to3"     # stop 94.5: rr (14.9)/(6.5) < 3
    bars = h1([(103, 104, 101, 103), (104, 116, 103, 115)])
    assert F.wait_d(bars, 0, FAR, SETUP, 10.0)[0] == "cancel_tp"


# ── management ───────────────────────────────────────────────────────────────

def test_both_touch_bar_counts_the_stop():
    bars = h1([(101, 101, 99.5, 100), (100, 125, 96, 110)])
    assert F.manage(bars, 0, 100, 97, 120, 50, on_bar=True, level=100)[:3] == (1, 97, "stop")


def test_gap_beyond_stop_exits_at_open():
    bars = h1([(101, 101, 99.5, 100), (95, 96, 94, 95)])
    assert F.manage(bars, 0, 100, 97, 120, 50, on_bar=True, level=100)[:3] == (1, 95, "stop_gap")


def test_target_on_fill_bar_only_after_a_gap_open():
    bars = h1([(101, 121, 99.5, 120), (110, 111, 109, 110)])
    assert F.manage(bars, 0, 100, 97, 120, 1, on_bar=True, level=100)[:3] == (1, 110, "time")
    bars = h1([(99.8, 121, 99.5, 120)])
    assert F.manage(bars, 0, 99.8, 97, 120, 50, on_bar=True, level=100)[:3] == (0, 120, "target")


def test_entry_at_close_is_managed_from_the_next_bar():
    bars = h1([(100, 125, 90, 101), (101, 102, 100, 101.5)])
    assert F.manage(bars, 0, 101, 97, 120, 1, on_bar=False)[:3] == (1, 101.5, "time")


def test_time_exits():
    start = datetime(2007, 3, 6, 8, 0, tzinfo=UTC)
    times = [start + timedelta(hours=i) for i in range(60)]
    assert F.time_exit_index(times, 3, "S", times[3]) == 123
    entry_t = times[5] + timedelta(hours=1)
    xi = F.time_exit_index(times, 5, "D", entry_t)
    assert times[xi] + timedelta(hours=1) == entry_t + timedelta(hours=24)
    gap = times[:10] + [t + timedelta(hours=48) for t in times[10:]]     # a weekend inside the hold
    xi = F.time_exit_index(gap, 5, "D", gap[5] + timedelta(hours=1))
    assert xi == 9                                    # last bar closing within 24 clock hours


# ── costs and R ──────────────────────────────────────────────────────────────

def test_spread_and_financing_pinned():
    t_in = datetime(2007, 3, 7, 16, 0, tzinfo=NY).astimezone(UTC)      # Wednesday
    t_out = datetime(2007, 3, 8, 16, 0, tzinfo=NY).astimezone(UTC)     # crosses only Wednesday's roll
    fin = F.financing("long", 1000.0, t_in, t_out, RATES)
    assert fin == pytest.approx(1000 * 7.5 / 100 / 365 * 3)
    assert F.financing("short", -1000.0, t_in, t_out, RATES) == pytest.approx(1000 * 2.5 / 100 / 365 * 3)
    assert F.financing("long", 1000.0, t_in, t_in + timedelta(minutes=30), RATES) == 0
    assert F.r_value(30.0, 0.5, fin, 10.0) == pytest.approx((30 - 0.5 - fin) / 10)


def test_gap_fill_r_uses_planned_risk():
    """Level 100, stop 97, filled at 97.5 on a gap, target 120: R on the planned
    risk of 3 is (22.5 - 0.5) / 3, not / 0.5 (+44R)."""
    st, w = F.wait_s(h1([(104, 105, 101, 104), (97.5, 98, 97.2, 97.8)]), 0, FAR, SETUP, 10.0)
    assert st == "entered" and w["entry"] == 97.5 and w["risk"] == 3.0
    assert F.r_value(120 - w["entry"], 0.5, 0.0, w["risk"]) == pytest.approx(22.0 / 3)


# ── whole cell: mirror, slot, stops, controls ────────────────────────────────

@pytest.fixture(scope="module")
def walk():
    bars = rw_h1(24 * 400, 3, vol=3.0)
    out = {}
    for cell, sb in (("S", h4_of(bars)), ("D", bars)):
        out[cell] = F.run_cell(bars, sb, d_of(bars), cell, RATES)
    return bars, out


def test_mirror_longs_equal_mirrored_shorts(walk):
    bars, _ = walk
    for cell, sb, sbm in (("S", h4_of(bars), h4_of(F.mirror(bars))), ("D", bars, F.mirror(bars))):
        tr, _ = F.run_cell(bars, sb, d_of(bars), cell, RATES)
        trm, _ = F.run_cell(F.mirror(bars), sbm, d_of(F.mirror(bars)), cell, RATES)
        pre = lambda t: round((t["gross"] - F.SPREAD) / t["risk"], 9)     # R before financing
        longs = [(t["t_in"], pre(t)) for t in tr if t["side"] == "long"]
        shorts_m = [(t["t_in"], pre(t)) for t in trm if t["side"] == "short"]
        assert longs and longs == shorts_m


def test_one_slot_trades_never_overlap(walk):
    _, out = walk
    skipped = 0
    for cell, (tr, cnt) in out.items():
        assert len(tr) > 5
        assert all(b["t_in"] >= a["t_out"] for a, b in zip(tr, tr[1:]))
        skipped += cnt["skip_slot"]
    assert skipped > 0


def test_every_trade_meets_1to3_and_its_stop_rule(walk):
    _, out = walk
    for t in out["S"][0]:
        assert t["rr"] >= 3.0 and t["level"] - t["stop"] == pytest.approx(0.30 * t["atr"])
    for t in out["D"][0]:
        assert t["rr"] >= 3.0 and 0.10 * t["atr"] - 1e-9 <= t["risk"] <= 1.5 * t["atr"] + 1e-9


def _control_r(bars, times, t, cell):
    """Independent re-implementation of §4.3 for one control."""
    r_i = t["control_i"]
    entry = bars[r_i][4]
    stop, target = entry - t["risk"], entry + (t["tp1"] - t["entry"])
    entry_t = times[r_i] + timedelta(hours=1)
    last = r_i + 120 if cell == "S" else max(j for j in range(len(times)) if times[j] + timedelta(hours=1) <= entry_t + timedelta(hours=24))
    for j in range(r_i + 1, len(bars)):
        _, o, h, lo, c = bars[j]
        px = o if o <= stop else stop if lo <= stop else o if o >= target else target if h >= target else c if j >= last else None
        if px is not None:
            fin = F.financing(t["side"], entry, entry_t, times[j] + timedelta(hours=1), RATES)
            return (px - entry - F.SPREAD - fin) / t["risk"]


def test_controls_match_an_independent_reimplementation(walk):
    bars, out = walk
    times = [b[0] for b in bars]
    mb = F.mirror(bars)
    n = 0
    for cell, (tr, _) in out.items():
        for t in tr:
            if t["r_control"] is None:
                continue
            ci = t["control_i"]
            assert ci != t["fi"]
            assert (times[ci].year, times[ci].month) == (t["t_in"].year, t["t_in"].month)
            want = _control_r(bars if t["side"] == "long" else mb, times, t, cell)
            assert t["r_control"] == pytest.approx(want)
            n += 1
    assert n > 10


def test_trades_match_an_independent_reimplementation(walk):
    """Each trade's exit, financing and R recomputed from its entry, stop and
    TP1 with a separate loop (time exit, both-touch, gaps, planned risk)."""
    bars, out = walk
    times = [b[0] for b in bars]
    mb = F.mirror(bars)
    n = 0
    for cell, (tr, _) in out.items():
        for t in tr:
            b = bars if t["side"] == "long" else mb
            fi, e, st, tg = t["fi"], t["entry"], t["stop"], t["tp1"]
            last = fi + 120 if cell == "S" else max(j for j in range(len(times))
                                                     if times[j] + timedelta(hours=1) <= t["t_in"] + timedelta(hours=24))
            px = None
            if t["on_bar"]:
                _, o, h, lo, c = b[fi]
                px = st if lo <= st else tg if (o <= t["level"] and h >= tg) else c if fi >= last else None
                j = fi
            if px is None:
                for j in range(fi + 1, len(b)):
                    _, o, h, lo, c = b[j]
                    px = o if o <= st else st if lo <= st else o if o >= tg else tg if h >= tg else c if j >= last else None
                    if px is not None:
                        break
            t_out = times[j] + timedelta(hours=1)
            fin = F.financing(t["side"], e, t["t_in"], t_out, RATES)
            assert t["t_out"] == t_out
            assert t["r"] == pytest.approx((px - e - F.SPREAD - fin) / t["risk"])
            n += 1
    assert n > 10


@pytest.mark.parametrize("cell,hold", [("S", 120), ("D", 24)])
def test_control_time_exit_in_a_flat_market(cell, hold):
    """A market that never reaches the control's stop or target: the control
    must end at its own time exit, charged for exactly the nights it held."""
    bars = [(T0 + timedelta(hours=i), 1000.0, 1000.5, 999.5, 1000.0) for i in range(2000)]
    times = [b[0] for b in bars]
    tr = {"side": "long", "t_in": times[30], "fi": 30, "risk": 10.0, "entry": 1000.0, "tp1": 1030.0}
    F.add_controls([tr], bars, F.mirror(bars), times, cell, RATES, 7)
    ci = tr["control_i"]
    entry_t = times[ci] + timedelta(hours=1)
    exit_i = ci + hold
    fin = F.financing("long", 1000.0, entry_t, times[exit_i] + timedelta(hours=1), RATES)
    assert tr["r_control"] == pytest.approx((0.0 - F.SPREAD - fin) / 10.0)


# ── statistics and verdict ───────────────────────────────────────────────────

def test_constants_pinned():
    assert F.CONF_LOWER == pytest.approx(0.974679, abs=1e-6)
    assert F.CONF_UPPER == 0.90 and F.CONF_DRIFT == 0.90 and F.REFUTE_LINE == 0.05 and F.MIN_N == 20
    assert (F.TP1, F.TP2, F.MIN_RR, F.STOP_ATR) == (0.27, 0.618, 3.0, 0.30)


def test_stats_pinned():
    rs = [-1.0] * 15 + [3.0] * 5 + [4.5]
    s = F.stats(rs)
    assert s["n"] == 21 and s["mean"] == pytest.approx(4.5 / 21)
    assert s["median"] == -1.0 and s["no_best"] == pytest.approx(0.0)
    assert s["maxdd"] == pytest.approx(15.0)
    assert s["lower"] == bootstrap_lower_bound(rs, conf=F.CONF_LOWER, iters=20000, seed=7)
    assert s["lower"] < bootstrap_lower_bound(rs, conf=0.90, iters=20000, seed=7)


def _s(n=100, lower=0.1, no_best=0.1, upper=0.5):
    return {"n": n, "lower": lower, "no_best": no_best, "upper": upper}


def test_verdict_rules_in_order():
    assert F.verdict(_s(n=19), 1.0) == "INSUFFICIENT"
    assert F.verdict(_s(), 0.01) == "SUPPORTED"
    assert F.verdict(_s(), -0.01) == "INCONCLUSIVE"                  # drift condition binds
    assert F.verdict(_s(), None) == "INCONCLUSIVE"
    assert F.verdict(_s(no_best=-0.01), 0.5) == "INCONCLUSIVE"
    assert F.verdict(_s(lower=-0.2, upper=0.049), 0.5) == "REFUTED"
    assert F.verdict(_s(lower=-0.2, upper=0.051), 0.5) == "INCONCLUSIVE"
    assert F.verdict(_s(lower=-0.2, upper=0.12), 0.5) == "INCONCLUSIVE"


def test_drift_lower_bound_is_90_percent():
    d = [0.5, -1.0, 2.0, -0.3, 0.1] * 5
    assert F.drift_lower(d) == bootstrap_lower_bound(d, conf=0.90, iters=20000, seed=7)
    assert F.drift_lower(d[:19]) is None


# ── short side, independent of the mirror ────────────────────────────────────

SHORT = [130, 120, 126, 100, 110, 105]               # level ~119.9, origin ~126.1


def test_short_setup_in_real_prices():
    bars = path_bars(SHORT, 6)
    sess = F.session_table(flat_daily(10.0, C.session_day(bars[0][0]) + timedelta(days=12), n=40))
    sets = F.build_setups(bars, "S", sess)
    s = [x for x in sets if x["side"] == "short"][0]
    assert -s["level"] == pytest.approx(119.9)
    assert -s["A"] == pytest.approx(126.1)
    assert -(s["level"] - F.STOP_ATR * s["atr"]) == pytest.approx(122.9)   # stop above the level
    assert not [x for x in sets if x["side"] == "long"]


# ── data guards ──────────────────────────────────────────────────────────────

def test_sealed_span_row_refused(tmp_path):
    p = tmp_path / "x.csv"
    with open(p, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time_utc", "o", "h", "l", "c", "span"])
        w.writerow(["2007-01-02T00:00:00+00:00", 1, 1, 1, 1, "STUDY"])
        w.writerow(["2015-06-01T00:00:00+00:00", 1, 1, 1, 1, "STUDY"])
    with pytest.raises(SystemExit):
        F.load(str(p))


def test_pinned_spec_hash_matches_the_frozen_spec():
    assert F.SPEC_SHA is not None and F.sha(F.SPEC) == F.SPEC_SHA


def test_full_refuses_if_spec_bytes_differ(tmp_path, monkeypatch):
    monkeypatch.setattr(F, "SPEC_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not frozen"):
        F.full(str(tmp_path), str(tmp_path), str(tmp_path / "r.md"))


def test_full_runs_once(tmp_path):
    (tmp_path / "r.md").write_text("earlier run")
    with pytest.raises(SystemExit, match="runs once"):
        F.full(str(tmp_path), str(tmp_path), str(tmp_path / "r.md"))
