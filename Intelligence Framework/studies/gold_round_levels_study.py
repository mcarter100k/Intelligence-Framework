"""gold_round_levels_study.py — GRL-1: do round-number prices act as barriers
on gold? (docs/specs/gold_round_levels_spec.md). Descriptive.

usage:
  python3 -I gold_round_levels_study.py counts <XAU_USD_M5_USED.csv>

This file holds the COUNTS step only: approaches per tier and per control,
exclusions, sessions; no bounce and no run computed (spec §5, §8). The full
step is written after review and sign-off.

Reads 2021-04-27 → 2026-09-09 (USED, learning only); refuses anything else.
Prices are handled in integer milli-dollars so every tie is exact (review L1).
"""
import csv
import os
import random
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

PT = ZoneInfo("America/Los_Angeles")
MILLS = 1000                    # integer milli-dollars
GRID = 10 * MILLS               # every family is a $10 grid
TOL_DEN, GAP_TOLS = 10000, 5    # tol = |L| / 10000 (0.01%); gap 5 tol (spec §4)
FIXED_OFFSETS = (3.37, 6.63)    # spec §3
N_RANDOM, SEED = 20, 20261208
RANDOM_RANGES = ((1.50, 3.50), (6.50, 8.50))
SPAN = (date(2021, 4, 27), date(2026, 9, 9))    # USED only (spec §2)
STEP = timedelta(minutes=5)
H_BARS = {15: 3, 30: 6, 60: 12}  # horizon = close of bar t+n, measured from bar t's close (spec §4)


def mills(x):
    return round(x * MILLS)


def tier(level):
    """$100, $50 or $10 for a multiple of 10 (dollars); None otherwise."""
    m = mills(level)
    if m % GRID:
        return None
    return 100 if m % (100 * MILLS) == 0 else 50 if m % (50 * MILLS) == 0 else 10


def random_offsets(n=N_RANDOM, seed=SEED):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        lo, hi = RANDOM_RANGES[rng.randrange(2)]
        out.append(round(rng.uniform(lo, hi), 2))
    return out


def far_from_fives(offset):
    """Every level M + offset (M a multiple of 10) is at least $1.50 from any $5 multiple."""
    r = mills(offset) % (5 * MILLS)
    return min(r, 5 * MILLS - r) >= 1500


def session_of(t_utc):
    """Gold's trading day: 3:00 PM PT to 2:00 PM PT the next day, named by its end date."""
    return (t_utc.astimezone(PT) + timedelta(hours=9)).date()


def levels_between(lo, hi, offset):
    """Levels (dollars) 10*k + offset with lo < level <= hi, ascending."""
    lo_m, hi_m, off = mills(lo), mills(hi), mills(offset)
    k = (lo_m - off) // GRID + 1
    out = []
    while GRID * k + off <= hi_m:
        lv = GRID * k + off
        if lv > lo_m:
            out.append(lv / MILLS)
        k += 1
    return out


# exact comparisons in mills: tol = |L| / TOL_DEN, so x < L - n*tol  <=>  TOL_DEN*x < TOL_DEN*L - n*|L|
def _below(x, L, n):
    return TOL_DEN * x < TOL_DEN * L - n * abs(L)


def _above(x, L, n):
    return TOL_DEN * x > TOL_DEN * L + n * abs(L)


def approaches(bars, offset, stats=None):
    """[(bar index, level $, 'below'|'above', session)] for one level family
    (offset 0 = round levels), entry rules only (spec §4):
    - from below: previous close below L - 5 tol, bar high reaches L - tol;
      from above, the mirror; the first level in the bar's path on each side;
    - the FIRST approach to a level in a session decides that level for the
      session; it is excluded (and counted in `stats`) when bar t opens
      already at or beyond L - tol (a gap open), or when bar t does not
      follow the previous bar by exactly 5 minutes."""
    stats = stats if stats is not None else Counter()
    seen, out = set(), []
    for i in range(1, len(bars)):
        c0 = mills(bars[i - 1][4])
        t, o, h, l, _ = bars[i]
        o, h, l = mills(o), mills(h), mills(l)
        sess = session_of(t)
        found = []
        up = [mills(L) for L in levels_between(c0 / MILLS, h / MILLS + 1.0, offset)]
        up = [L for L in up if _below(c0, L, GAP_TOLS) and not _below(h, L, 1)]
        if up:
            found.append((up[0], "below", not _below(o, up[0], 1)))
        dn = [mills(L) for L in levels_between(l / MILLS - 1.0, c0 / MILLS, offset)]
        dn = [L for L in dn if _above(c0, L, GAP_TOLS) and not _above(l, L, 1)]
        if dn:
            found.append((dn[-1], "above", not _above(o, dn[-1], 1)))
        for L, side, gap_open in found:
            if (sess, L) in seen:
                continue
            seen.add((sess, L))
            if t - bars[i - 1][0] != STEP:
                stats["excluded_time_gap"] += 1
            elif gap_open:
                stats["excluded_gap_open"] += 1
            else:
                out.append((i, L / MILLS, side, sess))
    return out


def window_ok(bars, i, n):
    """Bars i+1 .. i+n exist, each 5 minutes after the last, in bar i's session."""
    if i + n >= len(bars):
        return False
    s = session_of(bars[i][0])
    return all(bars[j][0] - bars[j - 1][0] == STEP and session_of(bars[j][0]) == s
               for j in range(i + 1, i + n + 1))


def load(path):
    if "STUDY" in os.path.basename(path).upper():
        raise SystemExit("GRL-1 reads 2021-2026 (USED) only; refusing STUDY data (spec §2)")
    bars = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["time_utc"]).astimezone(timezone.utc)
            if not SPAN[0] <= t.date() <= SPAN[1]:
                raise SystemExit(f"bar {t:%Y-%m-%d} outside 2021-04-27..2026-09-09; refusing STUDY data (spec §2)")
            bars.append((t, float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"])))
    if not bars:
        raise SystemExit("no bars")
    return bars


def counts(path):
    bars = load(path)
    print(f"GRL-1 counts: no bounce, no run. Bars {len(bars)}, "
          f"{bars[0][0]:%Y-%m-%d} -> {bars[-1][0]:%Y-%m-%d} UTC; sessions "
          f"{len({session_of(b[0]) for b in bars})}.\n")
    print("| family | events | from below | from above | sessions | window ok 15 / 30 / 60 min |")
    print("|---|---|---|---|---|---|")
    excl = []
    for name, off in [("round", 0.0)] + [(f"control +${o:.2f}", o) for o in FIXED_OFFSETS]:
        st = Counter()
        ev = approaches(bars, off, st)
        excl.append(f"{name}: gap open {st['excluded_gap_open']}, time gap {st['excluded_time_gap']}")
        groups = ([(f"round ${tr}", [e for e in ev if tier(e[1]) == tr]) for tr in (100, 50, 10)]
                  if off == 0 else [(name, ev)])
        for gname, g in groups:
            d = Counter(e[2] for e in g)
            w = [sum(window_ok(bars, e[0], H_BARS[h]) for e in g) for h in (15, 30, 60)]
            print(f"| {gname} | {len(g)} | {d['below']} | {d['above']} | {len({e[3] for e in g})} "
                  f"| {w[0]} / {w[1]} / {w[2]} |")
    print("\nExcluded first approaches: " + "; ".join(excl))
    offs = random_offsets()
    rc = sorted(len(approaches(bars, o)) for o in offs)
    print(f"\nRandom control sets ({N_RANDOM}, offsets {min(offs):.2f}-{max(offs):.2f}): events median "
          f"{rc[len(rc) // 2]}, range {rc[0]}-{rc[-1]}")
    rng = Counter()
    for b in bars:
        rng[(b[0].year, (b[2] - b[3]) < 3.37)] += 1
    print("\nBars with range under $3.37 (resolution subset), by year: " + "; ".join(
        f"{y}: {rng[(y, True)]}/{rng[(y, True)] + rng[(y, False)]}" for y in sorted({k[0] for k in rng})))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "counts":
        counts(sys.argv[2])
    else:
        raise SystemExit(__doc__)
