"""gold_round_levels_study.py — GRL-1: do round-number prices act as barriers
on gold? (docs/specs/gold_round_levels_spec.md). Descriptive.

usage:
  python3 -I gold_round_levels_study.py counts <XAU_USD_M5_USED.csv>

This file holds the COUNTS step only: approaches per tier and per control,
sessions, no bounce and no run computed (spec §5, §8). The full step is
written after review and sign-off.

Reads 2021-2026 (USED, learning only). Refuses STUDY data (spec §2).
"""
import csv
import math
import os
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

PT = ZoneInfo("America/Los_Angeles")
TOL_FRAC = 1e-4                 # tol = 0.01% of the level (spec §4)
GAP_TOLS = 5                    # previous close beyond 5 tol (spec §4)
FIXED_OFFSETS = (3.37, 6.63)    # spec §3
N_RANDOM, SEED = 20, 20261208
RANDOM_RANGES = ((1.50, 3.50), (6.50, 8.50))
MIN_YEAR = 2021                 # USED only (spec §2)


def tier(level):
    """$100, $50 or $10 for a multiple of 10; None otherwise."""
    m = round(level)
    if abs(level - m) > 1e-9 or m % 10:
        return None
    return 100 if m % 100 == 0 else 50 if m % 50 == 0 else 10


def random_offsets(n=N_RANDOM, seed=SEED):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        lo, hi = RANDOM_RANGES[rng.randrange(2)]
        out.append(round(rng.uniform(lo, hi), 2))
    return out


def far_from_fives(offset):
    """Every level M + offset (M a multiple of 10) is at least $1.50 from any $5 multiple."""
    r = offset % 5
    return min(r, 5 - r) >= 1.5 - 1e-9


def session_of(t_utc):
    """Gold's trading day: 3:00 PM PT to 2:00 PM PT the next day, named by its end date."""
    return (t_utc.astimezone(PT) + timedelta(hours=9)).date()


def tol(level):
    """0.01% of the level's size (spec §4)."""
    return TOL_FRAC * abs(level)


def levels_between(lo, hi, offset):
    """Levels 10*k + offset with lo < level <= hi, ascending."""
    k = math.floor((lo - offset) / 10) + 1
    out = []
    while True:
        lv = round(10 * k + offset, 2)
        if lv > hi:
            return out
        if lv > lo:
            out.append(lv)
        k += 1


def approaches(bars, offset):
    """[(bar index, level, 'below'|'above', session)] for one level family
    (offset 0 = round levels). First level in the bar's path on each side;
    first approach per level per session (spec §4)."""
    seen = set()
    out = []
    for i in range(1, len(bars)):
        c0 = bars[i - 1][4]
        t, _, h, l, _ = bars[i]
        sess = session_of(t)
        # from below: L - 5 tol > c0 and h >= L - tol; first such L above c0
        up = [L for L in levels_between(c0, h + 1.0, offset)
              if c0 < L - GAP_TOLS * tol(L) and h >= L - tol(L)]
        if up:
            L = up[0]
            if (sess, L) not in seen:
                seen.add((sess, L))
                out.append((i, L, "below", sess))
        dn = [L for L in levels_between(l - 1.0, c0, offset)
              if c0 > L + GAP_TOLS * tol(L) and l <= L + tol(L)]
        if dn:
            L = dn[-1]
            if (sess, L) not in seen:
                seen.add((sess, L))
                out.append((i, L, "above", sess))
    return out


def load(path):
    bars = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["time_utc"]).astimezone(timezone.utc)
            bars.append((t, float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"])))
    if not bars:
        raise SystemExit("no bars")
    if "STUDY" in os.path.basename(path).upper() or bars[0][0].year < MIN_YEAR:
        raise SystemExit("GRL-1 reads 2021-2026 (USED) only; refusing STUDY data (spec §2)")
    return bars


def counts(path):
    bars = load(path)
    print(f"GRL-1 counts: no bounce, no run. Bars {len(bars)}, "
          f"{bars[0][0]:%Y-%m-%d} -> {bars[-1][0]:%Y-%m-%d} UTC.\n")
    rnd = approaches(bars, 0.0)
    by_tier = defaultdict(list)
    for a in rnd:
        by_tier[tier(a[1])].append(a)
    sess_all = len({session_of(b[0]) for b in bars})
    print(f"Sessions in data: {sess_all}")
    ctrl = {o: approaches(bars, o) for o in FIXED_OFFSETS}
    ctrl_sess = {o: {a[3] for a in v} for o, v in ctrl.items()}
    print("\n| family | approaches | from below | from above | sessions with one | sessions shared with fixed controls |")
    print("|---|---|---|---|---|---|")
    both_fixed = ctrl_sess[FIXED_OFFSETS[0]] | ctrl_sess[FIXED_OFFSETS[1]]
    for tr in (100, 50, 10):
        a = by_tier[tr]
        d = Counter(x[2] for x in a)
        s = {x[3] for x in a}
        print(f"| round ${tr} | {len(a)} | {d['below']} | {d['above']} | {len(s)} | {len(s & both_fixed)} |")
    for o, a in ctrl.items():
        d = Counter(x[2] for x in a)
        print(f"| control +${o:.2f} | {len(a)} | {d['below']} | {d['above']} | {len(ctrl_sess[o])} | - |")
    offs = random_offsets()
    rc = [len(approaches(bars, o)) for o in offs]
    print(f"\nRandom control sets ({N_RANDOM}, offsets {min(offs):.2f}-{max(offs):.2f}): approaches median "
          f"{sorted(rc)[len(rc)//2]}, range {min(rc)}-{max(rc)}")
    win = Counter()
    for tr in (100, 50, 10):
        for i, *_ in by_tier[tr]:
            h = bars[i][0].astimezone(PT).hour
            win[(tr, 4 <= h < 8)] += 1
    print("\nRound approaches in the 4-8 AM PT window / rest: " + "; ".join(
        f"${tr}: {win[(tr, True)]} / {win[(tr, False)]}" for tr in (100, 50, 10)))
    print("\nCells under 20 sessions are INSUFFICIENT in the full run (spec §5).")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "counts":
        counts(sys.argv[2])
    else:
        raise SystemExit(__doc__)
