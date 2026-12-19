"""
test_gold_pullback_rule.py — gold_pullback_rule.py, the frozen live copy of GPF-4's Way 1
(GW-1 Task 1; docs/specs/gold_watcher_spec.md §2.1-2.2, pullback_record_spec.md §2.1-2.2 and 2.7).

1. On the pinned archive files the copy gives GPF-4's own Way 1 trades (316), trade for trade, replayed the
   way the 15-minute job will run it: the last 4,999 finished candles of each timeframe, stepping forward.
   The same replay over all the data gives the same rows (the window start never changes a setup).
2. On made-up prices with buys, sells and gaps the copy gives GPF-4's trades and counts.
3. Hand-made setups, every level worked out here by hand: a buy and a sell; fill, stop, target, time exit;
   gaps; no pullback in time; left without a pullback; below 1:3; opened through the stop; the side changing.

GPF-4's runner is imported here only, to compute the reference. The live module never imports a study.
"""
import bisect
import os
import random
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

import gold_pullback_rule as R
from _paths import ROOT, use_studies

UTC, NY = timezone.utc, ZoneInfo("America/New_York")
Q, H1, H4 = timedelta(minutes=15), timedelta(hours=1), timedelta(hours=4)
EARLIEST, FAR = datetime(1900, 1, 1, tzinfo=UTC), datetime(2100, 1, 1, tzinfo=UTC)
WINDOW = 4999                                   # finished candles per timeframe, as oanda_feed serves them
ARCHIVE = os.path.expanduser("~/intel_study_archives")
RATE = 5.0                                      # the Fed rate in the hand-made and made-up cases, % a year


def studies():
    """GPF-4's frozen runner (tests only)."""
    use_studies()
    import gold_fib_with_trend_study as G
    return G


# ── candles ──────────────────────────────────────────────────────────────────

def session_day(t):
    return (t.astimezone(NY) + timedelta(hours=7)).date()


def session_open(day):
    """17:00 New York the evening before `day`, in UTC."""
    return datetime.combine(day - timedelta(days=1), time(17), NY).astimezone(UTC)


def m15_times(first):
    """Open times of 15-minute candles, Monday to Friday sessions only, from the session of `first`."""
    d = first
    while True:
        if d.weekday() < 5:
            s = session_open(d)
            for k in range(96):
                yield s + k * Q
        d += timedelta(days=1)


def aggregate(q, key):
    groups = {}
    for b in q:
        groups.setdefault(key(b[0]), []).append(b)
    return [(g[0][0], g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4]) for g in (groups[k] for k in sorted(groups))]


def h4_key(t):
    s = session_open(session_day(t))
    return s + ((t - s) // H4) * H4


def frames(q):
    """{timeframe: [(t, o, h, l, c)]} from 15-minute rows, on the 17:00 New York clock."""
    return {"M15": q, "H1": aggregate(q, lambda t: t.replace(minute=0)), "H4": aggregate(q, h4_key), "D": aggregate(q, session_day)}


def to_bars(fr):
    return {tf: {"t": [b[0] for b in rows], "O": [b[1] for b in rows], "H": [b[2] for b in rows],
                 "L": [b[3] for b in rows], "C": [b[4] for b in rows]} for tf, rows in fr.items()}


def run(bars, side="long", side_at=None, start=EARLIEST, end=FAR):
    return R.replay(bars, side_at or (lambda t: side), lambda t: RATE, start, end)


def finished(r):
    return r["outcome"] != "open" and not (r["outcome"] == "filled" and r["exit_how"] == "open")


def done(rows):
    return sorted((r for r in rows if r["outcome"] == "filled" and r["exit_how"] != "open"), key=lambda r: r["order_t"])


ENDING = ("outcome", "B", "entry", "stop", "target", "fill_t", "fill_px", "exit_how", "exit_t", "exit_px", "gross_r", "cost_r", "r")
ORDER = ("key", "side", "A", "B0", "atr", "entry0", "stop0", "target0", "order_t")


def row_of(r):
    return tuple(r[k] for k in ORDER + ENDING)


def gpf4_trade(t):
    """A GPF-4 trade in real prices (GPF-4 keeps a sell's prices negated)."""
    sgn = 1 if t["side"] == "long" else -1
    return (t["side"], t["order_t"], t["t_in"], sgn * t["entry"], sgn * t["stop"], sgn * t["target"], t["t_out"], sgn * t["exit"], t["how"], t["r"])


def my_trade(r):
    return (r["side"], r["order_t"], r["fill_t"], r["fill_px"], r["stop"], r["target"], r["exit_t"], r["exit_px"], r["exit_detail"], r["r"])


def mismatches(mine, ref, tol=1e-9):
    """Pairs (mine, GPF-4's) that differ: times and kinds exactly, prices and R to tol."""
    bad = []
    for a, b in zip(mine, ref):
        for x, y in zip(a, b):
            if isinstance(x, float) and isinstance(y, float):
                if abs(x - y) > tol:
                    bad.append((a, b))
                    break
            elif x != y:
                bad.append((a, b))
                break
    return bad + [("count", len(mine), len(ref))] * (len(mine) != len(ref))


# ── the 15-minute job, played forward ────────────────────────────────────────

DUR = {"H4": H4, "H1": H1, "M15": Q}


def window_at(bars, sess_days, now, n=WINDOW):
    """The last n candles of each timeframe finished by `now` (a daily candle is finished when its session is over)."""
    out = {}
    for tf, cols in bars.items():
        k = bisect.bisect_left(sess_days, session_day(now)) if tf == "D" else bisect.bisect_right(cols["t"], now - DUR[tf])
        out[tf] = {c: v[max(0, k - n):k] for c, v in cols.items()}
    return out


def play_job(bars, side_at, rate_at, runs, n=WINDOW):
    """Each run: the window at that moment; ask for every setup from the oldest unfinished row (or the last run);
    record new keys, follow unfinished ones, and never let a finished row change. Returns (rows, problems)."""
    sess_days = [session_day(t) for t in bars["D"]["t"]]
    rec, problems, prev = {}, [], None
    for now in runs:
        win = window_at(bars, sess_days, now, n)
        if not win["M15"]["t"]:
            continue
        unfinished = [r["order_t"] for r in rec.values() if not finished(r)]
        start = min(unfinished + [prev]) if prev is not None else EARLIEST
        seen = set()
        for r in R.replay(win, side_at, rate_at, start, now + Q):
            seen.add(r["key"])
            old = rec.get(r["key"])
            if old is not None and finished(old):
                if row_of(old) != row_of(r):
                    problems.append(("a finished row changed", now, r["key"]))
                continue
            rec[r["key"]] = r
        problems += [("an unfinished row vanished", now, k) for k, r in rec.items() if not finished(r) and k not in seen]
        prev = now
    return rec, problems


def run_times(bars, full_rows):
    """15-minute run times (candle closes): each session's last close, and the closes around every moment at which a
    row of the full replay starts, fills or ends (the run that first sees it, and the one before). Every 15-minute
    close was also played once, outside the suite (task report, GW-1 Task 1)."""
    q = bars["M15"]["t"]
    last = {}
    for t in q:
        last[session_day(t)] = t + Q
    times = set(last.values())
    for r in full_rows:
        times.add(r["order_t"])
        for t in (r["fill_t"], r["decided_t"]):
            if t is not None:
                k = bisect.bisect_left(q, t)
                times.update(q[j] + Q for j in (k - 1, k) if 0 <= j < len(q))
    return sorted(times)


# ── 1. the pinned archive: GPF-4's own Way 1 ─────────────────────────────────

@pytest.fixture(scope="module")
def archive():
    if not os.path.isdir(ARCHIVE):
        pytest.skip("~/intel_study_archives is not on this machine (the pinned GPF-4 files)")
    G = studies()
    missing = [f for f in G.DATA_FILES if not os.path.exists(os.path.join(ARCHIVE, f))]
    if missing:
        pytest.skip(f"{len(missing)} pinned GPF-4 file(s) not on this machine, e.g. {missing[0]}")
    assert G.data_now(ARCHIVE) == G.DATA_SHA, "the archive files differ from the ones GPF-4 froze"
    data, rates, sides = G.load_bars(ARCHIVE), G.load_rates(ARCHIVE), G.load_sides(ARCHIVE)
    names = {1: "long", -1: "short", 0: None}
    out = {}
    for era in G.ERAS:
        ref, cnt = G.run_way(data[era], 1, rates, sides[era])
        side_at = (lambda s: lambda t: names[G.side_at(s, t)])(sides[era])
        rate_at = lambda t: G.F.rate_on(rates, t.astimezone(NY).date())
        bars = to_bars(data[era])
        full = R.replay(bars, side_at, rate_at, EARLIEST, FAR)
        out[era] = SimpleNamespace(ref=ref, cnt=cnt, bars=bars, side_at=side_at, rate_at=rate_at, full=full)
    return out


@pytest.fixture(scope="module")
def played(archive):
    return {era: play_job(a.bars, a.side_at, a.rate_at, run_times(a.bars, a.full)) for era, a in archive.items()}


def test_full_replay_equals_gpf4_way1(archive):
    total = 0
    for era, a in archive.items():
        mine, ref = [my_trade(r) for r in done(a.full)], [gpf4_trade(t) for t in a.ref]
        assert not mismatches(mine, ref), era
        total += len(ref)
    assert total == 316


def test_equals_gpf4_way1_trade_for_trade(archive, played):
    """The 316 trades, replayed in windows of 4,999 finished candles per timeframe stepping forward like the job."""
    total = 0
    for era, a in archive.items():
        rows, problems = played[era]
        assert not problems, problems[:5]
        mine, ref = [my_trade(r) for r in done(rows.values())], [gpf4_trade(t) for t in a.ref]
        assert not mismatches(mine, ref), era
        total += len(mine)
    assert total == 316


def test_window_start_never_changes_a_setup(archive, played):
    """Every row the job would write (all outcomes, not only trades) is the full replay's row."""
    for era, a in archive.items():
        rows, _ = played[era]
        assert sorted(row_of(r) for r in rows.values()) == sorted(row_of(r) for r in a.full), era


def test_counts_match_gpf4(archive):
    names = {"no pullback in time": "no pullback in time", "left without a pullback": "left without a pullback",
             "below 1:3": "below 1:3", "opened through stop": "gap through the stop", "side changed": "cancelled, side changed",
             "cancelled": "cancelled, side changed", "filled": "entered"}
    for era, a in archive.items():
        mine = Counter(names.get(r["outcome"], r["outcome"]) for r in a.full)
        assert all(mine[k] == a.cnt[k] for k in set(names.values())), (era, mine, a.cnt)
        assert sum(r["outcome"] == "filled" and r["exit_how"] == "open" for r in a.full) == a.cnt["still open when the data ends"]


# ── 2. made-up prices: buys, sells and gaps ──────────────────────────────────

def made_up(seed, drift, sessions=150, gap=0.01):
    """A random walk, Monday to Friday sessions from January to August 2007 (winter and summer time), busy and calm
    days in turn (calm days give time exits), with an occasional gap between candles."""
    rng, times, out, c, vol = random.Random(seed), m15_times(date(2007, 1, 8)), [], 1000.0, 0.8
    for i in range(sessions * 96):
        if i % 96 == 0:
            vol = rng.choice((0.8, 0.2))
        o = c + (rng.gauss(0, 6) if rng.random() < gap else 0.0)
        c = o + drift + rng.gauss(0, vol)
        out.append((next(times), o, max(o, c) + abs(rng.gauss(0, vol / 2)), min(o, c) - abs(rng.gauss(0, vol / 2)), c))
    return frames(out)


def made_up_sides(fr):
    """GPF-4-style switches at 17:00 New York every 7 sessions: up, down, unknown, in turn."""
    days = sorted({session_day(b[0]) for b in fr["D"]})
    return [(session_open(d), (1, -1, 0)[k % 3]) for k, d in enumerate(days[::7])]


@pytest.fixture(scope="module")
def made_up_runs():
    G = studies()
    names = {1: "long", -1: "short", 0: None}
    rates = [(date(2000, 1, 1), RATE)]
    out = []
    for seed, drift in ((11, 0.02), (12, -0.02), (13, 0.0), (14, 0.01), (15, -0.01)):
        fr = made_up(seed, drift)
        sides = made_up_sides(fr)
        ref, cnt = G.run_way(fr, 1, rates, sides)
        side_at = (lambda s: lambda t: names[G.side_at(s, t)])(sides)
        mine = R.replay(to_bars(fr), side_at, lambda t: RATE, EARLIEST, FAR)
        out.append(SimpleNamespace(fr=fr, ref=ref, cnt=cnt, mine=mine, side_at=side_at))
    return out


def test_made_up_prices_equal_gpf4_with_buys_sells_and_gaps(made_up_runs):
    seen = Counter()
    for m in made_up_runs:
        assert not mismatches([my_trade(r) for r in done(m.mine)], [gpf4_trade(t) for t in m.ref])
        seen.update(t["side"] for t in m.ref)
        seen.update(t["how"] for t in m.ref)
        seen.update(k for k in ("gap through the stop", "below 1:3", "left without a pullback", "no pullback in time",
                                "cancelled, side changed") if m.cnt[k])
    # the edges the archive's 316 trades never hit are exercised here
    assert all(seen[k] for k in ("long", "short", "stop", "stop_gap", "target", "time", "gap through the stop", "below 1:3",
                                 "left without a pullback", "no pullback in time", "cancelled, side changed")), seen


def test_made_up_prices_in_short_windows_change_nothing(made_up_runs):
    """The job played forward with windows of 1,500 candles, far tighter than the live 4,999."""
    for m in made_up_runs[:2]:
        bars = to_bars(m.fr)
        rows, problems = play_job(bars, m.side_at, lambda t: RATE, run_times(bars, m.mine), n=1500)
        assert not problems, problems[:5]
        assert sorted(row_of(r) for r in rows.values()) == sorted(row_of(r) for r in m.mine)


def test_the_window_check_can_fail(made_up_runs):
    """Positive control: a window of 600 candles (about 6 days) is shorter than an order's wait plus its hold, and the
    played job then loses rows. So the window tests above are able to fail."""
    m = made_up_runs[0]
    bars = to_bars(m.fr)
    rows, problems = play_job(bars, m.side_at, lambda t: RATE, run_times(bars, m.mine), n=600)
    assert any(p[0] == "an unfinished row vanished" for p in problems)
    assert sorted(row_of(r) for r in rows.values()) != sorted(row_of(r) for r in m.mine)


# ── 3. hand-made setups, levels worked out by hand ───────────────────────────

FIRST = date(2007, 1, 8)            # a Monday in winter time: every session opens at 22:00 UTC
WARM = [(1000 + n, 1004 + n, 997 + n, 1001 + n) for n in range(96)]           # (o, h, l, c): 16 rising sessions, no swing
SHAPE = [(1096, 1100, 1095, 1098), (1098, 1100, 1095, 1096),                  # equal highs: no swing high
         (1096, 1097, 1090, 1091), (1091, 1092, 1086, 1087), (1087, 1088, 1082, 1083), (1083, 1084, 1078, 1080),
         (1080, 1081, 1075, 1078),                                            # swing low 1075: A
         (1078, 1084, 1077, 1083), (1083, 1089, 1082, 1088), (1088, 1094, 1087, 1093), (1093, 1099, 1092, 1098),
         (1098, 1106, 1097, 1104),                                            # swing high 1106
         (1104, 1105, 1099, 1100), (1100, 1101, 1095, 1096), (1096, 1097, 1092, 1093), (1093, 1095, 1090, 1094),
         (1094, 1099, 1093, 1098), (1098, 1103, 1097, 1102), (1102, 1105, 1101, 1104),
         (1104, 1110, 1103, 1108)]                                            # closes above 1106: the break, top 1110
BREAK_I = len(WARM) + len(SHAPE) - 1


def expand(o, h, l, c):
    """16 15-minute rows (o, h, l, c) making one 4-hour candle: o down to l, up to h, down to c."""
    pts = ([o] + [o + (l - o) * k / 5 for k in range(1, 5)] + [l] + [l + (h - l) * k / 6 for k in range(1, 6)] + [h]
           + [h + (c - h) * k / 5 for k in range(1, 5)] + [c])
    return [(a, max(a, b), min(a, b), b) for a, b in zip(pts, pts[1:])]


def hand_levels(A, B, atr, side="long"):
    """GPF-1 §3.3 by hand: order line at 38.2%, stop 0.05 ATR beyond 50%, target 0.02 ATR before -0.27."""
    if side == "long":
        s = B - A
        return {"Z": B - 0.382 * s, "stop": B - 0.5 * s - 0.05 * atr, "target": B + 0.27 * s - 0.02 * atr}
    s = A - B
    return {"Z": B + 0.382 * s, "stop": B + 0.5 * s + 0.05 * atr, "target": B - 0.27 * s + 0.02 * atr}


def hand_atr(d_rows, day, n=14):
    """The mean true range of the n sessions completed before `day`."""
    before = [r for r in d_rows if session_day(r[0]) < day]
    trs = [max(h - l, abs(h - pc), abs(l - pc)) for (_, _, h, l, _), (_, _, _, _, pc) in zip(before[1:], before)]
    return sum(trs[-n:]) / n


def nights(t_in, t_out):
    """Financing nights by hand: each weekday 17:00 New York strictly inside the hold; Wednesday's counts 3."""
    n, day = 0, t_in.astimezone(NY).date()
    while (roll := datetime.combine(day, time(17), NY)) < t_out:
        if roll > t_in and roll.weekday() < 5:
            n += 3 if roll.weekday() == 2 else 1
        day += timedelta(days=1)
    return n


def hand_r(side, entry, exit_px, risk, t_in, t_out):
    gross = exit_px - entry if side == "long" else entry - exit_px
    fin = abs(entry) * ((RATE + 2.5) if side == "long" else 2.5) / 100 / 365 * nights(t_in, t_out)
    return (gross - 0.0002 * abs(entry) - fin) / risk


def base(f=1.0):
    """The 15-minute rows up to the order time, scaled by f around 1000, and the buy's numbers by hand."""
    px = lambda v: 1000 + f * (v - 1000)
    times = m15_times(FIRST)
    q = [(next(times), *bar) for o, h, l, c in WARM + SHAPE for bar in expand(px(o), px(h), px(l), px(c))]
    order_t = q[-1][0] + Q
    atr = hand_atr(frames(q)["D"], session_day(order_t))
    x = {"A": px(1075), "B0": px(1110), "atr": atr, "order_t": order_t, **hand_levels(px(1075), px(1110), atr)}
    x.update(u=x["B0"] - x["Z"], d=x["Z"] - x["stop"])
    return q, times, x


def scenario(tail, f=1.0, sell=False):
    """(bars, frames, x, tail times): the hand-made setup, then tail(x)'s 15-minute rows after the order time,
    written for a buy. A sell is the same picture turned upside down around 1000; x then holds the sell's numbers."""
    q, times, x = base(f)
    rows = tail(x)
    tt = [next(times) for _ in rows]
    q = q + [(t, *r) for t, r in zip(tt, rows)]
    if sell:
        q = [(t, 2000 - o, 2000 - l, 2000 - h, 2000 - c) for t, o, h, l, c in q]
        fr = frames(q)
        atr = hand_atr(fr["D"], session_day(x["order_t"]))
        A, B0 = 2000 - x["A"], 2000 - x["B0"]
        x = {"A": A, "B0": B0, "atr": atr, "order_t": x["order_t"], **hand_levels(A, B0, atr, "short")}
    fr = frames(q)
    return to_bars(fr), fr, x, tt


# Tail rows, in buy terms (u: top to order line; d: order line to stop)
def above(x, n=1):
    """Between the order line and the top: no touch, no new top."""
    return [(x["B0"] - 0.3 * x["u"], x["B0"] - 0.1 * x["u"], x["B0"] - 0.5 * x["u"], x["B0"] - 0.3 * x["u"])] * n


def touch(x):
    """Opens above the order line and trades 0.3 of the way down to the stop."""
    return (x["Z"] + 0.3 * x["u"], x["Z"] + 0.4 * x["u"], x["Z"] - 0.3 * x["d"], x["Z"] + 0.1 * x["u"])


def drift(x, n):
    """Holding: between the stop and the target."""
    return [(x["Z"] + 0.1 * x["u"], x["Z"] + 0.2 * x["u"], x["Z"] - 0.1 * x["d"], x["Z"] + 0.1 * x["u"])] * n


def to_target(x):
    return (x["Z"] + 0.2 * x["u"], x["target"] + 0.1 * x["u"], x["Z"] + 0.1 * x["u"], x["target"] - 0.1 * x["u"])


def to_stop(x):
    return (x["Z"] + 0.1 * x["u"], x["Z"] + 0.2 * x["u"], x["stop"] - 0.2 * x["d"], x["stop"] - 0.1 * x["d"])


def key_of(x, side="long"):
    return f"{x['order_t']:%Y-%m-%dT%H:%MZ} {side}"


def the(rows, x, side="long"):
    got = [r for r in rows if r["key"] == key_of(x, side)]
    assert len(got) == 1, [r["key"] for r in rows]
    return got[0]


def test_rule_id():
    assert R.RULE_ID == "GOLD_PULLBACK_TREND_v1"


def test_the_hand_made_setup_is_seen_with_its_levels():
    bars, fr, x, tt = scenario(lambda x: above(x, 2))
    assert x["order_t"] == fr["H4"][BREAK_I][0] + H4 == datetime(2007, 2, 2, 6, tzinfo=UTC)
    rows = run(bars)
    assert [r["key"] for r in rows] == ["2007-02-02T06:00Z long"]
    r = rows[0]
    assert (r["side"], r["order_t"], r["outcome"], r["A"], r["B0"]) == ("long", x["order_t"], "open", 1075, 1110)
    assert r["atr"] == pytest.approx(x["atr"], abs=1e-9) and x["atr"] == pytest.approx(200 / 14)
    for mine, hand in (("entry0", "Z"), ("stop0", "stop"), ("target0", "target"), ("entry", "Z"), ("stop", "stop"), ("target", "target")):
        assert r[mine] == pytest.approx(x[hand], abs=1e-9), mine
    assert r["B"] == 1110 and r["fill_t"] is None and r["cancel_by"] is None


@pytest.mark.parametrize("sell", [False, True])
def test_fill_then_target(sell):
    bars, fr, x, tt = scenario(lambda x: above(x, 2) + [touch(x)] + drift(x, 2) + [to_target(x)], sell=sell)
    side = "short" if sell else "long"
    r = the(run(bars, side), x, side)
    assert (r["outcome"], r["exit_how"], r["exit_detail"]) == ("filled", "target", "target")
    assert (r["fill_t"], r["exit_t"]) == (tt[2], tt[5] + Q)
    assert r["fill_px"] == pytest.approx(x["Z"], abs=1e-9) and r["exit_px"] == pytest.approx(x["target"], abs=1e-9)
    assert r["stop"] == pytest.approx(x["stop"], abs=1e-9) and r["B"] == pytest.approx(x["B0"], abs=1e-9)
    risk = abs(x["Z"] - x["stop"])
    assert r["r"] == pytest.approx(hand_r(side, x["Z"], x["target"], risk, tt[2], tt[5] + Q), abs=1e-9)
    assert r["r"] == pytest.approx(r["gross_r"] - r["cost_r"], abs=1e-12) and r["r"] > 3


@pytest.mark.parametrize("sell", [False, True])
def test_touch_on_the_first_candle_then_stop(sell):
    bars, fr, x, tt = scenario(lambda x: [touch(x), to_stop(x)], sell=sell)
    side = "short" if sell else "long"
    r = the(run(bars, side), x, side)
    assert (r["outcome"], r["exit_how"], r["fill_t"], r["exit_t"]) == ("filled", "stop", tt[0], tt[1] + Q)
    assert r["exit_px"] == pytest.approx(x["stop"], abs=1e-9)
    risk = abs(x["Z"] - x["stop"])
    assert r["r"] == pytest.approx(hand_r(side, x["Z"], x["stop"], risk, tt[0], tt[1] + Q), abs=1e-9) and r["r"] < -1


@pytest.mark.parametrize("sell", [False, True])
def test_gap_through_the_stop_exits_at_the_open(sell):
    def tail(x):
        return [touch(x), (x["stop"] - 0.5 * x["d"], x["stop"] - 0.4 * x["d"], x["stop"] - 0.6 * x["d"], x["stop"] - 0.5 * x["d"])]
    bars, fr, x, tt = scenario(tail, sell=sell)
    side = "short" if sell else "long"
    r = the(run(bars, side), x, side)
    gap_open = fr["M15"][bisect.bisect_left([b[0] for b in fr["M15"]], tt[1])][1]
    assert (r["exit_how"], r["exit_detail"], r["exit_t"]) == ("stop", "stop_gap", tt[1] + Q)
    assert r["exit_px"] == gap_open and (r["exit_px"] < r["stop"] if side == "long" else r["exit_px"] > r["stop"])


@pytest.mark.parametrize("sell", [False, True])
def test_time_exit_at_the_close_of_the_120th_hour(sell):
    bars, fr, x, tt = scenario(lambda x: [touch(x)] + drift(x, 600), sell=sell)
    side = "short" if sell else "long"
    r = the(run(bars, side), x, side)
    h1 = [b[0] for b in fr["H1"]]
    end = h1[h1.index(tt[0].replace(minute=0)) + 120] + H1
    q = {b[0]: b for b in fr["M15"]}
    assert (r["outcome"], r["exit_how"], r["exit_t"]) == ("filled", "time", end)
    assert r["exit_px"] == q[end - Q][4]
    assert nights(tt[0], end) >= 5          # the hold crosses a weekend and a Wednesday
    risk = abs(x["Z"] - x["stop"])
    assert r["r"] == pytest.approx(hand_r(side, x["Z"], r["exit_px"], risk, tt[0], end), abs=1e-9)


def test_gap_fill_takes_the_open_and_the_target_on_the_same_candle():
    bars, fr, x, tt = scenario(lambda x: above(x) + [(x["Z"] - 0.2 * x["d"], x["target"] + 0.1 * x["u"], x["Z"] - 0.3 * x["d"], x["target"] - 0.1 * x["u"])])
    r = the(run(bars), x)
    entry = x["Z"] - 0.2 * x["d"]
    assert (r["fill_t"], r["exit_how"], r["exit_t"]) == (tt[1], "target", tt[1] + Q)
    assert r["fill_px"] == pytest.approx(entry, abs=1e-9)
    # planned risk is from the order line, not the better fill
    assert r["r"] == pytest.approx(hand_r("long", entry, x["target"], x["d"], tt[1], tt[1] + Q), abs=1e-9)


def test_opened_through_the_stop_is_skipped():
    bars, fr, x, tt = scenario(lambda x: above(x) + [(x["stop"] - 0.2 * x["d"], x["stop"] + 0.1 * x["d"], x["stop"] - 0.3 * x["d"], x["stop"])] + drift(x, 2))
    r = the(run(bars), x)
    assert (r["outcome"], r["fill_t"], r["exit_how"], r["decided_t"]) == ("opened through stop", None, None, tt[1] + Q)
    assert r["B"] == 1110 and r["r"] is None


@pytest.mark.parametrize("sell", [False, True])
def test_no_pullback_in_time_after_30_four_hour_candles(sell):
    bars, fr, x, tt = scenario(lambda x: above(x, 30 * 16 + 8), sell=sell)
    side = "short" if sell else "long"
    deadline = fr["H4"][BREAK_I + 30][0] + H4
    r = the(run(bars, side), x, side)
    assert (r["outcome"], r["decided_t"], r["cancel_by"]) == ("no pullback in time", deadline, deadline)


def test_window_edge_the_deadline_candle_not_yet_seen_is_still_open():
    """Data that ends exactly at the 30th candle's close: the order is still waiting, its cancel time known."""
    bars, fr, x, tt = scenario(lambda x: above(x, 30 * 16))
    deadline = fr["H4"][BREAK_I + 30][0] + H4
    assert tt[-1] + Q == deadline
    r = the(run(bars), x)
    assert (r["outcome"], r["cancel_by"], r["decided_t"]) == ("open", deadline, None)


def test_left_without_a_pullback():
    bars, fr, x, tt = scenario(lambda x: above(x) + [(x["B0"] - 0.2 * x["u"], x["target"] + 0.05 * x["u"], x["B0"] - 0.3 * x["u"], x["target"] - 0.05 * x["u"])])
    r = the(run(bars), x)
    assert (r["outcome"], r["decided_t"], r["fill_t"]) == ("left without a pullback", tt[1] + Q, None)
    assert r["B"] == 1110 and r["target"] == pytest.approx(x["target"], abs=1e-9)


def test_the_top_runs_until_the_touch_then_freezes():
    """A new high moves the top and the order line; a later dip that only reaches the new line fills there."""
    def tail(x):
        hi = x["B0"] + 0.5 * x["u"]
        x2 = dict(x, B0=hi, **hand_levels(x["A"], hi, x["atr"]))
        x2.update(u=hi - x2["Z"], d=x2["Z"] - x2["stop"])
        assert touch(x2)[2] > x["Z"]                 # this dip would not reach the first order line
        tail.x2 = x2
        return [(x["B0"] - 0.2 * x["u"], hi, x["B0"] - 0.3 * x["u"], hi - 0.1 * x["u"]), touch(x2), (x2["Z"], x2["B0"] + 5, x2["Z"], x2["Z"]), to_target(x2)]
    bars, fr, x, tt = scenario(tail)
    x2 = tail.x2
    r = the(run(bars), x)
    assert r["B"] == x2["B0"] and r["B0"] == 1110 and r["fill_t"] == tt[1]
    for k, h in (("entry", "Z"), ("stop", "stop"), ("target", "target"), ("fill_px", "Z")):
        assert r[k] == pytest.approx(x2[h], abs=1e-9), k
    assert r["entry0"] == pytest.approx(x["Z"], abs=1e-9)      # the order row keeps the levels at the order time
    assert (r["exit_how"], r["exit_t"]) == ("target", tt[3] + Q)   # the new high after the fill did not move the target


def rr(x):
    sp = 0.0002 * x["Z"]
    return (x["target"] - x["Z"] - sp) / (x["Z"] - x["stop"] + sp)


def scale_for(want):
    """The scale at which the hand-made setup pays exactly `want` to 1 at its order line (bisection)."""
    lo, hi = 0.02, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if rr(base(mid)[2]) > want else (mid, hi)
    return (lo + hi) / 2


@pytest.mark.parametrize("want, outcome", [(2.95, "below 1:3"), (3.05, "filled")])
def test_the_one_to_three_rule(want, outcome):
    f = scale_for(want)
    bars, fr, x, tt = scenario(lambda x: above(x) + [touch(x)], f=f)
    assert rr(x) == pytest.approx(want, abs=1e-6)
    r = the(run(bars), x)
    assert r["outcome"] == outcome
    if outcome == "below 1:3":
        assert (r["fill_t"], r["decided_t"]) == (None, tt[1] + Q)
    else:
        assert (r["fill_t"], r["exit_how"]) == (tt[1], "open")


@pytest.mark.parametrize("new, outcome", [("short", "side changed"), (None, "cancelled")])
def test_side_change_while_waiting_cancels_the_order(new, outcome):
    bars, fr, x, tt = scenario(lambda x: above(x, 8) + [touch(x)] + drift(x, 2))
    switch = tt[4] + timedelta(minutes=7)                       # not on a candle's edge
    rows = run(bars, side_at=lambda t: "long" if t < switch else new)
    r = the(rows, x)
    assert (r["outcome"], r["decided_t"], r["fill_t"]) == (outcome, switch, None)
    assert len(rows) == 1


def test_side_change_while_holding_keeps_the_trade():
    bars, fr, x, tt = scenario(lambda x: [touch(x)] + drift(x, 3) + [to_target(x)])
    switch = tt[2]
    r = the(run(bars, side_at=lambda t: "long" if t < switch else "short"), x)
    assert (r["outcome"], r["exit_how"], r["exit_t"]) == ("filled", "target", tt[4] + Q)


def test_only_the_trends_side_at_the_order_time():
    bars, fr, x, tt = scenario(lambda x: [touch(x), to_target(x)])
    assert run(bars, "short") == [] and run(bars, side_at=lambda t: None) == []
    starts = run(bars, side_at=lambda t: "long" if t >= x["order_t"] else "short")    # the new side applies at its first moment
    assert [r["key"] for r in starts] == [key_of(x)]


def test_unfinished_states():
    bars, fr, x, tt = scenario(lambda x: above(x, 3))
    r = the(run(bars), x)
    assert (r["outcome"], r["exit_how"], r["fill_t"], r["r"]) == ("open", None, None, None)
    bars, fr, x, tt = scenario(lambda x: [touch(x)] + drift(x, 3))
    r = the(run(bars), x)
    assert (r["outcome"], r["exit_how"], r["exit_t"], r["exit_px"], r["r"]) == ("filled", "open", None, None, None)
    assert r["fill_px"] == pytest.approx(x["Z"], abs=1e-9)


def test_start_and_end_select_by_order_time():
    bars, fr, x, tt = scenario(lambda x: [touch(x), to_target(x)])
    assert len(run(bars, start=x["order_t"], end=x["order_t"] + Q)) == 1
    assert run(bars, start=x["order_t"] + timedelta(microseconds=1)) == []
    assert run(bars, end=x["order_t"]) == []


def test_window_edge_needs_15_minute_candles_from_the_order_time():
    bars, fr, x, tt = scenario(lambda x: [touch(x), to_target(x)])
    q = bars["M15"]
    k = q["t"].index(x["order_t"])
    cut = lambda j: dict(bars, M15={c: v[j:] for c, v in q.items()})
    assert row_of(the(run(cut(k)), x)) == row_of(the(run(bars), x))
    assert run(cut(k + 1)) == []


def test_weekend_rule_is_the_approved_conversion():
    use_studies()
    import history_study_convert as C
    sun = session_open(date(2007, 1, 8)) - timedelta(days=1)             # Saturday 22:00 UTC: a Sunday session
    sat = sun - timedelta(days=1)                                        # Friday 22:00 UTC: a Saturday session
    assert (session_day(sun).weekday(), session_day(sat).weekday()) == (6, 5)
    times = [sat, sun] + [session_open(date(2007, 1, 8)) + k * Q for k in range(200)]
    rng = random.Random(3)
    q = [(t, 1000 + rng.random(), 1002 + rng.random(), 998 - rng.random(), 1000 + rng.random()) for t in times]
    fr = frames(q)
    raw = {tf: {b[0]: b[1:] for b in rows} for tf, rows in fr.items()}
    conv = {tf: C.convert(raw["D"], raw[tf]) for tf in ("H4", "H1", "M15")}
    want = {"D": conv["H4"][0], **{tf: conv[tf][1] for tf in conv}}
    got = R.weekend_rule(to_bars(fr))
    for tf in ("D", "H4", "H1", "M15"):
        assert list(zip(got[tf]["t"], got[tf]["O"], got[tf]["H"], got[tf]["L"], got[tf]["C"])) == [(t, *v) for t, v in sorted(want[tf].items())], tf
    assert got["M15"]["t"][0] == session_open(date(2007, 1, 8)) and len(got["M15"]["t"]) == 200   # Saturday dropped, Sunday folded in


def test_the_weekend_check_misses_no_weekend_candle():
    """The quick UTC pass in in_weekend_session never misses: checked against the session's weekday at every
    15 minutes of 2007 and 2026 (winter and summer time, both clock changes each year)."""
    for year in (2007, 2026):
        t = datetime(year, 1, 1, tzinfo=UTC)
        while t.year == year:
            assert R.in_weekend_session(t) == (session_day(t).weekday() >= 5), t
            t += Q


def test_weekend_rule_does_nothing_to_weekday_candles():
    bars, fr, x, tt = scenario(lambda x: above(x, 3))
    assert R.weekend_rule(bars) == bars


def test_live_module_is_pure():
    """No study import, no file, network or clock in the frozen rule: its imports are exactly these, and it calls
    no open() and no now()."""
    import ast
    with open(os.path.join(ROOT, "gold_pullback_rule.py")) as fh:
        tree = ast.parse(fh.read())
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imported == {"bisect", "datetime", "zoneinfo", "market_basics"}
    called = {getattr(n.func, "id", getattr(n.func, "attr", None)) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    assert not called & {"open", "now", "utcnow", "today", "urlopen", "getenv"}
