"""
test_gold_h1_pullback.py — studies/pullbacks_and_fibs/gold_h1_pullback_study.py
(docs/specs/gold_h1_pullback_spec.md, Part 2). Made-up prices only; no real gold result is computed here.
"""
import os
import random
import subprocess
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


def span_run(walks, least, most=20):
    """A stand-in for run with a different count in each span: least = {span index: (buys, sells)}."""
    def run(ed, ch, rates, sides, spread=None, against=False, mode="full"):
        b, s = least[0 if ed is walks[0] else 1]
        trades = [{"side": "long"}] * most if mode == "most" else [{"side": "long"}] * b + [{"side": "short"}] * s
        return trades, Counter()
    return run


def test_too_few_edge_is_19_against_20(walks, monkeypatch):
    """19 in the least is TOO FEW and 20 is not; the same edge for the sells."""
    data, sides = two_spans(walks)
    text = lambda: "\n".join(S.count_lines(data, sides))  # noqa: E731
    monkeypatch.setattr(S, "run", span_run(walks, {0: (10, 0), 1: (9, 0)}))           # 19 in all
    assert "TOO FEW: the least is 19, under 20" in text()
    monkeypatch.setattr(S, "run", span_run(walks, {0: (10, 0), 1: (10, 0)}))          # 20 in all
    assert "TOO FEW" not in text()
    monkeypatch.setattr(S, "run", span_run(walks, {0: (0, 10), 1: (0, 9)}))           # 19 sells
    assert "sells too few: the least is 19, under 20" in text()
    monkeypatch.setattr(S, "run", span_run(walks, {0: (0, 10), 1: (0, 10)}))          # 20 sells
    assert "sells too few" not in text()


def test_trades_a_year_is_the_middle_of_least_and_most(walks, monkeypatch):
    """(least + most) / 2 over the years of both spans, and the line from it."""
    data = {"STUDY": walks[0], "USED": walks[1]}
    starts = {era: data[era]["M15"][-1][0] - timedelta(days=365.25) for era in data}   # one year of setups a span
    sides = {era: [(starts[era], 1)] for era in data}
    monkeypatch.setattr(S, "run", span_run(walks, {0: (30, 10), 1: (20, 0)}, most=80))  # least 60, most 160 in all
    text = "\n".join(S.count_lines(data, sides))
    assert "Trades a year: 55.0 (least 60, most 160, over 2.00 years of setups)" in text   # (60 + 160) / 2 / 2
    assert f"The line is +{S.line_for(55.0):.2f}R" in text and S.line_for(55.0) == 0.14


def test_count_lines_print_bars_and_years_per_span(walks):
    data = {"STUDY": walks[0], "USED": walks[1]}
    last = {era: data[era]["M15"][-1][0] for era in data}
    sides = {"STUDY": [(last["STUDY"] - timedelta(days=365.25), 1)], "USED": [(last["USED"] - timedelta(days=730.5), -1)]}
    text = "\n".join(S.count_lines(data, sides))
    for era, years in (("STUDY", 1.0), ("USED", 2.0)):
        ed = data[era]
        assert (f"  bars: D {len(ed['D'])}, H4 {len(ed['H4'])}, H1 {len(ed['H1'])}, M15 {len(ed['M15'])}; years of setups {years:.2f}, "
                f"from {sides[era][0][0]:%Y-%m-%d %H:%M} to {last[era]:%Y-%m-%d %H:%M} UTC") in text
    assert "over 3.00 years of setups" in text


# ── the real-price check (spec 2.4), on made-up prices ───────────────────────

def check_on(walks, monkeypatch):
    for name, v in dict(load_bars=lambda a: {"STUDY": walks[0], "USED": walks[1]}, load_rates=lambda a: RATES,
                        load_sides=lambda a: {"STUDY": UP, "USED": DOWN}).items():
        monkeypatch.setattr(S, name, v)


def test_check_finds_the_4_hour_settings_equal_to_gpf4(walks, monkeypatch, capsys):
    check_on(walks, monkeypatch)
    S.check("x")
    out = capsys.readouterr().out
    for era, sides in (("STUDY", UP), ("USED", DOWN)):
        ed = {"STUDY": walks[0], "USED": walks[1]}[era]
        theirs, _ = W.run_way(ed, 1, RATES, sides)
        rs = [t["r"] for t in theirs]
        assert len(theirs) > 0                                                   # not vacuous
        avg = f"{sum(rs) / len(rs):+.3f}R"
        assert (f"{W.TITLE[era]}: 4-hour settings {len(theirs)} trades, average {avg}; GPF-4 Way 1 {len(theirs)} trades, "
                f"average {avg}; same trade for trade: True") in out
    assert "Both spans the same as GPF-4 Way 1, trade for trade" in out


def test_check_stops_on_a_differing_trade(walks, monkeypatch, capsys):
    check_on(walks, monkeypatch)
    real = S.run
    def one_r_off(*a, **k):                                                       # same number of trades, one result moved
        ts, c = real(*a, **k)
        ts[0] = dict(ts[0], r=ts[0]["r"] + 0.5)
        return ts, c
    monkeypatch.setattr(S, "run", one_r_off)
    with pytest.raises(SystemExit, match="not the same as GPF-4 Way 1"):
        S.check("x")
    out = capsys.readouterr().out
    assert "same trade for trade: False" in out and "first difference: trade 1" in out
    def one_count_off(*a, **k):                                                   # same trades, a count moved
        ts, c = real(*a, **k)
        c = Counter(c)
        c["busy"] += 1
        return ts, c
    monkeypatch.setattr(S, "run", one_count_off)
    with pytest.raises(SystemExit, match="not the same as GPF-4 Way 1"):
        S.check("x")
    assert "counts differ" in capsys.readouterr().out


def test_main_runs_check(monkeypatch):
    seen = []
    monkeypatch.setattr(S, "check", lambda a: seen.append(("check", a)))
    S.main(["x", "check", "arch"])
    assert seen == [("check", "arch")]
    with pytest.raises(SystemExit):
        S.main(["x", "nope", "arch"])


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
    assert S.spot_lines(data, sides, trades=[]) == []


def test_spot_lines_show_atr_and_hour_rows_through_the_order_time(atr20):
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)})
    data, sides = {"STUDY": ed, "USED": ed}, {"STUDY": UP, "USED": UP}
    text = "\n".join(S.spot_lines(data, sides, n=1, seed=7))
    assert "ATR 20.00" in text and "spread 0.21" in text            # 0.0002 x 1055.06
    # the ATR is FRT-1's: the simple average true range of the 14 daily sessions finished before the order's session
    assert "ATR 20.00 (the average true range of the 14 daily sessions finished before the order's session)" in text
    assert "the day's range before the order" not in text and F.ATR_N == 14
    for h in (5, 10, 15, 16, 17):                                   # k bars before the swing (hour 5) ... the break (16), through the order time
        assert f"{times[h]:%Y-%m-%d %H:%M} " in text
    assert text.count(f"{times[16]:%Y-%m-%d %H:%M} 1001.00 1120.00 1000.00 1110.00") == 1   # the break bar's raw row
    assert f"{times[17]:%Y-%m-%d %H:%M} 1095.00 1100.00 1090.00 1095.00" in text            # the bar closing at the order time is not hidden


def test_spot_rows_start_before_the_prior_swing_a_is_measured_from(atr20):
    """A runs from the prior opposite swing (here the low of hour 6) to the break: the rows start k bars before it, so A can be
    worked from the printout, and the header names that bar."""
    spec = {6: (1000.0, 1001.0, 950.0, 1000.0), 20: (1000.0, 1100.0, 999.0, 1000.0), 26: (1001.0, 1120.0, 1000.0, 1110.0)}
    spec.update({i: (1095.0, 1100.0, 1090.0, 1095.0) for i in range(27, 100)})
    hb = hbars(spec)
    q = [(b[0] + j * Q, *((1095.0, 1096.0, 1050.0, 1060.0) if (i, j) == (40, 1) else b[1:])) for i, b in enumerate(hb) for j in range(4)]
    ed = era_of(q)
    (s,) = longs(S.build_setups(ed["H1"], None, H1))
    assert (s["level_i"], s["A_i"], s["A"]) == (20, 6, 950.0)
    data, sides = {"STUDY": ed, "USED": ed}, {"STUDY": UP, "USED": UP}
    text = "\n".join(S.spot_lines(data, sides, n=1, seed=7))
    assert f"prior swing bar {hb[6][0]:%Y-%m-%d %H:%M}, swing bar {hb[20][0]:%Y-%m-%d %H:%M}" in text
    assert f"    {hb[1][0]:%Y-%m-%d %H:%M} " in text and f"    {hb[0][0]:%Y-%m-%d %H:%M} " not in text
    assert "A 950.00" in text and "k bars before the prior swing" not in text and "5 bars before the prior swing through the order time" in text
    # no prior swing: A is None, the setup is never traded or printed (counted as no range or swing yet)
    none = [x for x in longs(S.build_setups(swing_case(16)[2:], None, H1)) if x["A"] is None]   # the low of hour 5 is now too near the start to be a swing
    assert len(none) == 1 and none[0]["A_i"] is None


def test_spot_lines_print_prices_unrounded(monkeypatch):
    """The archive's prices can carry three decimals; rounding them to cents hides a cent in Z, the stop and the target. The rows
    print each price as stored, the levels to four decimals, so the hand check is exact."""
    monkeypatch.setattr(F, "atr_before", lambda sess, sday: 20.123456)
    spec = {6: (1000.0, 1001.0, 950.005, 1000.0), 20: (1000.0, 1100.0, 999.0, 1000.0), 26: (1001.0, 1120.0, 1000.0, 1110.0)}
    spec.update({i: (1095.0, 1100.0, 1090.0, 1095.0) for i in range(27, 100)})
    hb = hbars(spec)
    q = [(b[0] + j * Q, *((1095.0, 1096.0, 1050.125, 1060.0) if (i, j) == (40, 1) else b[1:])) for i, b in enumerate(hb) for j in range(4)]
    ed = era_of(q)
    text = "\n".join(S.spot_lines({"STUDY": ed, "USED": ed}, {"STUDY": UP, "USED": UP}, n=1, seed=7))
    Z = 1120.0 - 0.382 * (1120.0 - 950.005)
    stop = 1120.0 - 0.5 * (1120.0 - 950.005) - 0.05 * 20.123456
    assert f"    {hb[6][0]:%Y-%m-%d %H:%M} 1000.00 1001.00 950.005 1000.00" in text                # a stored price, as stored
    assert f"{hb[40][0] + Q:%Y-%m-%d %H:%M} 1095.00 1096.00 1050.125 1060.00" in text
    assert f"A 950.005, B 1120.00, Z {Z:.4f}, stop {stop:.4f}" in text and "ATR 20.1235" in text
    assert "spread 0.211 (" in text and round(0.0002 * Z, 4) == 0.211                         # trailing zeros dropped past the cents
    assert [S.show(x) for x in (1000.0, 950.005, 1203.0365, 0.5)] == ["1000.00", "950.005", "1203.0365", "0.50"]
    assert S.show(1055.0619099999999, 4) == "1055.0619"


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


# ── Task 3: the decision, the random entries, the report and the guarded full ─

def test_decide_words():
    assert S.decide({}, 0.1) == ("TOO FEW", None)
    assert S.decide({"A": [1.0] * 19}, 0.1) == ("TOO FEW", None)
    assert S.decide({"A": [1.0] * 10, "B": [1.0] * 9}, 0.1) == ("TOO FEW", None)            # the total counts, not a span
    word, top = S.decide({"A": [2.0] * 20, "B": [2.0] * 20}, 0.2)
    assert word == "GO ON" and top == pytest.approx(2.0)
    word, top = S.decide({"A": [-1.0] * 20, "B": [-1.0] * 20}, 0.2)
    assert word == "STOP" and top == pytest.approx(-1.0)
    # span A +3.0, span B -0.2: the bound over all 40 is above the line, but B's mean is not above zero
    mixed = {"A": [3.0] * 20, "B": [-0.2] * 20}
    word, top = S.decide(mixed, 0.2)
    assert word == "MIXED" and top > 0.2
    assert top == pytest.approx(F.bootstrap_upper_bound(mixed["A"] + mixed["B"], conf=0.90, iters=20000, seed=7))
    # a span at exactly zero is MIXED too, and a bound under the line is STOP before the spans are looked at
    assert S.decide({"A": [1.0] * 20, "B": [0.0] * 20}, 0.2)[0] == "MIXED"
    assert S.decide(mixed, 5.0)[0] == "STOP"
    # an empty span is not above zero: all the evidence in one span cannot pass the both-spans rule
    assert S.decide({"A": [2.0] * 20, "B": []}, 0.2)[0] == "MIXED" and S.decide({"A": [], "B": [2.0] * 20}, 0.2)[0] == "MIXED"
    assert S.decide({"A": [2.0] * 10, "B": []}, 0.2) == ("TOO FEW", None)
    # the owner's "above zero": the same trades with the line raised just above the bound flip GO ON to STOP
    assert S.decide({"A": [2.0] * 20, "B": [2.0] * 20}, 2.01)[0] == "STOP"


def spy_manage(monkeypatch):
    seen, real = [], F.manage
    monkeypatch.setattr(F, "manage", lambda bars, i, *a, **k: (seen.append(i), real(bars, i, *a, **k))[1])
    return seen


def test_random_window_is_120_hours_on_h1(atr20, monkeypatch):
    """The pool is the 15-minute closes after the fill, up to the close of the 120th archive hour after the fill hour."""
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)}, n=300)
    (tr,), _ = S.run(ed, H1, RATES, UP)
    seen = spy_manage(monkeypatch)
    S.add_random([tr], ed, H1, RATES, UP, n=10 ** 6)
    q_times = [b[0] for b in ed["M15"]]
    assert tr["fi"] == 30 * 4 + 1
    assert sorted(seen) == list(range(tr["fi"] + 1, 150 * 4 + 4))      # every close once, the last one ends hour 150 (30 + 120)
    assert q_times[max(seen)] + Q == times[150] + HOUR
    assert tr["random"] is not None


def test_random_window_follows_the_chart(atr20, monkeypatch):
    """At the 4-hour settings the window is 480 hours (here cut by the data: entries that cannot finish their hold are not read)."""
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)}, n=300)
    (tr,), _ = S.run(ed, H1, RATES, UP)                               # the fill; the chart given to add_random sets the window and hold
    seen = spy_manage(monkeypatch)
    S.add_random([tr], ed, H4, RATES, UP, n=10 ** 6)
    assert sorted(seen) == list(range(tr["fi"] + 1, 179 * 4 + 4))      # the 120-hour hold must fit: the last entry hour is 179


def test_random_is_repeatable_and_never_before_the_fill(walks, monkeypatch):
    ed = walks[0]
    trades, _ = S.run(ed, H1, RATES, UP)
    assert trades
    S.add_random(trades, ed, H1, RATES, UP, n=20)
    first = [t["random"] for t in trades]
    S.add_random(trades, ed, H1, RATES, UP, n=20)
    assert [t["random"] for t in trades] == first
    seen, real, cur = [], F.manage, {}
    monkeypatch.setattr(F, "manage", lambda bars, i, *a, **k: (seen.append((cur["fi"], i)), real(bars, i, *a, **k))[1])
    for tr in trades:                                               # one trade at a time, so each entry is tied to its own fill
        cur["fi"] = tr["fi"]
        S.add_random([dict(tr)], ed, H1, RATES, UP, n=20)
    assert len(seen) > 20 and all(i > fi for fi, i in seen)         # no random entry at or before the fill bar
    cur["fi"] = -1
    seen.clear()
    S.add_random([dict(trades[0], fi=trades[0]["fi"] - 1)], ed, H1, RATES, UP, n=10 ** 6)
    assert any(i <= trades[0]["fi"] for _, i in seen) is True       # positive control: the check can fail (the pool starts after the fill it is given)


def test_add_random_at_h4_equals_gpf4_way1(walks):
    """Same sides, rates, n and seed: every trade's random value equals the frozen runner's."""
    checked = 0
    for ed in walks:
        trades, _ = S.run(ed, H4, RATES, UP)
        theirs = [dict(t) for t in trades]
        S.add_random(trades, ed, H4, RATES, UP, n=15, seed=7)
        W.add_random(theirs, ed, 1, RATES, UP, n=15, seed=7)
        assert [t["random"] for t in trades] == [t["random"] for t in theirs]
        checked += sum(t["random"] is not None for t in trades)
    assert checked > 0                                               # not vacuous


def daily(year, o, h, l, c, day=3):
    return (datetime(year, 6, day, 22, tzinfo=UTC), o, h, l, c)


def test_year_facts_by_hand():
    bars = [daily(2022, 100.0, 105.0, 99.0, 104.0, 1), daily(2022, 104.0, 112.0, 101.0, 110.0, 2), daily(2022, 110.0, 130.0, 108.0, 120.0, 3),
            daily(2023, 200.0, 201.0, 195.0, 190.0, 1), daily(2023, 190.0, 200.0, 180.0, 160.0, 2)]
    got = S.year_facts(bars)
    # 2022: (120 - 100) / 100 = +20%; ranges 6/104, 11/110, 22/120 as % of close -> median is 11/110 = 10%
    assert got[2022] == (pytest.approx(20.0), pytest.approx(10.0))
    # 2023: (160 - 200) / 200 = -20%; ranges 6/190 = 3.158%, 20/160 = 12.5% -> median is their mean
    assert got[2023] == (pytest.approx(-20.0), pytest.approx((600 / 190 + 12.5) / 2))
    assert set(got) == {2022, 2023} and S.year_facts([]) == {}
    unsorted = [bars[2], bars[0], bars[1]]
    assert S.year_facts(unsorted)[2022][0] == pytest.approx(20.0)                       # by time, not list order


def test_losing_streak_and_month_table_and_overlap_by_hand():
    assert S.losing_streak([]) == 0 and S.losing_streak([1.0, 2.0]) == 0
    assert S.losing_streak([1.0, -1.0, 0.0, -2.0, 3.0, -1.0]) == 3                      # zero counts as a loss
    d = lambda mo, day, h=0: datetime(2023, mo, day, h, tzinfo=UTC)  # noqa: E731
    h1 = [dict(t_in=d(1, 5), t_out=d(1, 6), side="long", r=1.0), dict(t_in=d(1, 9), t_out=d(1, 10), side="long", r=-0.5),
          dict(t_in=d(2, 3), t_out=d(2, 4), side="short", r=2.0)]
    h4 = [dict(t_in=d(1, 4), t_out=d(1, 7), side="long", r=0.25), dict(t_in=d(3, 1), t_out=d(3, 2), side="short", r=-1.0)]
    assert S.by_month(h1, h4) == {(2023, 1): (2, 0.5, 1, 0.25), (2023, 2): (1, 2.0, 0, 0.0), (2023, 3): (0, 0.0, 1, -1.0)}
    assert S.overlap_share(h1, h4) == (1, 3)                                              # only the 5 Jan fill is inside 4-7 Jan, same side
    # the other side, and an exit moment exactly at t_out, are outside
    assert S.overlap_share([dict(t_in=d(1, 7), side="long"), dict(t_in=d(1, 5), side="short")], h4) == (0, 2)
    assert S.overlap_share([], h4) == (0, 0)


def test_report_never_says_supported_and_shows_both_spans(walks, monkeypatch):
    data = {"STUDY": walks[0], "USED": walks[2]}
    sides = {"STUDY": UP, "USED": DOWN}
    lines = S.report_lines(data, RATES, sides, 0.10, ["head"], random_n=20)
    text = "\n".join(lines)
    assert "SUPPORTED" not in text and text.count("**GPF-7: ") == 1 and "head" in text
    # the MIXED wording matches decide(): an empty span counts as not above zero
    assert "MIXED means the bound clears the line but a span's average is at or below zero, or a span has no trades; it is treated as STOP." in text
    for want in ("- 2006-2013: ", "- 2022-2026: ", "- Buys", "- Sells", "reported, never deciding", "- Against the trend instead: ",
                 "without the best", "without the best ten", "worst drop", "longest losing streak", "ended by", "hours held, median",
                 "Spread $0.50 flat", "Spread 0.013% of price", "- By year: ", "- Random entries", "- Overlap", "- Both tools by month"):
        assert want in text, want
    both = {era: [t["r"] for t in S.run(data[era], H1, RATES, sides[era])[0]] for era in data}
    word, top = S.decide({S.W.TITLE[e]: v for e, v in both.items()}, 0.10)
    allr = both["STUDY"] + both["USED"]
    assert f"**GPF-7: {word}**" in text
    for name, side in (("Buys", "long"), ("Sells", "short")):
        v = [t["r"] for e in data for t in S.run(data[e], H1, RATES, sides[e])[0] if t["side"] == side]
        ln = next(x for x in lines if x.startswith(f"- {name}: "))
        assert ln == f"- {name}: {W.brief(v)}; " + (f"TOO FEW to give a bound ({len(v)} trades; 20 needed)" if len(v) < 20 else
                                                  f"90% upper bound {(b := F.bootstrap_upper_bound(v, conf=0.90, iters=20000, seed=7)):+.3f}R, {'clears' if b >= 0.10 else 'below'} the line of +0.10R") + " (reported, never deciding)"
    if allr:
        assert f"{sum(allr) / len(allr):+.3f}R over {len(allr)} trades" in text


def test_side_lines_give_a_bound_against_the_line_never_a_word():
    d = datetime(2008, 1, 2, tzinfo=UTC)
    def t(i, side, r):
        return {"t_in": d + i * HOUR, "t_out": d + (i + 1) * HOUR, "side": side, "entry": 1000.0, "risk": 10.0, "gross": 0.0, "fin": 0.0,
                "spread": 0.2, "r": r, "how": "target", "random": None}
    tr = [t(i, "long", 2.0) for i in range(20)] + [t(100 + i, "short", -1.0) for i in range(20)]
    lines = S.side_lines(tr, 0.2)
    assert lines[0] == f"- Buys: {W.brief([2.0] * 20)}; 90% upper bound +2.000R, clears the line of +0.20R (reported, never deciding)"
    assert lines[1] == f"- Sells: {W.brief([-1.0] * 20)}; 90% upper bound -1.000R, below the line of +0.20R (reported, never deciding)"
    few = S.side_lines(tr[:25], 0.2)
    assert few[1] == f"- Sells: {W.brief([-1.0] * 5)}; TOO FEW to give a bound (5 trades; 20 needed) (reported, never deciding)"
    for ln in lines + few:
        assert not any(w in ln for w in ("MIXED", "GO ON", "STOP"))


def test_report_on_hand_made_trades_gives_every_number(monkeypatch):
    """Planted trades through the report's own pieces: both spans, buys, sells, the best-ten cut, the streak, the exits."""
    d = lambda y, mo, day: datetime(y, mo, day, 10, tzinfo=UTC)  # noqa: E731
    def tr(y, mo, day, side, r, how="target", hours=10):
        t0 = d(y, mo, day)
        return {"t_in": t0, "t_out": t0 + timedelta(hours=hours), "side": side, "entry": 1000.0, "risk": 10.0, "gross": r * 10 + 0.4, "fin": 0.1,
                "spread": 0.2, "r": r, "how": how, "random": None}
    study = [tr(2008, 1, 2 + i, "long", 3.0) for i in range(12)] + [tr(2008, 2, 2 + i, "short", -1.0, "stop") for i in range(8)]
    used = [tr(2023, 3, 2 + i, "long", 1.0, "time", 30) for i in range(10)]
    ts = study + used
    text = "\n".join(S.trade_lines(ts, {"STUDY": study, "USED": used}))
    for want in ("- All: 30 trades, average +1.267R", "- 2006-2013: 20 trades, average +1.400R", "- 2022-2026: 10 trades, average +1.000R",
                 "ended by stop 8, target 12, time 10", "longest losing streak 8", "hours held, median 10.0",
                 "without the best trade +1.207R", "without the best ten +0.400R", "worst drop 8.0R"):
        assert want in text, want


def test_full_refuses_until_frozen_and_twice(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "MARKER", str(tmp_path / "m.json"))
    monkeypatch.setattr(S, "REPORT", str(tmp_path / "r.md"))
    monkeypatch.setattr(S, "SPEC_SHA", None)
    monkeypatch.setattr(S, "LINE", 0.15)
    with pytest.raises(SystemExit, match="not frozen"):
        S.full(str(tmp_path))
    monkeypatch.setattr(S, "SPEC_SHA", S.H.sha(S.SPEC))
    monkeypatch.setattr(S, "LINE", None)
    with pytest.raises(SystemExit, match="not frozen"):
        S.full(str(tmp_path))
    monkeypatch.setattr(S, "LINE", 0.15)
    (tmp_path / "m.json").write_text("{}")
    with pytest.raises(SystemExit, match="runs once"):
        S.full(str(tmp_path))
    (tmp_path / "m.json").unlink()
    (tmp_path / "r.md").write_text("x")
    with pytest.raises(SystemExit, match="runs once"):
        S.full(str(tmp_path))
    (tmp_path / "r.md").unlink()
    monkeypatch.setattr(S, "CODE_SHA", None)
    with pytest.raises(SystemExit, match="a file this study uses"):
        S.full(str(tmp_path))
    monkeypatch.setattr(S, "CODE_SHA", {"x": "y"})
    with pytest.raises(SystemExit, match="a file this study uses"):
        S.full(str(tmp_path))
    monkeypatch.setattr(S, "CODE_SHA", S.code_now())
    with pytest.raises(SystemExit, match="a data file"):                    # DATA_SHA still None
        S.full(str(tmp_path))
    monkeypatch.setattr(S, "data_now", lambda a: {"x": "1"})
    monkeypatch.setattr(S, "DATA_SHA", {"x": "2"})
    with pytest.raises(SystemExit, match="a data file"):
        S.full(str(tmp_path))
    assert not (tmp_path / "m.json").exists() and not (tmp_path / "r.md").exists()


def test_freeze_constants_and_paths():
    assert S.LINE is None and S.SPEC_SHA is None and S.CODE_SHA is None and S.DATA_SHA is None
    assert S.RUN_DIR == os.path.join(os.path.expanduser("~"), "intel_study_archives", "gold_h1_pullback")
    assert S.MARKER == os.path.join(S.RUN_DIR, "gpf7_run_started.json") and S.REPORT == os.path.join(S.RUN_DIR, "gpf7_result.md")
    assert S.DATA_FILES == W.DATA_FILES and os.path.isfile(S.SPEC)


@pytest.mark.parametrize("line, word", [(0.37, "GO ON"), (0.67, "STOP")])
def test_full_leaves_its_marker_and_report_and_prints_spot_lines(tmp_path, monkeypatch, walks, capsys, line, word):
    """The run folder does not exist yet (as ~/intel_study_archives/gold_h1_pullback/ does not): full makes it, after every guard.
    The decision uses LINE: on these walks the bound is +0.665R, so +0.37R says GO ON and +0.67R says STOP. The five hand-check
    trades go into the report as well as to the screen (under reality_run the screen lands in a temp folder)."""
    run_dir = tmp_path / "archives" / "gpf7"
    data, sides = {"STUDY": walks[0], "USED": walks[2]}, {"STUDY": UP, "USED": UP}
    for name, v in dict(RUN_DIR=str(run_dir), MARKER=str(run_dir / "m.json"), REPORT=str(run_dir / "r.md"), LINE=None, SPEC_SHA=S.H.sha(S.SPEC),
                        CODE_SHA=S.code_now(), DATA_SHA={}, data_now=lambda a: {}, load_bars=lambda a: data,
                        load_rates=lambda a: RATES, load_sides=lambda a: sides).items():
        monkeypatch.setattr(S, name, v)
    with pytest.raises(SystemExit, match="not frozen"):
        S.full("x")
    assert not run_dir.exists()                                                       # a refused run makes no folder
    monkeypatch.setattr(S, "LINE", line)
    S.full("x")
    out = capsys.readouterr().out
    report = (run_dir / "r.md").read_text()
    assert S.SPEC_SHA in (run_dir / "m.json").read_text() and f'"line": {line}' in (run_dir / "m.json").read_text()
    mine = {era: [t["r"] for t in S.run(data[era], H1, RATES, sides[era])[0]] for era in data}
    assert S.decide({W.TITLE[e]: v for e, v in mine.items()}, line)[0] == word
    assert f"**GPF-7: {word}** (line +{line:.2f}R)" in report and f"the line of +{line:.2f}R" in report
    assert "+0.10R" not in report
    assert "SUPPORTED" not in out and "Spot checks" in out
    pool = [(era, t) for era in W.ERAS for t in S.run(data[era], H1, RATES, sides[era])[0]]
    spot = S.spot_lines(data, sides, n=5, seed=7, trades=pool)
    assert len([ln for ln in spot if ln.startswith("Fill ")]) == 5 and any(ln.startswith("  Exit ") for ln in spot)
    section = "\n".join(["## Five trades to check by hand", ""] + spot)
    assert section in report and report.count("## Five trades to check by hand") == 1
    assert "\n".join(spot) in out                                                     # still printed too
    (run_dir / "r.md").unlink()
    with pytest.raises(SystemExit, match="runs once"):
        S.full("x")


def test_code_pins_are_exactly_the_project_files_the_run_loads():
    code = ("import sys, os; sys.path.insert(0, sys.argv[1]); import gold_h1_pullback_study as S; r = S.ROOT + os.sep; "
            "print(*sorted(os.path.realpath(m.__file__)[len(os.path.realpath(r)) + 1:] for m in list(sys.modules.values()) "
            "if getattr(m, '__file__', None) and os.path.realpath(m.__file__).startswith(os.path.realpath(r)) and 'site-packages' not in m.__file__), sep='\\n')")
    out = subprocess.run([sys.executable, "-B", "-c", code, os.path.dirname(S.__file__)], capture_output=True, text=True, check=True).stdout.split("\n")
    assert set(filter(None, out)) - {"studies/pullbacks_and_fibs/gold_h1_pullback_study.py"} == set(S.CODE_FILES)
    assert "studies/pullbacks_and_fibs/gold_fib_with_trend_study.py" in S.CODE_FILES
    assert S.CODE_SHA is None                                                           # pinned at the freeze, not before


def work_one_trade(side="long"):
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)})
    if side == "short":
        ed = {k: [(t, 4000 - o, 4000 - l, 4000 - h, 4000 - c) for t, o, h, l, c in v] for k, v in ed.items()}
    sides = UP if side == "long" else DOWN
    trades, _ = S.run(ed, H1, RATES, sides)
    return ed, times, trades, sides


def test_spot_lines_from_trades_run_swing_to_exit(atr20):
    ed, times, trades, sides = work_one_trade()
    (tr,) = trades
    data = {"STUDY": ed, "USED": ed}
    text = "\n".join(S.spot_lines(data, {"STUDY": sides, "USED": sides}, n=1, seed=7, trades=[("STUDY", tr)]))
    assert text.count("Fill ") == 1 and "A 950.00" in text and "B 1120.00" in text
    exit_bar = ed["M15"][tr["ei"]]
    assert f"{exit_bar[0]:%Y-%m-%d %H:%M} {exit_bar[1]:.2f} {exit_bar[2]:.2f} {exit_bar[3]:.2f} {exit_bar[4]:.2f}" in text   # the exit bar's raw row
    after = ed["M15"][tr["fi"] + 1]
    assert f"{after[0]:%Y-%m-%d %H:%M} " in text                                          # rows between the fill and the exit are there
    assert f"Exit {tr['t_out']:%Y-%m-%d %H:%M} UTC" in text and f"time, R {tr['r']:+.3f}" in text and f"price {tr['exit']:.2f}" in text
    # the same trade is not printed when the draw takes zero of them
    assert S.spot_lines(data, {"STUDY": sides, "USED": sides}, n=0, trades=[("STUDY", tr)]) == []
    # repeatable, and the fill-only version is untouched (no exit line)
    assert text == "\n".join(S.spot_lines(data, {"STUDY": sides, "USED": sides}, n=1, seed=7, trades=[("STUDY", tr)]))
    assert "Exit " not in "\n".join(S.spot_lines(data, {"STUDY": sides, "USED": sides}, n=1, seed=7))


def test_spot_lines_trades_draw_uses_seed_7_sample(atr20):
    ed, times, trades, sides = work_one_trade()
    pool = [("STUDY", trades[0]), ("USED", trades[0])]
    data, sd = {"STUDY": ed, "USED": ed}, {"STUDY": sides, "USED": sides}
    got = [ln for ln in S.spot_lines(data, sd, n=1, seed=7, trades=pool) if ln.startswith("Fill ")]
    want = random.Random(7).sample(pool, 1)
    assert len(got) == 1 and f"({S.W.TITLE[want[0][0]]})" in got[0]
    assert len([ln for ln in S.spot_lines(data, sd, n=5, seed=7, trades=pool) if ln.startswith("Fill ")]) == 2     # never more than there are


def test_stop_note_and_spread_label_per_side(atr20):
    ed, times, trades, sides = work_one_trade()
    buy = "\n".join(S.spot_lines({"STUDY": ed, "USED": ed}, {"STUDY": sides, "USED": sides}, n=1, seed=7))
    assert "stop is the 50% line less 0.05 ATR" in buy and "plus 0.05 ATR" not in buy
    assert "0.02% of price, in dollars, round trip" in buy and "flat dollars" not in buy
    ed, times, trades, sides = work_one_trade("short")
    sell = "\n".join(S.spot_lines({"STUDY": ed, "USED": ed}, {"STUDY": sides, "USED": sides}, n=1, seed=7))
    assert "stop is the 50% line plus 0.05 ATR" in sell and "less 0.05 ATR" not in sell
    assert "0.02% of price, in dollars, round trip" in sell


# ── final fix pass: the sealed years, the report's own figures, the counts' wiring ─

def write_bars(path, bars):
    with open(path, "w") as fh:
        fh.write("time_utc,o,h,l,c\n" + "".join(f"{t.isoformat()},{o},{h},{lo},{c}\n" for t, o, h, lo, c in bars))


def test_loaders_refuse_the_sealed_years(tmp_path, monkeypatch):
    """Spec 2.3: this runner's loader refuses a row dated 2014-01-01 to 2021-04-26, shown on a planted row in each file."""
    rows = {"STUDY": [(datetime(2006, 5, 5, 20, 0, tzinfo=UTC), 10, 11, 9, 10), (datetime(2006, 5, 8, 20, 0, tzinfo=UTC), 12, 13, 11, 12)],
            "USED": [(datetime(2022, 6, 6, 22, 0, tzinfo=UTC), 10, 11, 9, 10), (datetime(2022, 6, 7, 22, 0, tzinfo=UTC), 11, 12, 10, 11)]}
    files = {(era, tf): f"{era}_{tf}.csv" for era in rows for tf in ("D", "H4", "H1", "M15")}
    monkeypatch.setattr(W, "BARS", files)

    def write_all(plant=None):
        for (era, tf), name in files.items():
            extra = [(datetime(2014, 3, 3, 22, 0, tzinfo=UTC), 1300, 1301, 1299, 1300)] if (era, tf) == plant else []
            write_bars(tmp_path / name, sorted(rows[era] + extra))
    write_all()
    got = S.load_bars(str(tmp_path))                                   # positive control: a clean load goes through
    assert [b[0] for b in got["STUDY"]["M15"]] == [r[0] for r in rows["STUDY"]] and len(got["USED"]["H1"]) == 2
    for plant in files:
        write_all(plant)
        with pytest.raises(SystemExit, match="sealed"):
            S.load_bars(str(tmp_path))


def test_random_entries_skip_the_other_side_inside_the_window(atr20, monkeypatch):
    """The side flips down at hour 40 and back up at hour 60, inside the 120-hour window: entries while it is down are left out."""
    ed, times = scenario({(30, 1): (1095.0, 1096.0, 1050.0, 1060.0)}, n=300)
    (tr,), _ = S.run(ed, H1, RATES, UP)
    assert tr["fi"] == 121
    seen = spy_manage(monkeypatch)
    S.add_random([tr], ed, H1, RATES, [(EARLY, 1), (times[40], -1), (times[60], 1)], n=10 ** 6)
    # an entry at bar i is taken at its close, q_times[i] + 15 minutes: own side before hour 40 starts, and from hour 60 on
    assert sorted(seen) == list(range(122, 4 * 40 - 1)) + list(range(4 * 60 - 1, 150 * 4 + 4))
    seen.clear()
    S.add_random([dict(tr)], ed, H1, RATES, UP, n=10 ** 6)                 # positive control: unflipped, the whole window
    assert sorted(seen) == list(range(122, 150 * 4 + 4))


def planted_report(monkeypatch):
    """Two made-up spans of 11 blocks of 200 hours. In each block the price is 1000 + the hour in the block (o = h = l = c within an
    hour); a buy fills on the last quarter of hour 9 and the side is the buy side only through hour 10's closes, so its random
    entries are the four closes of hour 10, each 1010, held 30 hours to the close of hour 40 at 1040. The overnight charge is
    set to nothing so the result is by hand: (30 - 0.0002 x 1010) / 10 = +2.9798R every entry."""
    monkeypatch.setattr(F, "financing", lambda *a, **k: 0.0)
    starts = {"STUDY": datetime(2008, 1, 7, tzinfo=UTC), "USED": datetime(2023, 3, 6, tzinfo=UTC)}
    days = {"STUDY": [daily(2008, 100.0, 105.0, 99.0, 104.0, 1), daily(2008, 104.0, 112.0, 101.0, 110.0, 2), daily(2008, 110.0, 130.0, 108.0, 120.0, 3)],
            "USED": [daily(2023, 200.0, 201.0, 195.0, 190.0, 1), daily(2023, 190.0, 200.0, 180.0, 160.0, 2)]}
    data, sides, h1 = {}, {}, {}
    for era, s0 in starts.items():
        q = [(s0 + h * HOUR + j * Q, *(1000.0 + h % 200,) * 4) for h in range(11 * 200) for j in range(4)]
        data[era] = dict(era_of(q), D=days[era])
        sides[era] = [(EARLY, -1)] + [x for b in range(11) for x in ((s0 + (200 * b + 10) * HOUR, 1), (s0 + (200 * b + 11) * HOUR + Q, -1))]
        r = 3.0 if era == "STUDY" else 1.0
        h1[era] = [{"order_t": s0 + (200 * b + 5) * HOUR, "t_in": s0 + (200 * b + 9) * HOUR + 3 * Q, "t_out": s0 + (200 * b + 19) * HOUR,
                    "fi": 4 * (200 * b + 9) + 3, "side": "long", "entry": 1009.0, "target": 1509.0, "risk": 10.0, "spread": 0.2018,
                    "fin": 0.0, "gross": r * 10 + 0.2018, "r": r, "how": "time"} for b in range(11)]
    d = lambda era, h: starts[era] + h * HOUR  # noqa: E731
    h4 = {"STUDY": [dict(t_in=d("STUDY", 8), t_out=d("STUDY", 300), side="long", r=0.5),         # holds the fills at hours 9 and 209
                    dict(t_in=d("STUDY", 400), t_out=d("STUDY", 420), side="short", r=-1.0)],    # holds the fill at 409, the other side
          "USED": [dict(t_in=d("USED", 1000), t_out=d("USED", 1020), side="long", r=2.0)]}      # holds the fill at 1009
    h4_against = {"STUDY": [dict(t_in=d("STUDY", 0), t_out=d("STUDY", 2200), side="long", r=5.0)], "USED": []}

    def run(ed, ch, rates, sides_, spread=None, against=False, mode="full"):
        era = "STUDY" if ed is data["STUDY"] else "USED"
        src = {("H1", False): h1, ("H1", True): {"STUDY": [], "USED": []}, ("H4", False): h4, ("H4", True): h4_against}[ch.tf, against]
        return [dict(t) for t in src[era]], Counter()
    monkeypatch.setattr(S, "run", run)
    return data, sides


def test_report_figures_on_planted_trades(monkeypatch):
    """Random entries, by year, overlap and by month, each figure worked by hand from the planted input."""
    data, sides = planted_report(monkeypatch)
    lines = S.report_lines(data, RATES, sides, 0.13, ["head"], random_n=200)
    diff = [3.0 - 2.9798] * 11 + [1.0 - 2.9798] * 11
    lo, hi = F.bootstrap_lower_bound(diff, conf=0.95, iters=20000, seed=7), F.bootstrap_upper_bound(diff, conf=0.95, iters=20000, seed=7)
    assert ("- Random entries on the same side in the next 120 hours of trading (200 a trade): average +2.980R; "
            f"the pullback minus random -0.980R (90% range {lo:+.3f} to {hi:+.3f}R, 22 trades)") in lines
    # 2008: (120 - 100) / 100 = +20%, ranges 6/104, 11/110, 22/120 -> 10.00%; 2023: (160 - 200) / 200 = -20%, (3.158 + 12.5) / 2 = 7.83%
    assert ("- By year: 2008 +3.00R (11), gold +20.0%, median daily range 10.00% of price; "
            "2023 +1.00R (11), gold -20.0%, median daily range 7.83% of price") in lines
    assert "- Overlap: 3 of 22 1-hour trades were filled while a same-side GPF-4 Way 1 trade was open (14%)" in lines
    i = lines.index("- Both tools by month (1-hour, 4-hour, together; trades and total R):")
    assert lines[i + 1:i + 7] == [
        "  2008-01: 1-hour 3 (+9.00R); 4-hour 2 (-0.50R); together 5 (+8.50R)",     # fills 7, 15, 24 Jan; 4-hour 7 and 23 Jan
        "  2008-02: 1-hour 4 (+12.00R); 4-hour 0 (+0.00R); together 4 (+12.00R)",   # 1, 9, 18, 26 Feb
        "  2008-03: 1-hour 4 (+12.00R); 4-hour 0 (+0.00R); together 4 (+12.00R)",   # 5, 14, 22, 30 Mar
        "  2023-03: 1-hour 4 (+4.00R); 4-hour 0 (+0.00R); together 4 (+4.00R)",     # 6, 14, 23, 31 Mar
        "  2023-04: 1-hour 3 (+3.00R); 4-hour 1 (+2.00R); together 4 (+5.00R)",     # 8, 17, 25 Apr; 4-hour 16 Apr
        "  2023-05: 1-hour 4 (+4.00R); 4-hour 0 (+0.00R); together 4 (+4.00R)"]     # 3, 12, 20, 28 May
    assert lines[i + 7].startswith("- Counts ")
    assert "- Against the trend instead: 0 trades" in lines


def test_count_lines_median_leg_and_overlap_on_planted_setups(monkeypatch):
    """Three 1-hour setups with legs 100, 200, 300 and ATRs 10, 40, 50: the median leg is $200 and the median of the ratios
    (10, 5, 6) is 6.0, not one setup's ATR (200 / 10 = 20, 200 / 40 = 5, 200 / 50 = 4). One 4-hour window holds two of them."""
    d = lambda h: T0 + timedelta(hours=h)  # noqa: E731
    h1 = [{"side": "long", "order_t": d(10), "touch_deadline": d(40), "A": 900.0, "B0": 1000.0, "atr": 10.0},
          {"side": "long", "order_t": d(20), "touch_deadline": d(50), "A": 900.0, "B0": 1100.0, "atr": 40.0},
          {"side": "long", "order_t": d(300), "touch_deadline": d(330), "A": 900.0, "B0": 1200.0, "atr": 50.0}]
    h4 = [{"side": "long", "order_t": d(5), "touch_deadline": d(125)}]
    monkeypatch.setattr(S, "trend_setups", lambda ed, ch, sides: [dict(s) for s in (h1 if ch.tf == "H1" else h4)])
    monkeypatch.setattr(S, "run", fixed_run(10, 10))
    ed = era_of(walk(96, 1))
    lines = S.count_lines({"STUDY": ed, "USED": ed}, {"STUDY": UP, "USED": UP})
    assert lines.count("  median leg $200.00, 6.0 daily ranges (over 3 setups)") == 2
    assert lines.count("  1-hour setups inside a 4-hour setup's window on the same side: 2 of 3") == 2


def test_least_mode_below_one_to_three_holds_the_slot_30_one_hour_bars(monkeypatch):
    """A setup dropped by the 1:3 rule in least mode holds the slot to the close of the 30th 1-hour bar after the touch's bar:
    the touch is in the hour from T0, so the slot is free from T0 + 31 hours, not the 4-hour chart's T0 + 34 hours."""
    Z = 3666.0 - 0.382 * 66.0
    first = [(Z + 10, Z + 11, Z - 1, Z - 1)]
    for later, busy, below in (((30, 31), 1, 2), ((30,), 1, 1), ((31,), 0, 2), ((33,), 0, 2)):
        run = planted(first, monkeypatch, A=3600.0, B=3666.0, atr=100.0, tail=3641.0, later=later)
        _, cnt = run(mode="least")
        assert (cnt["busy"], cnt["below 1:3"]) == (busy, below), later
