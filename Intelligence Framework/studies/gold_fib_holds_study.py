"""gold_fib_holds_study.py — GFH-1: do gold pullbacks hold at Fibonacci levels
more than at other prices? (docs/specs/gold_fib_holds_spec.md). Descriptive.

usage:
  python3 -I gold_fib_holds_study.py counts <archive_dir>

counts   legs per timeframe, span and direction, legs skipped for ATR history,
         and, on matched legs (a level and both controls eligible after
         confirmation), touches of each level and of its controls (spec §4.2,
         §8). Ambiguous and truncated legs are excluded. No turn ratio, no
         hold.

<archive_dir> is ~/intel_study_archives. STUDY is 2006-2013, USED 2021-04-27 ->
2026-09-09; the sealed 2014-01-01 -> 2021-04-26 block is refused, forward bars
and the 2026-09-10 boundary session are skipped and counted (spec §2). Prices
are integer milli-dollars so every tie is exact.
"""
import csv
import os
import statistics
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
MILLS = 1000
STUDY = (date(2006, 3, 19), date(2013, 12, 31))   # the archive's first bar, H1 (spec §2)
SEALED = (date(2014, 1, 1), date(2021, 4, 26))
USED = (date(2021, 4, 27), date(2026, 9, 9))
LEVELS = (23.6, 38.2, 50.0, 61.8, 78.6)            # spec §4
OFFSET = 6.0                                       # controls at x - 6 and x + 6 (spec §4)
W = 2.0                                            # band half-width, ratio points
WINDOW = 60                                        # pullback window, bars (spec §3.4)
ATR_N = 14
K = {"W": 2, "D": 3, "H4": 4, "H1": 5, "M15": 5, "M5": 5}   # spec §3.1
FILES = {
    "STUDY": {"D": "leg_data/study/XAU_USD_D.csv", "H4": "leg_data/study/XAU_USD_H4.csv",
              "H1": "leg_data/study/XAU_USD_H1.csv",
              "M15": "gold_m15_study/XAU_USD_M15_STUDY.csv",
              "M5": "gold_subhourly_study/XAU_USD_M5_STUDY.csv"},
    "USED": {"D": "leg_data/modern/XAU_USD_D.csv", "H4": "leg_data/modern/XAU_USD_H4.csv",
             "H1": "leg_data/modern/XAU_USD_H1.csv",
             "M15": "gold_subhourly_used/XAU_USD_M15_USED.csv",
             "M5": "gold_subhourly_used/XAU_USD_M5_USED.csv"},
}
ORDER = ("W", "D", "H4", "H1", "M15", "M5")


def session_of(t):
    """Gold session date: New York time + 7 h (spec §2)."""
    return (t.astimezone(NY) + timedelta(hours=7)).date()


def _mills(x):
    return int(round(float(x) * MILLS))


def load(path, span):
    """Bars (t, o, h, l, c) in milli-dollars, inside `span` (a (lo, hi) session
    pair). Refuses a sealed bar; skips bars after the span's end (forward and the
    boundary session) and returns how many it skipped (spec §2)."""
    bars, skipped = [], 0
    with open(path) as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["time_utc"]).astimezone(timezone.utc)
            s = session_of(t)
            if SEALED[0] <= s <= SEALED[1]:
                raise SystemExit(f"bar {t:%Y-%m-%d %H:%M} is in the sealed 2014-2021 block; refusing (spec §2)")
            if s > span[1]:
                skipped += 1
                continue
            if s < span[0]:
                raise SystemExit(f"bar {t:%Y-%m-%d %H:%M} before the span {span[0]}")
            bars.append((t, _mills(r["o"]), _mills(r["h"]), _mills(r["l"]), _mills(r["c"])))
    if not bars:
        raise SystemExit(f"no bars in {path}")
    return bars, skipped


def weekly(daily):
    """Weekly bars from daily bars, grouped by the ISO week of the session (spec §3.1)."""
    out, cur, key = [], None, None
    for t, o, h, l, c in daily:
        k = session_of(t).isocalendar()[:2]
        if k != key:
            if cur:
                out.append(tuple(cur))
            cur, key = [t, o, h, l, c], k
        else:
            cur[2], cur[3], cur[4] = max(cur[2], h), min(cur[3], l), c
    if cur:
        out.append(tuple(cur))
    return out


def mirror(bars):
    """Falls as rallies: negate prices, swap high and low (spec §3.3)."""
    return [(t, -o, -l, -h, -c) for t, o, h, l, c in bars]


def swing_highs(bars, k):
    """Indices i with h[i] > max(h[i-k..i-1]) and h[i] >= max(h[i+1..i+k]);
    confirmed at the close of bar i + k (spec §3.2)."""
    h = [b[2] for b in bars]
    return [i for i in range(k, len(h) - k)
            if h[i] > max(h[i - k:i]) and h[i] >= max(h[i + 1:i + k + 1])]


def atr(bars, i, n=ATR_N):
    """Mean true range of the n bars ending at i; None without n earlier bars."""
    if i < n:
        return None
    trs = [max(bars[j][2], bars[j - 1][4]) - min(bars[j][3], bars[j - 1][4])
           for j in range(i - n + 1, i + 1)]
    return sum(trs) / n


def legs(bars, k):
    """Rally legs: B a swing high above the previous swing high, A the lowest low
    strictly between them, size >= ATR14 at B (spec §3.3). Returns (legs, skipped
    for ATR history, skipped for size)."""
    out, no_atr, small = [], 0, 0
    sh = swing_highs(bars, k)
    for p, b in zip(sh, sh[1:]):
        if bars[b][2] <= bars[p][2] or b - p < 2:
            continue
        a = min(range(p + 1, b), key=lambda j: (bars[j][3], j))
        a_tr = atr(bars, b)
        if a_tr is None:
            no_atr += 1
            continue
        size = bars[b][2] - bars[a][3]
        if size < a_tr:
            small += 1
            continue
        out.append({"a": a, "b": b, "hb": bars[b][2], "la": bars[a][3], "size": size})
    return out, no_atr, small


def price_at(leg, x):
    """Price at ratio x (0 = extreme, 100 = origin), in milli-dollars as a float
    (spec §3.3)."""
    return leg["hb"] - (leg["size"] * x) / 100.0


def window_end(bars, leg):
    """(kind, index): 'resumed' at E, 'failed', 'ambiguous', 'timeout', or
    'truncated' when the data ends first (spec §3.4)."""
    b = leg["b"]
    for j in range(b + 1, min(b + WINDOW, len(bars) - 1) + 1):
        up, down = bars[j][2] > leg["hb"], bars[j][3] < leg["la"]
        if up and down:
            return "ambiguous", j
        if up:
            return "resumed", j
        if down:
            return "failed", j
    if b + WINDOW > len(bars) - 1:
        return "truncated", len(bars) - 1
    return "timeout", b + WINDOW


def eligible(bars, leg, k, x, end):
    """True if no low in bars B + 1 .. B + k (within the window) reached p(x) (spec §4.2)."""
    b, px = leg["b"], price_at(leg, x)
    return not any(bars[j][3] <= px for j in range(b + 1, min(b + k, end) + 1))


def touch(bars, leg, k, x, end):
    """First bar after confirmation (B + k) whose low reaches p(x), up to and
    including `end`; None if p(x) was already reached by B + k or never reached
    (spec §4.2)."""
    if not eligible(bars, leg, k, x, end):
        return None
    for j in range(leg["b"] + k + 1, end + 1):
        if bars[j][3] <= price_at(leg, x):
            return j
    return None


def count_cell(bars, k):
    """Counts for one timeframe and direction (rallies; call with mirror() for
    falls). Matched legs only: a level counts on a leg only if the level and both
    controls are eligible after confirmation (spec §4.2). Ambiguous and truncated
    legs are excluded (spec §3.4)."""
    lg, no_atr, small = legs(bars, k)
    kinds = Counter()
    matched, touches = Counter(), Counter()
    weeks = {(x, r): set() for x in LEVELS for r in ("level", "low", "high")}
    for leg in lg:
        kind, end = window_end(bars, leg)
        kinds[kind] += 1
        if kind in ("ambiguous", "truncated"):
            continue
        for x in LEVELS:
            xs = {"low": x - OFFSET, "level": x, "high": x + OFFSET}
            if not all(eligible(bars, leg, k, v, end) for v in xs.values()):
                continue
            matched[x] += 1
            wk = session_of(bars[min(leg["b"] + k, len(bars) - 1)][0]).isocalendar()[:2]
            for r, v in xs.items():
                if touch(bars, leg, k, v, end) is not None:
                    touches[(x, r)] += 1
                    weeks[(x, r)].add(wk)
    sizes = [leg["size"] / MILLS for leg in lg]
    return {"legs": len(lg), "no_atr": no_atr, "small": small, "kinds": kinds,
            "matched": matched, "touches": touches,
            "weeks": {key: len(v) for key, v in weeks.items()}, "sizes": sizes}


def counts(archive):
    print("# GFH-1 counts rev 1 (no turn ratio, no hold computed)\n")
    print("Matched legs: the level and both controls (x - 6, x + 6) eligible after confirmation (spec §4.2). "
          "Touches: the low reaches p(x) within the pullback window. Ambiguous and truncated legs excluded.\n")
    for span_name, span in (("STUDY", STUDY), ("USED", USED)):
        print(f"## {span_name} {span[0]} -> {span[1]}\n")
        data = {}
        for tf, rel in FILES[span_name].items():
            bars, skipped = load(os.path.join(archive, rel), span)
            data[tf] = bars
            print(f"- {tf}: {len(bars)} bars, {bars[0][0]:%Y-%m-%d} -> {bars[-1][0]:%Y-%m-%d}, "
                  f"skipped after the span: {skipped}")
        data["W"] = weekly(data["D"])
        print(f"- W: {len(data['W'])} bars built from D\n")
        print("| TF | k | direction | legs | ambiguous / truncated | median leg $ "
              "| matched legs 23.6 / 38.2 / 50 / 61.8 / 78.6 "
              "| touches level (low ctrl, high ctrl) | weeks with a level touch |")
        print("|---|---|---|---|---|---|---|---|---|")
        for tf in ORDER:
            for name, bars in (("rally", data[tf]), ("fall", mirror(data[tf]))):
                c = count_cell(bars, K[tf])
                med = statistics.median(c["sizes"]) if c["sizes"] else 0.0
                tch = " / ".join(f"{c['touches'][(x, 'level')]} ({c['touches'][(x, 'low')]}, {c['touches'][(x, 'high')]})"
                                 for x in LEVELS)
                print(f"| {tf} | {K[tf]} | {name} | {c['legs']} | {c['kinds']['ambiguous']} / {c['kinds']['truncated']} "
                      f"| {med:.2f} | " + " / ".join(str(c["matched"][x]) for x in LEVELS)
                      + f" | {tch} | " + " / ".join(str(c["weeks"][(x, 'level')]) for x in LEVELS) + " |")
        print()


def main(argv):
    if len(argv) == 3 and argv[1] == "counts":
        counts(argv[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
