"""gold_round_levels_study.py — GRL-1: do round-number prices act as barriers
on gold? (docs/specs/gold_round_levels_spec.md). Descriptive.

usage:
  python3 -I gold_round_levels_study.py counts   <M5_USED.csv>
  python3 -I gold_round_levels_study.py full     <M5_USED.csv> <M5_BA_USED.csv> <report.md>
  python3 -I gold_round_levels_study.py progress <M5_FORWARD.csv>
  python3 -I gold_round_levels_study.py forward  <M5_FORWARD.csv> <M5_BA_FORWARD.csv> <used_result.md> <report.md>

counts    approaches per tier and control, exclusions, sessions; no outcome.
full      the one pre-registered run (spec §4-§6): refuses unless the spec's
          sha256 equals SPEC_SHA, and refuses if the report exists.
progress  forward counts only (sessions, approaches); no outcome (spec §10.3).
forward   the one forward look (spec §10): needs the USED result's FORWARD
          INPUTS line and at least N_fwd forward sessions; uses exactly the
          first N_fwd (or, capped, 774) forward sessions; runs once.

full reads 2021-04-27 -> 2026-09-09 (USED, learning only); forward reads only
bars from 2026-09-10 22:00 UTC (spec §10.1). Prices are integer milli-dollars
so every tie is exact (review L1).
"""
import csv
import hashlib
import os
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

PT = ZoneInfo("America/Los_Angeles")
NY = ZoneInfo("America/New_York")
UTC = timezone.utc
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
SPEC = os.path.join(study_paths.PROJECT_ROOT, "docs", "specs", "gold_round_levels_spec.md")
SPEC_SHA = "5ac5ead3b1d37d1d1ff7f8e82184e7e58334e42e71cd70a29cf9da965f1ac8a4"  # FROZEN Wed 9 Dec 2026 (owner approval 8 Dec 2026)
MILLS = 1000                    # integer milli-dollars
GRID = 10 * MILLS               # every family is a $10 grid
TOL_DEN, GAP_TOLS = 10000, 5    # tol = |L| / 10000 (0.01%); gap 5 tol (spec §4)
FIXED_OFFSETS = (3.37, 6.63)    # spec §3
N_RANDOM, SEED = 20, 20261208
RANDOM_RANGES = ((1.50, 3.50), (6.50, 8.50))
SPAN = (date(2021, 4, 27), date(2026, 9, 9))    # USED only (spec §2)
STEP = timedelta(minutes=5)
H_BARS = {15: 3, 30: 6, 60: 12}  # horizon = close of bar t+n, measured from bar t's close (spec §4)
CLEAN, TARGET = 750, 1250        # mills: clean break < $0.75 beyond L; run target $1.25 beyond L (spec §4)
ATR_N = 14
B_RESAMPLES, CONF = 10000, 0.90
MIN_SESS = 20
REGIME = 2500 * MILLS            # price regime split (spec §5)
RES_RANGE = 3370                 # resolution subset: bar t range under $3.37 (mills)
RELEASE_WIN = timedelta(minutes=15)
Z_POWER = 2.487                  # 80% power, one-sided 5% (spec §10.3)
FWD_START = datetime(2026, 9, 10, 22, 0, tzinfo=timezone.utc)   # first FORWARD session's first bar (spec §10.1)
FWD_CAP = 774                    # 3 years of forward sessions (spec §10.3)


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


def _span_ok(t, forward):
    return t >= FWD_START if forward else SPAN[0] <= t.date() <= SPAN[1]


def load(path, forward=False):
    if "STUDY" in os.path.basename(path).upper():
        raise SystemExit("GRL-1 reads 2021-2026 (USED) only; refusing STUDY data (spec §2)")
    bars = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["time_utc"]).astimezone(timezone.utc)
            if not _span_ok(t, forward):
                raise SystemExit(f"bar {t:%Y-%m-%d %H:%M} outside the span "
                                 + ("(forward starts 2026-09-10 22:00 UTC; spec §10.1)" if forward else
                                    "2021-04-27..2026-09-09; refusing STUDY data (spec §2)"))
            bars.append((t, float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"])))
    if not bars:
        raise SystemExit("no bars")
    return bars


def load_spreads(path, forward=False):
    """{bar time: ask close - bid close, dollars} (spec §6)."""
    out = {}
    with open(path) as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["time_utc"]).astimezone(timezone.utc)
            if not _span_ok(t, forward):
                raise SystemExit(f"bid/ask bar {t:%Y-%m-%d %H:%M} outside the span")
            out[t] = float(r["ask_c"]) - float(r["bid_c"])
    return out


def load_releases(path=None):
    """Release times (UTC) from the USED release table, scheduled rows with a time (spec §5)."""
    out = []
    with open(path or os.path.join(study_paths.EVENT_TABLES, "us_events_2021_2026.csv")) as fh:
        for r in csv.DictReader(fh):
            if r.get("scheduled", "true") == "true" and r["time_et"]:
                d = date.fromisoformat(r["date"])
                h, m = map(int, r["time_et"].split(":"))
                out.append(datetime(d.year, d.month, d.day, h, m, tzinfo=NY).astimezone(UTC))
    return sorted(out)


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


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


# ---------------------------------------------------------------- full step

def beyond(c, L, side):
    """Close at or beyond the far edge: >= L + tol from below, <= L - tol from above (mills, exact)."""
    if side == "below":
        return TOL_DEN * c >= TOL_DEN * L + abs(L)
    return TOL_DEN * c <= TOL_DEN * L - abs(L)


def session_atr(bars):
    """{session: mean true range ($) of the ATR_N completed sessions before it, or None} (spec §4, M42).
    A session's true range uses the previous session in the data; the in-progress session is never used."""
    hi, lo, last, order = {}, {}, {}, []
    for t, _, h, l, c in bars:
        s = session_of(t)
        if s not in hi:
            order.append(s)
            hi[s], lo[s] = h, l
        hi[s], lo[s], last[s] = max(hi[s], h), min(lo[s], l), c
    tr = {}
    for k in range(1, len(order)):
        s, p = order[k], order[k - 1]
        tr[s] = max(hi[s] - lo[s], abs(hi[s] - last[p]), abs(lo[s] - last[p]))
    out = {}
    for k, s in enumerate(order):
        prev = order[max(0, k - ATR_N):k]
        out[s] = sum(tr[x] for x in prev) / ATR_N if len(prev) == ATR_N and all(x in tr for x in prev) else None
    return out


def features(bars, ev, atr=None, spreads=None, releases=()):
    """Outcome record for one approach event (spec §4, §6). Reads no bar after t + 15."""
    i, Lf, side, sess = ev
    L, below = mills(Lf), side == "below"
    sgn = 1 if below else -1
    t = bars[i][0]
    rec = {"i": i, "L": L, "side": side, "sess": sess, "tier": tier(Lf), "t": t,
           "atr": (atr or {}).get(sess), "spread": (spreads or {}).get(t),
           "am": 4 <= t.astimezone(PT).hour < 8, "year": sess.year, "low_regime": L < REGIME,
           "res": mills(bars[i][2]) - mills(bars[i][3]) < RES_RANGE,
           "release": any(abs(t - r) <= RELEASE_WIN for r in releases)}
    for H, n in H_BARS.items():
        rec[f"b{H}"] = rec[f"s{H}"] = None
        if window_ok(bars, i, n):
            c = mills(bars[i + n][4])
            osler = c < L if below else c > L
            rec[f"b{H}"] = osler
            rec[f"s{H}"] = osler and not any(beyond(mills(bars[j][4]), L, side) for j in range(i, i + n + 1))
    rec["move"] = rec["move_pct"] = None
    if rec["b15"] is not None:
        c = mills(bars[i + 3][4])
        num = (TOL_DEN * L - abs(L)) - TOL_DEN * c if below else TOL_DEN * c - (TOL_DEN * L + abs(L))
        rec["move"] = num / TOL_DEN / MILLS
        rec["move_pct"] = 100 * rec["move"] / (L / MILLS)
    rec["q2"] = rec["x15"] = rec["x60"] = rec["xa15"] = rec["xa60"] = None
    if window_ok(bars, i, 3):
        b = next((j for j in range(i, i + 4) if beyond(mills(bars[j][4]), L, side)), None)
        if b is not None:
            cb = mills(bars[b][4])
            if sgn * (cb - L) < CLEAN and window_ok(bars, b, 3):
                tgt, ok = L + sgn * TARGET, False
                for j in range(b + 1, b + 4):
                    if (mills(bars[j][2]) >= tgt) if below else (mills(bars[j][3]) <= tgt):
                        ok = True      # reached inside bar j; its close comes at the bar's end (spec §4)
                        break
                    if (mills(bars[j][4]) < L) if below else (mills(bars[j][4]) > L):
                        break
                rec["q2"] = ok
            for H, n in ((15, 3), (60, 12)):
                if window_ok(bars, b, n):
                    seg = bars[b + 1:b + n + 1]
                    ext = (max(mills(x[2]) for x in seg) - cb) if below else (cb - min(mills(x[3]) for x in seg))
                    rec[f"x{H}"] = ext / MILLS
                    rec[f"xa{H}"] = ext / MILLS / rec["atr"] if rec["atr"] else None
    return rec


class Boot:
    """Session bootstrap weights (spec §5): one multinomial resample matrix shared by every cell,
    plus a week-block version (whole Monday-Friday weeks of session dates)."""

    def __init__(self, sessions, n=B_RESAMPLES, seed=SEED):
        self.sessions = sorted(sessions)
        self.idx = {s: k for k, s in enumerate(self.sessions)}
        rng = np.random.default_rng(seed)
        m = len(self.sessions)
        self.W = rng.multinomial(m, [1 / m] * m, size=n).astype(np.float64)
        weeks = sorted({s.isocalendar()[:2] for s in self.sessions})
        wk = {w: k for k, w in enumerate(weeks)}
        col = np.array([wk[s.isocalendar()[:2]] for s in self.sessions])
        Ww = rng.multinomial(len(weeks), [1 / len(weeks)] * len(weeks), size=n).astype(np.float64)
        self.Wweek = Ww[:, col]

    def sums(self, recs, key):
        n, v = np.zeros(len(self.sessions)), np.zeros(len(self.sessions))
        sess = set()
        for r in recs:
            x = r[key]
            if x is None:
                continue
            k = self.idx[r["sess"]]
            n[k] += 1
            v[k] += float(x)
            sess.add(r["sess"])
        return n, v, len(sess)

    def diff(self, a, b, key, week=False):
        """Pooled mean of `key` in a minus in b, with its 90% interval, SE and two-sided p (spec §5)."""
        W = self.Wweek if week else self.W
        an, av, asess = self.sums(a, key)
        bn, bv, bsess = self.sums(b, key)
        out = {"n_a": int(an.sum()), "n_b": int(bn.sum()), "sess_a": asess, "sess_b": bsess,
               "insufficient": min(asess, bsess) < MIN_SESS}
        if not an.sum() or not bn.sum():
            out.update(mean_a=None, mean_b=None, diff=None, lo=None, hi=None, se=None, p=None, nan=0)
            return out
        out["mean_a"], out["mean_b"] = float(av.sum() / an.sum()), float(bv.sum() / bn.sum())
        out["diff"] = out["mean_a"] - out["mean_b"]
        with np.errstate(invalid="ignore", divide="ignore"):
            d = (W @ av) / (W @ an) - (W @ bv) / (W @ bn)
        ok = d[np.isfinite(d)]
        out["nan"] = int(len(d) - len(ok))
        q = (1 - CONF) / 2
        out["lo"], out["hi"] = float(np.quantile(ok, q)), float(np.quantile(ok, 1 - q))
        out["se"] = float(ok.std(ddof=1))
        out["p"] = float(min(1.0, 2 * min((ok <= 0).mean(), (ok >= 0).mean())))
        return out


def holm(ps, alpha=1 - CONF):
    """Holm step-down at family-wide alpha; returns a pass flag per p (None never passes)."""
    order = sorted((p, k) for k, p in enumerate(ps) if p is not None)
    passed = [False] * len(ps)
    for rank, (p, k) in enumerate(order):
        if p <= alpha / (len(order) - rank):
            passed[k] = True
        else:
            break
    return passed


def n_forward(d, se, n_used):
    """Forward sessions needed (spec §10.3): None when USED is not positive (no test);
    (n, capped) otherwise, capped meaning n exceeds FWD_CAP ('unable to confirm')."""
    if d is None or se is None or d <= 0:
        return None
    n = int(np.ceil(n_used * (Z_POWER * se / d) ** 2))
    return n, n > FWD_CAP


def pct(x, nd=1):
    return "n/a" if x is None else f"{100 * x:+.{nd}f}"


def fmt(c, unit="points", scale=100):
    if c["diff"] is None:
        return f"no events (round {c['n_a']}, control {c['n_b']})"
    tag = " INSUFFICIENT" if c["insufficient"] else ""
    return (f"round {scale * c['mean_a']:.2f} vs control {scale * c['mean_b']:.2f}: difference "
            f"{scale * c['diff']:+.2f} {unit}, 90% interval {scale * c['lo']:+.2f} to {scale * c['hi']:+.2f} "
            f"(events {c['n_a']} / {c['n_b']}; sessions {c['sess_a']} / {c['sess_b']}){tag}")


def build(bars, spreads=None, releases=()):
    atr = session_atr(bars)
    fam = {}
    stats = {}
    for name, off in (("round", 0.0), ("c337", FIXED_OFFSETS[0]), ("c663", FIXED_OFFSETS[1])):
        st = Counter()
        fam[name] = [features(bars, e, atr, spreads, releases) for e in approaches(bars, off, st)]
        stats[name] = st
    return fam, stats, atr


def report_lines(bars, spreads, releases, header, forward_n=None):
    fam, stats, atr = build(bars, spreads, releases)
    rnd, ctl = fam["round"], fam["c337"] + fam["c663"]
    sessions = {session_of(b[0]) for b in bars}
    boot = Boot({r["sess"] for r in rnd + ctl})
    L = list(header)
    L.append(f"Bars {len(bars)}, {bars[0][0]:%Y-%m-%d} -> {bars[-1][0]:%Y-%m-%d} UTC; sessions {len(sessions)}. "
             f"Bootstrap: {B_RESAMPLES} session resamples, seed {SEED}.")
    for name, st in stats.items():
        L.append(f"- {name}: events {len(fam[name])}; excluded first approaches: time gap {st['excluded_time_gap']}, "
                 f"gap open {st['excluded_gap_open']}; usable at 15/30/60 min "
                 + "/".join(str(sum(r[f'b{h}'] is not None for r in fam[name])) for h in (15, 30, 60))
                 + f"; no ATR (fewer than {ATR_N} sessions before) {sum(r['atr'] is None for r in fam[name])}")
    L.append("")
    out = {}
    q1 = boot.diff(rnd, ctl, "b15")
    q1w = boot.diff(rnd, ctl, "b15", week=True)
    q2 = boot.diff(rnd, ctl, "q2")
    q2w = boot.diff(rnd, ctl, "q2", week=True)
    out.update(q1=q1, q2=q2)
    L += ["## Primary cells (spec §5)", "",
          f"- **Q1 bounce, 15 min, Osler's rule, all round tiers vs the fixed pair:** {fmt(q1)}",
          f"  - week-block sensitivity: 90% interval {pct(q1w['lo'], 2)} to {pct(q1w['hi'], 2)} points",
          f"  - bootstrap SE {pct(q1['se'], 2)} points; two-sided p {q1['p'] if q1['p'] is None else round(q1['p'], 4)}",
          f"- **Q2 clean-break run share ($1.25 beyond L within 15 min):** {fmt(q2)}",
          f"  - week-block sensitivity: 90% interval {pct(q2w['lo'], 2)} to {pct(q2w['hi'], 2)} points",
          ""]
    L += ["## Per tier, Holm across the three tiers at a family-wide 10% (spec §5)", "",
          "| Tier | Q1 | Q1 passes Holm | Q2 | Q2 passes Holm |", "|---|---|---|---|---|"]
    tq1 = {tr: boot.diff([r for r in rnd if r["tier"] == tr], ctl, "b15") for tr in (100, 50, 10)}
    tq2 = {tr: boot.diff([r for r in rnd if r["tier"] == tr], ctl, "q2") for tr in (100, 50, 10)}
    h1 = holm([tq1[t]["p"] for t in (100, 50, 10)])
    h2 = holm([tq2[t]["p"] for t in (100, 50, 10)])
    for k, tr in enumerate((100, 50, 10)):
        L.append(f"| ${tr} | {fmt(tq1[tr])} | {'yes' if h1[k] else 'no'} | {fmt(tq2[tr])} | {'yes' if h2[k] else 'no'} |")
    L.append("")
    mm = boot.diff(rnd, ctl, "move")
    mp = boot.diff(rnd, ctl, "move_pct")
    sp = sorted(r["spread"] for r in rnd if r["spread"] is not None and r["move"] is not None)
    med_sp = sp[len(sp) // 2] if sp else None
    out.update(money=mm, spread=med_sp)
    L += ["## Money metric (spec §6)", "",
          f"- Mean signed mid move to the 15-minute close (positive = back to the original side): "
          f"round ${mm['mean_a']:+.3f} vs control ${mm['mean_b']:+.3f}; difference ${mm['diff']:+.3f}, "
          f"90% interval ${mm['lo']:+.3f} to ${mm['hi']:+.3f}" if mm["diff"] is not None else "- Money metric: no events",
          f"- In % of price: difference {mp['diff']:+.4f}%, 90% interval {mp['lo']:+.4f}% to {mp['hi']:+.4f}%"
          if mp["diff"] is not None else "",
          f"- Median per-event spread at bar t's close, round events: "
          + (f"${med_sp:.3f} ({len(sp)} events with a spread)" if med_sp is not None else "n/a"),
          "- The spread at a close is a lower bound on the bar's widest spread.", ""]
    g1 = q1["lo"] is not None and q1["lo"] > 0
    g2 = mm["lo"] is not None and mm["lo"] > 0
    g3 = mm["mean_a"] is not None and med_sp is not None and mm["mean_a"] > med_sp
    L += ["## Gate to a pre-registered STUDY trading test (spec §6)", "",
          f"- Q1 primary 90% interval above zero: {'yes' if g1 else 'no'}",
          f"- Money metric round-minus-control interval above zero: {'yes' if g2 else 'no'}",
          f"- Mean signed move at round levels above the median spread: {'yes' if g3 else 'no'}",
          f"- **GATE: {'OPEN' if g1 and g2 and g3 else 'CLOSED'}.** Q2 is reported beside it and does not open it.",
          ""]
    # descriptive cells
    cells = []

    def cell(label, a, b, key):
        c = boot.diff(a, b, key)
        cells.append((label, c))

    for h in (30, 60):
        cell(f"Q1 {h} min, Osler's rule", rnd, ctl, f"b{h}")
    for h in (15, 30, 60):
        cell(f"Q1 {h} min, path-strict rule", rnd, ctl, f"s{h}")
    splits = [("from below", lambda r: r["side"] == "below"), ("from above", lambda r: r["side"] == "above"),
              ("4-8 AM PT", lambda r: r["am"]), ("rest of the day", lambda r: not r["am"]),
              ("price below $2,500", lambda r: r["low_regime"]), ("price $2,500 and above", lambda r: not r["low_regime"]),
              ("resolution subset (bar range under $3.37)", lambda r: r["res"]),
              ("within 15 min of a release", lambda r: r["release"]), ("away from releases", lambda r: not r["release"])]
    splits += [(f"year {y}", (lambda y: lambda r: r["year"] == y)(y)) for y in sorted({r["year"] for r in rnd})]
    for label, f in splits:
        cell(f"Q1 15 min, {label}", [r for r in rnd if f(r)], [r for r in ctl if f(r)], "b15")
    L += ["## Descriptive cells (spec §5: none of these opens the gate)", ""]
    for label, c in cells:
        L.append(f"- {label}: {fmt(c)}")
    n_excl = sum(1 for _, c in cells if c["lo"] is not None and (c["lo"] > 0 or c["hi"] < 0))
    L += ["", f"- {len(cells)} descriptive cells; expected chance exclusions of zero about {0.10 * len(cells):.1f}; "
          f"observed {n_excl}.", ""]
    # random sets
    rr = q1["mean_a"]
    diffs = []
    for off in random_offsets():
        ev = [features(bars, e) for e in approaches(bars, off)]
        u = [r["b15"] for r in ev if r["b15"] is not None]
        if u and rr is not None:
            diffs.append(rr - sum(u) / len(u))
    diffs.sort()
    L += ["## Random control sets (robustness only, spec §3)", "",
          f"- Round rate minus each random set's rate, 20 sets: median {pct(diffs[len(diffs) // 2], 2)}, "
          f"range {pct(diffs[0], 2)} to {pct(diffs[-1], 2)} points" if diffs else "- no random-set events", ""]
    # Q2 descriptive
    L += ["## Q2 descriptive: further excursion beyond the break close (spacing caveat, spec §4)", ""]
    for key, lab in (("xa15", "15 min, session ATR"), ("xa60", "60 min, session ATR"),
                     ("x15", "15 min, $"), ("x60", "60 min, $")):
        a = sorted(r[key] for r in rnd if r[key] is not None)
        b = sorted(r[key] for r in ctl if r[key] is not None)
        L.append(f"- {lab}: median round {a[len(a) // 2]:.3f} (N {len(a)}) vs control {b[len(b) // 2]:.3f} (N {len(b)})"
                 if a and b else f"- {lab}: too few breaks")
    L.append("")
    nf = n_forward(q1["diff"], q1["se"], len(sessions))
    out["n_fwd"] = nf
    L += ["## Forward check inputs (spec §10.3)", "",
          f"FORWARD INPUTS: d_used={float(q1['diff']) if q1['diff'] is not None else None!r} "
          f"se_used={q1['se']!r} n_used={len(sessions)} "
          + ("n_fwd=none positive=no" if nf is None else f"n_fwd={nf[0]} capped={'yes' if nf[1] else 'no'} positive=yes"),
          ""]
    if nf is None:
        L.append("- USED primary is not positive: there is nothing to confirm, so no forward test (spec §10.2).")
    elif nf[1]:
        L.append(f"- Needed {nf[0]} forward sessions, above the cap of {FWD_CAP}: **unable to confirm** at the "
                 f"USED effect size; one descriptive look at {FWD_CAP} sessions, labelled INSUFFICIENT.")
    else:
        L.append(f"- One forward look at the first {nf[0]} forward sessions (about {nf[0] / 258:.1f} years at 258 a year).")
    L += ["", "**Hindsight warning:** 2021-2026 has been looked at many times. A difference here is a hypothesis, "
          "not evidence."]
    return L, out


def full(path, path_ba, report):
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: GRL-1 runs once; refusing")
    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    bars = load(path)
    head = [f"# GRL-1 result (run {datetime.now(PT):%a %d %b %Y %I:%M %p} PT)", "",
            f"Spec sha256 {SPEC_SHA}; runner sha256 {sha(os.path.abspath(__file__))}. USED 2021-04-27 -> 2026-09-09, "
            "learning only. Descriptive: no trading rule, no verdict.", ""]
    lines, _ = report_lines(bars, load_spreads(path_ba), load_releases(), head)
    text = "\n".join(lines) + "\n"
    with open(report, "x") as fh:
        fh.write(text)
    print(text)


def forward_inputs(path_used_result):
    with open(path_used_result) as fh:
        m = re.search(r"FORWARD INPUTS: d_used=(\S+) se_used=(\S+) n_used=(\d+) n_fwd=(\S+)", fh.read())
    if not m:
        raise SystemExit("no FORWARD INPUTS line in the USED result")
    n = None if m.group(4) == "none" else int(m.group(4))
    return n


def first_sessions(bars, n):
    keep = sorted({session_of(b[0]) for b in bars})[:n]
    last = keep[-1] if keep else None
    return [b for b in bars if session_of(b[0]) <= last] if last else []


def forward(path, path_ba, path_used_result, report):
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: the GRL-1 forward look runs once; refusing")
    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    n = forward_inputs(path_used_result)
    if n is None:
        raise SystemExit("USED primary not positive: no forward test (spec §10.2)")
    need, capped = (FWD_CAP, True) if n > FWD_CAP else (n, False)
    bars = load(path, forward=True)
    have = len({session_of(b[0]) for b in bars})
    if have < need:
        raise SystemExit(f"not yet: {have} forward sessions of the {need} required (spec §10.3)")
    bars = first_sessions(bars, need)
    head = [f"# GRL-1 forward look (run {datetime.now(PT):%a %d %b %Y %I:%M %p} PT)", "",
            f"Spec sha256 {SPEC_SHA}; runner sha256 {sha(os.path.abspath(__file__))}. FORWARD, first {need} sessions."
            + (" Capped: descriptive only, INSUFFICIENT (spec §10.3)." if capped else ""), ""]
    lines, out = report_lines(bars, load_spreads(path_ba, forward=True), (), head)
    q1 = out["q1"]
    verdict = ("DESCRIPTIVE ONLY (capped)" if capped else
               "PASS" if q1["lo"] is not None and q1["lo"] > 0 else "FAIL")
    lines += ["", f"**FORWARD CHECK (Q1 primary, lower end of the 90% interval above zero): {verdict}.**"]
    text = "\n".join(lines) + "\n"
    with open(report, "x") as fh:
        fh.write(text)
    print(text)


def progress(path):
    """Forward counts only: sessions and approaches, no outcome (spec §10.3)."""
    bars = load(path, forward=True)
    print(f"GRL-1 forward progress: sessions {len({session_of(b[0]) for b in bars})}; approaches "
          + ", ".join(f"{n} {len(approaches(bars, o))}" for n, o in
                      (("round", 0.0), ("c337", FIXED_OFFSETS[0]), ("c663", FIXED_OFFSETS[1]))))


if __name__ == "__main__":
    a = sys.argv
    if len(a) == 3 and a[1] == "counts":
        counts(a[2])
    elif len(a) == 5 and a[1] == "full":
        full(a[2], a[3], a[4])
    elif len(a) == 3 and a[1] == "progress":
        progress(a[2])
    elif len(a) == 6 and a[1] == "forward":
        forward(a[2], a[3], a[4], a[5])
    else:
        raise SystemExit(__doc__)
