"""gold_hourly_break_detector.py — the hourly two-close breakout detector (R43)
as the gold program screen uses it: confirmed hourly swings, fresh closes
beyond the live level with the next close as the fake test, the retest limit,
and the D1 ATR per hourly bar.

Moved verbatim on 2026-12-10 from the retired 2005-2013 breakout-confirmation
study (docs/specs/breakout_confirmation_study_spec.md §4), so the screen keeps
the exact detector it was run with. Pure functions; no I/O, no network.
"""
import bisect
import os
import statistics
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import history_study_convert as C  # noqa: E402  session day (17:00 New York)

K = 5                          # hourly swing: strict max of bars i-5 .. i+5 (spec §4.1)
ATR_SESSIONS = 14              # completed sessions only (spec §4.4)
RETEST_BARS = 12               # C limit rests on bars j+2 .. j+13 (spec §4.3)


def session_table(d1):
    """D1 {open: (o,h,l,c)} -> (session days, true ranges). TR[0] is None."""
    ts = sorted(d1)
    days = [C.session_day(t) for t in ts]
    trs = [None]
    for k in range(1, len(ts)):
        _, h, l, _ = d1[ts[k]]
        pc = d1[ts[k - 1]][3]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return days, trs


def bar_atr(opens, sess):
    """Per H1 bar: D1 ATR from the ATR_SESSIONS sessions completed before the bar's own
    session. None while warming up."""
    days, trs = sess
    out = []
    for t in opens:
        k = bisect.bisect_left(days, C.session_day(t))
        out.append(statistics.fmean(trs[k - ATR_SESSIONS:k]) if k - ATR_SESSIONS >= 1 else None)
    return out


def confirmed_swings(H, k=K):
    """Swing highs as (confirm_bar, swing_bar, price), in confirmation order."""
    out = []
    for i in range(k, len(H) - k):
        if all(H[i] > H[x] for x in range(i - k, i + k + 1) if x != i):
            out.append((i + k, i, H[i]))
    return out


def find_events(C_, H, k=K):
    """Events (fresh closes above the live level) and confirmations (spec §4.1-4.3)."""
    sw = confirmed_swings(H, k)
    events, counts = [], Counter()
    level, si, n = None, 0, len(C_)
    for j in range(n):
        while si < len(sw) and sw[si][0] < j:       # confirmed at a close before bar j
            if level is not None and level["live"]:
                counts["levels replaced unbroken"] += 1
            level = {"price": sw[si][2], "first": sw[si][0] + 1, "live": True}
            counts["swings confirmed"] += 1
            si += 1
        if level is None or not level["live"] or j < level["first"]:
            continue
        lvl = level["price"]
        if C_[j] > lvl and C_[j - 1] <= lvl:
            ev = {"bar": j, "level": lvl, "fake": None}
            if j + 1 < n:
                ev["fake"] = C_[j + 1] <= lvl
                if not ev["fake"]:
                    level["live"] = False
                    counts["levels broken (confirmed)"] += 1
            else:
                counts["events on the last bar (not traded)"] += 1
            events.append(ev)
    return events, counts


def retest_fill(O, L, conf_bar, lvl, window=RETEST_BARS):
    """The C limit: bars conf_bar+1 .. conf_bar+window. Returns (fill bar, price) or
    (None, 'expired' | 'end of data')."""
    for f in range(conf_bar + 1, conf_bar + 1 + window):
        if f >= len(O):
            return None, "end of data"
        if L[f] <= lvl:
            return f, min(O[f], lvl)
    return None, "expired"
