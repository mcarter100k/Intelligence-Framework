"""gold_release_window_study.py — GRW-1: gold around US releases, on our own
data (docs/specs/gold_release_window_spec.md). Descriptive.

usage:
  python3 -I gold_release_window_study.py counts <M5_STUDY.csv> <M5_USED.csv>

COUNTS step only (spec §4, §8): releases per event and span, release bars
present, normal-day baselines available, horizon and window bars present,
sessions of ATR history. It reads bar TIMES only, never a price. The full
step is written after review and sign-off.
"""
import csv
import os
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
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


def release_utc(d, hhmm):
    h, m = map(int, hhmm.split(":"))
    return datetime.combine(d, time(h, m), tzinfo=NY).astimezone(UTC)


def events_study(path_events=None, path_fomc=None):
    """[(event, release time UTC)] for 2006-2013: scheduled NFP/CPI at their
    table time; FOMC only with a usable sourced time (spec §2.2)."""
    lo, hi = SPANS["STUDY"]
    out = []
    with open(path_events or os.path.join(HERE, "us_events_2005_2013.csv")) as fh:
        for r in csv.DictReader(fh):
            d = date.fromisoformat(r["date"])
            if r["event"] in ("NFP", "CPI") and r["scheduled"] == "true" and lo <= d <= hi:
                out.append((r["event"], release_utc(d, r["time_et"])))
    with open(path_fomc or os.path.join(HERE, "fomc_statement_times_2006_2013.csv")) as fh:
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
        paths = ([os.path.join(HERE, "us_events_2005_2013.csv"),
                  os.path.join(HERE, "fomc_statement_times_2006_2013.csv")] if span == "STUDY"
                 else [os.path.join(HERE, "us_events_2021_2026.csv")])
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
    path = path or os.path.join(HERE, "us_events_2021_2026.csv")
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
    a = rows(path_new or os.path.join(HERE, "us_events_2021_2026.csv"),
             lambda r: r.get("scheduled", "true") == "true")
    b = rows(path_2026 or os.path.join(HERE, "us_events_2026.csv"), lambda r: True)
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
    with open(os.path.join(HERE, "fomc_statement_times_2006_2013.csv")) as fh:
        posted = sum(1 for r in csv.DictReader(fh) if r["status"] == "POSTED_TIME")
    print(f"STUDY FOMC meetings timed from a posting time (reported separately): {posted}")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "counts":
        counts(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit(__doc__)
