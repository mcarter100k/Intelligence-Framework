"""gold_h1_pullback_study.py — GPF-7, the owner's 38.2% pullback on the 1-hour chart
(docs/specs/gold_h1_pullback_spec.md, Part 2).

The trade loop is GPF-4 Way 1 with the chart as a setting (`Chart`): swing k, bar length, wait and hold.
At the 4-hour settings `run` equals the frozen GPF-4 runner trade for trade (spec 2.4), which is the proof
that only the chart changed. Every frozen runner (GPF-1, FRT-1, GPF-4, GST-1) is imported and never edited.
Every rule is written for a BUY; a SELL runs the same code on mirrored prices.
"""
import bisect
import os
import sys
from collections import Counter, namedtuple
from datetime import timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import gold_fib_with_trend_study as W  # noqa: E402  GPF-4: the frozen trade loop, imported unchanged
import gold_pullback_fib_study as P  # noqa: E402  GPF-1: the setup, the touch, the levels

F, T, C, Q = W.F, W.T, P.C, P.Q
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
        t = {"order_t": s["order_t"], "t_in": q_times[i], "side": s["side"], "fi": i, "entry": entry, "stop": stop, "target": target, "risk": risk}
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
