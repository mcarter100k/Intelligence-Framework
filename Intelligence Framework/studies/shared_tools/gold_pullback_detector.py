"""gold_pullback_detector.py — the first-pullback leg detector and its daily
context, as the gold studies use them (R39 depth, R48 legs, GLS-1 inputs, the
LTF structure study and the program screen).

Moved verbatim on 2026-12-10 from the retired 2005-2013 first-pullback study
(docs/specs/first_pullback_study_spec.md §4), so the gold studies keep the
exact detector they were run with. Pure functions; no I/O, no network.
"""
import bisect
import os
import statistics
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import history_study_convert as C  # noqa: E402  approved weekend rule

RANGE_BARS = 120               # 20 sessions x 6 H4 bars: the range extreme (spec §4.1)
MIN_IMPULSE_ATR = 2.0          # impulse size in D1 ATR (spec §4.2)
ATR_SESSIONS = 14              # D1 ATR, completed sessions only (spec §4.2)
TREND_SESSIONS = 65            # 13-week direction, completed sessions only (spec §4.3)
LEG_WINDOW = 60                # H4 bars after the anchor in which the fill may come (spec §4.2)


def session_table(d1c):
    """Converted D1 {open: (o,h,l,c)} -> (session days, closes, true ranges). TR[0] is None."""
    ts = sorted(d1c)
    days = [C.session_day(t) for t in ts]
    closes = [d1c[t][3] for t in ts]
    trs = [None]
    for k in range(1, len(ts)):
        _, h, l, _ = d1c[ts[k]]
        pc = closes[k - 1]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return days, closes, trs


def bar_context(opens, sess):
    """Per H4 bar: (D1 ATR, trend sign) from sessions strictly before the bar's own session.
    None while warming up."""
    days, closes, trs = sess
    atr, trend = [], []
    for t in opens:
        k = bisect.bisect_left(days, C.session_day(t))   # sessions completed before this bar's session
        atr.append(statistics.fmean(trs[k - ATR_SESSIONS:k]) if k - ATR_SESSIONS >= 1 else None)
        if k - 1 - TREND_SESSIONS >= 0:
            d = closes[k - 1] - closes[k - 1 - TREND_SESSIONS]
            trend.append(1 if d > 0 else -1 if d < 0 else 0)
        else:
            trend.append(None)
    return atr, trend


def find_entries(O, H, L, atr, trend, level, use_trend=True, window=LEG_WINDOW,
                 range_bars=RANGE_BARS, min_impulse=MIN_IMPULSE_ATR):
    """Long-side first-pullback entries (spec §4).

    Anchor: a bar whose low is strictly below every low of the previous range_bars-1 bars.
    Impulse extreme B: the highest high of the bars AFTER the anchor bar.
    Qualified: B - A >= min_impulse x D1 ATR (ATR fixed at the anchor).
    Order: from each H4 close at which the leg is qualified, a buy limit rests at
    B - level x (B - A) for the next bar. The first bar whose low reaches it is THE
    pullback: filled at min(open, level). It consumes the leg whether or not the trend
    filter lets the trade be taken. Fills are allowed on bars anchor+1 .. anchor+window.
    A new range low replaces the leg."""
    n = len(O)
    out, legs, leg = [], Counter(), None
    for i in range(n):
        if leg and leg["live"] and leg["qualified"] and i - leg["a"] <= window:
            A, B = leg["A"], leg["B"]
            lvl = B - level * (B - A)
            if L[i] <= lvl:
                leg["live"] = False
                legs["first touches"] += 1
                if not use_trend or (trend[i] is not None and trend[i] > 0):
                    out.append({"bar": i, "fill": min(O[i], lvl), "level": lvl, "A": A, "B": B,
                                "atr": leg["atr"], "anchor_bar": leg["a"], "gap_open": O[i] < lvl})
                    legs["entries"] += 1
                else:
                    legs["touches against the 13-week direction (no trade)"] += 1
        if i >= range_bars - 1 and L[i] < min(L[i - range_bars + 1:i]):
            if leg and leg["live"]:
                legs["replaced by a lower low before a touch"] += 1
            if atr[i] is None or trend[i] is None:
                legs["anchors in warm-up (skipped)"] += 1
                leg = None
                continue
            leg = {"a": i, "A": L[i], "atr": atr[i], "B": None, "qualified": False, "live": True}
            legs["anchors"] += 1
            continue
        if leg and leg["live"]:
            if i - leg["a"] >= window:
                leg["live"] = False
                legs["expired qualified" if leg["qualified"] else "expired unqualified"] += 1
                continue
            leg["B"] = H[i] if leg["B"] is None else max(leg["B"], H[i])
            if not leg["qualified"] and leg["B"] - leg["A"] >= min_impulse * leg["atr"]:
                leg["qualified"] = True
                legs["qualified impulses"] += 1
    return out, legs


def mirrored(bars, trend):
    """The short side as a long side: negate prices (high <-> low) and the trend sign."""
    return ([-x for x in bars["O"]], [-x for x in bars["L"]], [-x for x in bars["H"]],
            [-x for x in bars["C"]], [None if t is None else -t for t in trend])
