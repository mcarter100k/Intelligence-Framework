"""
test_gold_fib_with_trend.py — studies/pullbacks_and_fibs/gold_fib_with_trend_study.py
(docs/specs/gold_fib_with_trend_spec.md §2.8). Made-up prices only; no real gold result is computed here.
"""
import os
import random
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from _paths import use_studies  # noqa: E402
use_studies()
sys.path.insert(0, os.path.join(_ROOT, "foundation", "tools"))
import gold_fib_with_trend_study as S  # noqa: E402

P, F = S.P, S.F
UTC = timezone.utc
T0 = datetime(2007, 3, 5, 22, 0, tzinfo=UTC)
Q = timedelta(minutes=15)
RATES = [(date(2000, 1, 1), 5.0)]
EARLY = datetime(2000, 1, 1, tzinfo=UTC)
UP, DOWN = [(EARLY, 1)], [(EARLY, -1)]


def agg(bars, key):
    groups = {}
    for b in bars:
        groups.setdefault(key(b[0]), []).append(b)
    return [(g[0][0], g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4]) for g in (groups[k] for k in sorted(groups))]


def era_of(q):
    return {"M15": q, "H1": agg(q, lambda t: t.replace(minute=0)),
            "H4": agg(q, lambda t: T0 + ((t - T0) // timedelta(hours=4)) * timedelta(hours=4)), "D": agg(q, P.C.session_day)}


def walk(n, seed, drift=0.0, vol=0.8, px=1000.0):
    rng, out, c = random.Random(seed), [], px
    for i in range(n):
        o = c
        c = o + drift + rng.gauss(0, vol)
        out.append((T0 + i * Q, o, max(o, c) + abs(rng.gauss(0, vol / 2)), min(o, c) - abs(rng.gauss(0, vol / 2)), c))
    return out


@pytest.fixture(scope="module")
def walks():
    return [era_of(walk(90 * 96, s, drift=d)) for s, d in ((1, 0.02), (2, -0.02), (3, 0.0))]


def mirrored(ed):
    return {k: F.mirror(v) for k, v in ed.items()}


# One planted setup: long space, A 900, B 1000, ATR 20, order placed at T0.
A, B, ATR = 900.0, 1000.0, 20.0
Z, STOP1, TARGET = 1000 - 38.2, 1000 - 50 - 1.0, 1000 + 27 - 0.4
STOP2 = 900 - 1.0


def planted(rows, monkeypatch, side="long", n_tail=4000, tail=970.0, deadline_h=120):
    """Run both ways on hand-written 15-minute rows (long space), then flat bars at `tail`."""
    rows = list(rows) + [(tail, tail + .5, tail - .5, tail)] * n_tail
    q = [(T0 + i * Q, *r) for i, r in enumerate(rows)]
    if side == "short":
        q = F.mirror(q)
    s = {"side": side, "order_t": T0, "atr": ATR, "A": A, "B0": B, "touch_deadline": T0 + timedelta(hours=deadline_h)}
    monkeypatch.setattr(P, "build_setups", lambda h4, sess: [dict(s)])
    ed = {"M15": q, "H1": agg(q, lambda t: t.replace(minute=0)), "H4": agg(q, lambda t: T0 + ((t - T0) // timedelta(hours=4)) * timedelta(hours=4)),
          "D": agg(q, P.C.session_day)}
    sides = UP if side == "long" else DOWN
    return lambda way, sides=sides, **k: S.run_way(ed, way, RATES, sides, **k)


TOUCH = [(990, 991, 985, 986), (986, 987, 961, 965)]           # second bar trades through 961.8


# ── what is fixed ────────────────────────────────────────────────────────────

def test_constants_pinned():
    assert (S.HOLD, S.LINE) == ({1: 120, 2: 480}, {1: 0.20, 2: 0.25})
    assert (S.SPREAD_PCT, S.DRAWS, S.SEED, S.CONF, S.MIN_N, S.RANDOM_N) == (0.0002, 20000, 7, 0.90, 20, 200)
    assert (P.ZONE, P.HALF, P.STOP_BUF_ATR, P.TP_OFF_ATR, P.WINDOW_H4, F.MIN_RR, F.TP1) == (0.382, 0.5, 0.05, 0.02, 30, 3.0, 0.27)


# ── the side (2.1, 2.9) ──────────────────────────────────────────────────────

def test_side_starts_at_2pm_pt_and_not_a_moment_before():
    sw = [(S.two_pm(date(2012, 6, 1)), 1), (S.two_pm(date(2012, 7, 2)), -1)]
    assert S.two_pm(date(2012, 7, 2)) == datetime(2012, 7, 2, 21, 0, tzinfo=UTC)          # summer time
    assert S.two_pm(date(2012, 12, 3)) == datetime(2012, 12, 3, 22, 0, tzinfo=UTC)        # winter time
    assert S.side_at(sw, datetime(2012, 7, 2, 20, 59, tzinfo=UTC)) == 1
    assert S.side_at(sw, datetime(2012, 7, 2, 21, 0, tzinfo=UTC)) == -1
    assert S.side_at(sw, datetime(2012, 5, 1, tzinfo=UTC)) == 0


def test_next_change_skips_months_on_the_same_side_and_stops_at_unknown():
    d = [S.two_pm(date(2012, m, 1)) for m in (1, 2, 3, 4)]
    sw = list(zip(d, (1, 1, 0, -1)))
    assert S.next_change(sw, d[0], 1) == d[2]
    assert S.next_change([(d[0], 1), (d[1], 1)], d[0], 1) == F.NEVER
    assert S.next_change(list(zip(d, (1, 1, 1, -1))), d[0], 1) == d[3]


def test_switches_match_gst1_months_and_add_only_the_last():
    rng, px, p, d = random.Random(5), [], 600.0, date(2006, 3, 20)
    while d < date(2009, 1, 1):
        if d.weekday() < 5:
            p *= 1 + rng.gauss(0, 0.012)
            px.append((d, p))
        d += timedelta(days=1)
    ends = S.T.month_ends(px)
    bills = {(y, m): 0.002 for y in range(2005, 2010) for m in range(1, 13)}
    rows, sw = S.T.months(px, ends, bills), S.switches(px, ends, bills)
    assert len(rows) > 15 and len({r.side for r in rows}) == 2
    assert sw[:len(rows)] == [(S.two_pm(r.enter), r.side) for r in rows]
    assert len(sw) == len(rows) + 1 and sw[-1][0] == S.two_pm(rows[-1].leave)
    turns = [k for k in range(4, len(rows)) if rows[k].side != rows[k - 1].side]            # stop the data where the side has just changed
    assert turns
    for k in turns:
        cut = S.switches([x for x in px if x[0] <= rows[k].enter], ends, bills)
        assert cut[-1] == (S.two_pm(rows[k].enter), rows[k].side)


# ── Way 1 and Way 2 by hand ──────────────────────────────────────────────────

def test_way1_target(monkeypatch):
    run = planted(TOUCH + [(965, 1030, 964, 1028)], monkeypatch)
    (t,), c = run(1)
    assert (t["how"], t["entry"], t["exit"]) == ("target", pytest.approx(Z), pytest.approx(TARGET))
    assert t["risk"] == pytest.approx(Z - STOP1)
    spread = 0.0002 * Z
    assert t["r"] == pytest.approx((TARGET - Z - spread - t["fin"]) / (Z - STOP1))
    assert c["entered"] == 1


def test_way1_stop_and_way2_lives_through_it(monkeypatch):
    run = planted(TOUCH + [(965, 966, 940, 945)], monkeypatch)
    (a,), _ = run(1)
    (b,), _ = run(2)
    assert (a["how"], a["exit"]) == ("stop", pytest.approx(STOP1))
    assert b["how"] == "time" and b["risk"] == pytest.approx(Z - STOP2) and b["exit"] == pytest.approx(970.0)


def test_way2_stop_under_the_bottom_of_the_move(monkeypatch):
    run = planted(TOUCH + [(965, 966, STOP2 + .01, 950), (950, 951, STOP2, 920)], monkeypatch)
    (t,), _ = run(2)
    assert (t["how"], t["exit"], t["ei"]) == ("stop", pytest.approx(STOP2), 3)


def test_way2_ignores_the_target(monkeypatch):
    run = planted(TOUCH + [(965, 1100, 964, 1090)], monkeypatch)
    (t,), _ = run(2)
    assert t["how"] == "time"


@pytest.mark.parametrize("way,hours", [(1, 120), (2, 480)])
def test_time_exit_is_the_close_of_the_last_hour(monkeypatch, way, hours):
    run = planted(TOUCH, monkeypatch)
    (t,), _ = run(way)
    assert t["how"] == "time"
    assert t["t_out"] == T0 + timedelta(hours=hours + 1)                                 # entry hour, then `hours` more


def test_way2_closes_when_the_side_changes_and_way1_does_not(monkeypatch):
    run = planted(TOUCH, monkeypatch)
    flip = T0 + timedelta(hours=50)
    sides = [(EARLY, 1), (flip, -1)]
    (b,), _ = run(2, sides)
    (a,), _ = run(1, sides)
    assert (b["how"], b["t_out"]) == ("side change", flip)
    assert (a["how"], a["t_out"]) == ("time", T0 + timedelta(hours=121))
    (u,), _ = run(2, [(EARLY, 1), (flip, 0)])
    assert (u["how"], u["t_out"]) == ("side change", flip)
    (same,), _ = run(2, [(EARLY, 1), (flip, 1)])
    assert same["how"] == "time"


def test_waiting_order_is_cancelled_when_the_side_changes(monkeypatch):
    run = planted(TOUCH, monkeypatch)
    for way in (1, 2):
        got, c = run(way, [(EARLY, 1), (T0 + Q, -1)])                                    # the touch bar opens at the change
        assert not got and c["cancelled, side changed"] == 1
        got, c = run(way, [(EARLY, 1), (T0 + 2 * Q, -1)])
        assert len(got) == 1


def test_window_ends_without_a_touch(monkeypatch):
    run = planted([(990, 991, 985, 986)], monkeypatch, tail=990.0, deadline_h=8)
    got, c = run(1)
    assert not got and c["no pullback in time"] == 1


def test_left_without_us(monkeypatch):
    run = planted([(990, 1030, 985, 1020)] + TOUCH, monkeypatch)
    for way in (1, 2):
        got, c = run(way)
        assert not got and c["left without a pullback"] == 1


def test_filter_takes_only_the_trends_side(monkeypatch):
    run = planted(TOUCH, monkeypatch)
    for sides, word in ((DOWN, "against"), ([(EARLY, 0)], "side unknown"), ([], "side unknown")):
        got, c = run(1, sides)
        assert not got and c[word] == 1 and c["with"] == 0
    got, c = run(1, DOWN, against=True)
    assert len(got) == 1
    got, c = run(1, UP, against=True)
    assert not got


def test_no_filter_takes_everything(monkeypatch):
    run = planted(TOUCH, monkeypatch)
    assert len(run(1, None)[0]) == 1


def test_gap_fill_and_gap_through_the_stop(monkeypatch):
    run = planted([(990, 991, 985, 986), (955, 957, 951, 956)], monkeypatch)
    (t,), _ = run(1)
    assert t["entry"] == 955 and t["risk"] == pytest.approx(Z - STOP1)
    run = planted([(990, 991, 985, 986), (945, 946, 940, 944)], monkeypatch)
    got, c = run(1)
    assert not got and c["gap through the stop"] == 1
    assert len(run(2)[0]) == 1                                                           # still above Way 2's stop


def test_stop_gap_fills_at_the_open(monkeypatch):
    run = planted(TOUCH + [(930, 935, 925, 930)], monkeypatch)
    (t,), _ = run(1)
    assert (t["how"], t["exit"]) == ("stop_gap", 930)


def test_stopped_inside_the_entry_bar(monkeypatch):
    (t,), _ = planted([(990, 991, 985, 986), (986, 987, 948, 965)], monkeypatch)(1)
    assert (t["how"], t["ei"]) == ("stop", t["fi"])


def test_one_to_three_rule_is_way1_only(monkeypatch):
    run = planted(TOUCH, monkeypatch)
    assert len(run(1, spread=2.0)[0]) == 1
    got, c = run(1, spread=40.0)
    assert not got and c["below 1:3"] == 1
    assert len(run(2, spread=40.0)[0]) == 1


def test_default_spread_is_a_share_of_price(monkeypatch, walks):
    run = planted(TOUCH, monkeypatch)
    (t,), _ = run(1)
    assert t["spread"] == pytest.approx(0.0002 * t["entry"])
    assert S.reprice(t, 0.50) == pytest.approx((t["gross"] - 0.5 - t["fin"]) / t["risk"])
    assert S.reprice(t, None, 0.00013) == pytest.approx((t["gross"] - 0.00013 * t["entry"] - t["fin"]) / t["risk"])
    monkeypatch.undo()
    sells, _ = S.run_way(walks[1], 1, RATES, DOWN)                                        # a sell's prices are negative inside the runner
    assert sells and all(b["entry"] < 0 < b["spread"] == pytest.approx(-0.0002 * b["entry"]) for b in sells)


def test_overnight_charge_long_and_short(monkeypatch):
    (a,), _ = planted(TOUCH, monkeypatch)(2)
    nights = F.held_nights(a["t_in"], a["t_out"])
    assert nights == 20 and a["fin"] == pytest.approx(a["entry"] * 0.075 / 365 * nights)
    (b,), _ = planted(TOUCH, monkeypatch, side="short")(2)
    assert b["fin"] == pytest.approx(abs(b["entry"]) * 0.025 / 365 * nights)


def test_sell_is_the_mirror(walks):
    """Same walk upside down, opposite side: the same trades and, but for the overnight charge and spread, the same result."""
    n = {1: 0, 2: 0}
    for ed in walks:
        for way in (1, 2):
            up, _ = S.run_way(ed, way, RATES, UP, spread=0.5)
            dn, _ = S.run_way(mirrored(ed), way, RATES, DOWN, spread=0.5)
            n[way] += len(up)
            assert [(t["t_in"], t["t_out"], t["how"]) for t in up] == [(t["t_in"], t["t_out"], t["how"]) for t in dn]
            assert [t["gross"] / t["risk"] for t in up] == pytest.approx([t["gross"] / t["risk"] for t in dn])
    assert n[1] > 10 and n[2] > 5


# ── against the frozen runner, slots, look-ahead ─────────────────────────────

def test_way1_without_filter_is_gpf1s_resting_order(walks):
    n = 0
    for ed in walks:
        ours, _ = S.run_way(ed, 1, RATES, None, spread=0.50)
        theirs, _ = P.run_cell(ed, "L", RATES)
        assert [(t["t_in"], t["t_out"], t["how"]) for t in ours] == [(t["t_in"], t["t_out"], t["how"]) for t in theirs]
        assert [t["r"] for t in ours] == pytest.approx([t["r"] for t in theirs])
        n += len(ours)
    assert n > 15


def test_one_position_at_a_time(walks):
    for ed in walks:
        for way in (1, 2):
            got, c = S.run_way(ed, way, RATES, None)
            assert all(a["t_out"] <= b["order_t"] for a, b in zip(got, got[1:]))
        assert c["busy"] > 0


def test_counts_mode_reads_no_outcome(walks, monkeypatch):
    ed = walks[0]
    real = {}
    for w in (1, 2):
        ts, c = S.run_way(ed, w, RATES, UP)
        real[w] = len(ts) + c["still open when the data ends"]
    monkeypatch.setattr(F, "manage", lambda *a, **k: pytest.fail("counts looked at an outcome"))
    for way in (1, 2):
        most, _ = S.run_way(ed, way, RATES, UP, mode="most")
        least, _ = S.run_way(ed, way, RATES, UP, mode="least")
        assert 0 < len(least) <= real[way] <= len(most)
        assert all("r" not in t and "exit" not in t for t in most + least)


def test_no_look_ahead(walks):
    """Cut the data the moment an entry is made: the entry must not change."""
    ed = walks[0]
    for way in (1, 2):
        full_run = S.run_way(ed, way, RATES, UP, mode="most")[0]
        for t in full_run[1:8:2]:
            cut = {k: [b for b in v if b[0] < t["t_in"] + Q] for k, v in ed.items()}
            cut["H4"] = [b for b in ed["H4"] if b[0] + timedelta(hours=4) <= t["t_in"] + Q]
            again = S.run_way(cut, way, RATES, UP, mode="most")[0]
            assert any((a["order_t"], a["entry"], a["stop"]) == (t["order_t"], t["entry"], t["stop"]) for a in again)


# ── random entries ───────────────────────────────────────────────────────────

def test_random_entries_by_hand(walks):
    ed = walks[2]
    trades, _ = S.run_way(ed, 1, RATES, UP)
    after = lambda t: next(i for i, b in enumerate(ed["M15"]) if b[0] > t["t_out"])
    t = next(t for t in trades[1:] if ed["M15"][after(t)][0].month == t["t_in"].month)
    late = after(t)                  # one wild bar that closes back where it was
    wild = list(ed["M15"])
    wild[late] = (*wild[late][:3], wild[late][4] - 3 * t["risk"], wild[late][4])
    ed = dict(ed, M15=wild)
    S.add_random(trades, ed, 1, RATES, UP, n=10 ** 9)                                     # every bar of the month
    q = ed["M15"]
    h1 = [b[0] for b in ed["H1"]]
    want = []
    for i, b in enumerate(q):
        if (b[0].year, b[0].month) != (t["t_in"].year, t["t_in"].month) or i == t["fi"]:
            continue
        px, res = b[4], None
        end = h1[min(len(h1) - 1, h1.index(b[0].replace(minute=0)) + 120)]
        if h1.index(b[0].replace(minute=0)) + 120 >= len(h1):
            continue
        for c in q[i + 1:]:
            if c[1] <= px - t["risk"] or c[1] >= px + t["target"] - t["entry"]:
                res = (c[0], c[1])
            elif c[3] <= px - t["risk"]:
                res = (c[0], px - t["risk"])
            elif c[2] >= px + t["target"] - t["entry"]:
                res = (c[0], px + t["target"] - t["entry"])
            elif c[0] + Q >= end + timedelta(hours=1):
                res = (c[0], c[4])
            if res:
                break
        if res:
            fin = F.financing("long", px, b[0] + Q, res[0] + Q, RATES)
            want.append((res[1] - px - 0.0002 * px - fin) / t["risk"])
    assert len(want) > 500 and t["random"] == pytest.approx(sum(want) / len(want))


def test_random_entries_stay_on_the_side_and_are_repeatable(walks, monkeypatch):
    ed = walks[1]
    half = ed["M15"][len(ed["M15"]) // 2][0]
    sides = [(EARLY, -1), (half, 1)]
    seen = []
    real = F.manage
    trades, _ = S.run_way(ed, 2, RATES, sides)
    monkeypatch.setattr(F, "manage", lambda bars, i, *a, **k: seen.append((bars[i][4] < 0, bars[i][0], a[3])) or real(bars, i, *a, **k))
    S.add_random(trades, ed, 2, RATES, sides, n=50)
    assert seen and all(S.side_at(sides, t + Q) == (-1 if short else 1) for short, t, _ in seen)
    ends_at = [ed["M15"][xi][0] + Q for short, _, xi in seen if short]
    assert ends_at and max(ends_at) <= half                                               # none is held past the change
    first = [t["random"] for t in trades]
    S.add_random(trades, ed, 2, RATES, sides, n=50)
    assert [t["random"] for t in trades] == first


# ── the decision ─────────────────────────────────────────────────────────────

def test_decision_lines():
    flat = [0.1, -0.1] * 50
    assert S.decide(flat, 1)[0] == "STOP"
    assert S.decide([x + 0.19 for x in flat], 1)[0] == "GO ON"                           # upper bound about 0.203
    assert S.decide([x + 0.19 for x in flat], 2)[0] == "STOP"
    assert S.decide([x + 0.25 for x in flat], 2)[0] == "GO ON"
    assert S.decide([-1.0] * 19, 1)[0] == "TOO FEW"
    assert S.decide([-1.0] * 20, 1)[0] == "STOP"
    xs = [-1.0] * 70 + [4.0] * 30
    assert S.decide(xs, 1)[1] == pytest.approx(F.bootstrap_upper_bound(xs, conf=0.90, iters=20000, seed=7))


def test_report_never_says_supported_and_decides_on_both_spans_together(walks, monkeypatch):
    monkeypatch.setattr(S, "MIN_N", 5)
    data = {"STUDY": walks[0], "USED": walks[2]}
    lines = S.report_lines(data, RATES, {"STUDY": UP, "USED": UP}, ["head"], random_n=20)
    text = "\n".join(lines)
    assert "SUPPORTED" not in text and text.count("**Way ") == 2
    for way in (1, 2):
        both = [t["r"] for e in data for t in S.run_way(data[e], way, RATES, UP)[0]]
        word, top = S.decide(both, way)
        assert f"**Way {way}: {word}**" in text and f"{sum(both) / len(both):+.3f}R over {len(both)} trades" in text


# ── data and the one run ─────────────────────────────────────────────────────

def write_bars(path, bars):
    with open(path, "w") as fh:
        fh.write("time_utc,o,h,l,c\n" + "".join(f"{t.isoformat()},{o},{h},{lo},{c}\n" for t, o, h, lo, c in bars))


def test_sealed_years_are_refused(tmp_path):
    bars = [(datetime(2014, 3, 3, 22, 0, tzinfo=UTC) + i * Q, 1, 2, 0, 1) for i in range(4)]
    write_bars(tmp_path / "x.csv", bars)
    with pytest.raises(SystemExit, match="sealed"):
        S.H.read_bars(str(tmp_path / "x.csv"))


def test_load_applies_the_weekend_rule_and_cuts_the_end(tmp_path, monkeypatch):
    fri = datetime(2006, 5, 5, 20, 0, tzinfo=UTC)                                         # Friday session
    sat, sun, mon = fri + timedelta(hours=4), datetime(2006, 5, 6, 22, 0, tzinfo=UTC), datetime(2006, 5, 7, 22, 0, tzinfo=UTC)
    late = datetime(2026, 9, 10, 22, 0, tzinfo=UTC)
    files = {}
    for era, rows in (("STUDY", [(fri, 10, 11, 9, 10), (sat, 50, 60, 40, 50), (sun, 12, 20, 11, 13), (mon, 13, 14, 12, 13.5)]),
                      ("USED", [(datetime(2022, 6, 6, 22, 0, tzinfo=UTC), 10, 11, 9, 10), (late, 99, 99, 99, 99)])):
        for tf in ("D", "H4", "H1", "M15"):
            files[(era, tf)] = f"{era}_{tf}.csv"
            write_bars(tmp_path / files[(era, tf)], rows)
    monkeypatch.setattr(S, "BARS", files)
    got = S.load_bars(str(tmp_path))
    for tf in ("D", "H4", "H1", "M15"):
        assert got["STUDY"][tf] == [(fri, 10, 11, 9, 10), (mon, 12, 20, 11, 13.5)]
        assert [b[1] for b in got["USED"][tf]] == [10]


def test_full_refuses_until_frozen_and_twice(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "MARKER", str(tmp_path / "m.json"))
    monkeypatch.setattr(S, "REPORT", str(tmp_path / "r.md"))
    monkeypatch.setattr(S, "SPEC_SHA", None)
    with pytest.raises(SystemExit, match="not frozen"):
        S.full(str(tmp_path))
    monkeypatch.setattr(S, "SPEC_SHA", S.H.sha(S.SPEC))
    (tmp_path / "m.json").write_text("{}")
    with pytest.raises(SystemExit, match="runs once"):
        S.full(str(tmp_path))
    (tmp_path / "m.json").unlink()
    monkeypatch.setattr(S, "CODE_SHA", {"x": "y"})
    with pytest.raises(SystemExit, match="a file this study uses"):
        S.full(str(tmp_path))
    monkeypatch.setattr(S, "CODE_SHA", S.code_now())
    monkeypatch.setattr(S, "data_now", lambda a: {"x": "1"})
    monkeypatch.setattr(S, "DATA_SHA", {"x": "2"})
    with pytest.raises(SystemExit, match="a data file"):
        S.full(str(tmp_path))
    assert not (tmp_path / "m.json").exists() and not (tmp_path / "r.md").exists()


def test_code_pins_are_exactly_the_project_files_the_run_loads():
    code = ("import sys, os; sys.path.insert(0, sys.argv[1]); import gold_fib_with_trend_study as S; r = S.ROOT + os.sep; "
            "print(*sorted(os.path.realpath(m.__file__)[len(os.path.realpath(r)) + 1:] for m in list(sys.modules.values()) "
            "if getattr(m, '__file__', None) and os.path.realpath(m.__file__).startswith(os.path.realpath(r)) and 'site-packages' not in m.__file__), sep='\\n')")
    out = subprocess.run([sys.executable, "-B", "-c", code, os.path.dirname(S.__file__)], capture_output=True, text=True, check=True).stdout.split("\n")
    assert set(filter(None, out)) - {"studies/pullbacks_and_fibs/gold_fib_with_trend_study.py"} == set(S.CODE_FILES)
