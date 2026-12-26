"""gold_h1_pullback_study.py — GPF-7, the owner's 38.2% pullback on the 1-hour chart
(docs/specs/gold_h1_pullback_spec.md, Part 2).

The trade loop is GPF-4 Way 1 with the chart as a setting (`Chart`): swing k, bar length, wait and hold.
At the 4-hour settings `run` equals the frozen GPF-4 runner trade for trade (spec 2.4), which is the proof
that only the chart changed. Every frozen runner (GPF-1, FRT-1, GPF-4, GST-1) is imported and never edited.
Every rule is written for a BUY; a SELL runs the same code on mirrored prices.
"""
import bisect
import math
import os
import random
import statistics
import sys
from collections import Counter, namedtuple
from datetime import timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import gold_fib_with_trend_study as W  # noqa: E402  GPF-4: the frozen trade loop, imported unchanged
import gold_pullback_fib_study as P  # noqa: E402  GPF-1: the setup, the touch, the levels

F, T, C, Q = W.F, W.T, P.C, P.Q
MIN_TRADES = 20      # under this many trades in the least count: TOO FEW
ROOT = study_paths.PROJECT_ROOT

Chart = namedtuple("Chart", "tf k bar wait hold window")
CHART = {"H4": Chart("H4", 4, timedelta(hours=4), 30, 120, 480),
         "H1": Chart("H1", 5, timedelta(hours=1), 30, 30, 120)}


def build_setups(bars, sess, ch):
    """GPF-1's setups with the chart's swing k, bar length and wait: every break of both sides (long space per
    side), A at the bottom of the move, order time, ATR and touch deadline; sorted by order time, long first."""
    out = []
    for side, bs in (("long", bars), ("short", F.mirror(bars))):
        L = [b[3] for b in bs]
        lows = F.swing_highs([-x for x in L], ch.k)
        for s in F.find_setups(bs, ch.k):
            k = bisect.bisect_left(lows, s["level_i"]) - 1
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
                f"  fills, most {fills('most')}; least {fills('least')}",
                f"  below 1:3: {c['below 1:3']}",
                f"  median leg ${mid:,.2f}, {mid_atr:.1f} daily ranges (over {len(h1)} setups)",
                f"  1-hour setups inside a 4-hour setup's window on the same side: {overlapping(h1, h4)} of {len(h1)}"]
        tot["most"] += len(ts["most"])
        tot["least"] += len(ts["least"])
        tot["least sells"] += sum(t["side"] == "short" for t in ts["least"])
    years = sum(years_of(data, sides).values())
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


def spot_lines(data, sides, n=5, seed=7, trades=None):
    """n fills drawn with random.Random(seed) from the most-mode fills (no exit read), each with its swing, break, A, B, Z,
    stop, target and fill bar and the raw rows from the swing to the fill, for working by hand (times UTC)."""
    if trades is not None:
        raise NotImplementedError("the swing-to-exit version is added after the run")
    ch, pool = CHART["H1"], []
    for era in W.ERAS:
        ts, _ = run(data[era], ch, (), sides[era], mode="most")
        pool += [(era, t) for t in ts]
    out = []
    for era, t in random.Random(seed).sample(pool, min(n, len(pool))):
        ed, sign = data[era], 1 if t["side"] == "long" else -1
        setups = {(s["order_t"], s["side"]): s for s in build_setups(ed[ch.tf], F.session_table(ed["D"]), ch)}
        s = setups[t["order_t"], t["side"]]
        px = lambda v: sign * v  # noqa: E731  back to real prices (a sell was mirrored)
        row = lambda b: f"    {b[0]:%Y-%m-%d %H:%M} " + " ".join(f"{x:.2f}" for x in b[1:5])  # noqa: E731  the archive's own real prices, either side
        bars, q = ed[ch.tf], ed["M15"]
        fill = q[t["fi"]]
        out += [f"Fill {t['t_in']:%Y-%m-%d %H:%M} UTC {t['side']} ({W.TITLE[era]}): swing bar {bars[s['level_i']][0]:%Y-%m-%d %H:%M}, "
                f"break bar {bars[s['break_i']][0]:%Y-%m-%d %H:%M}, A {px(s['A']):.2f}, B {px(t['B']):.2f}, Z {px(t['Z']):.2f}, "
                f"stop {px(t['stop']):.2f}, target {px(t['target']):.2f}, fill bar {fill[0]:%Y-%m-%d %H:%M}",
                f"  ATR {s['atr']:.2f} (the day's range before the order), spread {W.spread_of(t['Z']):.2f} (round trip, flat dollars); "
                f"a {'buy' if sign == 1 else 'sell'}: stop is the 50% line less 0.05 ATR",
                f"  {ch.tf} rows, {ch.k} bars before the swing through the order time (time, open, high, low, close):"]
        first = max(0, s["level_i"] - ch.k)
        out += [row(b) for b in bars[first:bisect.bisect_left([b[0] for b in bars], s["order_t"])]]
        out.append("  15-minute rows, order time to fill:")
        out += [row(b) for b in q[bisect.bisect_left([b[0] for b in q], s["order_t"]):t["fi"] + 1]]
    return out


def counts(archive):
    data, sides = W.load_bars(archive), W.load_sides(archive)
    print("\n".join(count_lines(data, sides) + ["", "Spot checks (most-mode fills, seed 7):"] + spot_lines(data, sides)))
