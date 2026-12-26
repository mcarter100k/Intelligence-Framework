"""
test_gold_h1_pullback.py — studies/pullbacks_and_fibs/gold_h1_pullback_study.py
(docs/specs/gold_h1_pullback_spec.md, Part 2). Made-up prices only; no real gold result is computed here.
"""
import os
import random
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from _paths import use_studies  # noqa: E402
use_studies()
sys.path.insert(0, os.path.join(_ROOT, "foundation", "tools"))
import gold_h1_pullback_study as S  # noqa: E402

W, P, F = S.W, S.P, S.F
UTC = timezone.utc
T0 = datetime(2007, 3, 5, 22, 0, tzinfo=UTC)
Q = timedelta(minutes=15)
HOUR = timedelta(hours=1)
RATES = [(date(2000, 1, 1), 5.0)]
EARLY = datetime(2000, 1, 1, tzinfo=UTC)
UP, DOWN = [(EARLY, 1)], [(EARLY, -1)]
H1, H4 = S.CHART["H1"], S.CHART["H4"]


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


def key(trades):
    return [(t["t_in"], t.get("t_out"), t.get("how"), round(t.get("r", 0), 9)) for t in trades]


# ── the 4-hour settings are GPF-4 Way 1, trade for trade (spec 2.4) ──────────

@pytest.mark.parametrize("mode", ["full", "most", "least"])
@pytest.mark.parametrize("sides_name", ["UP", "DOWN", "None"])
def test_h4_settings_are_gpf4_way1(walks, mode, sides_name):
    sides = {"UP": UP, "DOWN": DOWN, "None": None}[sides_name]
    for ed in walks:
        mine, mc = S.run(ed, S.CHART["H4"], RATES, sides, mode=mode)
        theirs, tc = W.run_way(ed, 1, RATES, sides, mode=mode)
        assert key(mine) == key(theirs)
        assert mc == tc
        assert [t["order_t"] for t in mine] == [t["order_t"] for t in theirs]


def test_h4_equality_is_not_vacuous(walks):
    """Positive control: the walks give trades in every mode, so the equality above compares something."""
    for mode in ("full", "most", "least"):
        assert sum(len(S.run(ed, H4, RATES, None, mode=mode)[0]) for ed in walks) >= 5
    assert sum(len(S.run(ed, H4, RATES, None)[1]) for ed in walks) > 0


def test_h1_settings_differ_from_h4(walks):
    """The chart setting does something: 1-hour settings give a different set of trades."""
    a = [key(S.run(ed, H1, RATES, None)[0]) for ed in walks]
    b = [key(S.run(ed, H4, RATES, None)[0]) for ed in walks]
    assert a != b and any(a)


def test_chart_settings():
    assert tuple(H1) == ("H1", 5, HOUR, 30, 30, 120)
    assert tuple(H4) == ("H4", 4, timedelta(hours=4), 30, 120, 480)


# ── setups on made-up 1-hour bars ────────────────────────────────────────────

def hours_from(start, n):
    return [start + i * HOUR for i in range(n)]


def hbars(spec, start=T0):
    """spec: {hour index: (o, h, l, c)}; every other hour is flat (1000, 1001, 999, 1000)."""
    n = max(spec) + 1
    return [(start + i * HOUR, *spec.get(i, (1000.0, 1001.0, 999.0, 1000.0))) for i in range(n)]


@pytest.fixture
def atr20(monkeypatch):
    monkeypatch.setattr(F, "atr_before", lambda sess, sday: 20.0)


def swing_case(break_hour):
    """A high of 1100 at hour 10 (A: a low of 950 at hour 5); bars 11-15 stay under 1100; the break closes above it."""
    spec = {5: (1000.0, 1001.0, 950.0, 1000.0), 10: (1000.0, 1100.0, 999.0, 1000.0), break_hour: (1001.0, 1120.0, 1000.0, 1110.0)}
    return hbars(spec)


def longs(setups):
    return [s for s in setups if s["side"] == "long"]


def test_h1_swing_needs_five_bars_each_side(atr20):
    # break on bar +6: the swing at hour 10 is confirmed (bars 11-15 all lower), so it is a setup
    got = longs(S.build_setups(swing_case(16), None, H1))
    assert len(got) == 1 and got[0]["break_i"] == 16 and got[0]["level_i"] == 10 and got[0]["A"] == 950.0
    # a high beating it on bar +5: hour 10 is no swing, and the bar is not a setup either (needs 5 later bars)
    bars5 = swing_case(15)
    assert longs(S.build_setups(bars5, None, H1)) == []
    # the same bars at k = 4 (the 4-hour setting) do break it on bar +5, so k really decides
    assert [s["break_i"] for s in longs(S.build_setups(bars5, None, H4))] == [15]


def test_h1_setup_fields(atr20):
    s = longs(S.build_setups(swing_case(16), None, H1))[0]
    bars = swing_case(16)
    assert s["order_t"] == bars[16][0] + HOUR
    assert s["B0"] == 1120.0 and s["atr"] == 20.0
    assert s["touch_deadline"] == F.NEVER                       # these bars end before the 30th bar after the break


def test_h1_wait_deadline_is_30_one_hour_bars(atr20):
    spec = {5: (1000.0, 1001.0, 950.0, 1000.0), 10: (1000.0, 1100.0, 999.0, 1000.0), 16: (1001.0, 1120.0, 1000.0, 1110.0), 60: (1000.0, 1001.0, 999.0, 1000.0)}
    bars = hbars(spec)
    s = longs(S.build_setups(bars, None, H1))[0]
    assert s["touch_deadline"] == bars[46][0] + HOUR
    assert S.build_setups(bars[:40], None, H1)[0]["touch_deadline"] == F.NEVER   # data ends before the 30th bar


def scenario(over=None, gap_at=None, gap=timedelta(hours=6), n=100):
    """Hourly bars as in swing_case(16) then flat 1095 hours, cut into 15-minute bars (each quarter repeats its hour;
    `over` replaces single quarters: {(hour index, quarter): (o, h, l, c)}). A gap of `gap` opens at hour gap_at."""
    spec = {5: (1000.0, 1001.0, 950.0, 1000.0), 10: (1000.0, 1100.0, 999.0, 1000.0), 16: (1001.0, 1120.0, 1000.0, 1110.0)}
    spec.update({i: (1095.0, 1100.0, 1090.0, 1095.0) for i in range(17, n)})
    hb = hbars(spec)
    times = [b[0] + (gap if gap_at is not None and i >= gap_at else timedelta(0)) for i, b in enumerate(hb)]
    q = []
    for i, (b, t) in enumerate(zip(hb, times)):
        for j in range(4):
            q.append((t + j * Q, *((over or {}).get((i, j), b[1:]))))
    return era_of(q), times


def test_h1_wait_is_30_one_hour_bars(atr20):
    # a touch on the last 15-minute bar before the deadline (hour 46's last quarter) fills
    ed, times = scenario({(46, 3): (1095.0, 1096.0, 1050.0, 1060.0)})
    trades, cnt = S.run(ed, H1, RATES, UP)
    assert cnt["entered"] == 1 and len(trades) == 1 and trades[0]["t_in"] == times[46] + 3 * Q
    # the same touch at the deadline (hour 47's first quarter): the order is gone
    ed, times = scenario({(47, 0): (1095.0, 1096.0, 1050.0, 1060.0)})
    trades, cnt = S.run(ed, H1, RATES, UP)
    assert trades == [] and cnt["no pullback in time"] == 1 and cnt["entered"] == 0


def test_h1_time_exit_is_the_30th_archive_hour(atr20):
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)})      # fill at the second quarter of hour 30
    t, cnt = S.run(ed, H1, RATES, UP)
    (tr,) = t
    assert tr["t_in"] == times[30] + Q and tr["how"] == "time"
    assert tr["t_out"] == times[60] + HOUR                                  # close of the 30th hour after the fill hour
    # with a 6-hour gap in the bars the exit is 30 bars later, not 30 clock hours
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)}, gap_at=41)
    (tr,), _ = S.run(ed, H1, RATES, UP)
    assert tr["t_out"] == times[60] + HOUR
    assert tr["t_out"] - tr["t_in"] > timedelta(hours=30) + timedelta(hours=5)
    assert tr["t_out"] != times[30] + timedelta(hours=31)


def test_h4_hold_is_120_hours_of_bars(atr20):
    """The hold is the chart's: at the 4-hour settings the same fill exits 120 archive hours on, not 30."""
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)}, n=200)
    q_times, h1_times = [b[0] for b in ed["M15"]], [b[0] for b in ed["H1"]]
    i = q_times.index(times[30] + Q)
    assert S.last_bar(i, q_times, h1_times, H1) == (q_times.index(times[60] + 3 * Q), "time")
    assert S.last_bar(i, q_times, h1_times, H4) == (q_times.index(times[150] + 3 * Q), "time")
    # past the end of the data: len(q_times)
    short = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)}, n=60)[0]
    qt, ht = [b[0] for b in short["M15"]], [b[0] for b in short["H1"]]
    assert S.last_bar(qt.index(times[30] + Q), qt, ht, H1)[0] == len(qt)


# ── hand-placed setups (the setup list is replaced; the loop is what runs) ───

def planted(rows, monkeypatch, side="long", n_tail=4000, tail=1000.0, deadline_h=100, A=900.0, B=1000.0, atr=20.0, later=()):
    """Run on hand-written 15-minute rows (long space), then flat bars at `tail`; one setup placed at T0."""
    rows = list(rows) + [(tail, tail + .5, tail - .5, tail)] * n_tail
    q = [(T0 + i * Q, *r) for i, r in enumerate(rows)]
    if side == "short":
        q = F.mirror(q)
    s = {"side": side, "order_t": T0, "atr": atr, "A": A, "B0": B, "touch_deadline": T0 + timedelta(hours=deadline_h)}
    monkeypatch.setattr(S, "build_setups", lambda bars, sess, ch: [dict(s)] + [dict(s, order_t=T0 + timedelta(hours=h)) for h in later])
    ed = era_of(q)
    sides = UP if side == "long" else DOWN
    return lambda ch=H1, sides=sides, **k: S.run(ed, ch, RATES, sides, **k)


def test_one_to_three_edge_on_a_67_dollar_leg(monkeypatch):
    def first(B):
        Z = B - 0.382 * (B - 3600.0)
        return [(Z + 10, Z + 11, Z - 1, Z - 1)]
    for B, status in ((3667.0, "entered"), (3666.0, "below 1:3"), (3640.0, "below 1:3")):
        run = planted(first(B), monkeypatch, A=3600.0, B=B, atr=100.0, tail=B - 25.0)
        trades, cnt = run()
        assert cnt[status] == 1 and sum(cnt[k] for k in ("entered", "below 1:3")) == 1
        assert len(trades) == (status == "entered")


TOUCH = [(990, 991, 985, 986), (986, 987, 961, 965)]           # second bar trades through 961.8


def test_side_flip_cancels_a_waiting_h1_order(monkeypatch):
    run = planted([(990, 991, 985, 986)] * 8, monkeypatch, tail=990.0)
    flips = [(EARLY, 1), (T0 + timedelta(hours=1), -1)]
    trades, cnt = run(sides=flips)
    assert trades == [] and cnt["cancelled, side changed"] == 1 and cnt["with"] == 1
    # positive control: the same order with the side unchanged and a touch fills
    trades, cnt = planted(TOUCH, monkeypatch)()
    assert len(trades) == 1 and cnt["entered"] == 1


def test_unknown_side_not_taken(monkeypatch):
    run = planted(TOUCH, monkeypatch)
    trades, cnt = run(sides=[(EARLY, 0)])
    assert trades == [] and cnt["side unknown"] == 1 and cnt["entered"] == 0
    trades, cnt = run(sides=[])
    assert trades == [] and cnt["side unknown"] == 1


def test_against_takes_the_other_side(monkeypatch):
    run = planted(TOUCH, monkeypatch)
    assert run(sides=UP, against=True)[0] == []
    assert len(run(sides=DOWN, against=True)[0]) == 1


def test_sell_is_the_mirror_on_h1(monkeypatch, walks):
    """Same prices upside down, opposite side: the same trades and, but for the overnight charge, the same result."""
    long_ = planted(TOUCH, monkeypatch)()
    short = planted(TOUCH, monkeypatch, side="short")()
    assert len(long_[0]) == 1 and short[0][0]["side"] == "short" and long_[1] == short[1]
    shape = lambda ts: [(t["t_in"], t["t_out"], t["how"], t["gross"] / t["risk"]) for t in ts]  # noqa: E731
    assert shape(long_[0]) == pytest.approx(shape(short[0]))
    n = 0
    monkeypatch.undo()
    for ed in walks:
        up, _ = S.run(ed, H1, RATES, UP, spread=0.5)
        dn, _ = S.run(mirrored(ed), H1, RATES, DOWN, spread=0.5)
        n += len(up)
        assert [(t["t_in"], t["t_out"], t["how"]) for t in up] == [(t["t_in"], t["t_out"], t["how"]) for t in dn]
        assert [t["gross"] / t["risk"] for t in up] == pytest.approx([t["gross"] / t["risk"] for t in dn])
    assert n > 10


def test_no_look_ahead_h1(walks, atr20):
    """Truncating the bars after a setup's break leaves every earlier setup unchanged."""
    bars = walks[0]["H1"]
    full = S.build_setups(bars, None, H1)
    assert len(full) > 5
    for cut in (len(bars) // 3, len(bars) // 2, len(bars) - 7):
        part = S.build_setups(bars[:cut], None, H1)
        before = [s for s in full if s["break_i"] < cut]
        assert len(before) == len(part) > 0
        drop = lambda s: {k: v for k, v in s.items() if k != "touch_deadline"}  # noqa: E731  (a deadline past the cut is NEVER)
        assert [drop(s) for s in part] == [drop(s) for s in before]


def test_setup_before_data_or_without_atr_is_counted(monkeypatch):
    # the setups exist on the 1-hour bars, but the 15-minute prices start after the order time
    ed, times = scenario()
    late = {**ed, "M15": [b for b in ed["M15"] if b[0] >= times[40]]}
    monkeypatch.setattr(F, "atr_before", lambda sess, sday: 20.0)
    trades, cnt = S.run(late, H1, RATES, UP)
    assert trades == [] and cnt["no range or swing yet"] >= 1 and cnt["with"] == 0
    # no ATR yet: counted the same way, never traded
    monkeypatch.setattr(F, "atr_before", lambda sess, sday: None)
    trades, cnt = S.run(ed, H1, RATES, UP)
    assert trades == [] and cnt["no range or swing yet"] >= 1 and cnt["with"] == 0
    # positive control: with data and ATR the same bars trade
    monkeypatch.setattr(F, "atr_before", lambda sess, sday: 20.0)
    ed2, _ = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)})
    assert len(S.run(ed2, H1, RATES, UP)[0]) == 1


def test_same_hour_both_sides_long_first(monkeypatch, atr20):
    """Breaks on both sides at the same bar: ordered by time, long first."""
    one = {"level": 1.0, "level_i": 3, "break_i": 8, "A": 0.0, "B0": 2.0}
    monkeypatch.setattr(F, "find_setups", lambda bars, k: [dict(one)])
    got = S.build_setups(hbars({20: (1000.0, 1001.0, 999.0, 1000.0)}), None, H1)
    assert [s["side"] for s in got] == ["long", "short"] and got[0]["order_t"] == got[1]["order_t"]
    # and by time first: a later long goes after an earlier short
    calls = []
    def fake(bars, k):
        calls.append(1)
        return [dict(one, break_i=9 if len(calls) == 1 else 8)]
    monkeypatch.setattr(F, "find_setups", fake)
    got = S.build_setups(hbars({20: (1000.0, 1001.0, 999.0, 1000.0)}), None, H1)
    assert [s["side"] for s in got] == ["short", "long"]


def test_dst_switch_hold():
    """A 30-bar hold across the weekend and the US clock change of Sun 8 Mar 2026 ends on the 30th archive bar."""
    ny = ZoneInfo("America/New_York")
    hrs, t = [], datetime(2026, 3, 5, 12, 0, tzinfo=UTC)
    while t < datetime(2026, 3, 11, tzinfo=UTC):
        n = t.astimezone(ny)
        closed = n.hour == 17 or n.weekday() == 5 or (n.weekday() == 4 and n.hour >= 17) or (n.weekday() == 6 and n.hour < 17)
        if not closed:
            hrs.append(t)
        t += HOUR
    q = [(h + j * Q, 1000.0, 1001.0, 999.0, 1000.0) for h in hrs for j in range(4)]
    q_times, h1_times = [b[0] for b in q], hrs
    fill_h = next(i for i, h in enumerate(hrs) if h.astimezone(ny).weekday() == 4 and h.astimezone(ny).hour == 13)
    i = q_times.index(hrs[fill_h] + Q)
    xi, why = S.last_bar(i, q_times, h1_times, H1)
    end = hrs[fill_h + 30] + HOUR
    assert q_times[xi] + Q == end and why == "time"
    # it crosses the weekend and the clock change: 30 archive bars are far more than 30 clock hours
    assert end - (hrs[fill_h]) > timedelta(hours=60)
    assert len([h for h in hrs if hrs[fill_h] < h <= hrs[fill_h + 30]]) == 30


# ── Task 2: the counts step (no outcomes) ───────────────────────────────────

def test_signal_deadline_matches_gpf1_at_h4():
    h4 = [T0 + i * timedelta(hours=4) for i in range(100)]
    touches = [h4[3], h4[3] + timedelta(minutes=45), h4[40] + timedelta(hours=3, minutes=45), h4[69] + Q, h4[70], h4[75] + Q, h4[99]]
    got = [S.signal_deadline(h4, t, H4) for t in touches]
    assert got == [P.signal_deadline(h4, t) for t in touches]
    assert F.NEVER in got and got[0] != F.NEVER          # the NEVER branch and a real deadline are both hit


@pytest.mark.parametrize("n, line", [(25, 0.21), (20, 0.23), (40, 0.17), (80, 0.12), (400, 0.10)])
def test_line_formula_and_floor(n, line):
    assert S.line_for(n) == line


def two_spans(walks, sides=None):
    data = {"STUDY": walks[0], "USED": walks[1]}
    return data, sides or {"STUDY": UP, "USED": DOWN}


def test_counts_read_no_outcome(walks, monkeypatch, atr20):
    data, sides = two_spans(walks)
    ok = S.count_lines(data, sides)
    assert sum(len(S.run(ed, H1, RATES, UP, mode="most")[0]) for ed in data.values()) > 0   # positive control: fills exist
    def boom(*a, **k):
        raise AssertionError("an outcome was read")
    monkeypatch.setattr(F, "manage", boom)
    monkeypatch.setattr(F, "financing", boom)
    with pytest.raises(AssertionError):                         # the trap can fire: the full run reads outcomes
        S.run(walks[0], H1, RATES, UP)
    lines = S.count_lines(data, sides)
    assert lines == ok
    text = "\n".join(lines)
    assert "R," not in text and "average" not in text and "2006-2013" in text and "2022-2026" in text


def fixed_run(least_buys, least_sells, most=20):
    """A stand-in for run (called once a span): `most` buys in most mode; the given buys and sells in least mode."""
    def run(ed, ch, rates, sides, spread=None, against=False, mode="full"):
        trades = [{"side": "long"}] * most if mode == "most" else [{"side": "long"}] * least_buys + [{"side": "short"}] * least_sells
        return trades, Counter()
    return run


def test_too_few_said_below_20(walks, monkeypatch):
    data, sides = two_spans(walks)
    text = lambda: "\n".join(S.count_lines(data, sides))  # noqa: E731
    monkeypatch.setattr(S, "run", fixed_run(5, 4))              # 9 a span: 18 in all, 8 sells
    assert "TOO FEW" in text() and "sells too few" in text()
    monkeypatch.setattr(S, "run", fixed_run(6, 4))              # 20 in all, 8 sells
    assert "TOO FEW" not in text() and "sells too few" in text()
    monkeypatch.setattr(S, "run", fixed_run(0, 10))             # 20 in all, 20 sells
    assert "TOO FEW" not in text() and "sells too few" not in text()
    monkeypatch.setattr(S, "run", fixed_run(5, 4))
    assert "TOO FEW" in text()                                  # and back again: nothing sticks


def test_overlap_counts_same_side_inside_window_only():
    d = lambda h: T0 + timedelta(hours=h)  # noqa: E731
    h4 = [{"side": "long", "order_t": d(10), "touch_deadline": d(130)}]
    h1 = [{"side": "long", "order_t": d(10)},                    # at the start of the window: inside
          {"side": "short", "order_t": d(50)},                   # inside the window, the other side
          {"side": "long", "order_t": d(130)},                   # at the deadline: outside
          {"side": "long", "order_t": d(9)},                     # before it
          {"side": "long", "order_t": d(129)}]                   # the last hour inside
    assert S.overlapping(h1, h4) == 2
    assert S.overlapping(h1, []) == 0 and S.overlapping([], h4) == 0
    assert S.overlapping([{"side": "long", "order_t": d(500)}], [dict(h4[0], touch_deadline=F.NEVER)]) == 1


def test_years_of_runs_from_the_first_known_side_to_the_last_bar(walks):
    ed = walks[0]
    last = ed["M15"][-1][0]
    start = last - timedelta(days=730.5)
    got = S.years_of({"STUDY": ed}, {"STUDY": [(start, 1), (last, -1)]})
    assert got == {"STUDY": pytest.approx(2.0)}


def test_count_lines_on_a_planted_span(atr20):
    """One 170-dollar leg, one fill: every printed number checked by hand."""
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)})
    data, sides = {"STUDY": ed, "USED": ed}, {"STUDY": UP, "USED": UP}
    text = "\n".join(S.count_lines(data, sides))
    assert text.count("setups with the trend 1, against 0, side unknown 0") == 2
    assert text.count("fills, most 1 (1 buys, 0 sells); least 1 (1 buys, 0 sells)") == 2
    assert text.count("median leg $170.00, 8.5 daily ranges") == 2
    assert text.count("below 1:3: 0") == 2
    # the leg is the break bar's extreme less the swing low below it: 1120 - 950; A is 950, B0 is 1120
    last = ed["M15"][-1][0]
    years = (last - EARLY) / timedelta(days=365.25)
    assert f"{2 * years:.2f} years" in text
    assert "TOO FEW" in text and "sells too few" in text


def test_spot_lines_are_repeatable_and_show_raw_rows(atr20):
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)})
    data, sides = {"STUDY": ed, "USED": ed}, {"STUDY": UP, "USED": UP}
    a = S.spot_lines(data, sides, n=2, seed=7)
    assert a == S.spot_lines(data, sides, n=2, seed=7)
    text = "\n".join(a)
    fill = times[30] + Q
    assert f"{fill:%Y-%m-%d %H:%M}" in text
    for b in ed["M15"]:                                          # the fill bar's raw 15-minute row is printed
        if b[0] == fill:
            assert f"{b[1]:.2f} {b[2]:.2f} {b[3]:.2f} {b[4]:.2f}" in text
    assert "swing" in text and "break" in text and "A 950.00" in text and "B 1120.00" in text
    # Z = 1120 - 0.382 * 170 = 1055.06, the stop is below the halfway level less 0.05 ATR
    assert "Z 1055.06" in text and "stop 1034.00" in text
    assert len([ln for ln in a if ln.startswith("Fill ")]) == 2        # one fill in each span
    assert len([ln for ln in S.spot_lines(data, sides, n=1, seed=7) if ln.startswith("Fill ")]) == 1
    with pytest.raises(NotImplementedError):
        S.spot_lines(data, sides, trades=[])


def test_spot_lines_show_atr_and_hour_rows_through_the_order_time(atr20):
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)})
    data, sides = {"STUDY": ed, "USED": ed}, {"STUDY": UP, "USED": UP}
    text = "\n".join(S.spot_lines(data, sides, n=1, seed=7))
    assert "ATR 20.00" in text and "spread 0.21" in text            # 0.0002 x 1055.06
    for h in (5, 10, 15, 16, 17):                                   # k bars before the swing (hour 5) ... the break (16), through the order time
        assert f"{times[h]:%Y-%m-%d %H:%M} " in text
    assert text.count(f"{times[16]:%Y-%m-%d %H:%M} 1001.00 1120.00 1000.00 1110.00") == 1   # the break bar's raw row
    assert f"{times[17]:%Y-%m-%d %H:%M} 1095.00 1100.00 1090.00 1095.00" in text            # the bar closing at the order time is not hidden


def test_spot_line_for_a_sell_shows_real_positive_prices(atr20):
    """The mirror of the buy scenario, run on the downward side: levels and candle rows are both real prices."""
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)})
    sell = {k: [(t, -o, -l, -h, -c) for t, o, h, l, c in v] for k, v in ed.items()}        # real prices for a sell: 1000 -> -1000 is mirrored, so shift back up
    shift = 4000.0
    sell = {k: [(t, o + shift, h + shift, l + shift, c + shift) for t, o, h, l, c in v] for k, v in sell.items()}
    data, sides = {"STUDY": sell, "USED": sell}, {"STUDY": DOWN, "USED": DOWN}
    lines = S.spot_lines(data, sides, n=2, seed=7)
    fills = [ln for ln in lines if ln.startswith("Fill ")]
    assert len(fills) == 2 and all("short" in ln for ln in fills)
    text = "\n".join(lines)
    raw = {b[0]: b for b in sell["M15"]}
    fill = times[30] + Q
    b = raw[fill]
    assert f"{fill:%Y-%m-%d %H:%M} {b[1]:.2f} {b[2]:.2f} {b[3]:.2f} {b[4]:.2f}" in text
    rows = [ln for ln in lines if ln.startswith("    20")]
    assert rows and all(not any(tok.startswith("-") for tok in ln.split()[2:]) for ln in rows)
    assert "A 3050.00" in text and "B 2880.00" in text and "spread" in text
