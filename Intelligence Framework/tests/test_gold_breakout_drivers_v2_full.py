"""BRK-1b full step (docs/specs/gold_breakout_drivers_v2_spec.md §4.2, §4.3, §5, §6, §7; rev 1)."""
import math
import os
import random
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies"))
import gold_breakout_drivers_v2_study as S  # noqa: E402

UTC = timezone.utc
T0 = datetime(2024, 3, 4, 22, 0, tzinfo=UTC)


def mk(rows, t0=T0, step=timedelta(hours=4)):
    return [(t0 + i * step, o, h, l, c, True) for i, (o, h, l, c) in enumerate(rows)]


def rec(side="up", held=1, band=0, week=0, tag=True, key="T3", i=0, year=2010, **kw):
    r = {"side": side, "held": held, "band": band, "week": week, "year": year, "i": i, key: tag}
    r.update(kw)
    return r


def many(n, **kw):
    return [rec(**kw) for _ in range(n)]


def test_constants_pinned():
    assert (S.SEED, S.N_BOOT, S.CONF, S.MIN_WEEKS, S.M_PRIMARY) == (20261209, 10_000, 0.90, 20, 2)
    assert S.BLOCK == {"D": 13, "H4": 4} and S.BANDS == (0.25, 0.5, 1.0) and S.MIN_SIDE == 5
    assert (S.N_PLACEBO, S.SHIFT_MIN, S.N_SHUFFLE, S.PCTL) == (200, 780, 200, 0.95)
    assert len(S.WEEK_SHIFTS) == 98 and 0 not in S.WEEK_SHIFTS and min(map(abs, S.WEEK_SHIFTS)) == 4
    assert max(S.WEEK_SHIFTS) == 52 and min(S.WEEK_SHIFTS) == -52
    assert S.PRIMARY == ("T2", "T3")


def test_band_edges():
    assert [S.band_of(x) for x in (0.0, 0.2499, 0.25, 0.4999, 0.5, 0.9999, 1.0, 5.0)] == [0, 0, 1, 1, 2, 2, 3, 3]


def _bands(tagged, untagged, side="up"):
    out = []
    for b, (t, u) in enumerate(zip(tagged, untagged)):
        out += many(t, side=side, band=b, tag=True) + many(u, side=side, band=b, tag=False)
    return out


def test_thin_cell_rule_each_step_at_4_and_5():
    L = S.LAYOUTS
    assert S.band_layout(_bands([5, 5, 5, 5], [5, 5, 5, 5]), "T3")["up"] == L[0]
    assert S.band_layout(_bands([4, 5, 5, 5], [5, 5, 5, 5]), "T3")["up"] == L[1]     # < 0.25 into 0.25-0.5
    assert S.band_layout(_bands([5, 5, 5, 4], [5, 5, 5, 5]), "T3")["up"] == L[2]     # then >= 1 into 0.5-1
    assert S.band_layout(_bands([5, 5, 5, 5], [5, 5, 4, 0]), "T3")["up"] == L[3]     # then one band
    assert S.band_layout(_bands([1, 1, 1, 1], [5, 5, 5, 5]), "T3")["up"] is None    # 4 tagged in all: dropped
    assert S.band_layout(_bands([2, 1, 1, 1], [5, 5, 5, 5]), "T3")["up"] == L[3]    # 5 tagged in all: one band
    lay = S.band_layout(_bands([5, 5, 5, 5], [5, 5, 5, 5]), "T3")
    assert lay["down"] is None                                                       # no down breaks at all


def test_layout_ignores_breaks_without_a_tag():
    rs = _bands([5, 5, 5, 5], [4, 5, 5, 5]) + many(30, band=0, tag=None)
    assert S.band_layout(rs, "T3")["up"] == S.LAYOUTS[1]           # band 0 stays thin: None is not "untagged"


def test_summarise_interval_and_two_sided_p():
    b = S.Boot(8, 4)
    lo, hi, p, nan = b.summarise(np.array([-1.0, 1.0, 2.0, 3.0, np.nan]))
    assert p == pytest.approx(0.5) and nan == 1                     # 2 x min(1/4, 3/4)
    lo, hi, p, _ = b.summarise(np.arange(1000) / 1000)
    assert lo == pytest.approx(np.quantile(np.arange(1000) / 1000, 0.05)) and hi == pytest.approx(0.94905)
    assert p == pytest.approx(0.002)


def test_clock_ratio():
    bars = mk([(1, 1, 1, 1)] * 10)
    cm = [(0, "release", 2), (1, "release", 0), (2, "control", 1), (3, "control", 0), (4, "control", 0),
          (5, "control", 0)]
    r = S.clock_ratio(cm, bars, (date(2024, 3, 4), date(2024, 12, 31)), S.Boot(40, 4))
    assert (r["release_bars"], r["release_breaks"], r["control_bars"], r["control_breaks"]) == (2, 2, 4, 1)
    assert r["ratio"] == pytest.approx((2 / 2) / (1 / 4))


def _confound():
    """Up breaks hold 70%, down 30%; the tag is on 80% of up and 20% of down breaks; no effect within
    direction. Spread over 40 weeks."""
    rs = []
    for k in range(80):
        rs.append(rec("up", int(k < 56), tag=True))
    for k in range(20):
        rs.append(rec("up", int(k < 14), tag=False))
    for k in range(20):
        rs.append(rec("down", int(k < 6), tag=True))
    for k in range(80):
        rs.append(rec("down", int(k < 24), tag=False))
    for n, r in enumerate(rs):
        r["week"] = n % 40
    return rs


def test_stratified_removes_a_direction_confound():
    rs = _confound()
    assert S.raw_diff(rs, "T3") == pytest.approx(0.24)
    lay = S.band_layout(rs, "T3")
    est, out = S.strat_point(S.strat_rows(rs, "T3", lay))
    assert est == pytest.approx(0.0) and out == 0


def test_stratified_removes_a_size_only_effect():
    rs = []
    for band, held_rate, tagged_share in ((0, 0.2, 0.2), (3, 0.9, 0.8)):
        for k in range(100):                         # held and tag on crossed counters: independent in a band
            rs.append(rec("up", int((k // 10) < held_rate * 10), band=band, tag=(k % 10) < tagged_share * 10,
                          week=k % 40))
    assert S.raw_diff(rs, "T3") > 0.3
    est, _ = S.strat_point(S.strat_rows(rs, "T3", S.band_layout(rs, "T3")))
    assert est == pytest.approx(0.0)


def test_strat_point_weights_and_left_out_stratum():
    rows = [(("up", 0), True, 1)] * 3 + [(("up", 0), False, 0)] * 1 \
        + [(("down", 0), True, 0)] * 2 + [(("down", 0), False, 1)] * 4 \
        + [(("down", 1), True, 1)] * 5
    est, out = S.strat_point(rows)
    # up: diff 1 - 0 = 1, weight 4; down 0: diff 0 - 1 = -1, weight 6; down 1 has no untagged: left out
    assert est == pytest.approx((4 * 1 + 6 * -1) / 10) and out == 1


def test_boot_with_unit_weights_equals_the_point_estimate():
    rs = _confound()
    for n, r in enumerate(rs):
        r["band"] = n % 3
        r["held"] = (n * 7) % 3 == 0
    lay = S.band_layout(rs, "T3")
    rows = S.strat_rows(rs, "T3", lay)
    weeks = [r["week"] for r in rs if lay[r["side"]] is not None]
    b = S.Boot(40, 4)
    b.W = np.ones((1, b.nb))
    est, left = b.strat(rows, weeks)
    assert est[0] == pytest.approx(S.strat_point(rows)[0]) and left == 0


def test_boot_weights_strata_by_all_their_breaks():
    # up: 3 tagged / 1 untagged, diff +1; down: 2 / 4, diff -1. By all breaks: (4 - 6) / 10 = -0.2;
    # by tagged breaks only it would be (3 - 2) / 5 = +0.2
    rows = [(("up", 0), True, 1)] * 3 + [(("up", 0), False, 0)] + [(("down", 0), True, 0)] * 2 \
        + [(("down", 0), False, 1)] * 4
    b = S.Boot(4, 4)
    b.W = np.ones((1, b.nb))
    est, _ = b.strat(rows, [0] * len(rows))
    assert est[0] == pytest.approx(-0.2) == S.strat_point(rows)[0]


def test_boot_leaves_out_an_emptied_stratum_and_counts_it():
    rows = [(("up", 0), True, 1), (("up", 0), False, 0), (("down", 0), True, 0), (("down", 0), False, 1)]
    weeks = [0, 0, 0, 8]                 # the down untagged break sits alone in block 2 (block of 4 weeks)
    b = S.Boot(12, 4)
    b.W = np.array([[1.0, 1.0, 0.0], [1.0, 1.0, 1.0]])
    est, left = b.strat(rows, weeks)
    assert left == 1 and est[0] == pytest.approx(1.0) and est[1] == pytest.approx(0.0)


def _planted(p_tag, p_un, seed, n=600, weeks=120):
    rng = random.Random(seed)
    rs = []
    for k in range(n):
        tag = rng.random() < 0.4
        rs.append(rec(rng.choice(["up", "down"]), int(rng.random() < (p_tag if tag else p_un)),
                      band=rng.randrange(4), week=rng.randrange(weeks), tag=tag))
    return rs


def test_q2_positive_control_detects_80_vs_50():
    c = S.q2_cell(_planted(0.8, 0.5, 1), "T3", S.Boot(120, 4))
    assert c["est"] == pytest.approx(0.3, abs=0.07) and c["lo"] > 0 and c["p"] < 0.10 and not c["insufficient"]


def test_q2_null_control_random_tags_span_zero():
    """20 null worlds: about 2 intervals should exclude zero by chance; more than 5 means the interval
    is too narrow."""
    excl = 0
    for seed in range(20):
        c = S.q2_cell(_planted(0.4, 0.4, 100 + seed), "T3", S.Boot(120, 4))
        excl += c["lo"] > 0 or c["hi"] < 0
    assert excl <= 5


def test_insufficient_at_19_weeks_and_both_directions_dropped():
    rs = [rec("up", k % 2, band=0, week=k % 19, tag=k % 2 == 0) for k in range(200)] \
        + [rec("up", 1, band=0, week=19 + k, tag=False) for k in range(5)]
    c = S.q2_cell(rs, "T3", S.Boot(60, 4))
    assert c["weeks"] == (19, 24) and c["insufficient"] and c["p"] is None
    rs.append(rec("up", 1, band=0, week=40, tag=True))
    c = S.q2_cell(rs, "T3", S.Boot(60, 4))
    assert c["weeks"][0] == 20 and not c["insufficient"] and c["p"] is not None
    c = S.q2_cell(many(30, tag=True, week=1) + many(3, tag=False, week=2), "T3", S.Boot(60, 4))
    assert c["est"] is None and c["insufficient"]


def test_holm_with_m_fixed_at_2():
    assert S.holm([0.04, 0.09]) == [True, True]
    assert S.holm([0.06, 0.01]) == [True, True]
    assert S.holm([0.051, 0.2]) == [False, False]
    assert S.holm([None, 0.05]) == [False, True]
    assert S.holm([None, 0.06]) == [False, False]       # an INSUFFICIENT cell still counts in m


def test_shift_moves_each_break_to_its_own_direction_bar():
    bt = [{("T3", "up"): i % 3 == 0, ("T3", "down"): None if i == 7 else i % 2 == 0} for i in range(10)]
    rs = [rec("up", i=2), rec("down", i=4), rec("down", i=2)]
    assert S.shifted_tags(rs, bt, "T3", 5) == [bt[7][("T3", "up")], bt[9][("T3", "down")], None]   # bar 7 down: None
    assert S.shifted_tags(rs, bt, "T3", 9) == [bt[1][("T3", "up")], bt[3][("T3", "down")], bt[1][("T3", "down")]]
    assert bt[7][("T3", "up")] is False and bt[1][("T3", "up")] is False and bt[3][("T3", "down")] is False


def test_shifts_inside_bounds_and_repeatable():
    a = S.shifts(5000)
    assert len(a) == 200 and a == S.shifts(5000)
    assert min(a) >= 780 and max(a) <= 5000 - 780 and len(set(a)) > 150


def test_placebo_keeps_the_real_layout_and_skips_untagged_breaks(monkeypatch):
    monkeypatch.setattr(S, "shifts", lambda n: [1])
    bt = [{("T3", "up"): i % 2 == 0, ("T3", "down"): None} for i in range(4)]
    rs = [rec("up", 1, i=1, tag=True), rec("up", 0, i=0, tag=False), rec("up", 1, i=2, tag=None)]
    lay = {"up": S.LAYOUTS[3], "down": None}
    vals, lo = S.placebo(rs, bt, "T3", lay)
    # shifted: break i=1 -> bar 2 (True, held 1), i=0 -> bar 1 (False, held 0); the None break is skipped
    assert vals == [pytest.approx(1.0)] and lo == 0


def test_placebo_pass_at_the_190th_value():
    vals = [(k + 1) / 1000 * (1 if k % 2 else -1) for k in range(200)]
    ok, rank, n, thr = S.placebo_pass(0.190, vals)
    assert thr == pytest.approx(0.190) and not ok and rank == 189 and n == 200
    ok, rank, _, _ = S.placebo_pass(-0.1905, vals)
    assert ok and rank == 190
    assert S.placebo_pass(None, vals)[0] is False


def test_week_shift_keeps_weekday_and_new_york_clock_across_dst():
    t = datetime(2024, 3, 1, 13, 30, tzinfo=UTC)                       # Fri 8:30 AM EST
    s = S.shift_week(t, 2)
    assert s == datetime(2024, 3, 15, 12, 30, tzinfo=UTC)              # Fri 8:30 AM EDT
    assert S.shift_week(s, -2) == t


def test_release_detail_inside_before_and_kinds():
    ev = [(datetime(2024, 1, 5, 13, 30, tzinfo=UTC), "NFP"), (datetime(2024, 1, 31, 19, 0, tzinfo=UTC), "FOMC")]
    assert S.release_detail(datetime(2024, 1, 5, 10, 0, tzinfo=UTC), ev) == (True, False, {"NFP"})
    assert S.release_detail(datetime(2024, 1, 5, 14, 0, tzinfo=UTC), ev) == (False, True, {"NFP"})
    assert S.release_detail(datetime(2024, 1, 5, 14, 31, tzinfo=UTC), ev) == (False, False, set())


def test_clock_matched_controls():
    # three weeks of 4-hour bars from Sun 2024-01-07 22:00 UTC (no clock change); NFP Fri 12 Jan 8:30 AM ET
    # (13:30 UTC, in the 10:00 UTC bar); Fri 26 Jan has a 10:00 AM ET release in the next bar, so its
    # 10:00 UTC bar is not a control; Fri 19 Jan's is
    bars = mk([(1, 1, 1, 1)] * (21 * 6), t0=datetime(2024, 1, 7, 22, 0, tzinfo=UTC))
    ev = [(datetime(2024, 1, 12, 13, 30, tzinfo=UTC), "NFP"), (datetime(2024, 1, 26, 15, 0, tzinfo=UTC), "X")]
    out = S.clock_matched(bars, [], ev)
    rel = [bars[i][0] for i, k, _ in out if k == "release"]
    ctl = [bars[i][0] for i, k, _ in out if k == "control"]
    assert rel == [datetime(2024, 1, 12, 10, 0, tzinfo=UTC), datetime(2024, 1, 12, 14, 0, tzinfo=UTC),  # hour before
                   datetime(2024, 1, 26, 14, 0, tzinfo=UTC)]
    assert ctl == [datetime(2024, 1, 19, 10, 0, tzinfo=UTC), datetime(2024, 1, 19, 14, 0, tzinfo=UTC)]
    recs = [rec(i=bars.index(next(b for b in bars if b[0] == ctl[0])))] * 2
    out = S.clock_matched(bars, recs, ev)
    assert [nb for _, k, nb in out if k == "control"] == [2, 0]


def _leg_world(n=60, seed=3):
    rng = random.Random(seed)
    g, p = [], 100.0
    for _ in range(n):
        c = p * math.exp(rng.gauss(0, 0.01))
        g.append((p, max(p, c) * 1.002, min(p, c) * 0.998, c))
        p = c
    bars = mk(g)
    legs = {}
    for name, _ in S.LEGS:
        lb, q = [], 1.0
        for i in range(n):
            x = 2 * math.log(g[i][3] / g[i - 1][3]) if i else 0.0
            c = q * math.exp(x)
            lb.append((q, max(q, c) * 1.001, min(q, c) * 0.999, c))
            q = c
        legs[name] = S.leg_index(mk(lb))
    return bars, legs


def test_joint_shuffle_keeps_each_bars_moves_together():
    bars, legs = _leg_world()
    g, lg = S.joint_shuffle(bars, legs, np.random.default_rng(1))
    assert [b[0] for b in g] == [b[0] for b in bars]
    gm = [math.log(g[i][4] / g[i - 1][4]) for i in range(1, len(g))]
    om = [math.log(bars[i][4] / bars[i - 1][4]) for i in range(1, len(bars))]
    assert sorted(gm) == pytest.approx(sorted(om)) and gm != pytest.approx(om)
    for name, _ in S.LEGS:
        lb = lg[name][0]
        lm = [math.log(lb[i][4] / lb[i - 1][4]) for i in range(1, len(lb))]
        assert lm == pytest.approx([2 * x for x in gm])


def test_joint_shuffle_leaves_a_missing_leg_bar_missing():
    bars, legs = _leg_world()
    lb, idx, atr = legs["EUR_USD"]
    del idx[bars[10][0]]
    g, lg = S.joint_shuffle(bars, legs, np.random.default_rng(1))
    assert len(lg["EUR_USD"][0]) == len(bars) - 2       # bar 10 lacks itself and is bar 11's previous


def test_dollar_measured_from_golds_previous_bar():
    # gold skips one bar time; the legs have it and move on it
    t = [T0 + timedelta(hours=4 * k) for k in range(25)]
    gold = [(x, 100, 100.5, 99.5, 100, True) for k, x in enumerate(t) if k != 23]
    legs = {}
    for name, _ in S.LEGS:
        rows = [(x, 1.0, 1.5, 0.5, 1.0, True) for x in t[:23]] + [(t[23], 1.0, 3.5, 0.5, 3.0, True),
                                                                   (t[24], 3.0, 3.5, 2.5, 3.0, True)]
        legs[name] = S.leg_index(rows)
    i = len(gold) - 1                                     # gold bar at t[24]; its previous is t[22]
    mv = S.leg_moves(i, gold, legs)
    atr22 = legs["USD_JPY"][2][22]
    assert mv["USD_JPY"] == pytest.approx(2.0 / atr22)    # 3.0 - 1.0 from t[22], not 0 from t[23]


def test_q1_planted_tag_on_every_break_gives_one_over_base():
    bt = [{"ok": True, "T6": k % 4 == 0} for k in range(400)]
    rs = [rec("up", T6=True) for _ in range(30)] + [rec("down", T6=True) for _ in range(10)]
    assert S.q1_ratio(rs, bt, "T6") == pytest.approx(4.0)


def test_q1_directional_base_by_side():
    bt = [{"ok": True, ("T3", "up"): k % 2 == 0, ("T3", "down"): k % 4 == 0} for k in range(400)]
    rs = [rec("up", tag=True), rec("down", tag=True)]
    assert S.q1_ratio(rs, bt, "T3") == pytest.approx(2 / (0.5 + 0.25))


def test_supported_needs_every_condition():
    cell = {"est": 0.1, "raw": 0.05}
    used = {"est": 0.02, "insufficient": False}
    plc = (True, 195, 200, 0.08)
    assert S.supported(cell, True, plc, used)
    assert S.supported({"est": -0.1, "raw": -0.05}, True, plc, {"est": -0.02, "insufficient": False})
    assert not S.supported(cell, False, plc, used)
    assert not S.supported(cell, True, (False, 100, 200, 0.2), used)
    assert not S.supported(cell, True, plc, {"est": -0.02, "insufficient": False})
    assert not S.supported(cell, True, plc, {"est": 0.02, "insufficient": True})
    assert not S.supported({"est": 0.1, "raw": -0.01}, True, plc, used)


def test_q3_bucket_order():
    base = {"T1": False, "T2": False, "T6": False, "T3": False, "T4": False}
    assert S.q3_bucket({**base, "T1": True, "T2": True}).startswith("1")
    assert S.q3_bucket({**base, "T2": True, "T6": True}).startswith("2")
    assert S.q3_bucket({**base, "T6": True, "T3": True, "T4": True}).startswith("3")
    assert S.q3_bucket({**base, "T3": True, "T4": True}).startswith("4")
    assert S.q3_bucket({**base, "T3": True, "T4": None}).startswith("5")


def test_yield_gaps():
    bars = mk([(1, 1, 1, 1)] * 4, t0=datetime(2010, 1, 3, 22, tzinfo=UTC), step=timedelta(days=1))
    days = [date(2010, 1, 4), date(2010, 1, 5), date(2010, 1, 6), date(2010, 1, 7)]
    assert S.yield_gaps(bars, (days, [1.0, None, 1.1, 1.2])) == (1, 1)   # 5 Jan none; 6 Jan spans two


def test_run_once_guards(tmp_path, monkeypatch):
    rep = tmp_path / "r.md"
    monkeypatch.setattr(S, "SPEC_SHA", None)
    with pytest.raises(SystemExit, match="not frozen"):
        S.full(str(tmp_path), str(rep))
    monkeypatch.setattr(S, "SPEC_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not frozen"):
        S.full(str(tmp_path), str(rep))
    rep.write_text("x")
    monkeypatch.setattr(S, "SPEC_SHA", S.sha(S.SPEC))
    with pytest.raises(SystemExit, match="runs once"):
        S.full(str(tmp_path), str(rep))
    assert rep.read_text() == "x"


def synthetic_world(weeks, seed, start=date(2006, 3, 20)):
    """A random-walk gold market (hourly bars aggregated to 4-hour and daily on the New York 5 PM
    clock), three random dollar legs on the same bars, monthly releases and daily yields. No effect."""
    rng = random.Random(seed)
    NY = S.NY
    h1, p = [], 600.0
    for day in range(weeks * 7):
        d = start + timedelta(days=day)
        if d.weekday() >= 5:
            continue
        open_ny = datetime(d.year, d.month, d.day, 17, tzinfo=NY) - timedelta(days=1)
        for h in range(24):
            t = (open_ny + timedelta(hours=h)).astimezone(UTC)
            c = p * math.exp(rng.gauss(0, 0.002))
            h1.append((t, p, max(p, c) * (1 + abs(rng.gauss(0, 0.0007))), min(p, c) * (1 - abs(rng.gauss(0, 0.0007))), c, True))
            p = c

    def agg(n):
        out = []
        for k in range(0, len(h1), n):
            w = h1[k:k + n]
            out.append((w[0][0], w[0][1], max(b[2] for b in w), min(b[3] for b in w), w[-1][4], True))
        return out
    g = {"H1": h1, "H4": agg(4), "D": agg(24)}
    legs = {}
    for tf in ("D", "H4"):
        legs[tf] = {}
        for name, _ in S.LEGS:
            q, lb = 1.0, []
            for b in g[tf]:
                c = q * math.exp(rng.gauss(0, 0.003 if tf == "H4" else 0.007))
                lb.append((b[0], q, max(q, c) * 1.001, min(q, c) * 0.999, c, True))
                q = c
            legs[tf][name] = S.leg_index(lb)
    ev = []
    for m in range(weeks // 4 + 2):
        y, mo = start.year + (start.month - 1 + m) // 12, (start.month - 1 + m) % 12 + 1
        first = date(y, mo, 1)
        fri = first + timedelta(days=(4 - first.weekday()) % 7)
        ev.append((datetime(fri.year, fri.month, fri.day, 8, 30, tzinfo=NY).astimezone(UTC), "NFP"))
        ev.append((datetime(y, mo, 14 if date(y, mo, 14).weekday() < 5 else 12, 8, 30, tzinfo=NY).astimezone(UTC), "CPI"))
        if m % 2 == 0:
            ev.append((datetime(y, mo, 20 if date(y, mo, 20).weekday() < 5 else 18, 14, 0, tzinfo=NY).astimezone(UTC), "FOMC"))
    ev.sort()
    days = [start + timedelta(days=k) for k in range(-3, weeks * 7)]
    days = [x for x in days if x.weekday() < 5]
    yv, v = [], 2.0
    for x in days:
        v += rng.gauss(0, 0.04)
        yv.append(v)
    return {"g": g, "legs": legs, "ev": ev, "ylds": (days, yv), "info": ["synthetic"]}


def test_end_to_end_report_on_a_null_world(monkeypatch):
    monkeypatch.setattr(S, "N_SHUFFLE", 3)
    monkeypatch.setattr(S, "N_BOOT", 1000)
    span = (date(2006, 3, 19), date(2009, 12, 31))
    study = S.analyse(synthetic_world(150, 11), span)
    used = S.analyse(synthetic_world(150, 12), span)
    h4 = study["H4"]
    assert len(h4["recs"]) > 200 and all(len(v) == 3 for k, v in h4["null"].items())
    h4["t1_placebo"] = S.t1_week_placebo(h4["recs"], synthetic_world(150, 11)["g"]["H4"],
                                         synthetic_world(150, 11)["ev"], h4["cells"]["T1"]["layout"])
    assert len(h4["t1_placebo"]) == 98
    prim = S.primary_cells(study, used)
    assert [p["key"] for p in prim] == ["T2", "T3"] and all(len(p["placebo_vals"]) == 200 for p in prim)
    text = "\n".join(S.report_lines(study, used, prim, ["# head", ""], [("STUDY", ["x"]), ("USED", ["y"])]))
    for needle in ("## Primary", "| T2 dollar moved with it (0.5) |", "| T3 with the big trend |",
                   "## STUDY H4", "## USED D", "T1 clock-matched", "Q3 split", "Overlap T1 x T2",
                   "T2 by leg", "Real yields:", "week-shift placebo", "## Chance check"):
        assert needle in text, needle
    assert "no tag is SUPPORTED" in text and not any(p["supported"] for p in prim)


def test_records_wire_every_tag_to_its_function():
    span = (date(2006, 3, 19), date(2009, 12, 31))
    w = synthetic_world(60, 21)
    bars, legs = w["g"]["H4"], w["legs"]["H4"]
    recs, bt = S.records(bars, "H4", legs, w["ev"], w["ylds"], w["g"]["H1"], span)
    evs = {(e["i"], e["side"]): e for e in S.breaks(bars, 4, 18) if e["status"] in ("held", "failed")}
    atr = S.atr_series(bars)
    qs = [S.quiet_ratio(i, bars, atr) for i in range(len(bars))]
    cut = S.lowest_third_cut(qs)
    rel = [t for t, _ in w["ev"]]
    assert len(recs) == len(evs) > 50
    seen = Counter()
    for r in recs:
        e = evs[(r["i"], r["side"])]
        i, side, t = r["i"], r["side"], bars[r["i"]][0]
        mv = S.leg_moves(i, bars, legs)
        assert r["held"] == int(e["status"] == "held") and r["band"] == S.band_of(e["distance_atr"])
        assert r["week"] == S.week_index(S.session_of(t), span[0]) and r["year"] == S.session_of(t).year
        assert r["T1"] == S.release_tag(t, "H4", rel)
        assert r["T2"] == S.dollar_tag(S.dollar_move(i, bars, legs), side)
        assert r["T2_025"] == S.dollar_tag(S.dollar_move(i, bars, legs), side, 0.25)
        assert r["T2_EUR"] == (None if mv is None else S.dollar_tag(mv["EUR_USD"], side))
        assert r["T3"] == S.trend_tag(i, bars, side, 390)
        inside, before, kinds = S.release_detail(t, w["ev"])
        assert (r["T1_in"], r["T1_before"], r["T1_NFP"]) == (inside, before, "NFP" in kinds)
        assert r["T7"] is None
        assert r["T6"] == S.big_tag(i, bars, atr, r["T1"])
        assert r["T4"] == (None if qs[i] is None else qs[i] < cut)
        seen.update(k for k in ("T1", "T2_EUR", "T3", "T6") if r[k])
        seen.update(["sunday"] if t.astimezone(S.NY).weekday() == 6 else [])
    assert all(seen[k] > 0 for k in ("T1", "T2_EUR", "T3", "T6", "sunday")), seen
