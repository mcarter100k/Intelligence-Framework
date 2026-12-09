"""GRL-1 counts step (docs/specs/gold_round_levels_spec.md §3, §4, §7)."""
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies"))
import gold_round_levels_study as R  # noqa: E402

T0 = datetime(2024, 3, 5, 12, 0, tzinfo=timezone.utc)      # Tue 4:00 AM PT (PST)


def bars_from(closes, highs=None, lows=None, t0=T0):
    out = []
    for k, c in enumerate(closes):
        h = highs[k] if highs else c
        l = lows[k] if lows else c
        out.append((t0 + timedelta(minutes=5 * k), c, h, l, c))
    return out


def test_constants_pinned():
    assert (R.TOL_FRAC, R.GAP_TOLS, R.FIXED_OFFSETS) == (1e-4, 5, (3.37, 6.63))
    assert (R.N_RANDOM, R.SEED, R.MIN_YEAR) == (20, 20261208, 2021)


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
    L = 2010.0
    tol = L * 1e-4
    # previous close 2008 (gap 2 > 5 tol ~ 1.0); high reaches L - tol exactly: an approach
    b = bars_from([2008.0, 2009.0], highs=[2008.0, L - tol])
    assert R.approaches(b, 0.0) == [(1, L, "below", R.session_of(b[1][0]))]
    # high one cent short: none
    b = bars_from([2008.0, 2009.0], highs=[2008.0, L - tol - 0.01])
    assert R.approaches(b, 0.0) == []
    # previous close inside the gap (L - 5 tol < c0): none
    b = bars_from([L - 0.5, 2009.9], highs=[L - 0.5, L])
    assert R.approaches(b, 0.0) == []


def test_approach_from_above_mirrors():
    L = 2010.0
    b = bars_from([2012.0, 2011.0], lows=[2012.0, L + L * 1e-4])
    assert R.approaches(b, 0.0) == [(1, L, "above", R.session_of(b[1][0]))]


def test_a_sweep_counts_only_the_first_level_in_its_path():
    b = bars_from([2005.0, 2034.0], highs=[2005.0, 2035.0])
    got = R.approaches(b, 0.0)
    assert [(L, d) for _, L, d, _ in got] == [(2010.0, "below")]


def test_first_approach_per_level_per_session_only():
    closes = [2008.0, 2009.5, 2007.0, 2009.6]
    highs = [2008.0, 2010.0, 2007.0, 2010.0]
    b = bars_from(closes, highs=highs)
    assert len(R.approaches(b, 0.0)) == 1


def test_a_new_session_counts_again():
    t1 = datetime(2024, 3, 5, 21, 55, tzinfo=timezone.utc)   # 1:55 PM PT
    t2 = datetime(2024, 3, 5, 23, 0, tzinfo=timezone.utc)    # 3:00 PM PT, next session
    assert R.session_of(t1) != R.session_of(t2)
    b = [(t1 - timedelta(minutes=5), 0, 2008, 2008, 2008.0), (t1, 0, 2010.0, 2008, 2009.0),
         (t2, 0, 2008.0, 2007, 2007.0), (t2 + timedelta(minutes=5), 0, 2010.0, 2007, 2009.0)]
    assert len(R.approaches(b, 0.0)) == 2


def test_session_boundary_at_3pm_pt():
    assert R.session_of(datetime(2024, 7, 9, 21, 55, tzinfo=timezone.utc)) == datetime(2024, 7, 9).date()
    assert R.session_of(datetime(2024, 7, 9, 22, 0, tzinfo=timezone.utc)) == datetime(2024, 7, 10).date()


def test_mirror_swaps_directions():
    closes = [2005.0, 2009.5, 2016.0, 2011.5, 2003.0]
    highs = [2005.0, 2010.0, 2016.0, 2012.0, 2004.0]
    lows = [2005.0, 2009.0, 2015.0, 2010.0, 2001.0]
    b = bars_from(closes, highs, lows)
    m = [(t, -o, -l, -h, -c) for t, o, h, l, c in b]
    a = [(i, L, d) for i, L, d, _ in R.approaches(b, 0.0)]
    am = [(i, -L, {"below": "above", "above": "below"}[d]) for i, L, d, _ in R.approaches(m, 0.0)]
    assert sorted(a) == sorted(am) and a


def test_refuses_study_data(tmp_path):
    p = tmp_path / "XAU_USD_M5_STUDY.csv"
    p.write_text("time_utc,o,h,l,c\n2007-01-02T00:00:00+00:00,600,600,600,600\n")
    with pytest.raises(SystemExit, match="refusing STUDY"):
        R.load(str(p))
    q = tmp_path / "x.csv"
    q.write_text("time_utc,o,h,l,c\n2010-01-04T00:00:00+00:00,1100,1100,1100,1100\n")
    with pytest.raises(SystemExit, match="refusing STUDY"):
        R.load(str(q))


def test_accepts_used_data_inside_a_folder_named_study(tmp_path):
    d = tmp_path / "intel_study_archives"
    d.mkdir()
    p = d / "XAU_USD_M5_USED.csv"
    p.write_text("time_utc,o,h,l,c\n2021-04-27T22:00:00+00:00,1776,1777,1776,1776.4\n")
    assert len(R.load(str(p))) == 1
