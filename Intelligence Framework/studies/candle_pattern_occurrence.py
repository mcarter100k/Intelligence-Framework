"""candle_pattern_occurrence.py — how candlestick patterns behave on gold's
candles, and how often the live engulfing rule's decision turns on a tiny
open difference (owner rulings 2026-11-30, T1 and T2; finding R51, incident
I34).

EXPLORATORY MEASUREMENT, NOT PRE-REGISTERED. The bucket thresholds below were
chosen after the first look at the data. Descriptive only: counts of candle
shapes, no outcomes, no R, no edge claimed.

usage:
  python3 -I studies/candle_pattern_occurrence.py live
      stdlib only (the framework's Python). The live rule
      (entry_confirmation._detect_engulfing, imported read-only): how many of
      its refusals missed the open line by less than a small amount.
  <python with TA-Lib> -I studies/candle_pattern_occurrence.py talib
      every TA-Lib pattern function, exact definitions, on gold. TA-Lib has
      no package for the framework's Python 3.14 (2026-11-30); the recorded
      run used TA-Lib 0.8.1 under Python 3.9.6.

Data: 2021-04-26 onward only (USED: learning, never proof). Hash-pinned
archives under ~/intel_study_archives. Reads only; writes nothing.

Penny test: close every small open gap (open := previous close) and rerun
the pattern. A firing that disappears is "lost", a new one is "gained";
changed% = (lost + gained) / original firings. Two tolerances: a fixed $0.10
(the 2026-11-30 rulings' line), and a relative one modelled on TA-Lib's own
"Equal" setting: 5% of the mean high-low of the 5 candles before the open.
"""
import csv
import hashlib
import os
import sys

_PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT not in sys.path:
    sys.path.insert(0, _PROJECT)

ARCH = os.path.expanduser("~/intel_study_archives")
# name -> (path, sha256, USED filter on a 'span' column, price of one unit, unit name)
DATA = {
    "gold D": ("research_archive_legs/XAU_USD_D.csv",
               "6202a13d86459d2d3453c31ea9ddf40a3aca44243a6d4ff75bf3d0c165d0e3ca", True, 1.0, "$"),
    "gold H4": ("research_archive_legs/XAU_USD_H4.csv",
                "e101117de1af589820a10eb4b5e65b30a4f294e9ee7683ac1baf8a8c02f0011c", True, 1.0, "$"),
    "gold H1": ("research_archive_legs/XAU_USD_H1.csv",
                "eabec6652e055540b256aa743971a1a5aa5cbb459e94b4887da6f28b8e02a4be", True, 1.0, "$"),
    "gold M30": ("gold_subhourly_used/XAU_USD_M30_USED.csv",
                 "3f8636bc08cbfd6e193d21cc01147066524e8ff52975ba7ea697df1f1f18a828", False, 1.0, "$"),
    "gold M15": ("gold_subhourly_used/XAU_USD_M15_USED.csv",
                 "ccc62418068d6f80fde399643b756638750fdd33c05a78bb9f1d882761ddc7f3", False, 1.0, "$"),
    "GBP/AUD H1": ("modern_data/GBP_AUD_H1.csv",
                   "7c8f899f31e4f1f4d92e6c932d202ff8d3375bd5c69eb8d684b8b3f5c3509fed", False, 0.0001, "pips"),
    "GBP/JPY H1": ("modern_data/GBP_JPY_H1.csv",
                   "f0d2437c79778e9fbe003282a7d4f3ec5301b14b54f179f26a1c9640597e1cd3", False, 0.01, "pips"),
}
GOLD = ("gold D", "gold H4", "gold H1", "gold M30", "gold M15")
LIVE_TOLS = {"$": (0.10,), "pips": (0.1, 1.0)}
ABS_TOL = 0.10
REL_FRAC, REL_N = 0.05, 5


def verify(path, sha):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    if h.hexdigest() != sha:
        raise SystemExit(f"hash mismatch: {path}")


def load(name):
    rel, sha, used_only, unit, uname = DATA[name]
    path = os.path.join(ARCH, rel)
    verify(path, sha)
    with open(path, newline="") as f:
        rows = [r for r in csv.DictReader(f) if not used_only or r["span"] == "USED"]
    O, H, L, C = ([float(r[k]) for r in rows] for k in "ohlc")
    return rows[0]["time_utc"][:10], rows[-1]["time_utc"][:10], O, H, L, C


def snap_abs(O, C, tol=ABS_TOL):
    """Opens within tol of the previous close become that close."""
    return [O[0]] + [C[i - 1] if abs(O[i] - C[i - 1]) < tol else O[i] for i in range(1, len(O))]


def snap_rel(O, H, L, C, frac=REL_FRAC, n=REL_N):
    """As snap_abs, tolerance = frac x mean high-low of the n candles before i."""
    out = list(O)
    for i in range(n, len(O)):
        tol = frac * sum(H[j] - L[j] for j in range(i - n, i)) / n
        if abs(O[i] - C[i - 1]) < tol:
            out[i] = C[i - 1]
    return out


def bucket(rate_per_1k, firings, changed_pct):
    """Exploratory thresholds, chosen after the first look (see module docstring)."""
    if firings < 10 or rate_per_1k < 0.5:
        return "NEAR-ZERO"
    if changed_pct > 50:
        return "PENNY-DRIVEN"
    if changed_pct > 10:
        return "PARTLY"
    return "STABLE"


def open_miss(O, C, i, bull):
    """How far candle i's open missed the live rule's open line (> 0 = refused)."""
    pbh, pbl = max(O[i - 1], C[i - 1]), min(O[i - 1], C[i - 1])
    return O[i] - pbl if bull else pbh - O[i]


def close_side(O, C, i, bull):
    pbh, pbl = max(O[i - 1], C[i - 1]), min(O[i - 1], C[i - 1])
    return (C[i] > O[i] and C[i] >= pbh) if bull else (C[i] < O[i] and C[i] <= pbl)


def live_open_side(O, H, L, C, unit, tols, detect=None):
    """Live-rule fires, and refusals whose open missed the line by < each tol
    (in units). With detect, every candle's call is checked against it."""
    fires, near, misses = 0, {t: 0 for t in tols}, []
    for i in range(1, len(C)):
        if detect is not None:
            got = detect(H[i - 1:i + 1], L[i - 1:i + 1], O[i - 1:i + 1], C[i - 1:i + 1])
        hit = ""
        for bull in (True, False):
            if not close_side(O, C, i, bull):
                continue
            m = open_miss(O, C, i, bull)
            if m <= 0:
                fires += 1
                hit = "LONG" if bull else "SHORT"
            else:
                misses.append(m / unit)
                for t in tols:
                    near[t] += m / unit < t
        if detect is not None and (got["detected"], got["direction"]) != (bool(hit), hit):
            raise SystemExit(f"live rule disagrees with this measurement at candle {i}")
    misses.sort()
    return {"fires": fires, "near": near, "refused": len(misses),
            "median_miss": misses[len(misses) // 2] if misses else float("nan")}


def live_main():
    from entry_confirmation import _detect_engulfing
    print("LIVE ENGULFING RULE (entry_confirmation._detect_engulfing): open-side near misses")
    print("Every candle's call cross-checked against the live function; a disagreement aborts.")
    for name in DATA:
        first, last, O, H, L, C = load(name)
        unit, uname = DATA[name][3], DATA[name][4]
        r = live_open_side(O, H, L, C, unit, LIVE_TOLS[uname], detect=_detect_engulfing)
        parts = [f"missed by under {t} {uname}: {r['near'][t]} = "
                 f"{100 * r['near'][t] / (r['fires'] + r['near'][t]):.0f}% of (fires + these)"
                 for t in LIVE_TOLS[uname]]
        print(f"{name} [{first}..{last}] candles {len(C)}: fires {r['fires']}; refused {r['refused']} "
              f"(median miss {r['median_miss']:.3f} {uname}); " + "; ".join(parts))
    return 0


def talib_main():
    import numpy as np
    import talib

    funcs = talib.get_function_groups()["Pattern Recognition"]
    print(f"TA-LIB {talib.__version__}, {len(funcs)} pattern functions, exact definitions; "
          f"Python {sys.version.split()[0]}")
    for name in GOLD:
        first, last, *ohlc = load(name)
        O, H, L, C = (np.array(x) for x in ohlc)
        n = len(C)
        variants = {"abs": np.array(snap_abs(list(O), list(C))),
                    "rel": np.array(snap_rel(list(O), list(H), list(L), list(C)))}
        print(f"\n## {name}: {n} candles, {first} -> {last}")
        print("pattern | per 1,000 | firings | $0.10: lost, gained, changed% | relative: lost, gained, "
              "changed% | bucket ($0.10) | bucket (relative)")
        tally = {"abs": {}, "rel": {}}
        for f in funcs:
            fn = getattr(talib, f)
            a = fn(O, H, L, C)
            fa = a != 0
            k = int(fa.sum())
            rate = 1000 * k / n
            cells = [f[3:], f"{rate:.2f}", str(k)]
            for v, O2 in variants.items():
                b = fn(O2, H, L, C)
                fb = b != 0
                same = fa & fb & (np.sign(a) == np.sign(b))
                lost, gained = int((fa & ~same).sum()), int((fb & ~same).sum())
                ch = 100 * (lost + gained) / k if k else 0.0
                cells.append(f"{lost}, {gained}, {ch:.0f}%")
                tally[v].setdefault(bucket(rate, k, ch), []).append(f[3:])
            cells += [bucket(rate, k, float(cells[3].split(", ")[2][:-1])),
                      bucket(rate, k, float(cells[4].split(", ")[2][:-1]))]
            print(" | ".join(cells))
        for v, label in (("abs", "$0.10"), ("rel", "relative")):
            print(f"buckets ({label}): " + "; ".join(
                f"{b} {len(tally[v].get(b, []))}" for b in ("STABLE", "PARTLY", "PENNY-DRIVEN", "NEAR-ZERO")))
        # engulfing: exact TA-Lib vs the close-only variant (open condition removed)
        t = talib.CDLENGULFING(O, H, L, C)
        Op, Cp, O1, C1 = O[:-1], C[:-1], O[1:], C[1:]
        white, pwhite = C1 >= O1, Cp >= Op
        bull_x = white & ~pwhite & (((C1 >= Op) & (O1 < Cp)) | ((C1 > Op) & (O1 <= Cp)))
        bear_x = ~white & pwhite & (((O1 >= Cp) & (C1 < Op)) | ((O1 > Cp) & (C1 <= Op)))
        # TA-Lib's lookback is 2: it gives no output for candle 1
        if not (np.array_equal(bull_x[1:], t[2:] > 0) and np.array_equal(bear_x[1:], t[2:] < 0)):
            raise SystemExit("engulfing reimplementation disagrees with TA-Lib")
        bull_x[0] = bear_x[0] = False
        bull_c, bear_c = white & ~pwhite & (C1 >= Op), ~white & pwhite & (C1 <= Op)
        gap = np.abs(O1 - Cp)
        for side, x, c in (("bullish", bull_x, bull_c), ("bearish", bear_x, bear_c)):
            d = c & ~x
            nd, sub = int(d.sum()), int((d & (gap < ABS_TOL)).sum())
            med = float(np.median(gap[d])) if nd else float("nan")
            print(f"ENGULFING {side}: exact {int(x.sum())} ({1000 * x.sum() / n:.1f} per 1,000) | close-only "
                  f"{int(c.sum())} ({1000 * c.sum() / n:.1f} per 1,000) | difference {nd}, of which {sub} "
                  f"({100 * sub / nd if nd else 0:.0f}%) opened under $0.10 from the previous close; "
                  f"median gap ${med:.3f}")
    return 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "live":
        sys.exit(live_main())
    if mode == "talib":
        sys.exit(talib_main())
    sys.exit("usage: candle_pattern_occurrence.py live|talib")
