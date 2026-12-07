"""
test_gold_fib_retest.py — studies/gold_fib_retest_study.py
(docs/specs/gold_fib_retest_spec.md §9). Synthetic bars only; no real gold
statistic is computed here.
"""
import csv
import os
import random
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "studies"))
import gold_fib_retest_study as F  # noqa: E402
import history_study_convert as C  # noqa: E402

UTC, NY = timezone.utc, ZoneInfo("America/New_York")
T0 = datetime(2007, 3, 5, 22, 0, tzinfo=UTC)          # a Monday-session open (17:00 New York, EST)
RATES = [(datetime(2000, 1, 1).date(), 5.0)]


def path_bars(waypoints, legs, start=T0, step=timedelta(hours=4)):
    """Piecewise-linear closes through the waypoints, `legs` bars per leg.
    A bar's high is 0.1 above a rising close but only 0.05 above a falling
    open (lows mirror), so each waypoint bar is a strict swing."""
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
    out = []
    for k in sorted(groups):
        g = groups[k]
        out.append((g[0][0], g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4]))
    return out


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


# ── structure ────────────────────────────────────────────────────────────────

def test_swing_highs_strict():
    H = [1, 2, 3, 5, 3, 2, 1, 2, 5, 5, 2, 1]
    assert F.swing_highs(H, 2) == [3]                 # the tied 5s at 8 and 9 are not strict swings


LONG = [100, 110, 104, 130, 120, 125]                 # level ~110.1, origin ~103.9, extreme ~130.1


def test_long_setup_geometry():
    bars = path_bars(LONG, 6)
    sets = [s for s in F.find_setups(bars, 4) if not s["void"]]
    s = sets[0]
    assert s["level"] == pytest.approx(110.1)
    assert s["A"] == pytest.approx(103.9)
    assert s["B"] == pytest.approx(130.1)
    assert bars[s["break_i"]][4] > s["level"] >= bars[s["break_i"] - 1][4]
    assert s["conf_i"] == s["B_i"] + 4
    tp1, tp2 = F.targets(s)
    assert tp1 == pytest.approx(130.1 + 0.27 * 26.2)
    assert tp2 == pytest.approx(130.1 + 0.618 * 26.2)


SHORT = [130, 120, 126, 100, 110, 105]               # level ~119.9, origin ~126.1, extreme ~99.9


def test_short_setup_geometry_in_real_prices():
    """Independent of the mirror: a hand-built SELL read back in real prices."""
    bars = path_bars(SHORT, 6)
    sess = F.session_table(flat_daily(10.0, C.session_day(bars[0][0]) + timedelta(days=12), n=40))
    s = [x for x in F.build_orders(bars, "S", sess) if x["side"] == "short" and x.get("stop")][0]
    assert -s["level"] == pytest.approx(119.9)
    assert -s["A"] == pytest.approx(126.1)
    assert -s["B"] == pytest.approx(99.9)
    assert -s["stop"] == pytest.approx(119.9 + 3.0)                  # stop above the level
    assert -s["tp1"] == pytest.approx(99.9 - 0.27 * 26.2)            # target below the low
    assert -s["tp2"] == pytest.approx(99.9 - 0.618 * 26.2)
    assert not [x for x in F.build_orders(bars, "S", sess) if x["side"] == "long" and x.get("stop")]


def test_wick_through_level_is_not_a_break():
    bars = path_bars(LONG[:3] + [109, 104], 6)        # never closes above the level
    lv = max(b[2] for b in bars[:8])                  # swing at bar 6, confirmed at bar 10
    k = 15                                            # after confirmation, inside the 104 -> 109 leg
    t, o, h, lo, c = bars[k]
    bars[k] = (t, o, lv + 5, lo, c)                   # a wick far above the level, close below
    assert [s for s in F.find_setups(bars, 4) if s["level"] == pytest.approx(lv)] == []


def test_failed_break_voids():
    bars = path_bars([100, 110, 104, 113, 108, 120, 112], 6)   # closes back under 110.1 before 113 confirms
    voids = [s["void"] for s in F.find_setups(bars, 4)]
    assert "failed_break" in voids


def _setup_cut_view(s):
    return {k: s[k] for k in ("level", "level_i", "break_i", "B_i", "conf_i", "A", "B", "void")}


@pytest.mark.parametrize("seed", range(12))
def test_truncation_no_lookahead(seed):
    """Every setup is reproduced from the series that ends at its own decision
    bar (conf_i): nothing after that bar is read."""
    bars = rw_h1(700, seed)
    full = [s for s in F.find_setups(bars, 4) if "conf_i" in s]
    assert full
    for s in full:
        part = {x["break_i"]: x for x in F.find_setups(bars[:s["conf_i"] + 1], 4) if "conf_i" in x}
        assert _setup_cut_view(part[s["break_i"]]) == _setup_cut_view(s)


def test_truncation_positive_control():
    """Cut one bar earlier (the decision bar missing) and setups no longer
    reproduce: the test above can fail."""
    mismatched = total = 0
    for seed in range(12):
        bars = rw_h1(700, seed)
        for s in [s for s in F.find_setups(bars, 4) if "conf_i" in s]:
            total += 1
            part = {x["break_i"]: x for x in F.find_setups(bars[:s["conf_i"]], 4) if "conf_i" in x}
            if s["break_i"] not in part or _setup_cut_view(part[s["break_i"]]) != _setup_cut_view(s):
                mismatched += 1
    assert total > 50 and mismatched == total


def test_level_is_unknown_until_confirmed():
    """Old level 110 (bar 4, confirmed at bar 8). Bar 12 spikes to 115 but
    closes 109; bar 13 closes 111. The 115 swing is not confirmed until bar 16,
    so bar 13 breaks the 110 level."""
    rows = [(100, 101, 99, 100), (100, 103, 99.5, 102), (102, 105, 101, 104), (104, 107, 103, 106),
            (106, 110, 105, 108),                                            # 4: swing high 110
            (108, 108.5, 106, 107), (107, 107.5, 105, 106), (106, 106.5, 104, 105), (105, 105.5, 103, 104),
            (104, 106, 103.5, 105.5), (105.5, 107, 105, 106.5), (106.5, 108, 106, 107.5),
            (107.5, 115, 107, 109),                                          # 12: wick to 115, close 109
            (109, 111.5, 108.5, 111), (111, 112.5, 110.5, 112), (112, 112.4, 110.6, 111), (111, 111.6, 110.4, 111),
            (111, 111.5, 110.2, 110.5)]
    bars = [(T0 + i * timedelta(hours=4), *r) for i, r in enumerate(rows)]
    sets = F.find_setups(bars, 4)
    s = [x for x in sets if x["level"] == 110][0]
    assert s["break_i"] == 13 and s["B"] == 115 and s["conf_i"] == 16 and s["void"] is None
    assert s["A"] == 103                                                 # lowest low, bars 4-12


# ── orders: stop, 1:3 rule ───────────────────────────────────────────────────

def _orders(atr):
    bars = path_bars(LONG, 6)
    sess = F.session_table(flat_daily(atr, C.session_day(bars[0][0]) + timedelta(days=12), n=40))
    return [s for s in F.build_orders(bars, "S", sess) if s["side"] == "long" and s.get("stop")]


def test_order_stop_and_rr():
    s = _orders(10.0)[0]
    assert s["atr"] == pytest.approx(10.0)
    assert s["stop"] == pytest.approx(110.1 - 3.0)
    assert s["rr"] == pytest.approx((130.1 + 0.27 * 26.2 - 110.1 - 0.5) / (3.0 + 0.5))
    assert s["void"] is None


def test_below_1to3_is_skipped():
    s = _orders(40.0)[0]                              # stop 12 away: reward:risk about 2.1
    assert s["rr"] < 3.0
    assert s["void"] == "below_1to3"


# ── execution ────────────────────────────────────────────────────────────────

def h1(rows, start=T0):
    return [(start + i * timedelta(hours=1), *r) for i, r in enumerate(rows)]


def test_fill_at_level_and_cancel_on_tp1():
    bars = h1([(105, 106, 104, 105), (105, 121, 104, 120)])
    assert F.fill(bars, 0, T0 + timedelta(days=1), 100, 97, 120) == ("cancel_tp", 1)
    bars = h1([(105, 106, 104, 105), (105, 106, 99.5, 101)])
    assert F.fill(bars, 0, T0 + timedelta(days=1), 100, 97, 120) == ("filled", 1)


def test_cancel_on_window_and_gap_through_stop():
    bars = h1([(105, 106, 104, 105), (105, 106, 99, 101)])
    assert F.fill(bars, 0, T0 + timedelta(hours=1), 100, 97, 120) == ("cancel_window", 1)
    bars = h1([(105, 106, 104, 105), (96, 97, 95, 96)])
    assert F.fill(bars, 0, T0 + timedelta(days=1), 100, 97, 120)[0] == "gap_through_stop"


def test_both_touch_bar_counts_the_stop():
    bars = h1([(101, 101, 99.5, 100), (100, 125, 96, 110)])
    assert F.manage(bars, 0, 100, 100, 97, 120, 50)[:3] == (1, 97, "stop")


def test_gap_beyond_stop_exits_at_open():
    bars = h1([(101, 101, 99.5, 100), (95, 96, 94, 95)])
    assert F.manage(bars, 0, 100, 100, 97, 120, 50)[:3] == (1, 95, "stop_gap")


def test_target_on_fill_bar_only_after_a_gap_open():
    bars = h1([(101, 121, 99.5, 120), (110, 111, 109, 110)])   # opened above the level: order unknown
    assert F.manage(bars, 0, 100, 100, 97, 120, 1)[:3] == (1, 110, "time")
    bars = h1([(99.8, 121, 99.5, 120)])               # opened at/below the level: filled first
    assert F.manage(bars, 0, 99.8, 100, 97, 120, 50)[:3] == (0, 120, "target")


def test_time_exit_day_cell_is_last_bar_before_roll():
    start = datetime(2007, 3, 6, 8, 0, tzinfo=UTC)
    bars = [(start + timedelta(hours=i), 1, 1, 1, 1) for i in range(30)]
    times = [b[0] for b in bars]
    xi = F.time_exit_index(bars, times, 0, "D")
    assert bars[xi][0] + timedelta(hours=1) == datetime(2007, 3, 6, 17, 0, tzinfo=NY).astimezone(UTC)
    assert F.time_exit_index(bars, times, 3, "S") == 3 + 120


# ── costs ────────────────────────────────────────────────────────────────────

def test_spread_and_financing_pinned():
    t_in = datetime(2007, 3, 7, 16, 0, tzinfo=NY).astimezone(UTC)      # Wednesday
    t_out = datetime(2007, 3, 8, 16, 0, tzinfo=NY).astimezone(UTC)     # crosses only Wednesday's roll
    r, fin = F.r_value("long", 1000.0, 1030.0, 990.0, t_in, t_out, RATES)
    assert fin == pytest.approx(1000 * 7.5 / 100 / 365 * 3)
    assert r == pytest.approx((30 - 0.5 - fin) / 10)
    r_s, fin_s = F.r_value("short", -1000.0, -970.0, -1010.0, t_in, t_out, RATES)
    assert fin_s == pytest.approx(1000 * 2.5 / 100 / 365 * 3)
    assert F.r_value("long", 1000.0, 1030.0, 990.0, t_in, t_in + timedelta(minutes=30), RATES)[1] == 0


# ── whole cell: mirror, one slot, controls ───────────────────────────────────

@pytest.fixture(scope="module")
def walk():
    bars = rw_h1(24 * 400, 3, vol=3.0)
    return bars, h4_of(bars), d_of(bars)


def test_mirror_longs_equal_mirrored_shorts(walk):
    hb, h4, dd = walk
    tr, _ = F.run_cell(hb, hb, dd, "D", RATES)
    trm, _ = F.run_cell(F.mirror(hb), F.mirror(hb), F.mirror(dd), "D", RATES)
    longs = [(t["t_in"], round(t["r"], 9)) for t in tr if t["side"] == "long"]
    shorts_m = [(t["t_in"], round(t["r"], 9)) for t in trm if t["side"] == "short"]
    assert longs and longs == shorts_m
    assert all(t["fin"] == 0 for t in tr)             # day cell: no night held


def test_one_slot_trades_never_overlap(walk):
    hb, h4, dd = walk
    skipped = 0
    for cell, sb in (("S", h4), ("D", hb)):
        tr, cnt = F.run_cell(hb, sb, dd, cell, RATES)
        assert len(tr) > 5
        assert all(b["t_in"] >= a["t_out"] for a, b in zip(tr, tr[1:]))
        skipped += cnt["skip_slot"]
    assert skipped > 0


def test_every_trade_meets_1to3_and_stop_band(walk):
    hb, h4, dd = walk
    tr, _ = F.run_cell(hb, h4, dd, "S", RATES)
    assert tr and all(t["rr"] >= 3.0 for t in tr)
    assert all(abs(t["level"] - t["stop"]) == pytest.approx(0.30 * t["atr"]) for t in tr)


def test_controls_drawn_same_month(walk):
    hb, h4, dd = walk
    tr, _ = F.run_cell(hb, h4, dd, "S", RATES)
    assert sum(t["r_control"] is not None for t in tr) >= len(tr) - 1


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


def test_full_refuses_while_unfrozen(tmp_path):
    with pytest.raises(SystemExit, match="not frozen"):
        F.full(str(tmp_path), str(tmp_path), str(tmp_path / "r.md"))
