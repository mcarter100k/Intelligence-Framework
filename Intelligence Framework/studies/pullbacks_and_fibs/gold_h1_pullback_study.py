"""gold_h1_pullback_study.py — GPF-7, the owner's 38.2% pullback on the 1-hour chart
(docs/specs/gold_h1_pullback_spec.md, Part 2).

The trade loop is GPF-4 Way 1 with the chart as a setting (`Chart`): swing k, bar length, wait and hold.
At the 4-hour settings `run` equals the frozen GPF-4 runner trade for trade (spec 2.4), which is the proof
that only the chart changed. Every frozen runner (GPF-1, FRT-1, GPF-4, GST-1) is imported and never edited.
Every rule is written for a BUY; a SELL runs the same code on mirrored prices.
"""
import bisect
import json
import math
import os
import random
import statistics
import sys
from collections import Counter, namedtuple
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import gold_fib_with_trend_study as W  # noqa: E402  GPF-4: the frozen trade loop, imported unchanged
import gold_pullback_fib_study as P  # noqa: E402  GPF-1: the setup, the touch, the levels

F, T, C, Q = W.F, W.T, P.C, P.Q
MIN_TRADES = 20      # under this many trades in the least count: TOO FEW
ROOT = study_paths.PROJECT_ROOT
H = W.H
SPEC = os.path.join(ROOT, "docs", "specs", "gold_h1_pullback_spec.md")
LINE = None          # set from the counts, before the freeze (spec 2.7)
SPEC_SHA = DATA_SHA = CODE_SHA = None   # pinned at the freeze, after review (spec 2.9 item 5)
DATA_FILES = W.DATA_FILES
CODE_FILES = tuple(sorted({*W.CODE_FILES, "studies/pullbacks_and_fibs/gold_fib_with_trend_study.py"}))
RUN_DIR = os.path.join(os.path.expanduser("~"), "intel_study_archives", "gold_h1_pullback")
MARKER, REPORT = os.path.join(RUN_DIR, "gpf7_run_started.json"), os.path.join(RUN_DIR, "gpf7_result.md")
DRAWS, SEED, CONF, RANDOM_N = W.DRAWS, W.SEED, W.CONF, W.RANDOM_N

Chart = namedtuple("Chart", "tf k bar wait hold window")
CHART = {"H4": Chart("H4", 4, timedelta(hours=4), 30, 120, 480),
         "H1": Chart("H1", 5, timedelta(hours=1), 30, 30, 120)}


def build_setups(bars, sess, ch):
    """GPF-1's setups with the chart's swing k, bar length and wait: every break of both sides (long space per
    side), A at the bottom of the move from the prior opposite swing (A_i) to the break, order time, ATR and touch
    deadline; sorted by order time, long first."""
    out = []
    for side, bs in (("long", bars), ("short", F.mirror(bars))):
        L = [b[3] for b in bs]
        lows = F.swing_highs([-x for x in L], ch.k)
        for s in F.find_setups(bs, ch.k):
            k = bisect.bisect_left(lows, s["level_i"]) - 1
            s["A_i"] = lows[k] if k >= 0 else None          # the prior opposite swing A is measured from
            s["A"] = min(L[lows[k]:s["break_i"] + 1]) if k >= 0 else None
            s["side"] = side
            s["order_t"] = bs[s["break_i"]][0] + ch.bar
            s["atr"] = F.atr_before(sess, C.session_day(s["order_t"]))
            d = s["break_i"] + ch.wait
            s["touch_deadline"] = bs[d][0] + ch.bar if d < len(bs) else F.NEVER
            out.append(s)
    out.sort(key=lambda s: (s["order_t"], s["side"]))
    return out


def last_bar(i, q_times, h1_times, ch):
    """(index of the 15-minute bar whose close ends the trade at the latest, why), Way 1: the close of the
    ch.hold-th archive 1-hour bar after the hour holding the fill. Past the end of the data: len(q_times)."""
    k = bisect.bisect_right(h1_times, q_times[i]) - 1 + ch.hold
    xi = bisect.bisect_right(q_times, h1_times[k] + F.H1BAR - Q) - 1 if k < len(h1_times) else len(q_times)
    return xi, "time"


def run(ed, ch, rates, sides, spread=None, against=False, mode="full"):
    """(trades, counts): GPF-4 Way 1 on chart `ch`. sides None: no filter. against: the trades on the other side
    of the trend instead. spread: a flat dollar spread. mode "most": every setup, no exits; "least": each setup
    and trade holds the slot as long as it could, no exits."""
    q, tf_times = ed["M15"], [b[0] for b in ed[ch.tf]]
    q_times, h1_times = [b[0] for b in q], [b[0] for b in ed["H1"]]
    spaces = {"long": q, "short": F.mirror(q)}
    trades, cnt, busy = [], Counter(), None
    for s in build_setups(ed[ch.tf], F.session_table(ed["D"]), ch):
        if s["atr"] is None or s["A"] is None or s["order_t"] < q_times[0]:
            cnt["no range or swing yet"] += 1
            continue
        own, change = 1 if s["side"] == "long" else -1, F.NEVER
        if sides is not None:
            trend = W.side_at(sides, s["order_t"])
            cnt["side unknown" if not trend else "with" if trend == own else "against"] += 1
            if not trend or trend != (-own if against else own):
                continue
            change = W.next_change(sides, s["order_t"], trend)
        if mode != "most" and busy is not None and s["order_t"] < busy:
            cnt["busy"] += 1
            continue
        wait = dict(s, touch_deadline=min(s["touch_deadline"], change))
        bars = spaces[s["side"]]
        got, i, B = P.wait_touch(bars, bisect.bisect_left(q_times, s["order_t"]), wait)
        if got != "touch":
            cut = got == "cancel_window" and change < s["touch_deadline"]
            cnt["cancelled, side changed" if cut else {"cancel_window": "no pullback in time", "cancel_tp": "left without a pullback"}.get(got, got)] += 1
            busy = (wait["touch_deadline"] if got == "cancel_window" or mode == "least" else F.NEVER if got == "end_of_data" else q_times[i] + Q)
            continue
        lv = P.levels(s["A"], B, s["atr"])
        sp = W.spread_of(lv[0], spread)
        status, *fill = W.place(bars[i], 1, s["A"], lv, s["atr"], sp)
        cnt[status] += 1
        if status != "entered":
            busy = signal_deadline(tf_times, q_times[i], ch) if mode == "least" else q_times[i] + Q
            continue
        entry, stop, target, risk = fill
        xi, why = last_bar(i, q_times, h1_times, ch)
        t = {"order_t": s["order_t"], "t_in": q_times[i], "side": s["side"], "fi": i, "B": B, "Z": lv[0], "entry": entry, "stop": stop, "target": target, "risk": risk}
        if mode != "full":
            busy = q_times[xi] + Q if xi < len(q) else F.NEVER
            trades.append(t)
            continue
        res = F.manage(bars, i, entry, stop, target, xi, True, lv[0])
        if res is None:
            cnt["still open when the data ends"] += 1
            busy = F.NEVER
            continue
        ei, px, how, _ = res
        t.update(ei=ei, t_out=q_times[ei] + Q, exit=px, how=why if how == "time" else how, gross=px - entry, spread=W.spread_of(entry, spread))
        t["fin"] = F.financing(s["side"], entry, t["t_in"], t["t_out"], rates)
        t["r"] = F.r_value(t["gross"], t["spread"], t["fin"], risk)
        trades.append(t)
        busy = t["t_out"]
    return trades, cnt


def signal_deadline(tf_times, touch_t, ch):
    """Close of the ch.wait-th chart bar after the one holding the touch (P.signal_deadline on the chart's bars)."""
    j = bisect.bisect_right(tf_times, touch_t) - 1
    d = j + ch.wait
    return tf_times[d] + ch.bar if d < len(tf_times) else F.NEVER


# ── The counts step (spec 2.6): no exit, R or price after a fill is read ─────

def line_for(trades_a_year):
    """The average R worth having (spec 2.7): 0.5 x 2.1 / sqrt(trades a year), rounded to 0.01, never under 0.10."""
    return max(0.10, round(0.5 * 2.1 / math.sqrt(trades_a_year), 2))


def years_of(data, sides):
    """{span: years of setups}: from the first moment the monthly side is known to the span's last 15-minute bar."""
    return {era: (data[era]["M15"][-1][0] - sides[era][0][0]) / timedelta(days=365.25) for era in data}


def trend_setups(ed, ch, sides):
    """The setups `run` weighs on the monthly side: with an ATR, an A and a 15-minute bar, on the side the month points to."""
    t0 = ed["M15"][0][0]
    out = []
    for s in build_setups(ed[ch.tf], F.session_table(ed["D"]), ch):
        if s["atr"] is None or s["A"] is None or s["order_t"] < t0:
            continue
        if W.side_at(sides, s["order_t"]) == (1 if s["side"] == "long" else -1):
            out.append(s)
    return out


def overlapping(h1_setups, h4_setups):
    """How many 1-hour setups have their order time inside [order_t, touch_deadline) of a same-side 4-hour setup."""
    wins = {}
    for s in h4_setups:
        wins.setdefault(s["side"], []).append((s["order_t"], s["touch_deadline"]))
    return sum(any(a <= s["order_t"] < b for a, b in wins.get(s["side"], ())) for s in h1_setups)


def count_lines(data, sides):
    """The counts step as printable lines. Reads only `run` in most and least mode, which never manage a trade."""
    out, tot = [], {"most": 0, "least": 0, "least sells": 0}
    span_years = years_of(data, sides)
    for era in W.ERAS:
        ed = data[era]
        ts, cnt = {}, {}
        for mode in ("most", "least"):
            ts[mode], c = run(ed, CHART["H1"], (), sides[era], mode=mode)
            cnt[mode] = c
        c = cnt["most"]
        h1, h4 = trend_setups(ed, CHART["H1"], sides[era]), trend_setups(ed, CHART["H4"], sides[era])
        legs = [s["B0"] - s["A"] for s in h1]
        mid = statistics.median(legs) if legs else float("nan")
        mid_atr = statistics.median(l / s["atr"] for l, s in zip(legs, h1)) if legs else float("nan")
        fills = lambda m: f"{len(ts[m])} ({sum(t['side'] == 'long' for t in ts[m])} buys, {sum(t['side'] == 'short' for t in ts[m])} sells)"  # noqa: E731
        out += [f"{W.TITLE[era]}: setups with the trend {c['with']}, against {c['against']}, side unknown {c['side unknown']}",
                f"  bars: D {len(ed['D'])}, H4 {len(ed['H4'])}, H1 {len(ed['H1'])}, M15 {len(ed['M15'])}; years of setups {span_years[era]:.2f}, "
                f"from {sides[era][0][0]:%Y-%m-%d %H:%M} to {ed['M15'][-1][0]:%Y-%m-%d %H:%M} UTC",
                f"  fills, most {fills('most')}; least {fills('least')}",
                f"  below 1:3: {c['below 1:3']}",
                f"  median leg ${mid:,.2f}, {mid_atr:.1f} daily ranges (over {len(h1)} setups)",
                f"  1-hour setups inside a 4-hour setup's window on the same side: {overlapping(h1, h4)} of {len(h1)}"]
        tot["most"] += len(ts["most"])
        tot["least"] += len(ts["least"])
        tot["least sells"] += sum(t["side"] == "short" for t in ts["least"])
    years = sum(span_years.values())
    mid = (tot["least"] + tot["most"]) / 2
    if years > 0 and mid > 0:
        per_year = mid / years
        out += [f"Trades a year: {per_year:.1f} (least {tot['least']}, most {tot['most']}, over {years:.2f} years of setups)",
                f"The line is +{line_for(per_year):.2f}R; it is fixed before any result"]
    else:
        out.append("Trades a year: none; no line can be set")
    if tot["least"] < MIN_TRADES:
        out.append(f"TOO FEW: the least is {tot['least']}, under {MIN_TRADES}; the plan stops at the counts")
    if tot["least sells"] < MIN_TRADES:
        out.append(f"sells too few: the least is {tot['least sells']}, under {MIN_TRADES}; no bound is reported on sells")
    return out


def show(x, places=6):
    """A price for working by hand: as stored (to `places` decimals, never fewer than two), so no cent is hidden by rounding."""
    whole, _, frac = repr(round(x, places)).partition(".")
    return f"{whole}.{frac.ljust(2, '0')}"


def spot_lines(data, sides, n=5, seed=7, trades=None):
    """n trades drawn with random.Random(seed), each with its prior swing, swing, break, A, B, Z, stop, target and fill bar and the
    raw rows from k bars before the prior swing (where A is measured from) to the fill, for working by hand (times UTC; prices as
    stored, levels to four decimals). Without `trades`: n fills from the most-mode fills (no exit read). With `trades` (a list of (span, trade) from a full run): the same blocks, then the 15-minute rows after the fill
    through the exit bar, and the exit price, how it ended and R."""
    ch, pool = CHART["H1"], trades
    if pool is None:
        pool = []
        for era in W.ERAS:
            ts, _ = run(data[era], ch, (), sides[era], mode="most")
            pool += [(era, t) for t in ts]
    out = []
    for era, t in random.Random(seed).sample(pool, min(n, len(pool))):
        ed, sign = data[era], 1 if t["side"] == "long" else -1
        setups = {(s["order_t"], s["side"]): s for s in build_setups(ed[ch.tf], F.session_table(ed["D"]), ch)}
        s = setups[t["order_t"], t["side"]]
        px = lambda v: sign * v  # noqa: E731  back to real prices (a sell was mirrored)
        row = lambda b: f"    {b[0]:%Y-%m-%d %H:%M} " + " ".join(show(x) for x in b[1:5])  # noqa: E731  the archive's own real prices, either side
        bars, q = ed[ch.tf], ed["M15"]
        fill = q[t["fi"]]
        out += [f"Fill {t['t_in']:%Y-%m-%d %H:%M} UTC {t['side']} ({W.TITLE[era]}): prior swing bar {bars[s['A_i']][0]:%Y-%m-%d %H:%M}, swing bar {bars[s['level_i']][0]:%Y-%m-%d %H:%M}, "
                f"break bar {bars[s['break_i']][0]:%Y-%m-%d %H:%M}, A {show(px(s['A']), 4)}, B {show(px(t['B']), 4)}, Z {show(px(t['Z']), 4)}, "
                f"stop {show(px(t['stop']), 4)}, target {show(px(t['target']), 4)}, fill bar {fill[0]:%Y-%m-%d %H:%M}",
                f"  ATR {show(s['atr'], 4)} (the average true range of the {F.ATR_N} daily sessions finished before the order's session), spread {show(W.spread_of(t['Z']), 4)} (0.02% of price, in dollars, round trip); "
                f"a {'buy' if sign == 1 else 'sell'}: stop is the 50% line {'less' if sign == 1 else 'plus'} 0.05 ATR",
                f"  {ch.tf} rows, {ch.k} bars before the prior swing through the order time (time, open, high, low, close):"]
        first = max(0, s["A_i"] - ch.k)
        out += [row(b) for b in bars[first:bisect.bisect_left([b[0] for b in bars], s["order_t"])]]
        out.append("  15-minute rows, order time to fill:")
        out += [row(b) for b in q[bisect.bisect_left([b[0] for b in q], s["order_t"]):t["fi"] + 1]]
        if trades is not None:
            out.append("  15-minute rows, after the fill through the exit bar:")
            out += [row(b) for b in q[t["fi"] + 1:t["ei"] + 1]]
            out.append(f"  Exit {t['t_out']:%Y-%m-%d %H:%M} UTC, price {show(px(t['exit']), 4)}, ended by {t['how']}, R {t['r']:+.3f} "
                       f"(the exit bar is {q[t['ei']][0]:%Y-%m-%d %H:%M})")
    return out


# ── The decision and the report (spec 2.5) ──────────────────────────────────

def decide(by_span, line):
    """(word, the top of the range): TOO FEW under 20 trades in all; STOP when the 90% upper bound over all of them is below the
    line; MIXED when it clears the line but a span's average is at or below zero, or a span has no trades; else GO ON."""
    allr = [r for rs in by_span.values() for r in rs]
    if len(allr) < MIN_TRADES:
        return "TOO FEW", None
    top = F.bootstrap_upper_bound(allr, conf=CONF, iters=DRAWS, seed=SEED)
    if top < line:
        return "STOP", top
    return ("MIXED" if any(not rs or statistics.fmean(rs) <= 0 for rs in by_span.values()) else "GO ON"), top


def add_random(trades, ed, ch, rates, sides, n=RANDOM_N, seed=SEED):
    """t["random"]: the average result of n entries at random 15-minute closes in the ch.window hours after the trade's fill,
    while the side was the trade's own, with the trade's stop and target distances, exits and costs. Never before the fill
    (GPF-4 spec 2.9.6). Way 1 only: no side-change exit."""
    rng, q = random.Random(seed), ed["M15"]
    q_times, h1_times = [b[0] for b in q], [b[0] for b in ed["H1"]]
    spaces = {"long": q, "short": F.mirror(q)}
    for tr in trades:
        own, bars, got = 1 if tr["side"] == "long" else -1, spaces[tr["side"]], []
        end = h1_times[min(bisect.bisect_right(h1_times, tr["t_in"]) - 1 + ch.window, len(h1_times) - 1)] + F.H1BAR
        pool = [i for i in range(tr["fi"] + 1, bisect.bisect_right(q_times, end - Q)) if W.side_at(sides, q_times[i] + Q) == own]
        for i in pool if n >= len(pool) else rng.sample(pool, n):
            entry, t_in = bars[i][4], q_times[i] + Q
            xi, _ = last_bar(i, q_times, h1_times, ch)
            res = F.manage(bars, i, entry, entry - tr["risk"], entry + tr["target"] - tr["entry"], xi, False) if xi < len(q) else None
            if res:
                fin = F.financing(tr["side"], entry, t_in, q_times[res[0]] + Q, rates)
                got.append(F.r_value(res[1] - entry, W.spread_of(entry), fin, tr["risk"]))
        tr["random"] = statistics.fmean(got) if got else None


def year_facts(daily_bars):
    """{calendar year: (gold's change over the year in %, the median daily high - low as a % of close)}.
    Change = (last close - first open) / first open; the year is the bar's own open time's."""
    by = {}
    for b in sorted(daily_bars, key=lambda b: b[0]):
        by.setdefault(b[0].year, []).append(b)
    return {y: ((v[-1][4] - v[0][1]) / v[0][1] * 100, statistics.median((b[2] - b[3]) / b[4] * 100 for b in v)) for y, v in by.items()}


def losing_streak(rs):
    """The most trades in a row at or below zero R, in the order given."""
    best = run_ = 0
    for r in rs:
        run_ = run_ + 1 if r <= 0 else 0
        best = max(best, run_)
    return best


def by_month(h1, h4):
    """{(year, month): (1-hour trades, their R, 4-hour trades, their R)}, by the month of the fill."""
    out = {}
    for k, trades in ((0, h1), (2, h4)):
        for t in trades:
            m = out.setdefault((t["t_in"].year, t["t_in"].month), [0, 0.0, 0, 0.0])
            m[k] += 1
            m[k + 1] += t["r"]
    return {m: tuple(v) for m, v in sorted(out.items())}


def overlap_share(h1, h4):
    """(1-hour trades filled while a same-side 4-hour trade was open, all 1-hour trades): the fill inside [t_in, t_out)."""
    n = sum(any(t["side"] == u["side"] and u["t_in"] <= t["t_in"] < u["t_out"] for u in h4) for t in h1)
    return n, len(h1)


def mean_of(rs):
    return f"{statistics.fmean(rs):+.3f}R" if rs else "none"


def trade_lines(ts, by_era):
    """The trade-level lines (everything but the decision, the random entries, the years and the overlap). ts is in time order."""
    if not ts:
        return ["- No trades"]
    rs = [t["r"] for t in ts]
    top = sorted(rs)
    L = [f"- All: {W.brief(rs)}; {sum(t['side'] == 'long' for t in ts) / len(ts):.0%} are buys"]
    L += [f"- {W.TITLE[era]}: {W.brief([t['r'] for t in by_era[era]])}" for era in W.ERAS]
    L += [f"- Averages without the best trade {mean_of(top[:-1])} and without the best ten {mean_of(top[:-10])}",
          f"- Worst drop {F.max_drawdown(rs):.1f}R; longest losing streak {losing_streak(rs)} in a row (a trade at zero or less counts)"]
    L += [f"- Spread {name}: average {statistics.fmean(W.reprice(t, flat, pct) for t in ts):+.3f}R" for name, flat, pct in W.OTHER_SPREADS]
    L += [f"- Average cost {statistics.fmean((t['spread'] + t['fin']) / t['risk'] for t in ts):.3f}R; hours held, median "
          f"{statistics.median((t['t_out'] - t['t_in']).total_seconds() / 3600 for t in ts):.1f}; ended by "
          + ", ".join(f"{k} {v}" for k, v in sorted(Counter(t["how"] for t in ts).items()))]
    return L


def side_lines(ts, line):
    """Buys and sells apart: the side's own 90% upper bound against the same line, in plain words. Reported, never deciding."""
    L = []
    for name, side in (("Buys", "long"), ("Sells", "short")):
        v = [t["r"] for t in ts if t["side"] == side]
        if len(v) < MIN_TRADES:
            tail = f"TOO FEW to give a bound ({len(v)} trades; {MIN_TRADES} needed)"
        else:
            b = F.bootstrap_upper_bound(v, conf=CONF, iters=DRAWS, seed=SEED)
            tail = f"90% upper bound {b:+.3f}R, {'clears' if b >= line else 'below'} the line of {line:+.2f}R"
        L.append(f"- {name}: {W.brief(v)}; {tail} (reported, never deciding)")
    return L


def report_lines(data, rates, sides, line, head, random_n=RANDOM_N):
    mine = {era: run(data[era], CHART["H1"], rates, sides[era])[0] for era in W.ERAS}
    other = {era: run(data[era], CHART["H1"], rates, sides[era], against=True)[0] for era in W.ERAS}
    h4 = {era: run(data[era], CHART["H4"], rates, sides[era])[0] for era in W.ERAS}
    for era in W.ERAS:
        add_random(mine[era], data[era], CHART["H1"], rates, sides[era], random_n)
    ts = sorted((t for era in W.ERAS for t in mine[era]), key=lambda t: t["t_in"])
    all4 = sorted((t for era in W.ERAS for t in h4[era]), key=lambda t: t["t_in"])
    word, top = decide({W.TITLE[era]: [t["r"] for t in mine[era]] for era in W.ERAS}, line)
    rs = [t["r"] for t in ts]
    L = ["# GPF-7 result: the 38.2% pullback on the 1-hour chart, on the 12-month trend's side", "", *head, "",
         "STOP means the average a trade would need to be worth having is unlikely. GO ON means only that it is not ruled out: these prices were "
         "seen before, so nothing here can show that the setup works. MIXED means the bound clears the line but a span's average is at or below "
         "zero, or a span has no trades; it is treated as STOP. Costs are placeholders.", ""]
    if word == "TOO FEW":
        L.append(f"**GPF-7: TOO FEW** ({len(rs)} trades; {MIN_TRADES} needed)")
    else:
        L.append(f"**GPF-7: {word}** (line {line:+.2f}R). Average {statistics.fmean(rs):+.3f}R over {len(rs)} trades, top of the range {top:+.3f}R; "
                 f"median {statistics.median(rs):+.3f}R, spread of results {statistics.stdev(rs):.2f}R.")
    L += [""] + trade_lines(ts, {era: sorted(mine[era], key=lambda t: t["t_in"]) for era in W.ERAS})
    L += side_lines(ts, line)
    L.append(f"- Against the trend instead: {W.brief([t['r'] for era in W.ERAS for t in other[era]])}")
    d = [(t["r"], t["random"]) for t in ts if t["random"] is not None]
    diff = [a - b for a, b in d]
    if len(diff) >= MIN_TRADES:
        lo, hi = (f(diff, conf=0.95, iters=DRAWS, seed=SEED) for f in (F.bootstrap_lower_bound, F.bootstrap_upper_bound))
        L.append(f"- Random entries on the same side in the next {CHART['H1'].window} hours of trading ({random_n} a trade): average {statistics.fmean(b for _, b in d):+.3f}R; "
                 f"the pullback minus random {statistics.fmean(diff):+.3f}R (90% range {lo:+.3f} to {hi:+.3f}R, {len(d)} trades)")
    else:
        L.append(f"- Random entries: under {MIN_TRADES} trades with a result ({len(d)}); no range given")
    facts = {}
    for era in W.ERAS:
        facts.update(year_facts(data[era]["D"]))
    years = sorted({t["t_in"].year for t in ts})
    L.append("- By year: " + "; ".join(f"{y} {statistics.fmean(v):+.2f}R ({len(v)}), gold {facts[y][0]:+.1f}%, median daily range {facts[y][1]:.2f}% of price"
                                      for y in years for v in [[t["r"] for t in ts if t["t_in"].year == y]]))
    n, of = overlap_share(ts, all4)
    L.append(f"- Overlap: {n} of {of} 1-hour trades were filled while a same-side GPF-4 Way 1 trade was open" + (f" ({n / of:.0%})" if of else ""))
    L.append("- Both tools by month (1-hour, 4-hour, together; trades and total R):")
    for (y, m), (a, ra, b, rb) in by_month(ts, all4).items():
        L.append(f"  {y}-{m:02d}: 1-hour {a} ({ra:+.2f}R); 4-hour {b} ({rb:+.2f}R); together {a + b} ({ra + rb:+.2f}R)")
    return L + [f"- Counts {W.TITLE[era]}: " + "; ".join(f"{k} {v}" for k, v in sorted(run(data[era], CHART['H1'], rates, sides[era])[1].items())) for era in W.ERAS]


# ── Modes ────────────────────────────────────────────────────────────────────

def load_bars(archive):
    return W.load_bars(archive)


def load_sides(archive):
    return W.load_sides(archive)


def load_rates(archive):
    return W.load_rates(archive)


def key(ts):
    return [(t["order_t"], t["side"], t["t_in"], t.get("t_out"), t.get("how"), round(t.get("r", 0), 9)) for t in ts]


def check(archive):
    """Spec 2.4: on the real prices and the real monthly sides, the 4-hour settings must give GPF-4 Way 1 trade for trade,
    in each span. Stops (exit 1) on the first difference."""
    data, rates, sides = load_bars(archive), load_rates(archive), load_sides(archive)
    ok, allr = True, []
    for era in W.ERAS:
        mine, mc = run(data[era], CHART["H4"], rates, sides[era])
        theirs, tc = W.run_way(data[era], 1, rates, sides[era])
        a, b = key(mine), key(theirs)
        same = a == b
        print(f"{W.TITLE[era]}: 4-hour settings {len(mine)} trades, average {mean_of([t['r'] for t in mine])}; GPF-4 Way 1 {len(theirs)} trades, "
              f"average {mean_of([t['r'] for t in theirs])}; same trade for trade: {same and mc == tc}")
        if not same:
            n = next((j for j, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            print(f"  first difference: trade {n + 1}: 4-hour settings {a[n] if n < len(a) else 'none'}; GPF-4 Way 1 {b[n] if n < len(b) else 'none'}")
        if mc != tc:
            print(f"  counts differ: 4-hour settings {dict(sorted(mc.items()))}; GPF-4 Way 1 {dict(sorted(tc.items()))}")
        ok = ok and same and mc == tc
        allr += [t["r"] for t in mine]
    if not ok:
        raise SystemExit("not the same as GPF-4 Way 1: stop here (spec 2.4)")
    print(f"Both spans the same as GPF-4 Way 1, trade for trade: {len(allr)} trades, average {mean_of(allr)}")


def counts(archive):
    data, sides = load_bars(archive), load_sides(archive)
    print("\n".join(count_lines(data, sides) + ["", "Spot checks (most-mode fills, seed 7):"] + spot_lines(data, sides)))


def code_now():
    return {f: H.sha(os.path.join(ROOT, f)) for f in CODE_FILES}


def data_now(archive):
    return {f: H.sha(os.path.join(archive, f)) for f in DATA_FILES}


def full(archive):
    """The frozen run, once: refuses while anything is unfrozen or differs, or if the marker or report exists."""
    if LINE is None or SPEC_SHA is None or H.sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (LINE or SPEC_SHA unset, or the file differs); refusing")
    for p in (MARKER, REPORT):
        if os.path.exists(p):
            raise SystemExit(f"{p} exists: this study runs once; refusing")
    if CODE_SHA is None or code_now() != CODE_SHA:
        raise SystemExit("a file this study uses differs from the freeze; refusing")
    if DATA_SHA is None or data_now(archive) != DATA_SHA:
        raise SystemExit("a data file differs from the freeze; refusing")
    now = datetime.now(W.PT)
    stamp = {"spec": SPEC_SHA, "runner": H.sha(os.path.abspath(__file__)), "data": DATA_SHA, "line": LINE, "started": now.isoformat(timespec="seconds")}
    for d in {os.path.dirname(MARKER), os.path.dirname(REPORT)}:   # the run folder (RUN_DIR), made only once every guard has passed
        os.makedirs(d, exist_ok=True)
    with open(MARKER, "x") as fh:
        json.dump(stamp, fh, indent=1)
    head = [f"Spec sha256 `{SPEC_SHA}`; runner sha256 `{stamp['runner']}`. {DRAWS:,} resamples, seed {SEED}. Run {now:%d %b %Y %I:%M %p} PT."]
    data, rates, sides = load_bars(archive), load_rates(archive), load_sides(archive)
    lines = report_lines(data, rates, sides, LINE, head)
    with open(REPORT, "x") as fh:
        fh.write("\n".join(lines) + "\n")
    pool = [(era, t) for era in W.ERAS for t in run(data[era], CHART["H1"], rates, sides[era])[0]]
    spot = spot_lines(data, sides, n=5, seed=7, trades=pool)
    with open(REPORT, "a") as fh:                                    # the hand check (spec 2.9 item 4) is kept with the result
        fh.write("\n".join(["", "## Five trades to check by hand", ""] + spot) + "\n")
    print("\n".join(lines + ["", "Spot checks (five trades, seed 7, swing to exit):"] + spot))


def main(argv):
    if len(argv) == 3 and argv[1] in ("check", "counts", "full"):
        {"check": check, "counts": counts, "full": full}[argv[1]](argv[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
