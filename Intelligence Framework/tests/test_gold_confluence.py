"""CNF-1 counts step (docs/specs/gold_confluence_spec.md §2, §3, §4, §5, §7, §8.1)."""
from datetime import date, datetime, timedelta, timezone

import pytest

from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
import gold_confluence_study as S  # noqa: E402
import gold_fib_holds_study as G  # noqa: E402

UTC = timezone.utc
T0 = datetime(2024, 3, 5, 14, 0, tzinfo=UTC)
H = timedelta(hours=1)


def mk(rows, t0=T0, step=H):
    """Bars from (o, h, l, c) tuples in milli-dollars."""
    return [(t0 + i * step, o, h, l, c) for i, (o, h, l, c) in enumerate(rows)]


def leg(b=10, hb=2_000_000, la=1_900_000, a=0):
    return {"a": a, "b": b, "hb": hb, "la": la, "size": hb - la, "atr": 1.0}


def test_constants_pinned():
    assert S.TFS == ("D", "H4", "H1", "M30")
    assert S.K == {"D": 3, "H4": 4, "H1": 5, "M30": 5}
    assert S.LEVELS == (23.6, 38.2, 50.0, 61.8, 78.6)
    assert S.WORLDS == (0.0, -6.0, 6.0)
    assert (S.TOL, S.STOP_PAD, S.TARGET_PAD, S.EXT) == (0.07, 0.05, 0.02, 27.0)
    assert (S.SPREAD, S.MIN_RR, S.MIN_WEEKS, S.MKT_BARS) == (500, 3.0, 20, 60)
    assert S.MKT_TF == ("D", "H4")
    assert S.PRIMARY_TF == ("H4", "H1", "M30")
    assert S.PRIMARY_LEVELS == (38.2, 50.0, 61.8, 78.6)
    assert S.STUDY == G.STUDY and S.USED == G.USED and S.SEALED == G.SEALED


# ── data (spec §2) ───────────────────────────────────────────────────────────

def write_csv(path, rows):
    with open(path, "w") as fh:
        fh.write("time_utc,o,h,l,c\n")
        for t, o, h, l, c in rows:
            fh.write(f"{t.isoformat()},{o},{h},{l},{c}\n")


def test_loader_refuses_sealed_bar_on_every_timeframe(tmp_path):
    good = (datetime(2013, 12, 30, 22, 0, tzinfo=UTC), 1.0, 1.0, 1.0, 1.0)
    bad = (datetime(2014, 1, 2, 14, 0, tzinfo=UTC), 1.0, 1.0, 1.0, 1.0)
    files = {}
    for tf in S.TFS:
        write_csv(tmp_path / f"{tf}.csv", [good])
        files[tf] = f"{tf}.csv"
    for tf in S.TFS:
        write_csv(tmp_path / f"{tf}.csv", [good, bad])
        with pytest.raises(SystemExit, match="sealed"):
            S.span_data(str(tmp_path), files, S.STUDY)
        write_csv(tmp_path / f"{tf}.csv", [good])


def test_files_name_the_thirty_minute_data():
    assert S.FILES["STUDY"]["M30"] == "gold_subhourly_study/XAU_USD_M30_STUDY.csv"
    assert S.FILES["USED"]["M30"] == "gold_subhourly_used/XAU_USD_M30_USED.csv"
    assert S.FILES["STUDY"]["H4"] == G.FILES["STUDY"]["H4"]


# ── lines (spec §3.1, §3.2) ──────────────────────────────────────────────────

def test_close_time_is_next_open_or_bar_length_at_the_end():
    bars = mk([(1, 1, 1, 1)] * 3)
    assert S.close_times(bars, H) == [bars[1][0], bars[2][0], bars[2][0] + H]


def window_bars(resume_at=20, n=40):
    """A rally leg B=10 (hb 2,000.000, la 1,900.000): quiet bars inside the leg, a new high at
    `resume_at`."""
    rows = []
    for i in range(n):
        if i == 10:
            rows.append((1_990_000, 2_000_000, 1_985_000, 1_995_000))
        elif i == resume_at:
            rows.append((1_990_000, 2_001_000, 1_985_000, 2_000_500))
        else:
            rows.append((1_970_000, 1_980_000, 1_960_000, 1_970_000))
    return mk(rows)


def test_leg_lines_appear_at_confirmation_close_and_end_at_window_end_close():
    bars = window_bars()
    closes = S.close_times(bars, H)
    lv = S.live_window(bars, closes, leg(), 5)
    assert lv["kind"] == "resumed" and lv["end"] == 20
    assert lv["from"] == closes[15] == bars[16][0]
    assert lv["to"] == closes[20]
    assert S.is_live(lv, bars[16][0]) and not S.is_live(lv, bars[15][0])
    assert S.is_live(lv, bars[20][0]) and not S.is_live(lv, closes[20])


def test_leg_failing_before_confirmation_is_never_live():
    rows = [(1_970_000, 1_980_000, 1_960_000, 1_970_000)] * 30
    rows[10] = (1_990_000, 2_000_000, 1_985_000, 1_995_000)
    rows[12] = (1_950_000, 1_960_000, 1_890_000, 1_900_000)    # below the origin at B + 2
    bars = mk(rows)
    lv = S.live_window(bars, S.close_times(bars, H), leg(), 5)
    assert lv["kind"] == "failed" and lv["from"] is None
    assert not any(S.is_live(lv, b[0]) for b in bars)


def lows_bars(lows):
    return mk([(lo + 5_000, lo + 10_000, lo, lo + 5_000) for lo in lows])


def test_market_level_needs_k_bars_to_confirm_and_vanishes_when_traded_through():
    # swing low at bar 5 (k = 4): lows fall to 5, rise after
    lows = [1_000_000 - 10_000 * i for i in range(6)] + [960_000 + 10_000 * i for i in range(1, 10)]
    bars = lows_bars(lows)
    m = S.market_swings(bars, 4)
    closes = S.close_times(bars, H)
    lvl = bars[5][3]
    assert lvl not in S.levels_at(m, closes, 4, bars[9][0])   # bar 9 (= 5 + k) still open
    assert lvl in S.levels_at(m, closes, 4, closes[9])         # confirmed at its close
    # a later low below it removes it
    lows2 = lows + [lvl - 1]
    bars2 = lows_bars(lows2)
    m2 = S.market_swings(bars2, 4)
    c2 = S.close_times(bars2, H)
    assert lvl in S.levels_at(m2, c2, 4, bars2[-1][0])     # the breaking bar is not complete yet
    assert lvl not in S.levels_at(m2, c2, 4, c2[-1])


def test_market_level_equal_low_does_not_trade_through():
    lows = [1_000_000 - 10_000 * i for i in range(6)] + [960_000 + 10_000 * i for i in range(1, 10)]
    lows.append(lows[5])
    bars = lows_bars(lows)
    m = S.market_swings(bars, 4)
    c = S.close_times(bars, H)
    assert bars[5][3] in S.levels_at(m, c, 4, c[-1])


def test_market_level_only_from_the_last_60_bars():
    lows = [1_000_000 - 10_000 * i for i in range(6)] + [960_000 + 10_000 * i for i in range(1, 70)]
    bars = lows_bars(lows)
    m = S.market_swings(bars, 4)
    closes = S.close_times(bars, H)
    assert bars[5][3] in S.levels_at(m, closes, 4, closes[64])     # bars 5..64 are the last 60
    assert bars[5][3] not in S.levels_at(m, closes, 4, closes[65])


# ── the stack count (spec §3.3) ──────────────────────────────────────────────

P = 1_950_000
TAU = 7_000.0


def test_two_other_moves_within_tolerance_count_three():
    src = [(("leg", 1, 1), [P + 3_000]), (("leg", 2, 2), [P - 6_000])]
    assert S.stack_count(P, TAU, ("leg", 9, 9), src, []) == 3


def test_a_second_line_of_the_same_move_does_not_add():
    src = [(("leg", 1, 1), [P + 1_000, P - 2_000, P + 5_000])]
    assert S.stack_count(P, TAU, ("leg", 9, 9), src, []) == 2


def test_the_same_move_on_another_timeframe_is_one_source_and_not_another_for_itself():
    src = [(("leg", 1, 1), [P + 1_000]), (("leg", 1, 1), [P + 1_000]), (("leg", 9, 9), [P])]
    assert S.stack_count(P, TAU, ("leg", 9, 9), src, []) == 2


def test_tolerance_edge_counts_exactly_tau_not_beyond():
    assert S.stack_count(P, TAU, ("leg", 9, 9), [(("leg", 1, 1), [P + 7_000])], []) == 2
    assert S.stack_count(P, TAU, ("leg", 9, 9), [(("leg", 1, 1), [P - 7_001])], []) == 1
    assert S.stack_count(P, TAU, ("leg", 9, 9), [], [P - 7_000]) == 2
    assert S.stack_count(P, TAU, ("leg", 9, 9), [], [P + 7_001]) == 1


def test_market_levels_at_one_price_count_once():
    assert S.stack_count(P, TAU, ("leg", 9, 9), [], [P + 100, P + 100, P - 200]) == 3


def test_buckets():
    assert [S.bucket(n) for n in (1, 2, 3, 7)] == ["S1", "S2", "S3+", "S3+"]


def test_fall_frames_are_built_from_mirrored_bars_only():
    data = {tf: window_bars() for tf in S.TFS}
    fr = S.build_frames(data)
    for tf in S.TFS:
        assert fr["rally"][tf]["bars"] == data[tf]
        assert fr["fall"][tf]["bars"] == G.mirror(data[tf])


def test_world_lines_shift_fib_lines_only():
    lg = leg()
    assert S.world_lines(lg, 0.0) == [G.price_at(lg, f) for f in S.LEVELS]
    assert S.world_lines(lg, 6.0) == [G.price_at(lg, f + 6.0) for f in S.LEVELS]
    assert S.world_lines(lg, -6.0) == [G.price_at(lg, f - 6.0) for f in S.LEVELS]


def frame_one(tf_bars):
    return S.frame({tf: tf_bars for tf in S.TFS})


def test_sources_live_at_touch_only_and_market_levels_unshifted():
    bars = window_bars()
    fr = frame_one(bars)
    fr["H1"]["legs"] = [dict(leg(), **S.live_window(bars, fr["H1"]["closes"], leg(), 5))]
    for tf in ("D", "H4", "M30"):
        fr[tf]["legs"] = []
    fr["D"]["swings"] = [(3, 1_955_000, 10**9)]          # (index, price, first breaking index)
    fr["H4"]["swings"] = []
    t_live, t_before = bars[16][0], bars[15][0]
    for w in S.WORLDS:
        legs_live, lv = S.sources_at(fr, t_live, w)
        assert legs_live == [(("leg", 2_000_000, 1_900_000), S.world_lines(leg(), w))]
        assert lv == [1_955_000]
        assert S.sources_at(fr, t_before, w)[0] == []     # confirmed one bar after: not counted


# ── trade geometry (spec §4.1) ───────────────────────────────────────────────

def test_trade_geometry_hand_worked():
    lg = leg()
    e, s, t, rr = S.geometry(lg, 50.0, 0.0, 50_000.0)
    assert e == 1_950_000 and s == pytest.approx(1_935_700) and t == pytest.approx(2_026_000)
    assert rr == pytest.approx(75_500 / 14_300)
    e, s, t, rr = S.geometry(lg, 78.6, 0.0, 50_000.0)
    assert e == pytest.approx(1_921_400) and s == pytest.approx(1_897_500)
    assert rr == pytest.approx(104_100 / 23_900)
    e, s, t, rr = S.geometry(lg, 38.2, 6.0, 50_000.0)     # 44.2 -> stop past 56.0
    assert e == pytest.approx(1_955_800) and s == pytest.approx(1_944_000 - 2_500)
    e, s, t, rr = S.geometry(lg, 78.6, -6.0, 50_000.0)    # 72.6 -> stop past the origin
    assert s == pytest.approx(1_897_500)


def test_three_to_one_filter_at_exactly_three():
    assert S.qualifies(3.0) and not S.qualifies(2.9999)


# ── touches (spec §4) ────────────────────────────────────────────────────────

def touch_bars(open_at, low_at, at=18):
    bars = window_bars(resume_at=30)
    t, o, h, l, c = bars[at]
    bars[at] = (t, open_at, max(h, open_at), low_at, c)
    return bars


def test_gap_touch_excluded():
    lg = dict(leg())
    px = G.price_at(lg, 50.0)
    ok = S.touch_or_gap(touch_bars(1_970_000, px), lg, 5, 50.0, 0.0, 30)
    assert ok == ("touch", 18)
    gap = S.touch_or_gap(touch_bars(int(px), px - 10), lg, 5, 50.0, 0.0, 30)
    assert gap == ("gap", 18)


def test_level_needs_itself_and_both_shifts_eligible():
    bars = window_bars(resume_at=30)
    lg = leg()
    assert S.matched(bars, lg, 5, 50.0, 30)
    t, o, h, l, c = bars[12]
    bars[12] = (t, o, h, int(G.price_at(lg, 44.0)), c)      # x - 6 of 50 reached inside B+1..B+k,
    assert not S.matched(bars, lg, 5, 50.0, 30)            # the 50 line itself not reached
    assert G.eligible(bars, lg, 5, 50.0, 30)
    assert S.matched(bars, lg, 5, 61.8, 30)                 # 55.8 / 61.8 / 67.8 untouched


def test_daily_atr_uses_sessions_completed_before_the_touch():
    start = datetime(2024, 1, 1, 22, 0, tzinfo=UTC)
    daily = [(start + timedelta(days=i), 100_000, 101_000, 99_000, 100_000) for i in range(20)]
    t_touch = daily[18][0] + timedelta(hours=3)            # inside session 18
    daily[18] = (daily[18][0], 100_000, 200_000, 50_000, 100_000)
    assert S.daily_atr(daily, t_touch) == pytest.approx(2_000)


def test_touch_week_is_the_week_of_confirmation():
    bars = window_bars()
    assert S.touch_week(bars, leg(), 5) == G.session_of(bars[15][0]).isocalendar()[:2]


# ── statistics (spec §5) ─────────────────────────────────────────────────────

def weeks_all(n):
    return {(w, x, b): set(range(n)) for w in S.WORLDS for x in S.PRIMARY_LEVELS for b in ("S1", "S3+")}


def test_insufficient_below_twenty_weeks_in_any_world_level_or_bucket():
    assert not S.insufficient(weeks_all(20))
    wk = weeks_all(20)
    wk[(6.0, 61.8, "S3+")] = set(range(19))
    assert S.insufficient(wk)
    wk = weeks_all(20)
    wk[(0.0, 38.2, "S1")] = set(range(19))
    assert S.insufficient(wk)


# ── end to end on a random walk ──────────────────────────────────────────────

def test_count_frame_on_a_random_walk_is_consistent():
    import random
    rnd = random.Random(7)
    p, rows = 1_500_000, []
    for _ in range(3000):
        o = p
        moves = [rnd.gauss(0, 800) for _ in range(4)]
        path = [o]
        for m in moves:
            path.append(path[-1] + m)
        p = int(path[-1])
        rows.append((int(o), int(max(path)), int(min(path)), p))
    start = datetime(2010, 1, 4, 0, 0, tzinfo=UTC)
    h1 = mk(rows, start, H)
    daily = mk(rows[:200], start - timedelta(days=200), timedelta(days=1))
    data = {"D": daily, "H4": mk(rows[:750], start, 4 * H), "H1": h1,
            "M30": mk(rows, start, H / 2)}
    fr = S.build_frames(data)
    recs, excl = S.count_frame(fr["rally"], "H1")
    assert recs, "the walk produced no touches: the end-to-end path was not exercised"
    for r in recs:
        assert r["tf"] == "H1" and r["n"] >= 1 and r["bucket"] == S.bucket(r["n"])
        assert r["world"] in S.WORLDS and r["x"] in S.LEVELS
        assert r["qual"] == S.qualifies(r["rr"])
    assert set(excl) >= {"gap", "no_atr", "ambiguous", "truncated"}
