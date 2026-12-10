"""gold_level_break_detector.py — daily and weekly level breaks (R44) as the
gold program screen uses them: hourly bars with their completed-session index
and D1 ATR, the D1 (k=3) and weekly (k=2) swing levels with their lives, the
daily structure trend, and fresh hourly closes above live levels.

Moved verbatim on 2026-12-10 from the retired 2005-2013 higher-timeframe
breakout study (docs/specs/htf_breakout_study_spec.md §4), so the screen keeps
the exact detector it was run with. Pure functions; no I/O, no network.
"""
import bisect
import os
import sys
from collections import Counter
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gold_hourly_break_detector as B1  # noqa: E402  swings, D1 ATR (moved verbatim)
import history_study_convert as C  # noqa: E402  session day

K_D, K_W = 3, 2                 # playbook swing k: daily 3, weekly 2 (spec §4.1)
D_AGE, W_AGE = 120, 520         # level life in sessions after the swing (spec §4.1)


def prepare(h1, d1):
    opens = sorted(h1)
    bars = {"opens": opens, "O": [h1[t][0] for t in opens], "H": [h1[t][1] for t in opens],
            "L": [h1[t][2] for t in opens], "C": [h1[t][3] for t in opens]}
    ts = sorted(d1)
    sess = {"days": [C.session_day(t) for t in ts], "H": [d1[t][1] for t in ts], "L": [d1[t][2] for t in ts]}
    bars["k"] = [bisect.bisect_left(sess["days"], C.session_day(t)) for t in opens]   # completed sessions
    bars["atr"] = B1.bar_atr(opens, B1.session_table(d1))
    return bars, sess


def weeks(sess):
    """Weekly bars from sessions: (high, low, index of the week's last session)."""
    out, cur = [], None
    for i, d in enumerate(sess["days"]):
        key = d - timedelta(days=d.weekday())
        if cur is None or key != cur[0]:
            cur = [key, sess["H"][i], sess["L"][i], i]
            out.append(cur)
        else:
            cur[1], cur[2], cur[3] = max(cur[1], sess["H"][i]), min(cur[2], sess["L"][i]), i
    return [(w[1], w[2], w[3]) for w in out]


def htf_levels(sess):
    """Long-side levels (swing highs): D1 k=3 and weekly k=2, with the completed-session
    count from which each is usable and the count at which it expires (spec §4.1)."""
    lv = []
    for conf, s, p in B1.confirmed_swings(sess["H"], K_D):
        lv.append({"price": p, "src": "D", "usable_k": conf + 1, "expire_k": s + D_AGE})
    wk = weeks(sess)
    for conf, w, p in B1.confirmed_swings([x[0] for x in wk], K_W):
        lv.append({"price": p, "src": "W", "usable_k": wk[conf][2] + 1, "expire_k": wk[w][2] + W_AGE})
    lv.sort(key=lambda x: (x["usable_k"], x["price"]))
    for x in lv:
        x["consumed_bar"] = None
    return lv


def trend_by_k(sess, nk):
    """Daily structure from D1 swings usable at each completed-session count k:
    +1 higher high and higher low, -1 lower high and lower low, 0 otherwise (spec §4.3)."""
    hs = [(c + 1, p) for c, s, p in B1.confirmed_swings(sess["H"], K_D)]
    ls = [(c + 1, -p) for c, s, p in B1.confirmed_swings([-x for x in sess["L"]], K_D)]
    out = []
    for k in range(nk + 1):
        h = [p for u, p in hs if u <= k][-2:]
        l = [p for u, p in ls if u <= k][-2:]
        if len(h) < 2 or len(l) < 2:
            out.append(0)
        elif h[1] > h[0] and l[1] > l[0]:
            out.append(1)
        elif h[1] < h[0] and l[1] < l[0]:
            out.append(-1)
        else:
            out.append(0)
    return out


def mirror_sess(sess):
    return {"days": sess["days"], "H": [-x for x in sess["L"]], "L": [-x for x in sess["H"]]}


def find_events(Cl, kk, levels):
    """Fresh closes above live levels (spec §4.2). Marks consumed_bar on levels."""
    active, li, events, counts = [], 0, [], Counter()
    for j in range(1, len(Cl)):
        k = kk[j]
        while li < len(levels) and levels[li]["usable_k"] <= k:
            lv = levels[li]
            li += 1
            if Cl[j - 1] > lv["price"]:
                lv["consumed_bar"] = j
                counts["levels already exceeded when usable"] += 1
            else:
                active.append(lv)
                counts[f"levels usable ({lv['src']})"] += 1
        keep = [x for x in active if x["expire_k"] > k]
        counts["levels expired unbroken"] += len(active) - len(keep)
        active = keep
        crossed = [x for x in active if Cl[j - 1] <= x["price"] < Cl[j]]
        if not crossed:
            continue
        lv = max(crossed, key=lambda x: x["price"])
        if j + 1 >= len(Cl):
            counts["events on the last bar (not traded)"] += 1
            continue
        fake = Cl[j + 1] <= lv["price"]
        events.append({"bar": j, "level": lv["price"], "src": lv["src"], "fake": fake})
        if not fake:
            for x in active:
                if x["price"] <= Cl[j + 1]:
                    x["consumed_bar"] = j + 1
            counts["levels consumed by confirmations"] += sum(x["price"] <= Cl[j + 1] for x in active)
            active = [x for x in active if x["price"] > Cl[j + 1]]
    return events, counts
