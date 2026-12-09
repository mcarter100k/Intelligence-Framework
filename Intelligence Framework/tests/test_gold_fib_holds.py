"""GFH-1 counts step (docs/specs/gold_fib_holds_spec.md §2, §3, §4.2, §7)."""
import os
import sys
from datetime import date, datetime, timedelta, timezone

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies"))
import gold_fib_holds_study as G  # noqa: E402

T0 = datetime(2024, 3, 5, 14, 0, tzinfo=timezone.utc)


def mk(rows, t0=T0, step=timedelta(hours=1)):
    """Bars from (o, h, l, c) tuples in milli-dollars."""
    return [(t0 + i * step, o, h, l, c) for i, (o, h, l, c) in enumerate(rows)]


def flat(n, p=100_000, rng=1000):
    return [(p, p + rng // 2, p - rng // 2, p)] * n


def write_csv(path, rows):
    with open(path, "w") as fh:
        fh.write("time_utc,o,h,l,c\n")
        for t, o, h, l, c in rows:
            fh.write(f"{t.isoformat()},{o},{h},{l},{c}\n")


def test_constants_pinned():
    assert G.LEVELS == (23.6, 38.2, 50.0, 61.8, 78.6)
    assert (G.W, G.WINDOW, G.ATR_N) == (2.0, 60, 14)
    assert G.K == {"W": 2, "D": 3, "H4": 4, "H1": 5, "M15": 5, "M5": 5}
    assert G.SEALED == (date(2014, 1, 1), date(2021, 4, 26))
    assert G.USED == (date(2021, 4, 27), date(2026, 9, 9))
    assert G.STUDY == (date(2006, 3, 19), date(2013, 12, 31))
    assert G.OFFSET == 6.0


# ── session and data ─────────────────────────────────────────────────────────

def test_session_daily_bar_stamped_5pm_new_york_is_next_day():
    # 2006-03-19 22:00 UTC = 5 PM EST Sunday: the Monday session
    assert G.session_of(datetime(2006, 3, 19, 22, 0, tzinfo=timezone.utc)) == date(2006, 3, 20)
    # summer: 21:00 UTC = 5 PM EDT
    assert G.session_of(datetime(2024, 7, 7, 21, 0, tzinfo=timezone.utc)) == date(2024, 7, 8)
    # 4:55 PM New York belongs to the same day
    assert G.session_of(datetime(2024, 7, 8, 20, 55, tzinfo=timezone.utc)) == date(2024, 7, 8)


def test_loader_refuses_sealed_bar(tmp_path):
    p = tmp_path / "x.csv"
    write_csv(p, [(datetime(2013, 12, 30, 22, 0, tzinfo=timezone.utc), 1.0, 1.0, 1.0, 1.0),
                  (datetime(2014, 1, 2, 14, 0, tzinfo=timezone.utc), 1.0, 1.0, 1.0, 1.0)])
    with pytest.raises(SystemExit, match="sealed"):
        G.load(str(p), G.STUDY)


def test_loader_refuses_last_sealed_day(tmp_path):
    p = tmp_path / "x.csv"
    write_csv(p, [(datetime(2021, 4, 26, 14, 0, tzinfo=timezone.utc), 1.0, 1.0, 1.0, 1.0)])
    with pytest.raises(SystemExit, match="sealed"):
        G.load(str(p), G.USED)


def test_loader_skips_forward_and_boundary_session(tmp_path):
    p = tmp_path / "x.csv"
    write_csv(p, [(datetime(2026, 9, 9, 14, 0, tzinfo=timezone.utc), 1.0, 2.0, 0.5, 1.5),
                  (datetime(2026, 9, 10, 14, 0, tzinfo=timezone.utc), 1.0, 1.0, 1.0, 1.0),
                  (datetime(2026, 9, 11, 14, 0, tzinfo=timezone.utc), 1.0, 1.0, 1.0, 1.0)])
    bars, skipped = G.load(str(p), G.USED)
    assert len(bars) == 1 and skipped == 2
    assert bars[0][1:] == (1000, 2000, 500, 1500)


def test_weekly_groups_by_session_week():
    t = datetime(2024, 7, 7, 21, 0, tzinfo=timezone.utc)          # Sunday 5 PM EDT = Monday session
    d = [(t + timedelta(days=i), 10 + i, 20 + i, 5 - i, 11 + i) for i in range(5)]
    d.append((t + timedelta(days=7), 50, 60, 40, 55))             # next Monday session
    w = G.weekly(d)
    assert len(w) == 2
    assert w[0][1:] == (10, 24, 1, 15) and w[1][1:] == (50, 60, 40, 55)


# ── swings and legs ──────────────────────────────────────────────────────────

def test_swing_high_found_and_needs_k_each_side():
    rows = flat(10)
    rows[5] = (100_000, 105_000, 99_500, 100_000)
    b = mk(rows)
    assert G.swing_highs(b, 3) == [5]
    assert G.swing_highs(b[:8], 3) == []          # only 2 bars to its right: not confirmed


def test_swing_tie_goes_to_first_bar():
    rows = flat(12)
    rows[5] = (100_000, 105_000, 99_500, 100_000)
    rows[6] = (100_000, 105_000, 99_500, 100_000)
    assert G.swing_highs(mk(rows), 3) == [5]


def _two_peaks(second_high, low_between=95_000, n=60):
    rows = flat(n)
    rows[20] = (100_000, 103_000, 99_500, 100_000)
    rows[24] = (99_000, 99_500, low_between, 99_000)
    rows[30] = (100_000, second_high, 99_500, 100_000)
    return mk(rows)


def test_leg_needs_higher_high():
    lg, _, _ = G.legs(_two_peaks(108_000), 3)
    assert [(x["a"], x["b"]) for x in lg] == [(24, 30)]
    assert lg[0]["la"] == 95_000 and lg[0]["hb"] == 108_000 and lg[0]["size"] == 13_000
    lg, _, _ = G.legs(_two_peaks(102_000), 3)
    assert lg == []


def test_leg_atr_minimum_edge_kept(monkeypatch):
    b = _two_peaks(108_000)
    size = 108_000 - 95_000
    monkeypatch.setattr(G, "atr", lambda bars, i, n=14: size)          # exactly 1 ATR: kept
    lg, _, small = G.legs(b, 3)
    assert len(lg) == 1 and small == 0
    monkeypatch.setattr(G, "atr", lambda bars, i, n=14: size + 1)      # just under 1 ATR: skipped
    lg, _, small = G.legs(b, 3)
    assert lg == [] and small == 1
    monkeypatch.setattr(G, "atr", lambda bars, i, n=14: None)          # no ATR history: skipped
    lg, no_atr, _ = G.legs(b, 3)
    assert lg == [] and no_atr == 1


def test_atr_needs_14_earlier_bars():
    b = mk(flat(20))
    assert G.atr(b, 13) is None and G.atr(b, 14) == 1000


def test_falls_mirror_rallies():
    b = _two_peaks(108_000)
    m = G.mirror(G.mirror(b))
    assert m == b
    lg_up, _, _ = G.legs(b, 3)
    lg_dn, _, _ = G.legs(G.mirror(G.mirror(b)), 3)
    assert lg_up == lg_dn
    # a mirrored fall leg: the low becomes the high
    fall = G.mirror(b)
    assert fall[30][2] == -99_500 and fall[30][3] == -108_000


# ── window and touch ─────────────────────────────────────────────────────────

B = 29          # the leg's extreme; the pullback path starts at bar 30 = B + 1


def _leg_with_path(path_lows, path_highs=None, k=3):
    """A leg A=95,000 (bar 25) -> B=105,000 (bar 29, size 10,000) after a swing
    high at bar 22; then the given pullback bars from bar 30."""
    rows = flat(30)
    rows[22] = (100_000, 101_000, 99_500, 100_000)
    rows[25] = (99_000, 99_500, 95_000, 99_000)
    rows[29] = (100_000, 105_000, 99_500, 104_000)
    for i, lo in enumerate(path_lows):
        hi = path_highs[i] if path_highs else 104_500
        rows.append((104_000, hi, lo, (hi + lo) // 2))
    b = mk(rows)
    lg, _, _ = G.legs(b, k)
    return b, [x for x in lg if x["b"] == B][0]


def test_window_resumed_failed_ambiguous_timeout():
    b, leg = _leg_with_path([104_000, 103_000, 102_000, 104_000], [104_500, 104_500, 104_500, 105_001])
    assert G.window_end(b, leg) == ("resumed", 33)
    b, leg = _leg_with_path([104_000, 103_000, 94_999])
    assert G.window_end(b, leg)[0] == "failed"
    b, leg = _leg_with_path([104_000, 104_000, 104_000, 94_999], [104_500, 104_500, 104_500, 105_001])
    assert G.window_end(b, leg) == ("ambiguous", 33)
    b, leg = _leg_with_path([104_000] * 70)
    assert G.window_end(b, leg) == ("timeout", B + 60)


def test_window_edge_equal_high_is_not_resumed():
    b, leg = _leg_with_path([103_000] * 70, [105_000] * 70)
    assert G.window_end(b, leg) == ("timeout", B + 60)


def test_touch_only_after_confirmation():
    # the 38.2 line: 105,000 - 3,820 = 101,180 (spec §4.2: the touch reaches p(x))
    b, leg = _leg_with_path([104_000, 104_000, 104_000, 101_180] + [104_000] * 5, [104_500] * 8 + [105_001])
    end = G.window_end(b, leg)[1]
    assert G.touch(b, leg, 3, 38.2, end) == 33
    # reached at bar 31, before confirmation at B + k = 32: not eligible
    b, leg = _leg_with_path([104_000, 101_180] + [104_000] * 5, [104_500] * 6 + [105_001])
    end = G.window_end(b, leg)[1]
    assert G.touch(b, leg, 3, 38.2, end) is None


def test_touch_edge_exact_and_one_short():
    b, leg = _leg_with_path([104_000, 104_000, 104_000, 101_181] + [104_000] * 3, [104_500] * 6 + [105_001])
    end = G.window_end(b, leg)[1]
    assert G.touch(b, leg, 3, 38.2, end) is None


def test_count_cell_matched_legs_and_touches():
    # pullback to ratio 46 (low 100,400) after confirmation, then a new high
    b, leg = _leg_with_path([104_000, 104_000, 104_000, 100_400, 104_000], [104_500] * 4 + [105_001])
    c = G.count_cell(b, 3)
    # 38.2 is matched (32.2, 38.2, 44.2 all eligible at B + k); its touches: level yes, 32.2 yes, 44.2 yes
    assert c["matched"][38.2] == 1
    assert (c["touches"][(38.2, "level")], c["touches"][(38.2, "low")], c["touches"][(38.2, "high")]) == (1, 1, 1)
    # 50 is matched (44, 50, 56 eligible); only 44 is touched
    assert c["matched"][50.0] == 1
    assert (c["touches"][(50.0, "level")], c["touches"][(50.0, "low")], c["touches"][(50.0, "high")]) == (0, 1, 0)


def test_count_cell_unmatched_when_shallow_control_reached_before_confirmation():
    # ratio 20 (103,000) reached at bar 30, before confirmation: 17.6 is not eligible, so 23.6 is unmatched;
    # 38.2's controls (32.2, 44.2) are still eligible, so it is matched
    b, leg = _leg_with_path([103_000, 104_000, 104_000, 101_000, 104_000], [104_500] * 4 + [105_001])
    c = G.count_cell(b, 3)
    assert c["matched"][23.6] == 0 and c["touches"][(23.6, "level")] == 0
    assert c["matched"][38.2] == 1 and c["touches"][(38.2, "level")] == 1


def test_count_cell_excludes_ambiguous_and_truncated_legs():
    b, leg = _leg_with_path([104_000, 104_000, 104_000, 94_999], [104_500, 104_500, 104_500, 105_001])
    c = G.count_cell(b, 3)
    assert c["kinds"]["ambiguous"] == 1 and sum(c["matched"].values()) == 0
    b, leg = _leg_with_path([104_000, 104_000, 104_000, 100_000, 104_000])     # data ends inside the window
    assert G.window_end(b, leg) == ("truncated", len(b) - 1)
    c = G.count_cell(b, 3)
    assert c["kinds"]["truncated"] == 1 and sum(c["matched"].values()) == 0


def test_fall_leg_written_by_hand():
    # a swing low at 22 (99,000), a bounce high 105,000 at 25, a lower low 95,000 at 29;
    # then a bounce to ratio 40 of the 10,000 fall (99,000) after confirmation and a new low
    rows = flat(30)
    rows[22] = (100_000, 100_500, 99_000, 100_000)
    rows[25] = (101_000, 105_000, 100_500, 101_000)
    rows[29] = (100_000, 100_500, 95_000, 96_000)
    path_h = [96_000, 96_000, 96_000, 99_000, 96_000, 95_500]
    path_l = [95_500, 95_500, 95_500, 95_500, 95_500, 94_999]
    for hi, lo in zip(path_h, path_l):
        rows.append((95_800, hi, lo, 95_800))
    fall = G.mirror(mk(rows))
    lg, _, _ = G.legs(fall, 3)
    assert [(x["a"], x["b"], x["hb"], x["la"], x["size"]) for x in lg] == [(25, 29, -95_000, -105_000, 10_000)]
    kind, end = G.window_end(fall, lg[0])
    assert (kind, end) == ("resumed", 35)
    assert G.touch(fall, lg[0], 3, 38.2, end) == 33       # 95,000 + 3,820 = 98,820, reached by the 99,000 high
    assert G.touch(fall, lg[0], 3, 50.0, end) is None      # 100,000 never reached


def test_touch_before_and_after_confirmation_is_not_eligible():
    # touched at bar 31 (before confirmation at 32) and again at 34: the level is not eligible
    b, leg = _leg_with_path([104_000, 101_180, 104_000, 104_000, 101_000, 104_000], [104_500] * 5 + [105_001])
    end = G.window_end(b, leg)[1]
    assert G.touch(b, leg, 3, 38.2, end) is None


def test_origin_is_strictly_before_the_extreme():
    rows = flat(60)
    rows[20] = (100_000, 103_000, 99_500, 100_000)
    rows[24] = (99_000, 99_500, 97_000, 99_000)
    rows[30] = (100_000, 110_000, 96_000, 100_000)     # the extreme bar's own low is lowest
    lg, _, _ = G.legs(mk(rows), 3)
    assert [(x["a"], x["la"]) for x in lg] == [(24, 97_000)]


def test_window_resumes_on_its_last_bar():
    lows = [104_000] * 60
    highs = [104_500] * 59 + [105_001]                 # new high at bar B + 60
    b, leg = _leg_with_path(lows, highs)
    assert G.window_end(b, leg) == ("resumed", B + 60)
