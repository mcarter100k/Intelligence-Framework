"""gold_release_window_study.py — GRW-1: gold around US releases, on our own
data (docs/specs/gold_release_window_spec.md). Descriptive.

usage:
  python3 -I gold_release_window_study.py counts   <M5_STUDY.csv> <M5_USED.csv>
  python3 -I gold_release_window_study.py full     <M5_STUDY.csv> <M5_USED.csv> <M5_BA_USED.csv> <report.md>
  python3 -I gold_release_window_study.py progress <M5_FORWARD.csv> <events_forward.csv>
  python3 -I gold_release_window_study.py forward  <cell> <M5_FORWARD.csv> <M5_BA_FORWARD.csv> <events_forward.csv> <used_result.md> <report.md>

counts    bar times only: releases, bars present, baselines (spec §4.1).
full      the one pre-registered run (spec §3-§5): refuses unless the spec's
          sha256 equals SPEC_SHA, and refuses if the report exists. On
          2006-2013 it computes Q1 range ratios only (spec §2.3).
progress  forward counts only, bar times and release dates (spec §10.3).
forward   one look for one cell (830, NFP, CPI or FOMC) at its first 20
          usable forward releases (spec §10).
"""
import csv
import hashlib
import os
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
NY = ZoneInfo("America/New_York")
PT = ZoneInfo("America/Los_Angeles")
UTC = timezone.utc
EVENTS = ("NFP", "CPI", "FOMC")
SPANS = {"STUDY": (date(2006, 3, 21), date(2013, 12, 30)),
         "USED": (date(2021, 4, 27), date(2026, 9, 9))}
FOMC_OK = {"SOURCED", "DERIVED", "SOURCED_SECONDARY", "POSTED_TIME"}   # as GNC-1 §2
BASE_DAYS, BASE_RANGE, BASE_MIN = 10, 15, 5                             # spec §3
MIN_N = 20
WINDOW = (-12, 35)                      # Q1 offsets, bars (spec §3)
HORIZONS = (0, 2, 11, 23)               # +5, +15, +60, +120 = closes of these bars (spec §3)
CLOSE_1PM_PT = time(15, 55)             # the ET bar whose close is 1:00 PM PT (spec §3)
ATR_SESSIONS = 14
EARLY_CLOSE_BEFORE = time(16, 0)        # a weekday whose last bar before 5 PM ET opens earlier (spec §3)
STEP = timedelta(minutes=5)
SPEC = os.path.join(study_paths.PROJECT_ROOT, "docs", "specs", "gold_release_window_spec.md")
SPEC_SHA = "561a071b613c96284a62c5eae1192084585ce4c8d532eac56a898577c6d3b08c"  # FROZEN Wed 9 Dec 2026 (owner approval 8 Dec 2026)
SEED = 20261208
B_RESAMPLES, NULL_DRAWS, SHUFFLES = 10000, 2000, 10000
ELEVATED, CONTEXT = 1.5, (1.25, 2.0)
SPREAD_WINDOW = (-12, 12)
PRE = 13                        # pre-release move: close of bar -13 to close of bar -1
SEALED = (date(2014, 1, 1), date(2021, 4, 26))
FWD_START = datetime(2026, 9, 10, 22, 0, tzinfo=timezone.utc)   # first FORWARD session's first bar (spec §10.1)
FWD_N = 20
EDGE = 3                        # forward "not too short": offsets just outside the USED window (spec §10.2)


def release_utc(d, hhmm):
    h, m = map(int, hhmm.split(":"))
    return datetime.combine(d, time(h, m), tzinfo=NY).astimezone(UTC)


def events_study(path_events=None, path_fomc=None):
    """[(event, release time UTC)] for 2006-2013: scheduled NFP/CPI at their
    table time; FOMC only with a usable sourced time (spec §2.2)."""
    lo, hi = SPANS["STUDY"]
    out = []
    with open(path_events or os.path.join(study_paths.EVENT_TABLES, "us_events_2005_2013.csv")) as fh:
        for r in csv.DictReader(fh):
            d = date.fromisoformat(r["date"])
            if r["event"] in ("NFP", "CPI") and r["scheduled"] == "true" and lo <= d <= hi:
                out.append((r["event"], release_utc(d, r["time_et"])))
    with open(path_fomc or os.path.join(study_paths.EVENT_TABLES, "fomc_statement_times_2006_2013.csv")) as fh:
        for r in csv.DictReader(fh):
            d = date.fromisoformat(r["date"])
            if r["scheduled"] == "true" and r["status"] in FOMC_OK and r["time_et"] and lo <= d <= hi:
                out.append(("FOMC", release_utc(d, r["time_et"])))
    return sorted(out, key=lambda x: x[1])


def good_friday(year):
    """Easter Sunday (anonymous Gregorian algorithm) minus two days."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month, day = divmod(h + l_ - 7 * m + 114, 31)
    return date(year, month, day + 1) - timedelta(days=2)


def table_events(span, paths=None):
    """{ET date: set of events} for EVERY row of the span's event tables:
    scheduled or not, timed or not (spec §3: baseline exclusion, review M1)."""
    lo, hi = SPANS[span]
    lo, hi = lo - timedelta(days=40), hi + timedelta(days=40)     # baselines reach past the span ends
    if paths is None:
        paths = ([os.path.join(study_paths.EVENT_TABLES, "us_events_2005_2013.csv"),
                  os.path.join(study_paths.EVENT_TABLES, "fomc_statement_times_2006_2013.csv")] if span == "STUDY"
                 else [os.path.join(study_paths.EVENT_TABLES, "us_events_2021_2026.csv")])
    out = defaultdict(set)
    for p in paths:
        with open(p) as fh:
            for r in csv.DictReader(fh):
                d = date.fromisoformat(r["date"])
                if lo <= d <= hi:
                    out[d].add(r.get("event", "FOMC"))
    return dict(out)


def events_used(path=None):
    lo, hi = SPANS["USED"]
    path = path or os.path.join(study_paths.EVENT_TABLES, "us_events_2021_2026.csv")
    out = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            d = date.fromisoformat(r["date"])
            if r["event"] in EVENTS and r.get("scheduled", "true") == "true" and lo <= d <= hi:
                out.append((r["event"], release_utc(d, r["time_et"])))
    return sorted(out, key=lambda x: x[1])


def check_2026(path_new=None, path_2026=None):
    """Spec §2.2 failing check: inside the USED price span, the new table's 2026
    rows equal us_events_2026.csv. Rows after the span cannot enter a
    measurement; they are returned for listing, never compared away silently.
    Returns (rows compared, rows after the span that are in one file only).
    Rows after the span that are in both files agree and are not listed."""
    end = SPANS["USED"][1].isoformat()

    def rows(p, keep):
        with open(p) as fh:
            return sorted((r["date"], r["event"], r["time_et"]) for r in csv.DictReader(fh)
                          if r["date"].startswith("2026") and keep(r))
    a = rows(path_new or os.path.join(study_paths.EVENT_TABLES, "us_events_2021_2026.csv"),
             lambda r: r.get("scheduled", "true") == "true")
    b = rows(path_2026 or os.path.join(study_paths.EVENT_TABLES, "us_events_2026.csv"), lambda r: True)
    ain, bin_ = [x for x in a if x[0] <= end], [x for x in b if x[0] <= end]
    if ain != bin_:
        ca, cb = Counter(ain), Counter(bin_)
        raise SystemExit("2026 rows inside the price span differ from us_events_2026.csv: "
                         f"new table only {sorted((ca - cb).elements())[:10]}, "
                         f"us_events_2026 only {sorted((cb - ca).elements())[:10]}")
    after = sorted(set(x for x in a + b if x[0] > end) - (set(a) & set(b)))
    return len(ain), after


def bar_times(path):
    with open(path) as fh:
        return {datetime.fromisoformat(r["time_utc"]).astimezone(UTC) for r in csv.DictReader(fh)}


def dates_by_clock(times):
    """{ET clock time: sorted ET dates holding a bar at that time}."""
    out = defaultdict(set)
    for t in times:
        e = t.astimezone(NY)
        out[e.time()].add(e.date())
    return {k: sorted(v) for k, v in out.items()}


def early_close_dates(times):
    """ET weekdays whose last bar opening before 5:00 PM ET opens before 4:00 PM ET
    (holiday early closes). Kept out of every baseline (spec §3, review M3)."""
    last = {}
    for t in times:
        e = t.astimezone(NY)
        if e.time() < time(17, 0):
            last[e.date()] = max(last.get(e.date(), e.time()), e.time())
    return {d for d, lt in last.items() if d.weekday() < 5 and lt < EARLY_CLOSE_BEFORE}


def session_of(t_utc):
    """Gold's trading day: 3:00 PM PT (6:00 PM ET) to 2:00 PM PT, named by its end date."""
    return (t_utc.astimezone(PT) + timedelta(hours=9)).date()


def baseline_days(t_rel, by_clock, event_dates):
    """Up to BASE_DAYS ET dates within ±BASE_RANGE trading days holding a bar at
    the same ET clock time and no release (spec §3). Trading days = ET dates
    with a bar at that clock time."""
    clock = t_rel.astimezone(NY).time()
    d0 = t_rel.astimezone(NY).date()
    cands = list(by_clock.get(clock, []))
    if d0 not in cands:
        cands = sorted(cands + [d0])
    k = cands.index(d0)
    near = [d for d in cands[max(0, k - BASE_RANGE): k + BASE_RANGE + 1] if d != d0 and d not in event_dates]
    near.sort(key=lambda d: (abs(cands.index(d) - k), d))
    return near[:BASE_DAYS]


def count_span(span, evs, times, table=None, exclude=frozenset(), sessions=None):
    """Per event: releases, Good Friday exclusions, release bar present, usable
    (>= BASE_MIN normal days), and among usable releases the horizon bars and
    window bars missing, and (with `sessions`) too little ATR history.
    `table` {date: events} defaults to the releases themselves; baseline days
    exclude every table date and every date in `exclude` (early closes)."""
    if table is None:
        table = defaultdict(set)
        for ev, t in evs:
            table[t.astimezone(NY).date()].add(ev)
    no_base = set(table) | set(exclude)
    by_clock = dates_by_clock(times)
    rows = defaultdict(Counter)
    for ev, t in evs:
        c = rows[ev]
        c["releases"] += 1
        d = t.astimezone(NY).date()
        if d == good_friday(d.year):
            c["good_friday"] += 1
            continue
        if t not in times:
            c["no_release_bar"] += 1
            continue
        c["release_bar"] += 1
        if len(baseline_days(t, by_clock, no_base)) < BASE_MIN:
            continue
        c["usable"] += 1
        for h in HORIZONS:
            if t + h * STEP not in times:
                c[f"missing_h{h}"] += 1
        e = t.astimezone(NY)
        if datetime.combine(e.date(), CLOSE_1PM_PT, tzinfo=NY).astimezone(UTC) not in times:
            c["missing_1pm"] += 1
        if any(t + k * STEP not in times for k in range(WINDOW[0], WINDOW[1] + 1)):
            c["window_incomplete"] += 1
        if sessions is not None and sum(1 for s in sessions if s < session_of(t)) < ATR_SESSIONS:
            c["atr_short"] += 1
    overlap = sorted(d for d in {t.astimezone(NY).date() for _, t in evs} if len(table.get(d, ())) > 1)
    return rows, overlap


def counts(path_study, path_used):
    print("GRW-1 counts: bar times only, no price read.\n")
    n26, after = check_2026()
    print(f"2026 check: inside the price span the new table's {n26} 2026 rows equal "
          f"studies/us_events_2026.csv. Rows after the span in one file only (not used): {after}\n")
    for span, evs, path in (("STUDY", events_study(), path_study), ("USED", events_used(), path_used)):
        times = bar_times(path)
        early = early_close_dates(times)
        sessions = sorted({session_of(t) for t in times}) if span == "USED" else None   # ATR: USED only (spec §2.3)
        rows, overlap = count_span(span, evs, times, table_events(span), early, sessions)
        print(f"== {span} {SPANS[span][0]} -> {SPANS[span][1]}")
        print(f"Early-close weekdays kept out of baselines: {len(early)}")
        print("| event | releases | Good Friday (excluded) | release bar present | usable (>= 5 normal days) "
              "| usable missing +5/+15/+60/+120/1 PM bar | usable with a window bar missing "
              "| usable with < 14 sessions of ATR | status |")
        print("|---|---|---|---|---|---|---|---|---|")
        for ev in EVENTS:
            c = rows[ev]
            st = "INSUFFICIENT" if c["usable"] < MIN_N else "ok"
            miss = "/".join(str(c[f"missing_h{h}"]) for h in HORIZONS) + f"/{c['missing_1pm']}"
            atr = c["atr_short"] if sessions is not None else "n/a"
            print(f"| {ev} | {c['releases']} | {c['good_friday']} | {c['release_bar']} | {c['usable']} "
                  f"| {miss} | {c['window_incomplete']} | {atr} | {st} |")
        print(f"Release days holding another table event: {len(overlap)} {[str(d) for d in overlap]}\n")
    with open(os.path.join(study_paths.EVENT_TABLES, "fomc_statement_times_2006_2013.csv")) as fh:
        posted = sum(1 for r in csv.DictReader(fh) if r["status"] == "POSTED_TIME")
    print(f"STUDY FOMC meetings timed from a posting time (reported separately): {posted}")



# ---------------------------------------------------------------- full step

def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def load_bars(path, span):
    """{time: (o, h, l, c)} for one span; refuses any bar outside it, the sealed block included."""
    out = {}
    with open(path) as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["time_utc"]).astimezone(UTC)
            d = t.date()
            if span == "FORWARD":
                ok = t >= FWD_START
            elif span == "STUDY":
                ok = date(2005, 1, 1) <= d < SEALED[0]
            else:
                ok = SEALED[1] < d <= SPANS["USED"][1] + timedelta(days=1)
            if not ok:
                raise SystemExit(f"bar {t:%Y-%m-%d %H:%M} outside the {span} span; refusing (spec §2.1, §10.1)")
            out[t] = (float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]))
    if not out:
        raise SystemExit("no bars")
    return out


def load_spreads(path, span):
    out = {}
    with open(path) as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["time_utc"]).astimezone(UTC)
            if (t < FWD_START) if span == "FORWARD" else not SEALED[1] < t.date() <= SPANS["USED"][1] + timedelta(days=1):
                raise SystemExit(f"bid/ask bar {t:%Y-%m-%d %H:%M} outside the {span} span; refusing")
            out[t] = float(r["ask_c"]) - float(r["bid_c"])
    return out


def events_table(path, lo_t=None):
    """[(event, UTC time)] from a release table, scheduled rows with a time, at or after lo_t."""
    out = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            if r["event"] in EVENTS and r.get("scheduled", "true") == "true" and r["time_et"]:
                t = release_utc(date.fromisoformat(r["date"]), r["time_et"])
                if lo_t is None or t >= lo_t:
                    out.append((r["event"], t))
    return sorted(out, key=lambda x: x[1])


def posted_times():
    with open(os.path.join(study_paths.EVENT_TABLES, "fomc_statement_times_2006_2013.csv")) as fh:
        return {release_utc(date.fromisoformat(r["date"]), r["time_et"]) for r in csv.DictReader(fh)
                if r["status"] == "POSTED_TIME" and r["time_et"]}


def session_atr(bars):
    """{session: mean true range of the ATR_SESSIONS completed sessions before it} (spec §3, M42)."""
    hi, lo, last, order = {}, {}, {}, []
    for t in sorted(bars):
        _, h, l, c = bars[t]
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
        prev = order[max(0, k - ATR_SESSIONS):k]
        out[s] = (sum(tr[x] for x in prev) / ATR_SESSIONS
                  if len(prev) == ATR_SESSIONS and all(x in tr for x in prev) else None)
    return out


def _same_clock(d, t):
    """The bar on ET date d at the ET clock time of t (same ET-date offset from the release day)."""
    e = t.astimezone(NY)
    return datetime.combine(d, e.time(), tzinfo=NY).astimezone(UTC)


def ratio_profile(t, base_days, bars, offsets=range(WINDOW[0], WINDOW[1] + 1), stats=None):
    """Q1 range ratios at each offset for a release (or pseudo-release) at t (spec §3).
    Blank (nan) when the bar is missing, fewer than BASE_MIN baseline bars exist, or the median is 0."""
    stats = stats if stats is not None else Counter()
    d0 = t.astimezone(NY).date()
    out = []
    for k in offsets:
        tk = t + k * STEP
        b = bars.get(tk)
        if b is None:
            out.append(np.nan)
            continue
        dk = tk.astimezone(NY).date() - d0
        base = [bars[x][1] - bars[x][2] for x in (_same_clock(d + dk, tk) for d in base_days) if x in bars]
        if len(base) < BASE_MIN:
            out.append(np.nan)
            continue
        med = float(np.median(base))
        if med == 0:
            stats["zero_median"] += 1
            out.append(np.nan)
            continue
        out.append((b[1] - b[2]) / med)
    return out


class Span:
    """Everything one span needs: bars, the baseline exclusions, and the release records."""

    def __init__(self, name, bars, evs, table, spreads=None):
        self.name, self.bars, self.spreads = name, bars, spreads
        self.times = set(bars)
        self.early = early_close_dates(self.times)
        self.table = table
        self.no_base = set(table) | self.early
        self.by_clock = dates_by_clock(self.times)
        self.atr = session_atr(bars) if name != "STUDY" else {}
        self.stats = Counter()
        self.releases = []
        for ev, t in evs:
            d = t.astimezone(NY).date()
            if d == good_friday(d.year) or t not in self.times:
                continue
            bd = baseline_days(t, self.by_clock, self.no_base)
            if len(bd) < BASE_MIN:
                continue
            self.releases.append({"event": ev, "t": t, "date": d, "base": bd,
                                  "ratio": ratio_profile(t, bd, bars, stats=self.stats)})
        self._pool, self.pool_dates = {}, {}

    def close(self, t):
        b = self.bars.get(t)
        return None if b is None else b[3]

    def pool(self, t):
        """Pseudo-release candidates for a release at t: days at the same ET clock and weekday in this
        span, holding that bar, not table dates, early closes or Good Fridays, with BASE_MIN baseline
        days; each with its own ratio profile (spec §3, noise ceiling)."""
        e = t.astimezone(NY)
        key = (e.time(), e.weekday())
        if key not in self._pool:
            rows, dates = [], []
            for d in self.by_clock.get(e.time(), []):
                if d.weekday() != e.weekday() or d in self.no_base or d == good_friday(d.year):
                    continue
                tp = datetime.combine(d, e.time(), tzinfo=NY).astimezone(UTC)
                bd = baseline_days(tp, self.by_clock, self.no_base)
                if len(bd) >= BASE_MIN:
                    rows.append(ratio_profile(tp, bd, self.bars))
                    dates.append(d)
            self.pool_dates[key] = dates
            self._pool[key] = np.array(rows, dtype=float).reshape(len(rows), WINDOW[1] - WINDOW[0] + 1)
        return self._pool[key]


def guard(span, question):
    """On 2006-2013 only Q1 range ratios may be computed (spec §2.3)."""
    if span == "STUDY" and question != "Q1":
        raise SystemExit(f"{question} on 2006-2013 refused: only Q1 range ratios are read there (spec §2.3)")


def _nanmedian(a, axis=0):
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            return np.nanmedian(a, axis=axis)


def q1_profile(sp, rels, seed=SEED, draws=NULL_DRAWS, boots=B_RESAMPLES):
    """Median ratio profile with quartiles, pointwise bootstrap intervals, the noise ceiling and the
    window (spec §3)."""
    guard(sp.name, "Q1")
    R = np.array([r["ratio"] for r in rels], dtype=float).reshape(len(rels), WINDOW[1] - WINDOW[0] + 1)
    n = len(rels)
    med = _nanmedian(R, 0)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            q25, q75 = np.nanpercentile(R, 25, axis=0), np.nanpercentile(R, 75, axis=0)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(boots, n))
    bm = np.stack([_nanmedian(R[idx[:, :], k], 1) for k in range(R.shape[1])], axis=1)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            lo, hi = np.nanpercentile(bm, 5, axis=0), np.nanpercentile(bm, 95, axis=0)
    # noise ceiling: pseudo-releases with the cell's clock and weekday mix, without replacement in a draw
    prng = random.Random(seed)
    need = Counter()
    pools = {}
    for r in rels:
        e = r["t"].astimezone(NY)
        key = (e.time(), e.weekday())
        need[key] += 1
        pools[key] = sp.pool(r["t"])
    maxima, profs = [], []
    for _ in range(draws):
        rows = []
        for key, k in need.items():
            P = pools[key]
            if len(P) == 0:
                continue
            pick = prng.sample(range(len(P)), k) if k <= len(P) else [prng.randrange(len(P)) for _ in range(k)]
            rows.append(P[pick])
        if not rows:
            break
        prof = _nanmedian(np.vstack(rows), 0)
        profs.append(prof)
        maxima.append(np.nanmax(prof) if np.isfinite(prof).any() else np.nan)
    maxima = np.array(maxima, dtype=float)
    ceiling = float(np.nanpercentile(maxima, 95)) if np.isfinite(maxima).any() else np.inf
    null_avg = np.nanmean(np.array(profs), 0) if profs else np.full(R.shape[1], np.nan)
    offs = list(range(WINDOW[0], WINDOW[1] + 1))
    elevated = elevated_offsets(offs, med, ceiling)
    win = window_of(elevated)
    return {"n": n, "offsets": offs, "median": med, "q25": q25, "q75": q75, "lo": lo, "hi": hi,
            "count": np.isfinite(R).sum(0), "ceiling": ceiling, "null_avg": null_avg,
            "null_max": float(np.nanmax(null_avg)) if profs else None,
            "null_min": float(np.nanmin(null_avg)) if profs else None,
            "elevated": elevated, "window": win,
            "isolated": [k for k in elevated if not win or not win[0] <= k <= win[1]],
            "context": {c: [k for k, m in zip(offs, med) if np.isfinite(m) and m >= c] for c in CONTEXT}}


def elevated_offsets(offs, med, ceiling):
    """Offsets whose median ratio is at least ELEVATED and above the noise ceiling (spec §3)."""
    return [k for k, m in zip(offs, med) if np.isfinite(m) and m >= ELEVATED and m > ceiling]


def window_of(elevated):
    """(first, last, gap_at_0) of the contiguous run(s) containing or touching bar 0, or None (spec §3)."""
    el = set(elevated)
    runs, cur = [], []
    for k in sorted(el):
        if cur and k == cur[-1] + 1:
            cur.append(k)
        else:
            if cur:
                runs.append(cur)
            cur = [k]
    if cur:
        runs.append(cur)
    keep = [r for r in runs if r[0] <= 0 <= r[-1] or r[-1] == -1 or r[0] == 1]
    if not keep:
        return None
    return (min(r[0] for r in keep), max(r[-1] for r in keep), 0 not in el)


def q2_spread(sp, rels):
    guard(sp.name, "Q2")
    out = []
    for k in range(SPREAD_WINDOW[0], SPREAD_WINDOW[1] + 1):
        ratios, dollars = [], []
        for r in rels:
            tk = r["t"] + k * STEP
            v = sp.spreads.get(tk)
            if v is None:
                continue
            dk = tk.astimezone(NY).date() - r["date"]
            base = [sp.spreads[x] for x in (_same_clock(d + dk, tk) for d in r["base"]) if x in sp.spreads]
            dollars.append(v)
            if len(base) >= BASE_MIN and float(np.median(base)) > 0:
                ratios.append(v / float(np.median(base)))
        out.append((k, float(np.median(ratios)) if ratios else None, float(np.median(dollars)) if dollars else None,
                    len(ratios)))
    return out


def boot_median(x, seed=SEED, boots=B_RESAMPLES):
    x = np.array(x, dtype=float)
    if len(x) == 0:
        return None, None, None
    idx = np.random.default_rng(seed).integers(0, len(x), size=(boots, len(x)))
    m = np.median(x[idx], axis=1)
    return float(np.median(x)), float(np.quantile(m, 0.05)), float(np.quantile(m, 0.95))


def q3_sizes(sp, rels):
    guard(sp.name, "Q3")
    out, skipped = [], Counter()
    for label, h in (("+5", 0), ("+15", 2), ("+60", 11), ("+120", 23), ("60 min before", None)):
        atr_v, usd = [], []
        for r in rels:
            t = r["t"]
            ref = sp.close(t - STEP)
            far = sp.close(t + h * STEP) if h is not None else sp.close(t - PRE * STEP)
            if ref is None or far is None:
                skipped[label] += 1
                continue
            m = abs(far - ref)
            usd.append(m)
            a = sp.atr.get(session_of(t))
            if a:
                atr_v.append(m / a)
            else:
                skipped[label + " ATR"] += 1
        out.append((label, boot_median(atr_v), boot_median(usd), len(atr_v), len(usd)))
    return out, skipped


def _sign(x):
    return (x > 0) - (x < 0)


def q4_direction(sp, rels, seed=SEED, shuffles=SHUFFLES):
    """Segmented sign match against 50% and an L shuffle; the overlapping count beside its own
    ATR-scaled null (spec §3)."""
    guard(sp.name, "Q4")
    rng = np.random.default_rng(seed)
    out = []
    for e in (0, 2):
        hz = [("+60", lambda t: t + 11 * STEP), ("+120", lambda t: t + 23 * STEP),
              ("1 PM PT", lambda t: datetime.combine(t.astimezone(NY).date(), CLOSE_1PM_PT, tzinfo=NY).astimezone(UTC))]
        for label, f in hz:
            E, L, A = [], [], []
            same = 0
            for r in rels:
                t = r["t"]
                th = f(t)
                if th == t + 23 * STEP and label == "1 PM PT":
                    same += 1
                ref, ce, ch = sp.close(t - STEP), sp.close(t + e * STEP), sp.close(th)
                if None in (ref, ce, ch) or th <= t + e * STEP:
                    continue
                E.append(ce - ref)
                L.append(ch - ce)
                A.append(sp.atr.get(session_of(t)))
            if not E:
                out.append({"e": e, "h": label, "n": 0})
                continue
            E, L = np.array(E), np.array(L)
            sE, sL = np.sign(E), np.sign(L)
            match = float(np.mean((sE == sL) & (sE != 0)))
            sh = np.array([np.mean((sE == np.sign(L[p])) & (sE != 0)) for p in
                           (rng.permutation(len(L)) for _ in range(shuffles))])
            over = float(np.mean((sE == np.sign(E + L)) & (sE != 0)))
            ok = [k for k, a in enumerate(A) if a]
            if len(ok) >= 2:
                Ek, Lk, Ak = E[ok], L[ok], np.array([A[k] for k in ok])
                on = []
                for _ in range(shuffles):
                    p = rng.permutation(len(ok))
                    tot = Ek + Lk[p] * Ak / Ak[p]
                    on.append(np.mean((np.sign(Ek) == np.sign(tot)) & (Ek != 0)))
                on = np.array(on)
                over_null = (float(on.mean()), float(np.quantile(on, 0.05)), float(np.quantile(on, 0.95)))
            else:
                over_null = None
            out.append({"e": e, "h": label, "n": len(E), "match": match,
                        "shuffle": (float(sh.mean()), float(np.quantile(sh, 0.05)), float(np.quantile(sh, 0.95))),
                        "overlap": over, "overlap_null": over_null, "same_as_120": same})
    return out


def _f(x, nd=2):
    return "-" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{nd}f}"


def q1_lines(title, sp, rels, insufficient):
    p = q1_profile(sp, rels)
    L = [f"### {title}: Q1 range ratio profile (N {p['n']}){' INSUFFICIENT' if insufficient else ''}", "",
         "| offset | median | 25th | 75th | 90% interval (pointwise) | releases |", "|---|---|---|---|---|---|"]
    for k, m, a, b, lo, hi, c in zip(p["offsets"], p["median"], p["q25"], p["q75"], p["lo"], p["hi"], p["count"]):
        L.append(f"| {k:+d} | {_f(m)} | {_f(a)} | {_f(b)} | {_f(lo)} to {_f(hi)} | {int(c)} |")
    w = p["window"]
    L += ["", f"- Noise ceiling (95th percentile of the null maximum, {NULL_DRAWS} draws): {_f(p['ceiling'])}",
          f"- Null profile averaged over draws: min {_f(p['null_min'], 3)}, max {_f(p['null_max'], 3)}"]
    if insufficient:
        L.append("- INSUFFICIENT: shown, not summarised (spec §4).")
    else:
        L.append("- **Window: " + ("none" if not w else f"offsets {w[0]:+d} to {w[1]:+d} ({5 * w[0]:+d} to "
                 f"{5 * (w[1] + 1):+d} minutes from the release){' with a gap at bar 0' if w[2] else ''}") + "**")
        L.append(f"- Isolated elevated offsets: {p['isolated'] or 'none'}")
        for c, ks in p["context"].items():
            L.append(f"- Context only, median at least {c}: {ks or 'none'}")
    L.append("")
    return L, p


def cells_of(sp, posted=frozenset()):
    rels = sp.releases
    cells = [(ev, [r for r in rels if r["event"] == ev]) for ev in EVENTS]
    if sp.name == "STUDY":
        cells.append(("FOMC without the 4 posting-time meetings",
                      [r for r in rels if r["event"] == "FOMC" and r["t"] not in posted]))
    else:
        cells.append(("830", [r for r in rels if r["event"] in ("NFP", "CPI")]))
    return cells


def full(path_study, path_used, path_ba, report):
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: GRW-1 runs once; refusing")
    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    n26, after = check_2026()
    L = [f"# GRW-1 result (run {datetime.now(PT):%a %d %b %Y %I:%M %p} PT)", "",
         f"Spec sha256 {SPEC_SHA}; runner sha256 {sha(os.path.abspath(__file__))}. Descriptive: no trading rule, "
         "no verdict. 2021-2026 is learning data: a pattern there is a hypothesis.", "",
         f"2026 table check passed ({n26} rows inside the price span; after it, in one file only: {after}).", ""]
    st = Span("STUDY", load_bars(path_study, "STUDY"), events_study(), table_events("STUDY"))
    us = Span("USED", load_bars(path_used, "USED"), events_used(), table_events("USED"),
              load_spreads(path_ba, "USED"))
    posted = posted_times()
    L += ["## 2006-2013: Q1 range ratios only (spec §2.3)", "",
          f"Usable releases {len(st.releases)}; offsets left blank for a zero baseline median: "
          f"{st.stats['zero_median']}.", ""]
    for name, rels in cells_of(st, posted):
        lines, _ = q1_lines(f"2006-2013 {name}", st, rels, len(rels) < MIN_N)
        L += lines
    L += ["## 2021-2026: Q1-Q4", "", f"Usable releases {len(us.releases)}; offsets left blank for a zero baseline "
          f"median: {us.stats['zero_median']}.", ""]
    windows = {}
    for name, rels in cells_of(us):
        ins = len(rels) < MIN_N
        lines, p = q1_lines(f"2021-2026 {name}" + (" (NFP and CPI pooled, the forward reference)" if name == "830" else ""),
                            us, rels, ins)
        L += lines
        windows[name] = p["window"]
        if name == "830":
            continue
        L += [f"#### 2021-2026 {name}: Q2 spread (ratio to the same baseline days, and dollars)", "",
              "| offset | median ratio | median $ | releases with a ratio |", "|---|---|---|---|"]
        for k, r, d, n in q2_spread(us, rels):
            L.append(f"| {k:+d} | {_f(r)} | {_f(d, 3)} | {n} |")
        L += ["", "Honest limit: the spread at the bar's close, a lower bound on the widest spread inside it.", "",
              f"#### 2021-2026 {name}: Q3 absolute move from the close of bar -1 (session ATR first)", "",
              "| to | median ATR (90% interval) | median $ (90% interval) | N ATR / $ |", "|---|---|---|---|"]
        sizes, skipped = q3_sizes(us, rels)
        for lab, a, d, na, nd in sizes:
            L.append(f"| {lab} | {_f(a[0], 3)} ({_f(a[1], 3)} to {_f(a[2], 3)}) | {_f(d[0])} ({_f(d[1])} to {_f(d[2])}) "
                     f"| {na} / {nd} |")
        L += ["", f"Skipped (missing bar or ATR history): {dict(skipped) or 'none'}", ""]
        for lab, sub in (("full span", rels), ("2021-2025 only", [r for r in rels if r["date"].year <= 2025])):
            L += [f"#### 2021-2026 {name}: Q4 direction, {lab} (cannot be cited for or against GNC-1)", "",
                  "| first | to | N | segmented match | L shuffle mean (5th-95th) | overlapping count | its own null mean (5th-95th) |",
                  "|---|---|---|---|---|---|---|"]
            for q in q4_direction(us, sub):
                if not q["n"]:
                    L.append(f"| +{5 * (q['e'] + 1)} min | {q['h']} | 0 | - | - | - | - |")
                    continue
                on = q["overlap_null"]
                L.append(f"| +{5 * (q['e'] + 1)} min | {q['h']}{' (same bar as +120)' if q['same_as_120'] == q['n'] else ''} "
                         f"| {q['n']} | {100 * q['match']:.1f}% | {100 * q['shuffle'][0]:.1f}% ({100 * q['shuffle'][1]:.1f} to "
                         f"{100 * q['shuffle'][2]:.1f}) | {100 * q['overlap']:.1f}% | "
                         + (f"{100 * on[0]:.1f}% ({100 * on[1]:.1f} to {100 * on[2]:.1f})" if on else "-") + " |")
            L += ["", "Chance for the segmented match is 50%. The overlapping count is never compared with 50%.", ""]
    L += ["Flagged: CPI 2024-06-12, whose +120 and 1 PM PT horizons span that day's FOMC.", "",
          "## Forward check inputs (spec §10.2)", ""]
    for name, w in windows.items():
        L.append(f"FORWARD WINDOW: cell={name} window=" + ("none" if not w else f"{w[0]}..{w[1]}"))
    text = "\n".join(L) + "\n"
    with open(report, "x") as fh:
        fh.write(text)
    print(text)


def forward_window(path_used_result, cell):
    with open(path_used_result) as fh:
        m = re.search(rf"FORWARD WINDOW: cell={re.escape(cell)} window=(none|-?\d+\.\.-?\d+)", fh.read())
    if not m:
        raise SystemExit(f"no FORWARD WINDOW line for {cell} in the USED result")
    if m.group(1) == "none":
        return None
    a, b = m.group(1).split("..")
    return int(a), int(b)


def window_holds(used, prof):
    """Spec §10.2: still elevated over the USED window (median across releases of each release's mean
    ratio over a..b at least 1.5) and not too short (no elevated offset in the EDGE offsets outside it).
    With no USED window it holds iff forward finds none."""
    if used is None:
        return prof["window"] is None, "no window expected"
    a, b = used
    offs = prof["offsets"]
    cols = [offs.index(k) for k in range(a, b + 1)]
    R = prof["R"]
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            per = np.nanmean(R[:, cols], axis=1)
    per = per[np.isfinite(per)]
    pooled = float(np.median(per)) if len(per) else float("nan")
    edges = [k for k in list(range(a - EDGE, a)) + list(range(b + 1, b + 1 + EDGE)) if k in prof["elevated"]]
    ok = np.isfinite(pooled) and pooled >= ELEVATED and not edges
    return bool(ok), f"pooled ratio over {a:+d}..{b:+d} {pooled:.2f}; elevated edge offsets {edges or 'none'}"


def cell_releases(sp, cell):
    rels = sp.releases if cell != "830" else [r for r in sp.releases if r["event"] in ("NFP", "CPI")]
    return rels if cell == "830" else [r for r in rels if r["event"] == cell]


def forward(cell, path, path_ba, path_events, path_used_result, report):
    if cell not in ("830",) + EVENTS:
        raise SystemExit("cell must be 830, NFP, CPI or FOMC")
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: the GRW-1 forward look for {cell} runs once; refusing")
    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    used = forward_window(path_used_result, cell)
    evs = events_table(path_events, FWD_START)
    table = defaultdict(set)
    for ev, t in evs:
        table[t.astimezone(NY).date()].add(ev)
    sp = Span("FORWARD", load_bars(path, "FORWARD"), evs, dict(table), load_spreads(path_ba, "FORWARD"))
    rels = cell_releases(sp, cell)
    if len(rels) < FWD_N:
        raise SystemExit(f"not yet: {len(rels)} usable forward {cell} releases of the {FWD_N} required (spec §10.3)")
    rels = rels[:FWD_N]
    prof = q1_profile(sp, rels)
    prof["R"] = np.array([r["ratio"] for r in rels], dtype=float)
    holds, why = window_holds(used, prof)
    L = [f"# GRW-1 forward look, {cell} (run {datetime.now(PT):%a %d %b %Y %I:%M %p} PT)", "",
         f"Spec sha256 {SPEC_SHA}; runner sha256 {sha(os.path.abspath(__file__))}. FORWARD, the first {FWD_N} usable "
         f"releases ({rels[0]['date']} to {rels[-1]['date']}). USED window: "
         + ("none" if used is None else f"{used[0]:+d}..{used[1]:+d}") + ".", ""]
    lines, _ = q1_lines(f"forward {cell}", sp, rels, False)
    L += lines
    L += [f"**WINDOW HOLDS: {'YES' if holds else 'NO'}** ({why}).", ""]
    if cell != "830":
        sz, _ = q3_sizes(sp, rels)
        L.append("Beside it, no pass/fail: spread at bar -1 / bar 0 "
                 + ", ".join(f"{_f(r)}x" for k, r, d, n in q2_spread(sp, rels) if k in (-1, 0))
                 + "; sizes in ATR " + ", ".join(f"{lab} {_f(a[0], 3)}" for lab, a, d, na, nd in sz))
        for q in q4_direction(sp, rels):
            if q["n"]:
                L.append(f"- Q4 +{5 * (q['e'] + 1)} min to {q['h']}: segmented match {100 * q['match']:.1f}% "
                         f"(shuffle {100 * q['shuffle'][1]:.1f} to {100 * q['shuffle'][2]:.1f}); not citable for GNC-1")
    text = "\n".join(L) + "\n"
    with open(report, "x") as fh:
        fh.write(text)
    print(text)


def progress(path, path_events):
    """Forward counts only: usable releases per cell, from bar times and release dates (spec §10.3)."""
    evs = events_table(path_events, FWD_START)
    times = bar_times(path)
    bad = [t for t in times if t < FWD_START]
    if bad:
        raise SystemExit(f"bar {min(bad):%Y-%m-%d %H:%M} before the forward start; refusing (spec §10.1)")
    table = defaultdict(set)
    for ev, t in evs:
        table[t.astimezone(NY).date()].add(ev)
    rows, _ = count_span("FORWARD", evs, times, dict(table), early_close_dates(times))
    u = {ev: rows[ev]["usable"] for ev in EVENTS}
    print(f"GRW-1 forward progress (no price read): usable NFP {u['NFP']}, CPI {u['CPI']}, FOMC {u['FOMC']}, "
          f"8:30 pooled {u['NFP'] + u['CPI']}; each cell is looked at once at {FWD_N}.")


if __name__ == "__main__":
    a = sys.argv
    if len(a) == 4 and a[1] == "counts":
        counts(a[2], a[3])
    elif len(a) == 6 and a[1] == "full":
        full(a[2], a[3], a[4], a[5])
    elif len(a) == 4 and a[1] == "progress":
        progress(a[2], a[3])
    elif len(a) == 8 and a[1] == "forward":
        forward(a[2], a[3], a[4], a[5], a[6], a[7])
    else:
        raise SystemExit(__doc__)
