"""GRL-1 counts step (docs/specs/gold_round_levels_spec.md §3, §4, §7)."""
import os
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies"))
import gold_round_levels_study as R  # noqa: E402

T0 = datetime(2024, 3, 5, 12, 0, tzinfo=timezone.utc)      # Tue 4:00 AM PT (PST)


def bars_from(closes, highs=None, lows=None, t0=T0, opens=None):
    """Contiguous 5-minute bars; each opens at the previous close unless given."""
    out = []
    for k, c in enumerate(closes):
        o = opens[k] if opens else (closes[k - 1] if k else c)
        h = highs[k] if highs else max(o, c)
        l = lows[k] if lows else min(o, c)
        out.append((t0 + timedelta(minutes=5 * k), o, h, l, c))
    return out


def events(b, off=0.0):
    return [(i, L, d) for i, L, d, _ in R.approaches(b, off)]


def test_constants_pinned():
    assert (R.MILLS, R.TOL_DEN, R.GAP_TOLS, R.FIXED_OFFSETS) == (1000, 10000, 5, (3.37, 6.63))
    assert (R.N_RANDOM, R.SEED, R.H_BARS) == (20, 20261208, {15: 3, 30: 6, 60: 12})
    assert R.SPAN == (datetime(2021, 4, 27).date(), datetime(2026, 9, 9).date())


def test_tiers_are_disjoint():
    assert [R.tier(x) for x in (2000, 2050, 2010, 2005, 2003.37)] == [100, 50, 10, None, None]


def test_controls_stay_away_from_fives():
    assert all(R.far_from_fives(o) for o in R.FIXED_OFFSETS)
    offs = R.random_offsets()
    assert len(offs) == 20 and all(R.far_from_fives(o) for o in offs)
    assert not R.far_from_fives(4.0) and not R.far_from_fives(1.2)


def test_levels_between_is_half_open():
    assert R.levels_between(2000, 2030, 0.0) == [2010, 2020, 2030]
    assert R.levels_between(2000, 2010, 3.37) == [2003.37]


def test_approach_from_below_needs_the_gap_and_the_reach():
    # L = 2010, tol = 0.201, 5 tol = 1.005
    b = bars_from([2008.0, 2009.0], highs=[2008.0, 2009.799])
    assert events(b) == [(1, 2010.0, "below")]
    b = bars_from([2008.0, 2009.0], highs=[2008.0, 2009.798])          # 1 mill short
    assert events(b) == []
    b = bars_from([2009.5, 2009.9], highs=[2009.5, 2010.0])            # previous close inside 5 tol
    assert events(b) == []


def test_ties_at_exactly_five_tol_are_not_approaches():
    # L = 1820: 5 tol = 0.910 exactly, so a previous close of 1819.090 is not "below L - 5 tol"
    b = bars_from([1819.090, 1819.5], highs=[1819.09, 1820.0])
    assert events(b) == []
    b = bars_from([1819.089, 1819.5], highs=[1819.089, 1820.0])
    assert events(b) == [(1, 1820.0, "below")]


def test_tolerance_uses_the_size_of_the_level_not_its_sign():
    # tol = |L|/10000; a signed tol would flip both bands for a negative level (review L1)
    assert R._below(R.mills(-1000.2), R.mills(-1000.0), 1)          # 0.2 below, tol 0.1
    assert not R._below(R.mills(-1000.05), R.mills(-1000.0), 1)
    assert R._above(R.mills(-999.8), R.mills(-1000.0), 1)


def test_approach_from_above_mirrors():
    b = bars_from([2012.0, 2011.0], lows=[2012.0, 2010.201])
    assert events(b) == [(1, 2010.0, "above")]
    b = bars_from([2012.0, 2011.0], lows=[2012.0, 2010.202])
    assert events(b) == []


def test_from_above_needs_the_gap():
    b = bars_from([2010.5, 2010.1], lows=[2010.5, 2010.0])             # previous close inside 5 tol
    assert events(b) == []


def test_a_sweep_counts_only_the_first_level_in_its_path():
    b = bars_from([2005.0, 2034.0], highs=[2005.0, 2035.0])
    assert [(L, d) for _, L, d in events(b)] == [(2010.0, "below")]


def test_a_sweep_down_counts_only_the_first_level_in_its_path():
    b = bars_from([2035.0, 2006.0], lows=[2035.0, 2005.0])
    assert [(L, d) for _, L, d in events(b)] == [(2030.0, "above")]


def test_first_approach_per_level_per_session_only():
    b = bars_from([2008.0, 2009.5, 2007.0, 2009.6], highs=[2008.0, 2010.0, 2009.5, 2010.0])
    assert len(events(b)) == 1


def test_the_same_level_from_the_other_side_later_that_session_is_not_counted():
    b = bars_from([2008.0, 2009.5, 2012.0, 2011.0], highs=[2008.0, 2010.0, 2012.0, 2011.0],
                  lows=[2008.0, 2009.5, 2009.5, 2010.0])
    got = events(b)
    assert [(L, d) for _, L, d in got] == [(2010.0, "below")]


def test_gap_open_is_excluded_and_counted():
    st = Counter()
    b = bars_from([2008.0, 2011.0], opens=[2008.0, 2010.5], highs=[2008.0, 2011.0], lows=[2008.0, 2010.4])
    assert R.approaches(b, 0.0, st) == [] and st["excluded_gap_open"] == 1


def test_time_gap_is_excluded_and_counted():
    st = Counter()
    b = bars_from([2008.0, 2009.0], highs=[2008.0, 2010.0])
    b[1] = (b[1][0] + timedelta(minutes=5),) + b[1][1:]
    assert R.approaches(b, 0.0, st) == [] and st["excluded_time_gap"] == 1


def test_an_excluded_first_approach_still_uses_up_the_level_for_the_session():
    b = bars_from([2008.0, 2011.0, 2008.0, 2009.5], opens=[2008.0, 2010.5, 2011.0, 2008.0],
                  highs=[2008.0, 2011.0, 2011.0, 2010.0], lows=[2008.0, 2010.4, 2008.0, 2008.0])
    assert events(b) == []


def test_window_ok_needs_contiguous_bars_in_the_same_session():
    b = bars_from([2000.0] * 20)
    assert R.window_ok(b, 2, 12) and not R.window_ok(b, 10, 12)
    b[5] = (b[5][0] + timedelta(minutes=1),) + b[5][1:]
    assert not R.window_ok(b, 2, 3)
    late = datetime(2024, 3, 5, 22, 50, tzinfo=timezone.utc)           # 2:50 PM PT: bar 2 opens 3:00 PM, next session
    b = bars_from([2000.0] * 20, t0=late)
    assert not R.window_ok(b, 0, 3)


def test_a_new_session_counts_again():
    t1 = datetime(2024, 3, 5, 21, 50, tzinfo=timezone.utc)   # 1:50 PM PT
    t2 = datetime(2024, 3, 5, 23, 0, tzinfo=timezone.utc)    # 3:00 PM PT, next session
    assert R.session_of(t1) != R.session_of(t2)
    b = [(t1 - timedelta(minutes=5), 2008.0, 2008.0, 2008.0, 2008.0), (t1, 2008.0, 2010.0, 2008.0, 2009.0),
         (t2, 2009.0, 2009.0, 2007.0, 2007.0), (t2 + timedelta(minutes=5), 2007.0, 2010.0, 2007.0, 2009.0)]
    assert len(R.approaches(b, 0.0)) == 2


def test_session_boundary_at_3pm_pt():
    assert R.session_of(datetime(2024, 7, 9, 21, 55, tzinfo=timezone.utc)) == datetime(2024, 7, 9).date()
    assert R.session_of(datetime(2024, 7, 9, 22, 0, tzinfo=timezone.utc)) == datetime(2024, 7, 10).date()


def test_mirror_swaps_directions():
    closes = [2005.0, 2009.5, 2025.0]
    highs = [2005.0, 2010.0, 2025.0]
    lows = [2005.0, 2005.0, 2009.5]
    b = bars_from(closes, highs, lows)
    m = [(t, -o, -l, -h, -c) for t, o, h, l, c in b]
    a = events(b)
    am = [(i, -L, {"below": "above", "above": "below"}[d]) for i, L, d in events(m)]
    assert sorted(a) == sorted(am) and len(a) >= 2


def test_refuses_study_data(tmp_path):
    p = tmp_path / "XAU_USD_M5_STUDY.csv"
    p.write_text("time_utc,o,h,l,c\n2022-01-03T00:00:00+00:00,1800,1800,1800,1800\n")
    with pytest.raises(SystemExit, match="refusing STUDY"):
        R.load(str(p))
    for when in ("2010-01-04T00:00:00+00:00", "2021-04-26T23:55:00+00:00", "2026-09-10T00:00:00+00:00"):
        q = tmp_path / "x.csv"
        q.write_text(f"time_utc,o,h,l,c\n2022-01-03T00:00:00+00:00,1800,1800,1800,1800\n{when},1,1,1,1\n")
        with pytest.raises(SystemExit, match="refusing STUDY"):
            R.load(str(q))


def test_accepts_used_data_inside_a_folder_named_study(tmp_path):
    d = tmp_path / "intel_study_archives"
    d.mkdir()
    p = d / "XAU_USD_M5_USED.csv"
    p.write_text("time_utc,o,h,l,c\n2021-04-27T22:00:00+00:00,1776,1777,1776,1776.4\n")
    assert len(R.load(str(p))) == 1


# ---------------------------------------------------------------- full step (spec §4-§7, §10)
import random  # noqa: E402

import numpy as np  # noqa: E402


def _rise(level_close_seq, t0=T0):
    """Approach from below at L=2010: bar 0 closes 2005, bar 1 reaches 2010, then the given closes."""
    closes = [2005.0, 2009.5] + list(level_close_seq)
    highs = [2005.0, 2010.0] + [max(c, closes[k + 1]) for k, c in enumerate(level_close_seq)]
    return bars_from(closes, highs=highs, t0=t0)


def _feat(b, k=0):
    ev = R.approaches(b, 0.0)
    assert ev and ev[k][1] == 2010.0
    return R.features(b, ev[k])


def test_a_close_exactly_at_the_level_is_not_a_bounce():
    assert _feat(_rise([2009.0, 2009.0, 2010.0] + [2009.0] * 15))["b15"] is False
    assert _feat(_rise([2009.0, 2009.0, 2009.999] + [2009.0] * 15))["b15"] is True


def test_a_close_exactly_at_l_plus_tol_is_a_break():
    L = R.mills(2010.0)                                   # tol = 0.201
    assert R.beyond(R.mills(2010.201), L, "below") and not R.beyond(R.mills(2010.200), L, "below")
    assert R.beyond(R.mills(2009.799), L, "above") and not R.beyond(R.mills(2009.800), L, "above")


def test_a_break_closing_exactly_75_cents_beyond_is_not_clean():
    assert _feat(_rise([2010.75] + [2010.5] * 17))["q2"] is None
    assert _feat(_rise([2010.749] + [2010.5] * 17))["q2"] is not None


def test_run_target_reached_before_a_close_back_counts():
    b = _rise([2010.5, 2010.6, 2011.3] + [2011.0] * 15)            # bar 4 high 2011.3 >= 2011.25
    assert _feat(b)["q2"] is True
    b = _rise([2010.5, 2009.9, 2011.3] + [2011.0] * 15)            # closes back below L first
    assert _feat(b)["q2"] is False
    closes = [2005.0, 2009.5, 2010.5, 2009.0] + [2009.0] * 15      # reaches 2011.3 inside bar 3, closes back
    highs = [2005.0, 2010.0, 2010.5, 2011.3] + [2009.0] * 15
    assert _feat(bars_from(closes, highs=highs))["q2"] is True


def test_features_read_no_bar_after_t_plus_15():
    b = _rise([2009.9, 2009.9, 2010.5] + [2010.6 + 0.1 * k for k in range(20)])   # break at t+3: reads to t+15
    ev = R.approaches(b, 0.0)[0]
    base = R.features(b, ev)
    i = ev[0]
    peek = b[:i + 16] + [(x[0], 1.0, 9999.0, 0.5, 1.0) for x in b[i + 16:]]
    assert R.features(peek, ev) == base
    early = b[:i + 15] + [(x[0], 1.0, 9999.0, 0.5, 1.0) for x in b[i + 15:]]
    assert R.features(early, ev) != base                              # the check can see bar t+15


def test_session_atr_uses_only_completed_sessions():
    bars, p = [], 2000.0
    t = datetime(2024, 3, 4, 13, 0, tzinfo=timezone.utc)              # Mon 5 AM PT
    for d in range(17):                                               # 17 sessions, one bar each, range d+1
        bars.append((t + timedelta(days=d), p, p + d + 1, p, p))
    atr = R.session_atr(bars)
    sess = [R.session_of(x[0]) for x in bars]
    assert atr[sess[14]] is None                                      # only 13 true ranges before it
    assert atr[sess[15]] == pytest.approx(sum(range(2, 16)) / 14)     # sessions 1..14
    bars[15] = (bars[15][0], p, p + 500, p, p)                        # change the in-progress session
    assert R.session_atr(bars)[sess[15]] == pytest.approx(sum(range(2, 16)) / 14)


def test_holm():
    assert R.holm([0.01, 0.04, 0.2]) == [True, True, False]
    assert R.holm([0.04, 0.01, 0.2]) == [True, True, False]
    assert R.holm([0.05, 0.2, 0.3]) == [False, False, False]
    assert R.holm([None, 0.01, 0.02]) == [False, True, True]


def test_forward_sessions_needed():
    n, capped = R.n_forward(0.046, 0.008, 1387)
    assert n == int(np.ceil(1387 * (2.487 * 0.008 / 0.046) ** 2)) and not capped
    assert R.n_forward(0.0, 0.008, 1387) is None and R.n_forward(-0.01, 0.008, 1387) is None
    assert R.n_forward(0.02, 0.008, 1387)[1] is True                  # needs > 774 sessions
    assert R.FWD_CAP == 774 and R.Z_POWER == 2.487


def _event_layer(seed, diff, n_sess=1387, r_per=4.2, c_per=8.5, base=0.50):
    """Session-clustered Bernoulli bounces at the real primary-cell N (spec §7.7-7.8)."""
    rng = random.Random(seed)
    s0 = date(2021, 5, 3)
    rnd, ctl = [], []
    for k in range(n_sess):
        s = s0 + timedelta(days=k)
        u = rng.gauss(0, 0.05)
        for _ in range(int(r_per) + (rng.random() < r_per % 1)):
            rnd.append({"sess": s, "b15": rng.random() < base + diff + u})
        for _ in range(int(c_per) + (rng.random() < c_per % 1)):
            ctl.append({"sess": s, "b15": rng.random() < base + u})
    return rnd, ctl


def test_positive_control_osler_size_is_detected_at_the_real_n():
    hits = 0
    for seed in range(100):
        rnd, ctl = _event_layer(seed, 0.046)
        c = R.Boot({r["sess"] for r in rnd + ctl}, n=400, seed=seed).diff(rnd, ctl, "b15")
        hits += c["lo"] > 0
    assert hits >= 80, hits


def test_null_control_interval_covers_zero_in_at_least_84_of_100():
    cover = 0
    for seed in range(100):
        rnd, ctl = _event_layer(1000 + seed, 0.0)
        c = R.Boot({r["sess"] for r in rnd + ctl}, n=400, seed=seed).diff(rnd, ctl, "b15")
        cover += c["lo"] <= 0 <= c["hi"]
    assert cover >= 84, cover


def _walk(seed, n_bars, refl=0.0, ticks=12, sd=0.3):
    """5-minute bars from a tick random walk; round $10 levels reflect their FIRST touch in a session
    with probability refl and are inert afterwards (no cascade; spec §7.9)."""
    rng = random.Random(seed)
    t = datetime(2024, 1, 2, 0, 0, tzinfo=timezone.utc)
    p, out, touched = 2003.0, [], set()
    while len(out) < n_bars:
        pt = t.astimezone(R.PT)
        if pt.weekday() < 5 and pt.hour != 14:
            sess, tk = R.session_of(t), [p]
            for _ in range(ticks):
                q = p + rng.gauss(0, sd)
                lo, hi = min(p, q), max(p, q)
                k = int(np.floor(hi / 10)) * 10
                if refl and lo < k <= hi and (sess, k) not in touched:
                    touched.add((sess, k))
                    if rng.random() < refl:
                        q = 2 * k - q
                p = round(q, 3)
                tk.append(p)
            out.append((t, tk[0], max(tk), min(tk), tk[-1]))
        t += timedelta(minutes=5)
    return out


def _cells(bars, key, n=300, seed=1):
    fam, _, _ = R.build(bars)
    rnd, ctl = fam["round"], fam["c337"] + fam["c663"]
    return R.Boot({r["sess"] for r in rnd + ctl}, n=n, seed=seed).diff(rnd, ctl, key)


def test_end_to_end_a_planted_reflecting_barrier_is_detected():
    c = _cells(_walk(7, 20000, refl=0.6), "b15")
    assert c["lo"] > 0, c


def test_end_to_end_a_plain_walk_shows_no_bounce_difference():
    c = _cells(_walk(8, 20000), "b15")
    assert c["lo"] <= 0 <= c["hi"], c


def test_reflect_only_barrier_shows_no_q2_difference():
    # 12,000 bars a seed gives about 40 round clean breaks; at about 10 (3,000 bars) percentile
    # intervals under-cover even with no barrier (88/100 observed 2026-12-09), so the size matters.
    cover = 0
    for seed in range(100):
        c = _cells(_walk(200 + seed, 12000, refl=0.6), "q2", n=200, seed=seed)
        cover += c["diff"] is None or c["lo"] <= 0 <= c["hi"]
    assert cover >= 84, cover


def test_reflect_only_barrier_large_walk_q2_covers_zero():
    c = _cells(_walk(999, 120000, refl=0.6), "q2", n=500, seed=1)
    assert c["lo"] <= 0 <= c["hi"] and c["n_a"] > 300, c


def test_mirror_swaps_bounce_results_exactly(monkeypatch):
    # tol is 0.01% of the level, so mirroring 2030 into 1970 changes the band and edge touches flip.
    # With tol shrunk below one milli-dollar the rules must be exactly symmetric.
    monkeypatch.setattr(R, "TOL_DEN", 10 ** 9)
    b = _walk(9, 3000)
    K = 4000.0
    m = [(t, K - o, K - l, K - h, K - c) for t, o, h, l, c in b]
    def recs(bars, off):
        return {(e["i"], e["L"], e["side"]): e["b15"] for e in
                (R.features(bars, x) for x in R.approaches(bars, off))}
    a, z = recs(b, 0.0), recs(m, 0.0)
    flip = {(i, R.mills(K) - L, "above" if s == "below" else "below"): v for (i, L, s), v in a.items()}
    assert flip == z and len(z) > 20
    a3, z6 = recs(b, 3.37), recs(m, 6.63)                              # the fixed pair maps onto itself
    assert {(i, R.mills(K) - L, "above" if s == "below" else "below"): v for (i, L, s), v in a3.items()} == z6


def _csv(path, bars):
    path.write_text("time_utc,o,h,l,c\n" + "".join(f"{t.isoformat()},{o},{h},{l},{c}\n" for t, o, h, l, c in bars))
    return str(path)


def test_forward_loader_refuses_the_boundary_session(tmp_path):
    ok = [(R.FWD_START, 2000.0, 2000.0, 2000.0, 2000.0)]
    assert len(R.load(_csv(tmp_path / "f.csv", ok), forward=True)) == 1
    bad = [(R.FWD_START - timedelta(minutes=5), 2000.0, 2000.0, 2000.0, 2000.0)] + ok
    with pytest.raises(SystemExit, match="forward starts"):
        R.load(_csv(tmp_path / "g.csv", bad), forward=True)


def test_first_sessions_keeps_exactly_n():
    b = _walk(3, 2000)
    got = R.first_sessions(b, 3)
    assert len({R.session_of(x[0]) for x in got}) == 3 and got == b[:len(got)]


def _frozen(monkeypatch):
    monkeypatch.setattr(R, "SPEC_SHA", R.sha(R.SPEC))


def test_full_refuses_while_unfrozen_and_runs_once(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "SPEC_SHA", None)
    with pytest.raises(SystemExit, match="not frozen"):
        R.full("x.csv", "y.csv", str(tmp_path / "r.md"))
    monkeypatch.setattr(R, "SPEC_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not frozen"):
        R.full("x.csv", "y.csv", str(tmp_path / "r.md"))
    (tmp_path / "r.md").write_text("done")
    _frozen(monkeypatch)
    with pytest.raises(SystemExit, match="runs once"):
        R.full("x.csv", "y.csv", str(tmp_path / "r.md"))


def test_forward_refuses_without_a_positive_used_result(tmp_path, monkeypatch):
    _frozen(monkeypatch)
    res = tmp_path / "used.md"
    res.write_text("FORWARD INPUTS: d_used=-0.01 se_used=0.008 n_used=1387 n_fwd=none positive=no\n")
    with pytest.raises(SystemExit, match="not positive"):
        R.forward("f.csv", "g.csv", str(res), str(tmp_path / "fw.md"))


def test_forward_waits_for_enough_sessions_and_runs_once(tmp_path, monkeypatch):
    _frozen(monkeypatch)
    res = tmp_path / "used.md"
    res.write_text("FORWARD INPUTS: d_used=0.046 se_used=0.008 n_used=1387 n_fwd=260 capped=no positive=yes\n")
    f = _csv(tmp_path / "f.csv", [(R.FWD_START + timedelta(minutes=5 * k), 2000.0, 2000.0, 2000.0, 2000.0)
                                   for k in range(20)])
    with pytest.raises(SystemExit, match="not yet: 1 forward sessions of the 260"):
        R.forward(f, "g.csv", str(res), str(tmp_path / "fw.md"))
    (tmp_path / "fw.md").write_text("done")
    with pytest.raises(SystemExit, match="runs once"):
        R.forward(f, "g.csv", str(res), str(tmp_path / "fw.md"))
    assert R.forward_inputs(str(res)) == 260


def test_progress_computes_no_outcome(tmp_path, monkeypatch, capsys):
    def boom(*a, **k):
        raise AssertionError("progress read an outcome")
    monkeypatch.setattr(R, "features", boom)
    bars = [(R.FWD_START + timedelta(minutes=5 * k), 2005.0 + k, 2006.0 + k, 2004.0 + k, 2005.0 + k)
            for k in range(30)]
    R.progress(_csv(tmp_path / "f.csv", bars))
    assert "sessions 1; approaches round" in capsys.readouterr().out


def test_path_strict_fails_when_bar_t_itself_closes_beyond():
    closes = [2005.0, 2010.3, 2009.0, 2009.0, 2009.0] + [2009.0] * 15     # bar t closes beyond L + tol
    highs = [2005.0, 2010.3, 2010.3, 2009.0, 2009.0] + [2009.0] * 15
    f = _feat(bars_from(closes, highs=highs))
    assert f["b15"] is True and f["s15"] is False
    f = _feat(_rise([2009.0, 2009.0, 2009.0] + [2009.0] * 15))
    assert f["b15"] is True and f["s15"] is True


def test_money_metric_is_signed_toward_the_original_side():
    f = _feat(_rise([2009.0, 2009.0, 2008.0] + [2008.0] * 15))      # L - tol = 2009.799; close 2008
    assert f["move"] == pytest.approx(1.799) and f["move_pct"] == pytest.approx(100 * 1.799 / 2010)
    closes = [2015.0, 2010.5, 2011.0, 2011.0, 2012.0] + [2012.0] * 15  # from above: L + tol = 2010.201
    lows = [2015.0, 2010.0, 2010.5, 2011.0, 2011.0] + [2012.0] * 15
    ev = R.approaches(bars_from(closes, lows=lows), 0.0)
    f = R.features(bars_from(closes, lows=lows), ev[0])
    assert ev[0][2] == "above" and f["move"] == pytest.approx(1.799)


def test_release_morning_and_spread_flags():
    b = _rise([2009.0] * 18)                                           # bar t opens 12:05 UTC = 4:05 AM PT
    ev = R.approaches(b, 0.0)[0]
    t = b[ev[0]][0]
    f = R.features(b, ev, spreads={t: 0.42}, releases=[t + timedelta(minutes=15)])
    assert f["am"] and f["release"] and f["spread"] == 0.42
    f = R.features(b, ev, releases=[t + timedelta(minutes=20)])
    assert not f["release"] and f["spread"] is None


def test_week_block_weights_are_shared_within_a_week():
    s = [date(2024, 3, 4) + timedelta(days=k) for k in range(5)] + [date(2024, 3, 11) + timedelta(days=k) for k in range(5)]
    bt = R.Boot(s, n=50, seed=1)
    assert (bt.Wweek[:, 0:5] == bt.Wweek[:, [0]]).all() and (bt.Wweek[:, 5:10] == bt.Wweek[:, [5]]).all()
    assert bt.Wweek.sum(axis=1).tolist() == [10.0] * 50 and bt.W.sum(axis=1).tolist() == [10.0] * 50


def test_p_value_is_two_sided():
    s = [date(2024, 1, 1) + timedelta(days=k) for k in range(60)]
    a = [{"sess": d, "b15": True} for d in s]
    b = [{"sess": d, "b15": k % 2 == 0} for k, d in enumerate(s)]
    c = R.Boot(s, n=500, seed=2).diff(a, b, "b15")
    assert c["diff"] == pytest.approx(0.5) and c["p"] == 0.0
    c = R.Boot(s, n=500, seed=2).diff(b, a, "b15")
    assert c["diff"] == pytest.approx(-0.5) and c["p"] == 0.0 and c["hi"] < 0


def test_a_break_must_come_by_bar_t_plus_3():
    f = _feat(_rise([2009.9, 2009.9, 2010.5] + [2010.6] * 15))        # first close beyond at t+3: a break
    assert f["q2"] is not None and f["x15"] is not None
    f = _feat(_rise([2009.9, 2009.9, 2009.9, 2010.5] + [2010.6] * 14))  # at t+4: too late, no break
    assert f["q2"] is None and f["x15"] is None and f["x60"] is None


def test_morning_window_ends_before_8_am_pt():
    eight = datetime(2024, 3, 5, 15, 55, tzinfo=timezone.utc)          # bar t opens 8:00 AM PST
    b = _rise([2009.0] * 18, t0=eight)
    f = R.features(b, R.approaches(b, 0.0)[0])
    assert R.features(b, R.approaches(b, 0.0)[0])["t"].astimezone(R.PT).hour == 8 and f["am"] is False
    seven = datetime(2024, 3, 5, 14, 55, tzinfo=timezone.utc)          # 7:00 AM PST
    b = _rise([2009.0] * 18, t0=seven)
    assert R.features(b, R.approaches(b, 0.0)[0])["am"] is True


def test_forward_start_is_pinned():
    assert R.FWD_START == datetime(2026, 9, 10, 22, 0, tzinfo=timezone.utc)


def test_pinned_spec_hash_matches_the_frozen_spec():
    assert R.SPEC_SHA is not None and R.sha(R.SPEC) == R.SPEC_SHA
