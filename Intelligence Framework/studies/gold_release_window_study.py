"""gold_release_window_study.py — GRW-1: gold around US releases, on our own
data (docs/specs/gold_release_window_spec.md). Descriptive.

usage:
  python3 -I gold_release_window_study.py counts <M5_STUDY.csv> <M5_USED.csv>

COUNTS step only (spec §4, §8): releases per event and span, release bars
present, normal-day baselines available. It reads bar TIMES only, never a
price. The full step is written after review and sign-off.
"""
import csv
import os
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
NY = ZoneInfo("America/New_York")
UTC = timezone.utc
EVENTS = ("NFP", "CPI", "FOMC")
SPANS = {"STUDY": (date(2006, 3, 21), date(2013, 12, 30)),
         "USED": (date(2021, 4, 27), date(2026, 9, 9))}
FOMC_OK = {"SOURCED", "DERIVED", "SOURCED_SECONDARY", "POSTED_TIME"}   # as GNC-1 §2
BASE_DAYS, BASE_RANGE, BASE_MIN = 10, 15, 5                             # spec §3
MIN_N = 20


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
    Returns (rows compared, rows after the span in either file)."""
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
        diff = sorted(set(ain) ^ set(bin_))[:10]
        raise SystemExit(f"2026 rows inside the price span differ from us_events_2026.csv: {diff}")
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


def count_span(span, evs, times):
    event_dates = {t.astimezone(NY).date() for _, t in evs}
    by_clock = dates_by_clock(times)
    rows = defaultdict(Counter)
    by_date = defaultdict(set)
    for ev, t in evs:
        by_date[t.astimezone(NY).date()].add(ev)
    for ev, t in evs:
        c = rows[ev]
        c["releases"] += 1
        if t not in times:
            c["no_release_bar"] += 1
            continue
        c["release_bar"] += 1
        if len(baseline_days(t, by_clock, event_dates)) >= BASE_MIN:
            c["usable"] += 1
    overlap = sorted(d for d, s in by_date.items() if len(s) > 1)
    return rows, overlap


def counts(path_study, path_used):
    print("GRW-1 counts: bar times only, no price read.\n")
    n26, after = check_2026()
    print(f"2026 check: inside the price span the new table's {n26} 2026 rows equal "
          f"studies/us_events_2026.csv. Rows after the span in one file only (not used): {after}\n")
    for span, evs, path in (("STUDY", events_study(), path_study), ("USED", events_used(), path_used)):
        rows, overlap = count_span(span, evs, bar_times(path))
        print(f"== {span} {SPANS[span][0]} -> {SPANS[span][1]}")
        print("| event | releases | release bar present | usable (>= 5 normal days) | status |")
        print("|---|---|---|---|---|")
        for ev in EVENTS:
            c = rows[ev]
            st = "INSUFFICIENT" if c["usable"] < MIN_N else "ok"
            print(f"| {ev} | {c['releases']} | {c['release_bar']} | {c['usable']} | {st} |")
        print(f"Days with two releases: {len(overlap)} {[str(d) for d in overlap][:12]}\n")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "counts":
        counts(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit(__doc__)
