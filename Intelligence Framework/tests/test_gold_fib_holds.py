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


# ══ full step (spec §4-§7) ═══════════════════════════════════════════════════

import random  # noqa: E402

def _leg_rows(after):
    """The fixture leg (A 95,000 at bar 25, B 105,000 at bar 29, size 10,000, k = 3, confirmed at
    bar 32) followed by full (o, h, l, c) bars from bar 30. p(x) = 105,000 - 100 x."""
    rows = flat(30)
    rows[22] = (100_000, 101_000, 99_500, 100_000)
    rows[25] = (99_000, 99_500, 95_000, 99_000)
    rows[29] = (100_000, 105_000, 99_500, 104_000)
    b = mk(rows + list(after))
    lg, _, _ = G.legs(b, 3)
    leg = [x for x in lg if x["b"] == B][0]
    return b, leg


QUIET = (104_000, 104_500, 104_000, 104_200)          # bars 30-32: nothing reached before confirmation
RESUME = (104_000, 105_001, 104_000, 105_000)


def rec50(after, ratios=(50.0,)):
    b, leg = _leg_rows([QUIET] * 3 + list(after))
    kind, end = G.window_end(b, leg)
    return G.leg_records(b, leg, 3, end, list(ratios))[G.key(ratios[0])]


def test_full_constants_pinned():
    assert G.D_BAR == 8.0 and G.PLACEBOS == (12.0, 17.0, 29.0, 44.0, 56.0, 72.0, 88.0)
    assert G.THIRDS == (33.3, 66.7) and G.OFFSET_SENS == 8.0 and (G.NEWX_BRK, G.BOUNCE) == (2.0, 20.0)
    assert (G.N_BOOT, G.SEED, G.CONF, G.MIN_WEEKS, G.M_PRIMARY) == (10_000, 20261209, 0.90, 20, 12)
    assert G.PRIMARY_TF == ("H4", "H1", "M15") and G.PRIMARY_LEVELS == (38.2, 50.0, 61.8, 78.6)
    assert G.BLOCK == {"W": 52, "D": 13, "H4": 4, "H1": 1, "M15": 1, "M5": 1}
    assert G.LOWER == {"W": "D", "D": "H4", "H4": "H1", "H1": "M15", "M15": "M5"}
    assert G.RELEASE_PAD == timedelta(minutes=15)


# ── Q2: the 1:1 outcome (p(42) = 100,800 hold, p(58) = 99,200 break) ───────────

def test_q2_hold():
    r = rec50([(100_500, 100_500, 100_000, 100_300), (100_300, 100_800, 100_500, 100_700), RESUME])
    assert r["t"] == 33 and not r["gap"] and r["q2"] == "hold"


def test_q2_touch_bar_high_does_not_count():
    # the touch bar's high reaches 100,800, but it may have come before the touch; then a break
    r = rec50([(101_500, 101_500, 100_000, 100_300), (100_300, 100_400, 99_200, 99_300), RESUME])
    assert r["q2"] == "break"


def test_q2_touch_bar_reaching_both_is_ambiguous():
    r = rec50([(101_500, 101_500, 99_200, 100_000), RESUME])
    assert r["q2"] == "ambiguous"


def test_q2_later_bar_reaching_both_is_ambiguous():
    r = rec50([(100_500, 100_500, 100_000, 100_300), (100_300, 100_800, 99_200, 100_000), RESUME])
    assert r["q2"] == "ambiguous"


def test_q2_barrier_edges_one_short():
    r = rec50([(100_500, 100_500, 100_000, 100_300)] + [(100_300, 100_799, 99_201, 100_000)] * 70)
    assert r["q2"] == "timeout"


def test_q2_gap_excluded():
    r = rec50([(100_000, 100_400, 99_900, 100_300), (100_300, 100_800, 100_500, 100_700), RESUME])
    assert r["gap"] and "q2" not in r
    b, leg = _leg_rows([QUIET] * 3 + [(100_000, 100_400, 99_900, 100_300), RESUME])
    ent = G.entries_for(b, 3, date(2024, 1, 1), "rally")
    _, ex = G.family(ent, 50.0, 6.0)
    assert ex["gap"] >= 1


def test_q2_hold_past_the_pullback_window_counts():
    # touch at B + 59 (bar 88), window times out at B + 60, hold at bar 92
    after = [QUIET] * 58 + [(100_500, 100_500, 100_000, 100_300)] + [(100_500, 100_600, 100_400, 100_500)] * 3 \
        + [(100_500, 100_800, 100_400, 100_700)] + [QUIET] * 5
    b, leg = _leg_rows(after)
    kind, end = G.window_end(b, leg)
    assert (kind, end) == ("timeout", B + 60)
    r = G.leg_records(b, leg, 3, end, [50.0])[G.key(50.0)]
    assert r["t"] == B + 59 and r["q2"] == "hold"


def test_barrier_timeout_and_truncated():
    bars = mk([(100, 105, 95, 100)] * 70)
    assert G.barrier(bars, 0, 200, 0) == "timeout"
    assert G.barrier(bars, 0, 200, 0, n=60) == "timeout"
    assert G.barrier(bars, 20, 200, 0) == "truncated"          # 20 + 60 > 69


def test_leg_records_touch_matches_touch_on_random_walks():
    r = random.Random(7)
    p, rows = 100_000, []
    for _ in range(4000):
        o = p
        path = [p] + [p := p + int(r.gauss(0, 300)) for _ in range(4)]
        rows.append((o, max(path), min(path), p))
    bars = mk(rows)
    lg, _, _ = G.legs(bars, 5)
    ratios = G.all_ratios()
    n = 0
    for leg in lg:
        kind, end = G.window_end(bars, leg)
        recs = G.leg_records(bars, leg, 5, end, ratios)
        for v in ratios:
            t = G.touch(bars, leg, 5, v, end)
            rec = recs[G.key(v)]
            assert (rec is None) == (not G.eligible(bars, leg, 5, v, end))
            assert (rec["t"] if rec else None) == t
            n += t is not None
    assert n > 1000


# ── Q3 ──────────────────────────────────────────────────────────────────────

def test_close_version_wick_through_holds_on_closes():
    r = rec50([(100_500, 100_500, 100_000, 100_300), (100_300, 100_400, 99_100, 99_500),
               (99_500, 100_800, 99_500, 100_600), RESUME])
    assert r["q2"] == "break" and r["close"] == "hold"


def test_close_version_close_beyond_breaks():
    r = rec50([(100_500, 100_500, 100_000, 100_300), (100_300, 100_400, 99_100, 99_200), RESUME])
    assert r["close"] == "break"


def test_close_version_touch_bar_both_ambiguous_later_bar_high_first():
    r = rec50([(101_500, 101_500, 99_000, 99_100), RESUME])
    assert r["close"] == "ambiguous"
    bars = mk([(100, 100, 100, 100), (100, 150, 40, 40)])
    assert G.close_barrier(bars, 0, 150, 50, 2, True) == "hold"     # a later bar's high precedes its close
    assert G.close_barrier(mk([(100, 100, 100, 100)] * 3), 0, 150, 50, 3, False) == "truncated"


def test_new_extreme_hold_and_bounce():
    # p(52) = 99,800 breaks both; p(30) = 102,000 is the bounce target; 105,001 a new extreme
    r = rec50([(100_500, 100_500, 100_000, 100_300), (100_300, 102_000, 100_100, 101_900), RESUME])
    assert r["bounce"] == "hold" and r["newx"] == "hold"
    r = rec50([(100_500, 100_500, 100_000, 100_300), (100_300, 101_900, 99_800, 101_000), RESUME])
    assert r["bounce"] == "break" and r["newx"] == "break"


def _htf_ltf():
    t0 = datetime(2024, 3, 5, 0, 0, tzinfo=timezone.utc)
    htf = mk([(100, 110, 90, 100)] * 100, t0=t0)
    ltf = mk([(100, 110, 95, 100)] * 400, t0=t0, step=timedelta(minutes=15))
    return htf, ltf


def test_ltf_start_bar_and_end():
    htf, ltf = _htf_ltf()
    lt = [b[0] for b in ltf]

    def put(i, h, lo):
        ltf[i] = (ltf[i][0], 100, h, lo, 100)
    put(39, 110, 50)            # before the touch bar's open (bar 10 = ltf 40): ignored
    put(42, 110, 60)            # first reach of px = 60 at or after the touch bar's open
    put(43, 120, 70)            # hold barrier 120 on the bar after the start
    assert G.ltf_close(htf, 10, ltf, lt, 60, 120, 20) == "hold"
    put(41, 110, 95)
    put(42, 120, 60)            # the start bar's own high does not count; nothing after: timeout
    put(43, 110, 70)
    assert G.ltf_close(htf, 10, ltf, lt, 60, 120, 20) == "timeout"
    put(4 * 71, 120, 70)        # the hold falls at the open of higher bar t + 61: outside the span
    assert G.ltf_close(htf, 10, ltf, lt, 60, 120, 20) == "timeout"
    put(4 * 71 - 1, 120, 70)    # the last lower bar inside the span
    assert G.ltf_close(htf, 10, ltf, lt, 60, 120, 20) == "hold"


def test_ltf_missing_and_no_touch():
    htf, ltf = _htf_ltf()
    lt = [b[0] for b in ltf]
    assert G.ltf_close(htf, 10, ltf, lt, 60, 120, 20) == "ltf_no_touch"
    gap = [b for b in ltf if not (htf[10][0] <= b[0] < htf[71][0])]
    assert G.ltf_close(htf, 10, gap, [b[0] for b in gap], 60, 120, 20) == "ltf_missing"


# ── Q1 ──────────────────────────────────────────────────────────────────────

def _q1(ds, weeks=None):
    return [{"kind": "resumed", "week": (weeks[i] if weeks else i % 200), "d": d, "dc": d} for i, d in enumerate(ds)]


def test_q1_band_edges():
    g = G.q1_groups(_q1([36.2, 40.2]), 38.2)
    assert [v for _, v in g[0]] == [1, 0]              # f - w inside, f + w outside


def test_q1_turn_ratio_excludes_the_resumption_bar_low():
    b, leg = _leg_rows([QUIET] * 3 + [(104_000, 104_500, 101_000, 104_000), (104_000, 105_001, 97_000, 105_000)])
    e = G.entries_for(b, 3, date(2024, 1, 1), "rally")[0]
    assert e["kind"] == "resumed" and e["d"] == pytest.approx(40.0)


def test_q1_positive_and_null_controls():
    r = random.Random(3)
    smooth = [r.uniform(0, 100) for _ in range(4000)]
    boot = G.Boot(200, 1)
    null = boot.diff(G.q1_groups(_q1(smooth), 38.2))
    assert null["lo"] < 0 < null["hi"]
    spike = smooth + [38.2] * 120
    pos = boot.diff(G.q1_groups(_q1(spike), 38.2))
    assert pos["lo"] > 0


# ── statistics ───────────────────────────────────────────────────────────────

def test_week_blocks_share_one_weight():
    boot = G.Boot(8, 4)
    assert boot.nb == 2
    W = boot.W
    got = boot.rates([(0, 1), (3, 0), (5, 1)])
    want = (W[:, 0] * 1 + W[:, 1] * 1) / (W[:, 0] * 2 + W[:, 1] * 1)
    assert got == pytest.approx(want, nan_ok=True)


def test_equal_weight_control_mean():
    lvl = [(w, 1 if w % 2 else 0) for w in range(100)]                    # 50%
    low = [(w, 1 if w % 5 == 0 else 0) for w in range(100)]               # 20%, n 100
    high = [(w * 10, 1 if w < 8 else 0) for w in range(10)]               # 80%, n 10
    c = G.Boot(100, 1).diff((lvl, low, high))
    assert c["diff"] == pytest.approx(0.0)                                 # pooled would give +0.245


def test_planted_level_detected_and_null_spans_zero():
    r = random.Random(11)
    boot = G.Boot(120, 1)
    mkg = lambda p: [(w, 1 if r.random() < p else 0) for w in range(120) for _ in range(5)]   # noqa: E731
    pos = boot.diff((mkg(0.8), mkg(0.5), mkg(0.5)))
    assert pos["lo"] > 0 and pos["p"] < 0.01
    null = boot.diff((mkg(0.5), mkg(0.5), mkg(0.5)))
    assert null["lo"] < 0 < null["hi"]


def test_two_sided_p_and_insufficient():
    one = [(w, 1) for w in range(30)]
    zero = [(w, 0) for w in range(30)]
    c = G.Boot(30, 1).diff((one, zero, zero))
    assert c["p"] == 0.0 and c["diff"] == 1.0
    c = G.Boot(30, 1).diff((one, one, one))
    assert c["p"] == 1.0
    assert G.Boot(30, 1).diff(([(w, 1) for w in range(19)], one, one))["insufficient"]
    assert not G.Boot(30, 1).diff(([(w, 1) for w in range(20)], one, one))["insufficient"]


def test_holm_known_values_and_fixed_m():
    assert G.holm([0.001, 0.02, None, 0.5]) == [True, False, False, False]
    assert G.holm([0.03, 0.04, 0.2], m=3) == [True, True, False]
    assert G.holm([0.06, None], m=2) == [False, False]          # INSUFFICIENT still counts in m
    assert G.holm([0.06], m=1) == [True]


def test_placebo_rank_and_supported_rule():
    cell = lambda d, ins=False: {"diff": d, "insufficient": ins}          # noqa: E731
    pl = [cell(0.01), cell(0.02), cell(0.5, True), cell(None)]
    assert G.placebo_rank(cell(0.05), pl) == (2, 2, 2)
    assert G.placebo_rank(cell(0.015), pl) == (1, 2, 2)
    good = cell(0.05)
    assert G.supported(good, True, (2, 2, 2), cell(0.03))
    assert not G.supported(good, False, (2, 2, 2), cell(0.03))           # Holm
    assert not G.supported(cell(-0.05), True, (2, 2, 2), cell(0.03))     # sign
    assert not G.supported(good, True, (1, 2, 2), cell(0.03))            # a placebo beats it
    assert not G.supported(good, True, (0, 0, 7), cell(0.03))            # no usable placebo
    assert not G.supported(good, True, (2, 2, 2), cell(0.03, True))      # USED INSUFFICIENT
    assert not G.supported(good, True, (2, 2, 2), cell(-0.01))           # USED sign
    assert not G.supported(good, True, (2, 2, 2), cell(None))


def test_week_index_and_entry_week_is_confirmation_week():
    assert G.week_index(date(2006, 3, 20), date(2006, 3, 19)) == 1      # Sunday start, Monday next week
    assert G.week_index(date(2006, 3, 25), date(2006, 3, 20)) == 0
    b, leg = _leg_rows([QUIET] * 3 + [RESUME])
    e = G.entries_for(b, 3, date(2024, 1, 1), "rally")[0]
    assert e["week"] == G.week_index(G.session_of(b[B + 3][0]), date(2024, 1, 1))


def test_morning_and_release_flags():
    after = [(100_500, 100_500, 100_000, 100_300), (100_300, 100_800, 100_500, 100_700), RESUME]
    b, leg = _leg_rows([QUIET] * 3 + after)
    t0 = b[33][0]
    near = [t0 + timedelta(minutes=74)]
    far = [t0 + timedelta(minutes=75)]
    e = G.entries_for(b, 3, date(2024, 1, 1), "rally", releases=near, tf="H1")[0]
    assert e["r"][G.key(50.0)]["release"] is True
    e = G.entries_for(b, 3, date(2024, 1, 1), "rally", releases=far, tf="H1")[0]
    assert e["r"][G.key(50.0)]["release"] is False
    assert e["r"][G.key(50.0)]["morning"] == (4 <= t0.astimezone(G.PT).hour < 8)
    early = [(t0 - timedelta(minutes=15))]
    e = G.entries_for(b, 3, date(2024, 1, 1), "rally", releases=early, tf="H1")[0]
    assert e["r"][G.key(50.0)]["release"] is True


def test_family_matched_legs_only():
    rec = lambda o: {"t": 1, "gap": False, "q2": o}                      # noqa: E731
    k = G.key
    ent = [{"week": 0, "r": {k(50.0): rec("hold"), k(44.0): rec("break"), k(56.0): rec("hold")}},
           {"week": 1, "r": {k(50.0): rec("hold"), k(44.0): None, k(56.0): rec("hold")}}]
    g, _ = G.family(ent, 50.0, 6.0)
    assert g == ([(0, 1)], [(0, 0)], [(0, 1)])


def test_random_walk_null_end_to_end():
    r = random.Random(1)
    p, rows = 600_000, []
    t0 = datetime(2006, 3, 20, 0, 0, tzinfo=timezone.utc)
    for _ in range(49_000):
        o = p
        path = [p] + [p := p + int(r.gauss(0, 300)) for _ in range(4)]
        rows.append((o, max(path), min(path), p))
    res = G.analyse({"H1": mk(rows, t0=t0)}, G.STUDY, [], tfs=("H1",))
    for x in G.PRIMARY_LEVELS:
        c = res["H1"]["cells"][("q2", x)]
        assert c["lo"] < 0 < c["hi"], (x, c["diff"])


def test_full_runs_once_and_only_frozen(tmp_path, monkeypatch):
    rep = tmp_path / "r.md"
    monkeypatch.setattr(G, "SPEC_SHA", None)
    with pytest.raises(SystemExit, match="not frozen"):
        G.full(str(tmp_path), str(rep))
    monkeypatch.setattr(G, "SPEC_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not frozen"):
        G.full(str(tmp_path), str(rep))
    rep.write_text("x")
    monkeypatch.setattr(G, "SPEC_SHA", G.sha(G.SPEC))
    with pytest.raises(SystemExit, match="runs once"):
        G.full(str(tmp_path), str(rep))


def _retime(bars, i, target, step=None):
    """Shift every bar so bar i opens at `target` (keeping the spacing, or re-spacing by `step`)."""
    if step is None:
        d = target - bars[i][0]
        return [(b[0] + d,) + b[1:] for b in bars]
    return [(target + (j - i) * step,) + b[1:] for j, b in enumerate(bars)]


def test_entry_week_is_the_confirmation_bar_not_the_extreme():
    b, _ = _leg_rows([QUIET] * 3 + [RESUME])
    fri = datetime(2024, 3, 8, 21, 30, tzinfo=timezone.utc)                # Friday 4:30 PM EST: Friday session
    b = _retime(b, B, fri, step=timedelta(days=1))                         # B + 3 = Monday 4:30 PM: next week
    e = G.entries_for(b, 3, date(2024, 1, 1), "rally")[0]
    assert G.session_of(b[B][0]).isocalendar()[1] != G.session_of(b[B + 3][0]).isocalendar()[1]
    assert e["week"] == G.week_index(G.session_of(b[B + 3][0]), date(2024, 1, 1))


def test_morning_window_edges():
    after = [(100_500, 100_500, 100_000, 100_300), (100_300, 100_800, 100_500, 100_700), RESUME]
    for utc_hour, want in ((12, True), (16, False), (11, False), (15, True)):   # PST: 4, 8, 3, 7 AM
        b, _ = _leg_rows([QUIET] * 3 + after)
        b = _retime(b, 33, datetime(2024, 1, 10, utc_hour, 0, tzinfo=timezone.utc))
        e = G.entries_for(b, 3, date(2024, 1, 1), "rally", tf="H1")[0]
        assert e["r"][G.key(50.0)]["morning"] is want, utc_hour


def test_load_releases_scheduled_only_and_new_york_time(tmp_path, monkeypatch):
    (tmp_path / "ev.csv").write_text("date,event,time_et,scheduled,source_id\n"
                                     "2007-01-05,NFP,08:30,true,x\n2007-07-06,NFP,08:30,true,x\n"
                                     "2007-01-10,FOMC,,true,x\n2007-01-11,X,10:00,false,x\n")
    monkeypatch.setitem(G.RELEASE_FILES, "STUDY", ("archive", "ev.csv"))
    assert G.load_releases(str(tmp_path), "STUDY") == [datetime(2007, 1, 5, 13, 30, tzinfo=timezone.utc),
                                                       datetime(2007, 7, 6, 12, 30, tzinfo=timezone.utc)]


def _walk(n, seed, t0, step, sd=300):
    r = random.Random(seed)
    p, rows = 600_000, []
    for i in range(n):
        o = p
        path = [p] + [p := p + int(r.gauss(0, sd)) for _ in range(4)]
        rows.append((t0 + i * step, o, max(path), min(path), p))
    return rows


def test_analyse_wiring_matches_independent_cells():
    t0 = datetime(2006, 3, 20, 0, 0, tzinfo=timezone.utc)
    h1 = _walk(12_000, 5, t0, timedelta(hours=1))
    m15 = _walk(48_000, 6, t0, timedelta(minutes=15), sd=150)
    span = G.STUDY
    rel = [t0 + timedelta(hours=h) for h in range(10, 12_000, 37)]
    res = G.analyse({"H1": h1, "M15": m15}, span, rel, tfs=("H1",))["H1"]["cells"]
    ent = (G.entries_for(h1, 5, span[0], "rally", m15, rel, "H1")
           + G.entries_for(G.mirror(h1), 5, span[0], "fall", G.mirror(m15), rel, "H1"))
    n = lambda g: [len(x) for x in g]                                          # noqa: E731
    ms = sorted(e["atr_mult"] for e in ent)
    c1, c2 = ms[len(ms) // 3], ms[2 * len(ms) // 3]
    for x in G.LEVELS:
        assert res[("q2", x)]["n"] == n(G.family(ent, x, 6.0)[0])
        assert res[("ltf", x)]["n"] == n(G.family(ent, x, 6.0, "ltf")[0])
        assert res[("pm8", x)]["n"] == n(G.family(ent, x, 8.0)[0])
        assert res[("atr2", x)]["n"] == n(G.family([e for e in ent if e["atr_mult"] >= 2.0], x, 6.0)[0])
        assert res[("dir", "fall", x)]["n"] == n(G.family([e for e in ent if e["dir"] == "fall"], x, 6.0)[0])
        assert res[("size", "mid", x)]["n"] == n(G.family([e for e in ent if c1 <= e["atr_mult"] < c2], x, 6.0)[0])
        assert res[("release", True, x)]["n"] == n(G.family(ent, x, 6.0, pred=lambda e, r: r["release"])[0])
        assert res[("year", 2006, x)]["n"] == n(G.family([e for e in ent if e["year"] == 2006], x, 6.0)[0])
        g = G.q1_groups(ent, x)
        assert res[("q1", "d", x)]["weeks"] == [len({w for w, v in gg if v}) for gg in g]
    # the fall entries' lower-timeframe outcomes use the mirrored lower bars
    assert any(r and r.get("ltf") in G.GRADED for e in ent if e["dir"] == "fall" for r in e["r"].values())


def test_primary_rows_holm_insufficient_and_verdict():
    def c(d, p, ins=False):
        return {"diff": d, "p": p, "insufficient": ins, "n": [50, 50, 50], "rates": [0.5, 0.5, 0.5],
                "lo": d - 0.01, "hi": d + 0.01}
    study = {tf: {"cells": {("q2", x): c(0.0, 0.9) for x in G.PRIMARY_LEVELS}} for tf in G.PRIMARY_TF}
    used = {tf: {"cells": {("q2", x): c(0.05, 0.1) for x in G.PRIMARY_LEVELS}} for tf in G.PRIMARY_TF}
    for tf in G.PRIMARY_TF:
        for pc in G.PLACEBOS:
            study[tf]["cells"][("q2", pc)] = c(0.01, 0.5)
    study["H1"]["cells"][("q2", 50.0)] = c(0.10, 0.0001)                       # passes everything
    study["M15"]["cells"][("q2", 61.8)] = c(0.10, 0.0, ins=True)               # INSUFFICIENT: cannot pass
    rows = {(r["tf"], r["x"]): r for r in G.primary(study, used)}
    assert rows[("H1", 50.0)]["holm"] and rows[("H1", 50.0)]["supported"]
    assert rows[("M15", 61.8)]["p"] is None and not rows[("M15", 61.8)]["holm"]
    assert not rows[("M15", 61.8)]["supported"]
    assert sum(r["supported"] for r in rows.values()) == 1


def test_two_sided_p_on_a_negative_difference_and_weeks_not_records():
    one = [(w, 1) for w in range(30)]
    zero = [(w, 0) for w in range(30)]
    c = G.Boot(30, 1).diff((zero, one, one))
    assert c["diff"] == -1.0 and c["p"] == 0.0
    many = [(w, 1) for w in range(19) for _ in range(5)]          # 95 records in 19 weeks
    assert G.Boot(30, 1).diff((many, one, one))["insufficient"]


def test_outcome_on_the_sixtieth_bar_counts():
    after = [(100_500, 100_500, 100_000, 100_300)] + [(100_300, 100_500, 100_100, 100_300)] * 59 \
        + [(100_300, 100_800, 100_100, 100_700)] + [QUIET] * 3
    r = rec50(after)
    assert r["t"] == 33 and r["q2"] == "hold" and r["close"] == "hold"
    after[60] = (100_300, 100_500, 100_100, 100_300)
    r = rec50(after)
    assert r["q2"] == "timeout" and r["close"] == "timeout"


def test_placebo_tie_is_not_beaten():
    assert G.placebo_rank({"diff": 0.02, "insufficient": False}, [{"diff": 0.02, "insufficient": False}]) == (0, 1, 0)


def test_atr2_subset_drops_legs_under_two_atr(monkeypatch):
    after = [(100_500, 100_500, 100_000, 100_300), (100_300, 100_800, 100_500, 100_700), RESUME]
    b, _ = _leg_rows([QUIET] * 5 + after + [QUIET] * 70)                 # H1: k = 5
    b = _retime(b, 0, datetime(2006, 3, 20, 0, 0, tzinfo=timezone.utc))
    for mult, dropped in ((1.5, True), (2.5, False)):
        monkeypatch.setattr(G, "atr", lambda bars, i, n=14, m=mult: 10_000 / m)
        res = G.analyse({"H1": b}, G.STUDY, [], tfs=("H1",))["H1"]["cells"]
        assert res[("q2", 50.0)]["n"][0] >= 1
        assert (res[("atr2", 50.0)]["n"] == [0, 0, 0]) is dropped
