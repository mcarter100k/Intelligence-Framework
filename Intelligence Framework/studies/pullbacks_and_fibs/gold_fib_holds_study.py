"""gold_fib_holds_study.py — GFH-1: do gold pullbacks hold at Fibonacci levels
more than at other prices? (docs/specs/gold_fib_holds_spec.md). Descriptive.

usage:
  python3 -I gold_fib_holds_study.py counts <archive_dir>
  python3 -I gold_fib_holds_study.py full <archive_dir> <report.md>

counts   legs per timeframe, span and direction, legs skipped for ATR history,
         and, on matched legs (a level and both controls eligible after
         confirmation), touches of each level and of its controls (spec §4.2,
         §8). Ambiguous and truncated legs are excluded. No turn ratio, no
         hold.
full     the one pre-registered run (spec §4-§6): refuses unless the spec's
         sha256 equals SPEC_SHA, and refuses if the report exists.

<archive_dir> is ~/intel_study_archives. STUDY is 2006-2013, USED 2021-04-27 ->
2026-09-09; the sealed 2014-01-01 -> 2021-04-26 block is refused, forward bars
and the 2026-09-10 boundary session are skipped and counted (spec §2). Prices
are integer milli-dollars so every tie is exact.
"""
import bisect
import csv
import hashlib
import os
import statistics
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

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
        out.append({"a": a, "b": b, "hb": bars[b][2], "la": bars[a][3], "size": size, "atr": a_tr})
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


# ── full step (spec §4-§6) ────────────────────────────────────────────────────

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
SPEC = os.path.join(study_paths.PROJECT_ROOT, "docs", "specs", "gold_fib_holds_spec.md")
# 2026-12-10 owner ruling (gold only): spec background lines removed, no rule changed;
# old -> new: b8ff2338525ed8c0af9b4a35481b34d299376000e2b57f5d6d7e4b86fc1a6c95 (as frozen and run; git 9e97244) -> 30d1d64d0bdebd4b431b1352063227d270b1a9e3cf832a415aae420570bb7650
SPEC_SHA = "30d1d64d0bdebd4b431b1352063227d270b1a9e3cf832a415aae420570bb7650"  # FROZEN rev 2, Wed 9 Dec 2026 (owner: "approve the fib spec")
PT = ZoneInfo("America/Los_Angeles")
D_BAR = 8.0                                        # the 1:1 barrier, ratio points (spec §4.2)
PLACEBOS = (12.0, 17.0, 29.0, 44.0, 56.0, 72.0, 88.0)
THIRDS = (33.3, 66.7)
OFFSET_SENS = 8.0                                  # controls at +-8 (spec §4.4)
NEWX_BRK = 2.0                                     # new-extreme hold and bounce break at p(x + 2) (spec §4.3)
BOUNCE = 20.0                                      # bounce target p(x - 20)
N_BOOT, SEED, CONF = 10_000, 20261209, 0.90
MIN_WEEKS = 20
PRIMARY_TF = ("H4", "H1", "M15")
PRIMARY_LEVELS = (38.2, 50.0, 61.8, 78.6)
M_PRIMARY = 12
BLOCK = {"W": 52, "D": 13, "H4": 4, "H1": 1, "M15": 1, "M5": 1}       # weeks per block (spec §5)
LOWER = {"W": "D", "D": "H4", "H4": "H1", "H1": "M15", "M15": "M5"}   # spec §4.3
BAR = {"W": timedelta(days=7), "D": timedelta(days=1), "H4": timedelta(hours=4),
       "H1": timedelta(hours=1), "M15": timedelta(minutes=15), "M5": timedelta(minutes=5)}
INTRADAY = ("H4", "H1", "M15", "M5")
RELEASE_FILES = {"STUDY": ("archive", "us_events_2005_2013/us_events_2005_2013.csv"),
                 "USED": ("here", "us_events_2021_2026.csv")}
RELEASE_PAD = timedelta(minutes=15)
MEASURES = ("q2", "close", "ltf", "newx", "bounce")
GRADED = ("hold", "break")


def key(v):
    return round(v, 4)


def ratio_of(leg, p):
    """r(p) = (hB - p) / (hB - lA) x 100 (spec §3.3)."""
    return (leg["hb"] - p) * 100.0 / leg["size"]


def barrier(bars, t, up_px, dn_px, n=WINDOW):
    """Outcome after a touch at bar t of a rally leg (spec §4.2): 'hold' if a high reaches up_px
    before a low reaches dn_px. On the touch bar only the low counts (its high may come before the
    touch), and a touch bar reaching both is 'ambiguous'. On later bars (t + 1 .. t + n) a bar
    reaching both is 'ambiguous'. 'timeout' without either; 'truncated' if the data ends first."""
    if bars[t][3] <= dn_px:
        return "ambiguous" if bars[t][2] >= up_px else "break"
    last = min(t + n, len(bars) - 1)
    for j in range(t + 1, last + 1):
        up, dn = bars[j][2] >= up_px, bars[j][3] <= dn_px
        if up and dn:
            return "ambiguous"
        if up:
            return "hold"
        if dn:
            return "break"
    return "truncated" if t + n > len(bars) - 1 else "timeout"


def close_barrier(bars, t, up_px, dn_px, stop, complete):
    """Close version (spec §4.3): 'hold' if a high reaches up_px; 'break' only when a bar closes at
    or beyond dn_px. On the start bar t a high does not count, and a start bar that closes beyond
    dn_px while its high reaches up_px is 'ambiguous'. On a later bar a high reaching up_px comes
    no later than its close, so it holds. Scans bars t .. stop - 1; then 'timeout' if the span was
    complete, else 'truncated'."""
    if bars[t][4] <= dn_px:
        return "ambiguous" if bars[t][2] >= up_px else "break"
    for j in range(t + 1, stop):
        if bars[j][2] >= up_px:
            return "hold"
        if bars[j][4] <= dn_px:
            return "break"
    return "timeout" if complete else "truncated"


def ltf_close(bars, t, ltf, ltf_times, px, up_px, dn_px):
    """Close version on the next timeframe down (spec §4.3). Starts at the first lower bar opening
    at or after the touch bar's open whose low reaches px, and runs to the open of the higher bar
    t + WINDOW + 1 (the touch bar plus 60 bars). 'ltf_missing' if no lower bars fall in that span,
    'ltf_no_touch' if none reaches px."""
    t_end = bars[t + WINDOW + 1][0] if t + WINDOW + 1 < len(bars) else None
    i = bisect.bisect_left(ltf_times, bars[t][0])
    j = len(ltf_times) if t_end is None else bisect.bisect_left(ltf_times, t_end)
    if i >= j:
        return "ltf_missing"
    q = next((q for q in range(i, j) if ltf[q][3] <= px), None)
    if q is None:
        return "ltf_no_touch"
    return close_barrier(ltf, q, up_px, dn_px, j, t_end is not None and j < len(ltf_times))


def leg_records(bars, leg, k, end, ratios, ltf=None, ltf_times=None):
    """{ratio key: None if not eligible at B + k, else {"t": touch index or None, "gap": bool,
    and one outcome per measure}} for one leg (spec §4.2, §4.3). The touch search uses the running
    minimum of the lows after B + k, which gives the same bar as touch()."""
    b = leg["b"]
    pre = [bars[j][3] for j in range(b + 1, min(b + k, end) + 1)]
    pre_min = min(pre) if pre else float("inf")
    neg, m = [], float("inf")
    for j in range(b + k + 1, end + 1):
        m = min(m, bars[j][3])
        neg.append(-m)
    out = {}
    for v in ratios:
        px = price_at(leg, v)
        if pre_min <= px:
            out[key(v)] = None
            continue
        i = bisect.bisect_left(neg, -px)
        if i >= len(neg):
            out[key(v)] = {"t": None}
            continue
        t = b + k + 1 + i
        rec = {"t": t, "gap": bars[t][1] <= px}
        if not rec["gap"]:
            up, dn = price_at(leg, v - D_BAR), price_at(leg, v + D_BAR)
            last = min(t + WINDOW, len(bars) - 1)
            rec["q2"] = barrier(bars, t, up, dn)
            rec["close"] = close_barrier(bars, t, up, dn, last + 1, t + WINDOW <= len(bars) - 1)
            rec["ltf"] = ltf_close(bars, t, ltf, ltf_times, px, up, dn) if ltf is not None else "ltf_none"
            rec["newx"] = barrier(bars, t, leg["hb"] + 1, price_at(leg, v + NEWX_BRK))
            rec["bounce"] = barrier(bars, t, price_at(leg, v - BOUNCE), price_at(leg, v + NEWX_BRK))
        out[key(v)] = rec
    return out


def week_index(s, start):
    """Weeks since the Monday of the span's first session (spec §5)."""
    return ((s - timedelta(days=s.weekday())) - (start - timedelta(days=start.weekday()))).days // 7


def all_ratios():
    vs = set()
    for x in LEVELS + PLACEBOS + THIRDS:
        vs |= {x, x - OFFSET, x + OFFSET}
    for x in LEVELS:
        vs |= {x - OFFSET_SENS, x + OFFSET_SENS}
    return sorted(vs)


def entries_for(bars, k, span_start, direction, ltf=None, releases=(), tf="H1"):
    """One entry per leg: its window kind, week (of B + k), size in ATR, Q1 turn ratios and the
    per-ratio records (spec §3-§4)."""
    lg, _, _ = legs(bars, k)
    ltf_times = [b[0] for b in ltf] if ltf is not None else None
    ratios = all_ratios()
    rel = sorted(releases)
    out = []
    for leg in lg:
        kind, end = window_end(bars, leg)
        conf = bars[min(leg["b"] + k, len(bars) - 1)][0]
        e = {"dir": direction, "kind": kind, "week": week_index(session_of(conf), span_start),
             "year": session_of(conf).year, "atr_mult": leg["size"] / leg["atr"], "r": {}}
        if kind == "resumed":
            e["d"] = ratio_of(leg, min(bars[j][3] for j in range(leg["b"] + 1, end)))
            e["dc"] = ratio_of(leg, min(bars[j][4] for j in range(leg["b"] + 1, end)))
        elif kind == "failed":
            e["d"] = e["dc"] = float("inf")
        if kind not in ("ambiguous", "truncated"):
            e["r"] = leg_records(bars, leg, k, end, ratios, ltf, ltf_times)
            for rec in e["r"].values():
                if rec and rec["t"] is not None:
                    t0 = bars[rec["t"]][0]
                    rec["morning"] = 4 <= t0.astimezone(PT).hour < 8
                    i = bisect.bisect_left(rel, t0 - RELEASE_PAD)
                    rec["release"] = i < len(rel) and rel[i] < t0 + BAR[tf] + RELEASE_PAD
        out.append(e)
    return out


def family(entries, x, off, measure="q2", pred=None):
    """Q2/Q3 groups (level, low control, high control) of (week, 1 hold / 0 break) on matched legs:
    the level and both controls eligible at B + k (spec §4.2). Returns (groups, excluded counts)."""
    roles = (key(x), key(x - off), key(x + off))
    groups, excl = ([], [], []), Counter()
    for e in entries:
        recs = [e["r"].get(v) for v in roles]
        if not e["r"] or any(r is None for r in recs):
            continue
        for g, rec in zip(groups, recs):
            if rec["t"] is None or (pred is not None and not pred(e, rec)):
                continue
            o = "gap" if rec["gap"] else rec[measure]
            if o in GRADED:
                g.append((e["week"], 1 if o == "hold" else 0))
            else:
                excl[o] += 1
    return groups, excl


def q1_groups(entries, f, off=OFFSET, field="d"):
    """Q1 (spec §4.1): over resumed and failed pullbacks, groups (band at f, band at f - off, band at
    f + off) of (week, 1 if the turn ratio is in [v - W, v + W))."""
    den = [e for e in entries if e["kind"] in ("resumed", "failed")]
    return tuple([(e["week"], 1 if v - W <= e[field] < v + W else 0) for e in den]
                 for v in (f, f - off, f + off))


class Boot:
    """Block bootstrap of weeks (spec §5): blocks of `block` consecutive weeks, resampled with
    multinomial weights, N_BOOT resamples, seed SEED."""

    def __init__(self, n_weeks, block):
        self.block = block
        self.nb = (n_weeks - 1) // block + 1
        rng = np.random.default_rng(SEED)
        self.W = rng.multinomial(self.nb, np.full(self.nb, 1.0 / self.nb), size=N_BOOT).astype(np.float64)

    def rates(self, g):
        bl = np.array([w // self.block for w, _ in g], dtype=np.int64)
        val = np.array([v for _, v in g], dtype=np.float64)
        n = np.bincount(bl, minlength=self.nb).astype(np.float64)
        s = np.bincount(bl, weights=val, minlength=self.nb)
        with np.errstate(invalid="ignore", divide="ignore"):
            return (self.W @ s) / (self.W @ n)

    def diff(self, groups, weeks=None):
        """Level rate minus the equal-weight mean of the two control rates, its 90% percentile
        interval and two-sided p = 2 min(share <= 0, share >= 0) (spec §4.2, §5). `weeks` overrides
        the weeks counted for INSUFFICIENT (default: weeks with a graded record in each group)."""
        wk = weeks if weeks is not None else [len({w for w, _ in g}) for g in groups]
        out = {"n": [len(g) for g in groups], "weeks": wk, "insufficient": min(wk) < MIN_WEEKS}
        if not all(groups):
            out.update(rates=None, diff=None, lo=None, hi=None, p=None, nan=0)
            return out
        rates = [sum(v for _, v in g) / len(g) for g in groups]
        out["rates"] = rates
        out["diff"] = rates[0] - (rates[1] + rates[2]) / 2
        r = [self.rates(g) for g in groups]
        d = r[0] - (r[1] + r[2]) / 2
        ok = d[np.isfinite(d)]
        out["nan"] = int(len(d) - len(ok))
        q = (1 - CONF) / 2
        out["lo"], out["hi"] = float(np.quantile(ok, q)), float(np.quantile(ok, 1 - q))
        out["p"] = float(min(1.0, 2 * min((ok <= 0).mean(), (ok >= 0).mean())))
        return out


def holm(ps, m=M_PRIMARY, alpha=1 - CONF):
    """Holm step-down with m fixed (spec §5): an INSUFFICIENT cell (p None) counts in m and never
    passes."""
    order = sorted((p, i) for i, p in enumerate(ps) if p is not None)
    passed = [False] * len(ps)
    for rank, (p, i) in enumerate(order):
        if p <= alpha / (m - rank):
            passed[i] = True
        else:
            break
    return passed


def placebo_rank(level, placebos):
    """(beaten, compared, skipped): the level's estimate against every placebo centre that has an
    estimate and is not INSUFFICIENT (spec §6, freeze note)."""
    usable = [c for c in placebos if c["diff"] is not None and not c["insufficient"]]
    if level["diff"] is None:
        return 0, len(usable), len(placebos) - len(usable)
    return sum(level["diff"] > c["diff"] for c in usable), len(usable), len(placebos) - len(usable)


def supported(cell, holm_pass, rank, used):
    """Spec §6: passes Holm with a positive estimate, beats every usable placebo (at least one),
    and USED is not INSUFFICIENT with the same sign."""
    beaten, compared, _ = rank
    return bool(holm_pass and cell["diff"] is not None and cell["diff"] > 0
                and compared > 0 and beaten == compared
                and used["diff"] is not None and not used["insufficient"] and used["diff"] > 0)


def load_releases(archive, span_name):
    where, rel = RELEASE_FILES[span_name]
    path = os.path.join(archive if where == "archive" else study_paths.EVENT_TABLES, rel)
    out = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            if r.get("scheduled", "true") == "true" and r["time_et"]:
                d = date.fromisoformat(r["date"])
                h, m = map(int, r["time_et"].split(":"))
                out.append(datetime(d.year, d.month, d.day, h, m, tzinfo=NY).astimezone(timezone.utc))
    return sorted(out)


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def pts(x):
    return "n/a" if x is None else f"{100 * x:+.1f}"


def fmt(c, word="hold"):
    if c["diff"] is None:
        return f"no data (n {'/'.join(map(str, c['n']))})"
    tag = " INSUFF" if c["insufficient"] else ""
    nd = 1 if word == "share" else 0
    return (f"{pts(c['diff'])} [{pts(c['lo'])}, {pts(c['hi'])}] "
            f"({word} {100 * c['rates'][0]:.{nd}f}% vs {100 * (c['rates'][1] + c['rates'][2]) / 2:.{nd}f}%; "
            f"n {c['n'][0]}/{c['n'][1]}/{c['n'][2]}){tag}")


def excludes_zero(c):
    return c["diff"] is not None and not c["insufficient"] and (c["lo"] > 0 or c["hi"] < 0)


def span_data(archive, span_name, span):
    data = {}
    for tf, rel in FILES[span_name].items():
        data[tf], _ = load(os.path.join(archive, rel), span)
    data["W"] = weekly(data["D"])
    return data


def analyse(data, span, releases, tfs=ORDER):
    """All cells for one span: {tf: {...}} (spec §4-§5)."""
    out = {}
    n_weeks = week_index(span[1], span[0]) + 1
    for tf in tfs:
        bars = data[tf]
        ltf = data.get(LOWER.get(tf))
        ent = []
        for name, bb, lb in (("rally", bars, ltf), ("fall", mirror(bars), mirror(ltf) if ltf else None)):
            ent += entries_for(bb, K[tf], span[0], name, lb, releases, tf)
        boot = Boot(n_weeks, BLOCK[tf])
        cells, excl = {}, {}

        def cell(name, x, off=OFFSET, measure="q2", sub=None, pred=None):
            g, ex = family(sub if sub is not None else ent, x, off, measure, pred)
            cells[name] = boot.diff(g)
            excl[name] = ex

        for x in LEVELS + PLACEBOS + THIRDS:
            cell(("q2", x), x)
        ms_sorted = sorted(e["atr_mult"] for e in ent)
        cuts = (ms_sorted[len(ms_sorted) // 3], ms_sorted[2 * len(ms_sorted) // 3]) if ms_sorted else None
        for x in LEVELS:
            for ms in MEASURES[1:]:
                cell((ms, x), x, measure=ms)
            cell(("pm8", x), x, OFFSET_SENS)
            cell(("atr2", x), x, sub=[e for e in ent if e["atr_mult"] >= 2.0])
            for d in ("rally", "fall"):
                cell(("dir", d, x), x, sub=[e for e in ent if e["dir"] == d])
            if tf in INTRADAY:
                for flag in (True, False):
                    cell(("morning", flag, x), x, pred=lambda e, r, f=flag: r["morning"] == f)
                    cell(("release", flag, x), x, pred=lambda e, r, f=flag: r["release"] == f)
            if cuts:
                for name, lo, hi in (("small", 0, cuts[0]), ("mid", cuts[0], cuts[1]), ("large", cuts[1], float("inf"))):
                    cell(("size", name, x), x, sub=[e for e in ent if lo <= e["atr_mult"] < hi])
            for y in sorted({e["year"] for e in ent}):
                cell(("year", y, x), x, sub=[e for e in ent if e["year"] == y])
        for field in ("d", "dc"):
            for f in LEVELS + PLACEBOS:
                g = q1_groups(ent, f, OFFSET, field)
                cells[("q1", field, f)] = boot.diff(g, weeks=[len({w for w, v in gg if v}) for gg in g])
        out[tf] = {"cells": cells, "excl": excl, "kinds": Counter((e["dir"], e["kind"]) for e in ent),
                   "legs": len(ent)}
    return out


def primary(study, used):
    """The 12 primary cells with Holm, placebo rank, USED replication and the §6 verdict."""
    prim = [(tf, x) for tf in PRIMARY_TF for x in PRIMARY_LEVELS]
    cs = [study[tf]["cells"][("q2", x)] for tf, x in prim]
    ps = [None if c["insufficient"] else c["p"] for c in cs]
    hp = holm(ps)
    rows = []
    for (tf, x), c, p, h in zip(prim, cs, ps, hp):
        rank = placebo_rank(c, [study[tf]["cells"][("q2", pc)] for pc in PLACEBOS])
        u = used[tf]["cells"][("q2", x)]
        rows.append({"tf": tf, "x": x, "cell": c, "p": p, "holm": h, "rank": rank, "used": u,
                     "supported": supported(c, h, rank, u)})
    return rows


def report_lines(study, used, header):
    L = list(header)
    rows = primary(study, used)
    L += ["## Primary: does a touched level hold more than the prices 6 points either side? (STUDY, 12 cells)", "",
          "1:1 test from the level: back 8 points toward the extreme before 8 points through. Difference = the "
          "level's hold rate minus the mean of its two controls' rates, in points; 90% week-block interval.", "",
          "| TF | level | STUDY difference [90%] (hold level vs controls; n level/low/high) | p | Holm | "
          "placebos beaten | USED difference [90%] | SUPPORTED |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        p = r["p"]
        L.append(f"| {r['tf']} | {r['x']} | {fmt(r['cell'])} | {'n/a' if p is None else f'{p:.4f}'} | "
                 f"{'pass' if r['holm'] else '-'} | {r['rank'][0]} of {r['rank'][1]} (skipped {r['rank'][2]}) | "
                 f"{fmt(r['used'])} | {'**SUPPORTED**' if r['supported'] else 'no'} |")
    sup = [f"{r['tf']} {r['x']}" for r in rows if r["supported"]]
    L += ["", "**Reading (spec §6):** " + (
        "SUPPORTED on STUDY: " + ", ".join(sup) + ". Each earns one pre-registered entry test with costs; "
        "SUPPORTED is not VALIDATED and not a trading rule." if sup else
        "no level is SUPPORTED. DESCRIPTIVE: on gold, Fibonacci levels do not hold more often than the prices "
        "next to them."), ""]
    n_desc, n_excl = 0, 0
    for span_name, res in (("STUDY", study), ("USED", used)):
        L += [f"## {span_name}: every timeframe (descriptive except the 12 cells above)", ""]
        for tf in [t for t in ORDER if t in res]:
            r = res[tf]
            kinds = r["kinds"]
            L += [f"### {span_name} {tf} (k = {K[tf]}, block {BLOCK[tf]} weeks)", "",
                  "Legs (rally / fall): " + "; ".join(
                      f"{kd} {kinds[('rally', kd)]}/{kinds[('fall', kd)]}"
                      for kd in ("resumed", "failed", "timeout", "ambiguous", "truncated")), ""]
            rws = [("1:1 hold (Q2)", "q2"), ("close, same TF", "close"), ("close, next TF down", "ltf"),
                   ("new-extreme hold", "newx"), ("bounce 20 before 2 through", "bounce"),
                   ("1:1, controls at +-8", "pm8"), ("1:1, legs >= 2 ATR", "atr2")]
            L += ["| measure | " + " | ".join(str(x) for x in LEVELS) + " |", "|---" * (len(LEVELS) + 1) + "|"]
            for label, ms in rws:
                L.append(f"| {label} | " + " | ".join(fmt(r["cells"][(ms, x)]) for x in LEVELS) + " |")
            splits = [("rally", ("dir", "rally")), ("fall", ("dir", "fall"))]
            if tf in INTRADAY:
                splits += [("touch 4-8 AM PT", ("morning", True)), ("touch other hours", ("morning", False)),
                           ("touch near a US release", ("release", True)), ("not near a release", ("release", False))]
            splits += [(f"leg size {s} third", ("size", s)) for s in ("small", "mid", "large")]
            years = sorted({kk[1] for kk in r["cells"] if kk[0] == "year"})
            splits += [(f"year {y}", ("year", y)) for y in years]
            for label, sk in splits:
                L.append(f"| {label} | " + " | ".join(
                    fmt(r["cells"][sk + (x,)]) if sk + (x,) in r["cells"] else "n/a" for x in LEVELS) + " |")
            L += ["", "Placebo centres and thirds, 1:1 hold: " + "; ".join(
                f"{x}: {fmt(r['cells'][('q2', x)])}" for x in PLACEBOS + THIRDS), ""]
            for field, lab in (("d", "wicks"), ("dc", "closes")):
                L.append(f"Q1, where pullbacks end ({lab}; band +-2 points; share at the level minus the mean of the "
                         "bands 6 points either side): " + "; ".join(
                             f"{f}: {fmt(r['cells'][('q1', field, f)], 'share')}" for f in LEVELS + PLACEBOS)
                         + ". Placebo rank: " + "; ".join(
                             "{}: {} of {}".format(f, *placebo_rank(r["cells"][("q1", field, f)],
                                                                    [r["cells"][("q1", field, pc)] for pc in PLACEBOS])[:2])
                             for f in LEVELS))
                L.append("")
            ex = Counter()
            for x in LEVELS:
                ex.update(r["excl"][("q2", x)])
            exl = Counter()
            for x in LEVELS:
                exl.update(r["excl"][("ltf", x)])
            L += ["Excluded touches, 1:1, levels and controls: " + (", ".join(
                f"{k2} {v}" for k2, v in sorted(ex.items())) or "none") + ". Next-TF-down exclusions: " + (", ".join(
                f"{k2} {v}" for k2, v in sorted(exl.items())) or "none") + ".", ""]
            for kk, c in r["cells"].items():
                if span_name == "STUDY" and kk[0] == "q2" and tf in PRIMARY_TF and kk[1] in PRIMARY_LEVELS:
                    continue
                n_desc += 1
                n_excl += excludes_zero(c)
    L += ["## Chance check", "",
          f"Descriptive cells: {n_desc}. Intervals excluding zero (not INSUFFICIENT): {n_excl}; expected by chance "
          f"about {0.10 * n_desc:.0f} (cells x 0.10). Descriptive cells are not evidence.", "",
          "**Hindsight warning:** 2021-2026 (USED) has been looked at many times, and STUDY was used for "
          "R52-R55's 38.2% entry tests. What the comparison cannot show: why a level holds."]
    return L


def full(archive, report):
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: GFH-1 runs once; refusing")
    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    started = datetime.now(PT)
    res = {}
    for span_name, span in (("STUDY", STUDY), ("USED", USED)):
        res[span_name] = analyse(span_data(archive, span_name, span), span, load_releases(archive, span_name))
    head = [f"# GFH-1 result (run {started:%a %d %b %Y %I:%M %p} PT)", "",
            f"Spec sha256 {SPEC_SHA}; runner sha256 {sha(os.path.abspath(__file__))}. STUDY {STUDY[0]} -> "
            f"{STUDY[1]} (primary); USED {USED[0]} -> {USED[1]} (replication, learning only). "
            "Descriptive: no trading rule.", ""]
    text = "\n".join(report_lines(res["STUDY"], res["USED"], head)) + "\n"
    with open(report, "x") as fh:
        fh.write(text)
    print(text)


def main(argv):
    if len(argv) == 3 and argv[1] == "counts":
        counts(argv[2])
    elif len(argv) == 4 and argv[1] == "full":
        full(argv[2], argv[3])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
