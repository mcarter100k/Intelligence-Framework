"""GRL-1 counts step (docs/specs/gold_round_levels_spec.md §3, §4, §7)."""
import os
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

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
