"""gold_breakout_drivers_v2_study.py — BRK-1b: what is around gold's breakouts, and does it change
whether they hold? (docs/specs/gold_breakout_drivers_v2_spec.md). Descriptive. BRK-1 rev 1 with a
three-pair dollar basket (owner ruling 2026-12-10: gold only, the fourth pair removed); nothing else changed.

usage:
  python3 -I gold_breakout_drivers_v2_study.py counts <archive_dir>
  python3 -I gold_breakout_drivers_v2_study.py floor <archive_dir>          (pre-freeze; no real statistic)
  python3 -I gold_breakout_drivers_v2_study.py full <archive_dir> <report.md>   (frozen; runs once)

counts   breaks per timeframe, span and direction (R45's close-break definition on the markup
         swings); held, failed, warm-up and ungraded totals; how many graded breaks carry each
         tag; each tag's base share over all bars; dollar bars matched and missing; hourly
         session found and missing; yields missing. No held share by tag (spec §9).
floor    each primary cell's shifted-tag placebo SD and the difference 80% power could detect
         (spec §9 step 4). No real statistic.
full     the frozen run (spec §4.2-§7): refuses unless the spec's sha256 matches SPEC_SHA and the
         report does not exist.

<archive_dir> is ~/intel_study_archives. STUDY 2006-03-19 -> 2013-12-31, USED 2021-04-27 ->
2026-09-09. The sealed 2014-01-01 -> 2021-04-26 block is refused; bars before a span's start
and after its end are skipped and counted.
"""
import bisect
import csv
import statistics
import os
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
from markup_swings import swings  # noqa: E402  (the markup rule R45 used)
from gold_breakout_study import atr_series  # noqa: E402  (R45's Wilder ATR)
import history_study_convert as C  # noqa: E402  (the approved weekend rule, study_weekend_candle_spec §6)

NY = ZoneInfo("America/New_York")
PT = ZoneInfo("America/Los_Angeles")
UTC = timezone.utc
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = (date(2006, 3, 19), date(2013, 12, 31))
SEALED = (date(2014, 1, 1), date(2021, 4, 26))
USED = (date(2021, 4, 27), date(2026, 9, 9))
K = {"D": 3, "H4": 4}
FAIL_N = {"D": 3, "H4": 18}                      # spec §3 (owner: "use 3 days")
TREND_N = {"D": 65, "H4": 390}                   # 13 weeks (spec §4.1 T3)
QUIET_N = 20                                     # T4 lookback
BIG_TR = 2.0                                     # T6: true range >= 2 ATR
DOLLAR = 0.5                                     # T2 threshold; sensitivities 0.25, 1.0
DOLLAR_SENS = (0.25, 1.0)
YIELD_BP = 0.05                                  # T7: 5 basis points
BAR = {"D": timedelta(days=1), "H4": timedelta(hours=4), "H1": timedelta(hours=1)}
LEGS = (("USD_JPY", +1), ("EUR_USD", -1), ("AUD_USD", -1))   # dollar up = +  (BRK-1b: three pairs)
PARTS = {"STUDY": "study", "USED": "modern"}
RELEASE_FILES = {"STUDY": ("archive", "us_events_2005_2013/us_events_2005_2013.csv"),
                 "USED": ("here", "us_events_2021_2026.csv")}
FRED = {"STUDY": "fred/DFII10_study.csv", "USED": "fred/DFII10_used.csv"}


def session_of(t):
    """Gold session date: New York time + 7 h (spec §2)."""
    return (t.astimezone(NY) + timedelta(hours=7)).date()


def read_raw(path):
    """{open time (UTC): (o, h, l, c)} of a raw archive file; refuses a sealed bar (spec §2)."""
    rows = {}
    with open(path) as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["time_utc"]).astimezone(UTC)
            if SEALED[0] <= session_of(t) <= SEALED[1]:
                raise SystemExit(f"bar {t:%Y-%m-%d %H:%M} is in the sealed 2014-2021 block; refusing (spec §2)")
            rows[t] = (float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]))
    return rows


def span_bars(rows, span):
    """Bars (t, o, h, l, c, True) inside `span`, skipping and counting bars before the start and
    after the end. Returns (bars, skipped_before, skipped_after)."""
    bars, before, after = [], 0, 0
    for t in sorted(rows):
        s = session_of(t)
        if SEALED[0] <= s <= SEALED[1]:
            raise SystemExit(f"bar {t:%Y-%m-%d %H:%M} is in the sealed 2014-2021 block; refusing (spec §2)")
        if s < span[0]:
            before += 1
            continue
        if s > span[1]:
            after += 1
            continue
        bars.append((t,) + rows[t] + (True,))
    return bars, before, after


def load(path, span):
    """One raw file, unconverted, inside `span` (used by the tests)."""
    return span_bars(read_raw(path), span)


def load_instrument(folder, inst, span):
    """{tf: (bars, before, after)} for D, H4 and H1 of one instrument, converted by the approved
    weekend rule (Saturday-session candles dropped, Sunday-session folded into the next session;
    history_study_convert, exactly as research_archive_legs was built) before the span cut
    (spec §2, rev 0.2)."""
    raw = {g: read_raw(os.path.join(folder, f"{inst}_{g}.csv")) for g in ("D", "H4", "H1")}
    d1c, h4c, _ = C.convert(raw["D"], raw["H4"])
    _, h1c, _ = C.convert(raw["D"], raw["H1"])
    return {"D": span_bars(d1c, span), "H4": span_bars(h4c, span), "H1": span_bars(h1c, span)}


def breaks(bars, k, fail_n):
    """R45's definition C on the markup swings (spec §3): the first close beyond the latest swing
    confirmed by the close of the previous bar; failed if a close is back inside on bars
    d + 1 .. d + fail_n. Status 'warm-up' without an ATR, 'ungraded' if the window runs off."""
    atr = atr_series(bars)
    at = {b[0]: i for i, b in enumerate(bars)}
    conf = sorted((at[t] + k, kind, price, at[t]) for t, kind, price in swings(bars, k))
    latest = {"H": None, "L": None}
    used = set()
    out, p = [], 0
    for d in range(1, len(bars)):
        while p < len(conf) and conf[p][0] <= d - 1:
            _, kind, price, si = conf[p]
            latest[kind] = (price, si)
            p += 1
        a = atr[d - 1]
        c = bars[d][4]
        for kind, side in (("H", "up"), ("L", "down")):
            if latest[kind] is None or (kind, latest[kind][1]) in used:
                continue
            level, si = latest[kind]
            up = side == "up"
            if not (c > level if up else c < level):
                continue
            used.add((kind, si))
            ev = {"i": d, "side": side, "level": level, "t": bars[d][0]}
            if a is None:
                ev["status"] = "warm-up"
            elif d + fail_n >= len(bars):
                ev["status"] = "ungraded"
            else:
                back = any((bars[x][4] < level) if up else (bars[x][4] > level)
                           for x in range(d + 1, d + fail_n + 1))
                ev["status"] = "failed" if back else "held"
            if a is not None:
                ev["distance_atr"] = abs(c - level) / a
            out.append(ev)
    return out


# ── tags (spec §4) ───────────────────────────────────────────────────────────

def release_tag(t, tf, rel):
    """T1: 4-hour, a release in [open - 1 h, open + 4 h); daily, a release on the break session."""
    if tf == "D":
        s = session_of(t)
        i = bisect.bisect_left(rel, t - timedelta(days=2))
        return any(session_of(r) == s for r in rel[i:i + 40])
    i = bisect.bisect_left(rel, t - timedelta(hours=1))
    return i < len(rel) and rel[i] < t + BAR["H4"]


def leg_moves(i, bars, legs):
    """{pair: dollar-signed move} on gold bar i: each pair's close at gold bar i's time minus its
    close at gold's PREVIOUS bar time, over the pair's Wilder ATR at that previous time (spec §4.1
    T2; rev 1 build note: measured from gold's previous bar, so a gap in gold's data cannot pair
    a leg's move with a different stretch of time). None if any pair lacks either bar or an ATR."""
    if i == 0:
        return None
    t, tp = bars[i][0], bars[i - 1][0]
    out = {}
    for name, sign in LEGS:
        lb, idx, atr = legs[name]
        j, jp = idx.get(t), idx.get(tp)
        if j is None or jp is None or atr[jp] is None:
            return None
        out[name] = sign * (lb[j][4] - lb[jp][4]) / atr[jp]
    return out


def dollar_move(i, bars, legs):
    """The basket (r_USDJPY - r_EURUSD - r_AUDUSD) / 3 on gold bar i (spec §4.1 T2)."""
    mv = leg_moves(i, bars, legs)
    return None if mv is None else sum(mv.values()) / len(LEGS)


def dollar_tag(move, side, thr=DOLLAR):
    """T2: the dollar moved at least `thr` against the break (down for an upside gold break)."""
    if move is None:
        return None
    return move <= -thr if side == "up" else move >= thr


def trend_tag(i, bars, side, n):
    """T3: the break's direction matches the sign of the close minus the close n bars earlier."""
    if i < n:
        return None
    d = bars[i][4] - bars[i - n][4]
    return d > 0 if side == "up" else d < 0


def quiet_ratio(i, bars, atr):
    """The range of the QUIET_N bars before bar i over the ATR at bar i - 1 (spec §4.1 T4)."""
    if i < QUIET_N or atr[i - 1] is None:
        return None
    w = bars[i - QUIET_N:i]
    return (max(b[2] for b in w) - min(b[3] for b in w)) / atr[i - 1]


def lowest_third_cut(values):
    v = sorted(x for x in values if x is not None)
    return v[len(v) // 3] if v else None


def session_name(t):
    """T5 on the PT opening hour of the hourly bar: 3-11 PM Asia, midnight-4:59 AM London,
    5 AM-1:59 PM New York, 2 PM none (the daily break)."""
    h = t.astimezone(PT).hour
    if 15 <= h <= 23:
        return "Asia"
    if h < 5:
        return "London"
    if h < 14:
        return "New York"
    return None


def first_hourly_close(t0, t1, level, side, h1, h1_times):
    """The first hourly bar opening in [t0, t1) whose close is beyond the level; None if none."""
    i = bisect.bisect_left(h1_times, t0)
    j = bisect.bisect_left(h1_times, t1)
    for q in range(i, j):
        if (h1[q][4] > level) if side == "up" else (h1[q][4] < level):
            return h1[q][0]
    return None


def big_tag(i, bars, atr, rel_flag):
    """T6: the bar's true range is at least 2 ATR (previous bar) and no scheduled release."""
    if i == 0 or atr[i - 1] is None:
        return None
    tr = max(bars[i][2], bars[i - 1][4]) - min(bars[i][3], bars[i - 1][4])
    return tr >= BIG_TR * atr[i - 1] and not rel_flag


def yield_change(s, ylds):
    """DFII10 on session s minus the previous valid value; None if s has no value."""
    days, vals = ylds
    i = bisect.bisect_left(days, s)
    if i >= len(days) or days[i] != s or vals[i] is None:
        return None
    j = i - 1
    while j >= 0 and vals[j] is None:
        j -= 1
    return None if j < 0 else vals[i] - vals[j]


def yield_tag(chg, side):
    """T7: real yields moved at least 5 bp against the break (down for an upside break)."""
    if chg is None:
        return None
    return chg <= -YIELD_BP if side == "up" else chg >= YIELD_BP


# ── data ─────────────────────────────────────────────────────────────────────

def load_releases(archive, span_name):
    where, rel = RELEASE_FILES[span_name]
    path = os.path.join(archive if where == "archive" else study_paths.EVENT_TABLES, rel)
    out = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            if r.get("scheduled", "true") == "true" and r["time_et"]:
                d = date.fromisoformat(r["date"])
                h, m = map(int, r["time_et"].split(":"))
                out.append(datetime(d.year, d.month, d.day, h, m, tzinfo=NY).astimezone(UTC))
    return sorted(out)


def load_yields(archive, span_name):
    days, vals = [], []
    with open(os.path.join(archive, FRED[span_name])) as fh:
        for r in csv.DictReader(fh):
            days.append(date.fromisoformat(r["date"]))
            vals.append(float(r["dfii10"]) if r["dfii10"] else None)
    return days, vals


def archive_match(bars, ref_path, span_name):
    """True if `bars` equal the approved archive's rows labelled `span_name` (times and prices)."""
    ref = []
    with open(ref_path) as fh:
        for r in csv.DictReader(fh):
            if r["span"] == span_name:
                ref.append((datetime.fromisoformat(r["time_utc"]).astimezone(UTC), float(r["o"]), float(r["h"]),
                            float(r["l"]), float(r["c"])))
    return [b[:5] for b in bars] == ref


def leg_index(bars):
    return bars, {b[0]: i for i, b in enumerate(bars)}, atr_series(bars)


# ── counts step ──────────────────────────────────────────────────────────────

def tag_row(ev, tf, bars, atr, legs, rel, h1, h1_times, ylds):
    i, side = ev["i"], ev["side"]
    t1 = bars[i + 1][0] if i + 1 < len(bars) else bars[i][0] + BAR[tf]
    first = first_hourly_close(bars[i][0], t1, ev["level"], side, h1, h1_times)
    rf = release_tag(bars[i][0], tf, rel)
    mv = dollar_move(i, bars, legs)
    return {"T1": rf, "T2": dollar_tag(mv, side), "T3": trend_tag(i, bars, side, TREND_N[tf]),
            "q": quiet_ratio(i, bars, atr), "T5": session_name(first) if first else None,
            "T5_found": first is not None, "T6": big_tag(i, bars, atr, rf),
            "T7": yield_tag(yield_change(session_of(bars[i][0]), ylds), side) if tf == "D" else None}


def counts(archive):
    print("# BRK-1b counts (no held share by tag)\n")
    for span_name, span in (("STUDY", STUDY), ("USED", USED)):
        part = PARTS[span_name]
        print(f"## {span_name} {span[0]} -> {span[1]}\n")
        folder = os.path.join(archive, "leg_data", part)
        g = {}
        xau = load_instrument(folder, "XAU_USD", span)
        ref = os.path.join(archive, "research_archive_legs")
        for tf in ("D", "H4", "H1"):
            g[tf], b4, af = xau[tf]
            same = archive_match(g[tf], os.path.join(ref, f"XAU_USD_{tf}.csv"), span_name)
            print(f"- XAU_USD {tf}: {len(g[tf])} bars after the weekend rule; skipped before {b4}, after {af}; "
                  f"identical to research_archive_legs {span_name}: {same}")
        legs = {"D": {}, "H4": {}}
        for name, _ in LEGS:
            conv = load_instrument(folder, name, span)
            for tf in ("D", "H4"):
                lb, b4, af = conv[tf]
                legs[tf][name] = leg_index(lb)
                print(f"- {name} {tf}: {len(lb)} bars after the weekend rule; skipped before {b4}, after {af}")
        rel = load_releases(archive, span_name)
        ylds = load_yields(archive, span_name)
        h1_times = [b[0] for b in g["H1"]]
        print(f"- releases {len(rel)}; yield days {len(ylds[0])} ({sum(v is None for v in ylds[1])} holidays)\n")
        for tf in ("D", "H4"):
            bars = g[tf]
            atr = atr_series(bars)
            evs = breaks(bars, K[tf], FAIL_N[tf])
            qs = [quiet_ratio(i, bars, atr) for i in range(len(bars))]
            cut = lowest_third_cut(qs)
            print(f"### {span_name} {tf} (k {K[tf]}, failed if back inside within {FAIL_N[tf]} bars)\n")
            for side in ("up", "down"):
                ev = [e for e in evs if e["side"] == side]
                st = Counter(e["status"] for e in ev)
                gr = [e for e in ev if e["status"] in ("held", "failed")]
                rows = [tag_row(e, tf, bars, atr, legs[tf], rel, g["H1"], h1_times, ylds) for e in gr]
                weeks = len({session_of(e["t"]).isocalendar()[:2] for e in gr})
                tc = Counter()
                miss = Counter()
                for r in rows:
                    for tg in ("T1", "T2", "T3", "T6", "T7"):
                        if r[tg] is None:
                            miss[tg] += 1
                        elif r[tg]:
                            tc[tg] += 1
                    if r["q"] is None:
                        miss["T4"] += 1
                    elif cut is not None and r["q"] < cut:
                        tc["T4"] += 1
                    tc[f"T5 {r['T5']}"] += 1
                    miss["T5 no hourly close"] += not r["T5_found"]
                dist = Counter(("<0.25" if e["distance_atr"] < 0.25 else "0.25-0.5" if e["distance_atr"] < 0.5
                                else "0.5-1" if e["distance_atr"] < 1 else ">=1") for e in gr)
                # base shares over all bars (after warm-up), this direction
                base, nbase = Counter(), Counter()
                for i in range(1, len(bars)):
                    if atr[i - 1] is None:
                        continue
                    rf = release_tag(bars[i][0], tf, rel)
                    vals = {"T1": rf, "T2": dollar_tag(dollar_move(i, bars, legs[tf]), side),
                            "T3": trend_tag(i, bars, side, TREND_N[tf]),
                            "T4": (qs[i] < cut) if qs[i] is not None and cut is not None else None,
                            "T6": big_tag(i, bars, atr, rf)}
                    if tf == "D":
                        vals["T7"] = yield_tag(yield_change(session_of(bars[i][0]), ylds), side)
                    for tg, v in vals.items():
                        if v is not None:
                            nbase[tg] += 1
                            base[tg] += bool(v)
                print(f"- **{side}:** breaks {len(ev)}: held {st['held']}, failed {st['failed']}, "
                      f"warm-up {st['warm-up']}, ungraded {st['ungraded']}; weeks with a graded break {weeks}")
                print("  - graded breaks with each tag: " + ", ".join(f"{k} {v}" for k, v in sorted(tc.items())))
                print("  - tag not computable: " + (", ".join(f"{k} {v}" for k, v in sorted(miss.items()) if v) or "none"))
                print("  - break size (ATR): " + ", ".join(f"{k} {dist[k]}" for k in ("<0.25", "0.25-0.5", "0.5-1", ">=1")))
                print("  - base share over all bars: " + ", ".join(
                    f"{tg} {100 * base[tg] / nbase[tg]:.1f}% of {nbase[tg]}" for tg in sorted(nbase)))
            print()


# ── full step (spec §4.2, §4.3, §5, §7; rev 1) ─────────────────────────────

SPEC = os.path.join(study_paths.PROJECT_ROOT, "docs", "specs", "gold_breakout_drivers_v2_spec.md")
SPEC_SHA = "521433fa315be672703dbbbbae679ba1ff5ef10fd801c65a2b2af3196b1335ca"  # BRK-1b FROZEN Thu 10 Dec 2026 (owner: "Re-run without it")
SEED = 20261209
N_BOOT = 10_000
CONF = 0.90
ALPHA = 0.10                                     # exact: 1 - CONF is 0.0999... in floating point
MIN_WEEKS = 20
M_PRIMARY = 2
BLOCK = {"D": 13, "H4": 4}
BANDS = (0.25, 0.5, 1.0)                         # R45's break-size bands
MIN_SIDE = 5                                     # thin-cell rule
LAYOUTS = ({0: 0, 1: 1, 2: 2, 3: 3},             # the four bands, then the merges in their fixed order
           {0: 0, 1: 0, 2: 1, 3: 2},             # < 0.25 into 0.25-0.5
           {0: 0, 1: 0, 2: 1, 3: 1},             # then >= 1 into 0.5-1
           {0: 0, 1: 0, 2: 0, 3: 0})             # then the two remaining into one
N_PLACEBO = 200
SHIFT_MIN = 780                                  # about 26 weeks of 4-hour bars
WEEK_SHIFTS = tuple(k for k in range(-52, 53) if abs(k) >= 4)
N_SHUFFLE = 200
PCTL = 0.95
PRIMARY = ("T2", "T3")
NAMES = {"T1": "scheduled release", "T1_in": "release inside the bar", "T1_before": "release in the hour before",
         "T1_NFP": "NFP", "T1_CPI": "CPI", "T1_FOMC": "FOMC", "T2": "dollar moved with it (0.5)",
         "T2_025": "dollar (0.25)", "T2_1": "dollar (1.0)", "T2_EUR": "EUR/USD alone (0.5)",
         "T3": "with the big trend", "T4": "quiet before", "T5_Asia": "session Asia", "T5_London": "session London",
         "T5_NY": "session New York", "T6": "big move, no scheduled news", "T7": "real yields against the break"}
SESS = {"T5_Asia": "Asia", "T5_London": "London", "T5_NY": "New York"}


def band_of(d):
    return sum(d >= x for x in BANDS)


def week_index(s, start):
    """Weeks since the Monday of the span's first session."""
    return ((s - timedelta(days=s.weekday())) - (start - timedelta(days=start.weekday()))).days // 7


def sha(path):
    import hashlib
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def load_release_events(archive, span_name):
    """[(time UTC, event)] of scheduled releases with a time, sorted."""
    where, rel = RELEASE_FILES[span_name]
    path = os.path.join(archive if where == "archive" else study_paths.EVENT_TABLES, rel)
    out = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            if r.get("scheduled", "true") == "true" and r["time_et"]:
                d = date.fromisoformat(r["date"])
                h, m = map(int, r["time_et"].split(":"))
                out.append((datetime(d.year, d.month, d.day, h, m, tzinfo=NY).astimezone(UTC), r["event"]))
    return sorted(out)


def release_detail(t, ev):
    """For a 4-hour bar opening at t: (inside the bar, in the hour before only, {events in the window})."""
    i = bisect.bisect_left(ev, (t - timedelta(hours=1),))
    inside = before = False
    kinds = set()
    while i < len(ev) and ev[i][0] < t + BAR["H4"]:
        if ev[i][0] >= t:
            inside = True
        else:
            before = True
        kinds.add(ev[i][1])
        i += 1
    return inside, before and not inside, kinds


def shift_week(t, k):
    """A release time moved by k whole weeks, keeping its weekday and New York clock time."""
    loc = t.astimezone(NY).replace(tzinfo=None) + timedelta(weeks=k)
    return loc.replace(tzinfo=NY).astimezone(UTC)


# ── per-bar tags, both directions ────────────────────────────────────────────

def bar_tags(bars, tf, legs, rel, ylds=None):
    """One dict per bar: everything §4 needs, for both directions. 'ok' is False before the ATR."""
    atr = atr_series(bars)
    qs = [quiet_ratio(i, bars, atr) for i in range(len(bars))]
    cut = lowest_third_cut(qs)
    out = []
    for i in range(len(bars)):
        rf = release_tag(bars[i][0], tf, rel)
        mv = leg_moves(i, bars, legs)
        dm = None if mv is None else sum(mv.values()) / len(LEGS)
        row = {"ok": i > 0 and atr[i - 1] is not None, "T1": rf, "mv": mv, "dm": dm,
               "T4": (qs[i] < cut) if qs[i] is not None and cut is not None else None,
               "q": qs[i], "T6": big_tag(i, bars, atr, rf)}
        for side in ("up", "down"):
            row[("T2", side)] = dollar_tag(dm, side)
            row[("T3", side)] = trend_tag(i, bars, side, TREND_N[tf])
        if ylds is not None and tf == "D":
            row["ychg"] = yield_change(session_of(bars[i][0]), ylds)
        out.append(row)
    return out, atr


def records(bars, tf, legs, ev_rel, ylds, h1, span):
    """One record per graded break (spec §3) with every tag (spec §4.1); None = not computable."""
    rel = [t for t, _ in ev_rel]
    bt, atr = bar_tags(bars, tf, legs, rel, ylds)
    h1_times = [b[0] for b in h1]
    out = []
    for e in breaks(bars, K[tf], FAIL_N[tf]):
        if e["status"] not in ("held", "failed"):
            continue
        i, side = e["i"], e["side"]
        r = bt[i]
        s = session_of(bars[i][0])
        rec = {"i": i, "side": side, "held": int(e["status"] == "held"), "band": band_of(e["distance_atr"]),
               "dist": e["distance_atr"], "week": week_index(s, span[0]), "year": s.year,
               "T1": r["T1"], "T2": r[("T2", side)], "T3": r[("T3", side)], "T4": r["T4"], "T6": r["T6"],
               "T2_025": dollar_tag(r["dm"], side, 0.25), "T2_1": dollar_tag(r["dm"], side, 1.0),
               "T2_EUR": None if r["mv"] is None else dollar_tag(r["mv"]["EUR_USD"], side),
               "legs": None if r["mv"] is None else {n: dollar_tag(v, side) for n, v in r["mv"].items()},
               "T7": yield_tag(r.get("ychg"), side) if tf == "D" else None}
        if tf == "H4":
            inside, before, kinds = release_detail(bars[i][0], ev_rel)
            rec.update(T1_in=inside, T1_before=before, T1_NFP="NFP" in kinds, T1_CPI="CPI" in kinds,
                       T1_FOMC="FOMC" in kinds)
        else:
            rec.update(T1_in=None, T1_before=None, T1_NFP=None, T1_CPI=None, T1_FOMC=None)
        t1 = bars[i + 1][0] if i + 1 < len(bars) else bars[i][0] + BAR[tf]
        first = first_hourly_close(bars[i][0], t1, e["level"], side, h1, h1_times)
        sess = session_name(first) if first else None
        for k, v in SESS.items():
            rec[k] = None if sess is None else sess == v
        out.append(rec)
    return out, bt


# ── the stratified difference (spec §5) ─────────────────────────────────────

def band_layout(recs, key):
    """The thin-cell rule (spec §5), per direction: the first of LAYOUTS in which every group has
    at least MIN_SIDE tagged and MIN_SIDE untagged breaks; None (the direction dropped) if even one
    group is thin. Breaks whose tag is None are left out."""
    lay = {}
    for side in ("up", "down"):
        rs = [r for r in recs if r["side"] == side and r[key] is not None]
        lay[side] = None
        for m in LAYOUTS:
            cnt = Counter((m[r["band"]], bool(r[key])) for r in rs)
            if all(cnt[(g, True)] >= MIN_SIDE and cnt[(g, False)] >= MIN_SIDE for g in set(m.values())):
                lay[side] = m
                break
    return lay


def strat_point(rows):
    """rows: (stratum, tagged, held). The weighted mean over strata of held(tagged) - held(untagged),
    weights = each stratum's share of breaks; a stratum with an empty side is left out and the
    weights renormalised. Returns (estimate or None, strata left out)."""
    c = {}
    for st, tg, h in rows:
        x = c.setdefault(st, [0, 0, 0, 0])
        x[0 if tg else 2] += 1
        x[1 if tg else 3] += h
    num = den = 0.0
    out = 0
    for nt, ht, nu, hu in c.values():
        if nt == 0 or nu == 0:
            out += 1
            continue
        w = nt + nu
        num += w * (ht / nt - hu / nu)
        den += w
    return (num / den if den else None), out


def strat_rows(recs, key, lay, tags=None):
    """(stratum, tagged, held) for every break with a tag and a kept direction."""
    out = []
    for n, r in enumerate(recs):
        tg = r[key] if tags is None else tags[n]
        if tg is None or lay[r["side"]] is None:
            continue
        out.append(((r["side"], lay[r["side"]][r["band"]]), bool(tg), r["held"]))
    return out


def raw_diff(recs, key, side=None):
    a = [r["held"] for r in recs if r[key] is not None and r[key] and (side is None or r["side"] == side)]
    b = [r["held"] for r in recs if r[key] is not None and not r[key] and (side is None or r["side"] == side)]
    return (sum(a) / len(a) - sum(b) / len(b)) if a and b else None


class Boot:
    """Week-block bootstrap: blocks of `block` consecutive weeks, multinomial weights, N_BOOT
    resamples, seed SEED (spec §5)."""

    def __init__(self, n_weeks, block):
        import numpy as np
        self.np = np
        self.block = block
        self.nb = (n_weeks - 1) // block + 1
        rng = np.random.default_rng(SEED)
        self.W = rng.multinomial(self.nb, np.full(self.nb, 1.0 / self.nb), size=N_BOOT).astype(np.float64)

    def summarise(self, d):
        np = self.np
        ok = d[np.isfinite(d)]
        if len(ok) == 0:
            return None, None, None, len(d)
        q = (1 - CONF) / 2
        p = float(min(1.0, 2 * min((ok <= 0).mean(), (ok >= 0).mean())))
        return float(np.quantile(ok, q)), float(np.quantile(ok, 1 - q)), p, int(len(d) - len(ok))

    def strat(self, rows, weeks):
        """Resampled stratified differences for `rows` (aligned with `weeks`); also the number of
        resamples in which a stratum was left out."""
        np = self.np
        strata = sorted({st for st, _, _ in rows})
        S = len(strata)
        si = {st: k for k, st in enumerate(strata)}
        A = np.zeros((4, S, self.nb))
        for (st, tg, h), w in zip(rows, weeks):
            b = w // self.block
            A[0 if tg else 2, si[st], b] += 1
            A[1 if tg else 3, si[st], b] += h
        NT, HT, NU, HU = (self.W @ A[k].T for k in range(4))
        valid = (NT > 0) & (NU > 0)
        with np.errstate(invalid="ignore", divide="ignore"):
            diff = np.where(valid, HT / NT - HU / NU, 0.0)
            w = np.where(valid, NT + NU, 0.0)
            est = (w * diff).sum(axis=1) / w.sum(axis=1)
        return est, int((~valid).any(axis=1).sum())

    def ratio(self, blocks, num, den):
        """Resampled sum(num) / sum(den) with per-item block indices."""
        np = self.np
        b = np.array(blocks, dtype=np.int64)
        n = np.bincount(b, weights=np.array(num, float), minlength=self.nb)
        d = np.bincount(b, weights=np.array(den, float), minlength=self.nb)
        with np.errstate(invalid="ignore", divide="ignore"):
            return (self.W @ n) / (self.W @ d)


def q2_cell(recs, key, boot):
    """Spec §5: the stratified difference with its 90% interval and p, the raw pooled and
    within-direction differences, the layout and every count the report prints."""
    rs = [r for r in recs if r[key] is not None]
    lay = band_layout(rs, key)
    tw = {r["week"] for r in rs if r[key]}
    uw = {r["week"] for r in rs if not r[key]}
    out = {"key": key, "n_tag": sum(1 for r in rs if r[key]), "n_un": sum(1 for r in rs if not r[key]),
           "missing": len(recs) - len(rs), "weeks": (len(tw), len(uw)), "layout": lay,
           "raw": raw_diff(rs, key), "up": raw_diff(rs, key, "up"), "down": raw_diff(rs, key, "down")}
    out["insufficient"] = min(out["weeks"]) < MIN_WEEKS or (lay["up"] is None and lay["down"] is None)
    if lay["up"] is None and lay["down"] is None:
        out.update(est=None, lo=None, hi=None, p=None, left_out=0, nan=0)
        return out
    rows = strat_rows(rs, key, lay)
    weeks = [r["week"] for r in rs if lay[r["side"]] is not None]
    out["est"], _ = strat_point(rows)
    d, out["left_out"] = boot.strat(rows, weeks)
    out["lo"], out["hi"], out["p"], out["nan"] = boot.summarise(d)
    if out["insufficient"]:
        out["p"] = None
    return out


def holm(ps, m=M_PRIMARY, alpha=ALPHA):
    """Holm step-down with m fixed: an INSUFFICIENT cell (p None) counts in m and never passes."""
    order = sorted((p, i) for i, p in enumerate(ps) if p is not None)
    passed = [False] * len(ps)
    for rank, (p, i) in enumerate(order):
        if p <= alpha / (m - rank):
            passed[i] = True
        else:
            break
    return passed


# ── placebos (spec §5) ──────────────────────────────────────────────────────

def shifts(n_bars):
    """N_PLACEBO bar offsets drawn uniformly from [SHIFT_MIN, n_bars - SHIFT_MIN], seed SEED."""
    import numpy as np
    rng = np.random.default_rng(SEED)
    return [int(x) for x in rng.integers(SHIFT_MIN, n_bars - SHIFT_MIN + 1, size=N_PLACEBO)]


def shifted_tags(recs, bt, key, s):
    """Each break takes the tag of bar (i + s) mod N for its own direction."""
    n = len(bt)
    return [bt[(r["i"] + s) % n][(key, r["side"])] for r in recs]


def placebo(recs, bt, key, lay):
    """The stratified statistic under every shift, with the real layout held fixed, over the breaks
    whose real tag is computable. Returns (values, shifts in which a stratum was left out)."""
    recs = [r for r in recs if r[key] is not None]
    vals, lo = [], 0
    for s in shifts(len(bt)):
        est, out = strat_point(strat_rows(recs, key, lay, shifted_tags(recs, bt, key, s)))
        vals.append(est)
        lo += out > 0
    return vals, lo


def placebo_pass(est, vals):
    """(passes, rank, usable, threshold): |est| must exceed the PCTL quantile of the placebo sizes,
    the ceil(PCTL * n)-th smallest (the 190th of 200)."""
    import math
    sizes = sorted(abs(v) for v in vals if v is not None)
    if est is None or not sizes:
        return False, 0, len(sizes), None
    thr = sizes[math.ceil(PCTL * len(sizes)) - 1]
    return abs(est) > thr, sum(abs(est) > x for x in sizes), len(sizes), thr


def t1_week_placebo(recs, bars, ev_rel, lay):
    """T1 (descriptive): the stratified statistic with the release times shifted by every k in
    WEEK_SHIFTS weeks, keeping weekday and New York clock time."""
    rel = [t for t, _ in ev_rel]
    vals = []
    for k in WEEK_SHIFTS:
        sh = sorted(shift_week(t, k) for t in rel)
        tags = [release_tag(bars[r["i"]][0], "H4", sh) for r in recs]
        vals.append(strat_point(strat_rows(recs, "T1", lay, tags))[0])
    return vals


def supported(cell, holm_pass, plc, used):
    """Spec §7: Holm, the placebo, USED not INSUFFICIENT with the same sign, and the raw pooled and
    stratified differences with the same sign."""
    e = cell["est"]
    return bool(holm_pass and plc[0] and e is not None and e != 0
                and used["est"] is not None and not used["insufficient"] and (used["est"] > 0) == (e > 0)
                and cell["raw"] is not None and cell["raw"] != 0 and (cell["raw"] > 0) == (e > 0))


# ── Q1 and its baselines (spec §4.2) ────────────────────────────────────────

Q1_TAGS = ("T1", "T2", "T3", "T4", "T6")


def base_share(bt, tg):
    """{side: the tag's share over bars with an ATR where it is computable} (directional for T2, T3)."""
    out = {}
    for side in ("up", "down"):
        k = (tg, side) if tg in ("T2", "T3") else tg
        v = [bool(r[k]) for r in bt if r["ok"] and r[k] is not None]
        out[side] = sum(v) / len(v) if v else None
    return out


def q1_parts(recs, bt, tg):
    """Per break: (record, tagged 0/1, expected = the base share for its direction), computable only."""
    base = base_share(bt, tg)
    out = []
    for r in recs:
        if r[tg] is not None and base[r["side"]]:
            out.append((r, int(bool(r[tg])), base[r["side"]]))
    return out


def q1_ratio(recs, bt, tg):
    p = q1_parts(recs, bt, tg)
    e = sum(x[2] for x in p)
    return (sum(x[1] for x in p) / e) if e else None


def clock_matched(bars, recs, ev_rel, tf="H4"):
    """T1's baseline: per bar, (kind, breaks) with kind 'release' for release bars and 'control' for
    bars with the same session weekday and New York opening clock as some release bar, in a week
    with no release on that weekday; other bars are left out."""
    rel = [t for t, _ in ev_rel]
    rel_days = {session_of(t) for t in rel}
    key = lambda t: (session_of(t).weekday(), t.astimezone(NY).strftime("%H:%M"))  # noqa: E731
    is_rel = [release_tag(b[0], tf, rel) for b in bars]
    keys = {key(b[0]) for b, f in zip(bars, is_rel) if f}
    nb = Counter(r["i"] for r in recs)
    out = []
    for i, b in enumerate(bars):
        if is_rel[i]:
            out.append((i, "release", nb[i]))
        elif key(b[0]) in keys and session_of(b[0]) not in rel_days:
            out.append((i, "control", nb[i]))
    return out


def clock_ratio(cm, bars, span, boot):
    """T1's clock-matched break-rate ratio: breaks per release bar over breaks per control bar, with
    its week-block interval."""
    blocks = [week_index(session_of(bars[i][0]), span[0]) // boot.block for i, _, _ in cm]
    rel_n = [nb if k == "release" else 0 for _, k, nb in cm]
    rel_b = [1 if k == "release" else 0 for _, k, _ in cm]
    ctl_n = [nb if k == "control" else 0 for _, k, nb in cm]
    ctl_b = [1 if k == "control" else 0 for _, k, _ in cm]
    rr = sum(rel_n) / sum(rel_b) if sum(rel_b) else None
    cr = sum(ctl_n) / sum(ctl_b) if sum(ctl_b) else None
    with boot.np.errstate(invalid="ignore", divide="ignore"):
        bs = boot.ratio(blocks, rel_n, rel_b) / boot.ratio(blocks, ctl_n, ctl_b)
    lo, hi, _, _ = boot.summarise(boot.np.asarray(bs))
    return {"release_bars": sum(rel_b), "release_breaks": sum(rel_n), "control_bars": sum(ctl_b),
            "control_breaks": sum(ctl_n), "ratio": (rr / cr) if rr is not None and cr else None, "lo": lo, "hi": hi}


def joint_shuffle(bars, legs, rng):
    """Spec §4.2: gold's bars and the three legs' moves on the same bars, shuffled together across
    bars (one permutation), as log moves from the previous bar's close; prices rebuilt. A leg
    without a bar at a gold time (or at the previous one) stays missing there after the shuffle."""
    import math
    n = len(bars)
    perm = rng.permutation(n - 1) + 1
    goff = [None] + [tuple(math.log(bars[i][k] / bars[i - 1][4]) for k in (1, 2, 3, 4)) for i in range(1, n)]
    loff = {}
    for name, _ in LEGS:
        lb, idx, _ = legs[name]
        o = [None]
        for i in range(1, n):
            j, jp = idx.get(bars[i][0]), idx.get(bars[i - 1][0])
            o.append(None if j is None or jp is None else
                     tuple(math.log(lb[j][k] / lb[jp][4]) for k in (1, 2, 3, 4)))
        loff[name] = o
    g = [bars[0]]
    c = bars[0][4]
    lc = {name: 1.0 for name, _ in LEGS}
    lbars = {name: [(bars[0][0], 1.0, 1.0, 1.0, 1.0, True)] for name, _ in LEGS}
    for pos, src in enumerate(perm, start=1):
        t = bars[pos][0]
        o, h, lo, cc = (c * math.exp(x) for x in goff[src])
        g.append((t, o, h, lo, cc, True))
        c = cc
        for name, _ in LEGS:
            x = loff[name][src]
            if x is None:
                continue
            o, h, lo, cc = (lc[name] * math.exp(v) for v in x)
            lbars[name].append((t, o, h, lo, cc, True))
            lc[name] = cc
    return g, {name: leg_index(lbars[name]) for name, _ in LEGS}


def shuffle_null(bars, tf, legs, ev_rel, span):
    """Q1 ratios for T2, T4 and T6, and the held share, on N_SHUFFLE joint shuffles (seed SEED)."""
    import numpy as np
    rng = np.random.default_rng(SEED)
    out = {"T2": [], "T4": [], "T6": [], "held": []}
    h1 = []
    for _ in range(N_SHUFFLE):
        g, lg = joint_shuffle(bars, legs, rng)
        recs, bt = records(g, tf, lg, ev_rel, None, h1, span)
        for tg in ("T2", "T4", "T6"):
            out[tg].append(q1_ratio(recs, bt, tg))
        out["held"].append(sum(r["held"] for r in recs) / len(recs) if recs else None)
    return out


def pct(vals, q):
    import numpy as np
    v = [x for x in vals if x is not None]
    return float(np.quantile(v, q)) if v else None


# ── the plain-English split and overlaps (spec §4.3) ────────────────────────

def q3_bucket(r):
    if r["T1"]:
        return "1 scheduled release"
    if r["T2"]:
        return "2 the dollar moved with it"
    if r["T6"]:
        return "3 big move, no scheduled news"
    if r["T3"] and r["T4"]:
        return "4 with the big trend after a quiet range"
    return "5 none of these"


def overlap(recs, a, b):
    c = Counter((bool(r[a]), bool(r[b])) for r in recs if r[a] is not None and r[b] is not None)
    return c


# ── data and the analysis ────────────────────────────────────────────────────

def span_data(archive, span_name, span):
    part = PARTS[span_name]
    folder = os.path.join(archive, "leg_data", part)
    ref = os.path.join(archive, "research_archive_legs")
    xau = load_instrument(folder, "XAU_USD", span)
    d = {"g": {}, "info": [], "legs": {"D": {}, "H4": {}}}
    for tf in ("D", "H4", "H1"):
        d["g"][tf], b4, af = xau[tf]
        same = archive_match(d["g"][tf], os.path.join(ref, f"XAU_USD_{tf}.csv"), span_name)
        d["info"].append(f"XAU_USD {tf}: {len(d['g'][tf])} bars after the weekend rule (skipped before {b4}, "
                         f"after {af}); identical to research_archive_legs: {same}")
    for name, _ in LEGS:
        conv = load_instrument(folder, name, span)
        for tf in ("D", "H4"):
            d["legs"][tf][name] = leg_index(conv[tf][0])
        d["info"].append(f"{name}: D {len(conv['D'][0])}, H4 {len(conv['H4'][0])} bars after the weekend rule")
    d["ev"] = load_release_events(archive, span_name)
    d["ylds"] = load_yields(archive, span_name)
    d["info"].append(f"releases {len(d['ev'])} ({', '.join(f'{k} {v}' for k, v in sorted(Counter(e for _, e in d['ev']).items()))}); "
                     f"yield days {len(d['ylds'][0])} ({sum(v is None for v in d['ylds'][1])} holidays)")
    return d


DESC_KEYS = {"H4": ("T1", "T1_in", "T1_before", "T1_NFP", "T1_CPI", "T1_FOMC", "T2", "T2_025", "T2_1", "T2_EUR",
                    "T3", "T4", "T5_Asia", "T5_London", "T5_NY", "T6"),
             "D": ("T1", "T2", "T2_025", "T2_1", "T2_EUR", "T3", "T4", "T5_Asia", "T5_London", "T5_NY", "T6", "T7")}


def yield_gaps(bars, ylds):
    """(sessions with no yield value, changes that span more than one gold session)."""
    days, vals = ylds
    have = {d for d, v in zip(days, vals) if v is not None}
    sess = [session_of(b[0]) for b in bars]
    none = sum(s not in have for s in sess)
    span2 = 0
    for k in range(1, len(sess)):
        if sess[k] in have:
            prev = max((d for d in have if d < sess[k]), default=None)
            span2 += prev is not None and prev < sess[k - 1]
    return none, span2


def analyse(d, span, with_null=True):
    res = {}
    n_weeks = week_index(span[1], span[0]) + 1
    for tf in ("H4", "D"):
        bars = d["g"][tf]
        recs, bt = records(bars, tf, d["legs"][tf], d["ev"], d["ylds"], d["g"]["H1"], span)
        boot = Boot(n_weeks, BLOCK[tf])
        r = {"recs": recs, "bt": bt, "cells": {}, "dir": {}, "year": {}}
        for k in DESC_KEYS[tf]:
            r["cells"][k] = q2_cell(recs, k, boot)
        for k in PRIMARY:
            for side in ("up", "down"):
                r["dir"][(k, side)] = q2_cell([x for x in recs if x["side"] == side], k, boot)
            if tf == "H4":
                for y in sorted({x["year"] for x in recs}):
                    r["year"][(k, y)] = q2_cell([x for x in recs if x["year"] == y], k, boot)
        r["q1"] = {}
        for tg in Q1_TAGS:
            parts = q1_parts(recs, bt, tg)
            if parts:
                est = sum(x[1] for x in parts) / sum(x[2] for x in parts)
                lo, hi, _, _ = boot.summarise(boot.ratio([x[0]["week"] // boot.block for x in parts],
                                                         [x[1] for x in parts], [x[2] for x in parts]))
                r["q1"][tg] = (est, lo, hi, sum(x[1] for x in parts), len(parts))
        r["clock"] = clock_ratio(clock_matched(bars, recs, d["ev"], tf), bars, span, boot)
        if with_null:
            r["null"] = shuffle_null(bars, tf, d["legs"][tf], d["ev"], span)
        if tf == "D":
            r["ygaps"] = yield_gaps(bars, d["ylds"])
        res[tf] = r
    return res


def primary_cells(study, used):
    """The 2 primary cells (spec §5, §7) with Holm, the placebo and the verdict."""
    h4 = study["H4"]
    cells = [h4["cells"][k] for k in PRIMARY]
    hp = holm([c["p"] for c in cells])
    out = []
    for k, c, ok in zip(PRIMARY, cells, hp):
        vals, lo = placebo(h4["recs"], h4["bt"], k, c["layout"])
        plc = placebo_pass(c["est"], vals)
        u = used["H4"]["cells"][k]
        out.append({"key": k, "cell": c, "holm": ok, "placebo": plc, "placebo_vals": vals,
                    "placebo_left_out": lo, "used": u, "supported": supported(c, ok, plc, u)})
    return out


def floor(archive):
    """Pre-freeze (spec §9 step 4): each primary cell's placebo SD on STUDY 4-hour, and the
    difference it would let 80% power detect. Prints no real statistic."""
    import numpy as np
    d = span_data(archive, "STUDY", STUDY)
    recs, bt = records(d["g"]["H4"], "H4", d["legs"]["H4"], d["ev"], d["ylds"], d["g"]["H1"], STUDY)
    print("# BRK-1b detection floor (pre-freeze; no real statistic)\n")
    for k in PRIMARY:
        lay = band_layout([r for r in recs if r[k] is not None], k)
        vals, lo = placebo(recs, bt, k, lay)
        v = np.array([x for x in vals if x is not None])
        sd = float(v.std(ddof=1))
        print(f"- {k} {NAMES[k]}: layout up {lay['up']}, down {lay['down']}; placebo SD {100 * sd:.1f} points "
              f"over {len(v)} shifts (a stratum left out in {lo}); detectable at 80% power: "
              f"{100 * 2.486 * sd:.1f} points at 10%, {100 * 2.802 * sd:.1f} at 5% (Holm's first step, m = 2)")


# ── the report ───────────────────────────────────────────────────────────────

def pts(x):
    return "n/a" if x is None else f"{100 * x:+.1f}"


def fmt(c):
    if c["est"] is None:
        s = f"no estimate (n {c['n_tag']}/{c['n_un']})"
    else:
        s = (f"{pts(c['est'])} [{pts(c['lo'])}, {pts(c['hi'])}] p {c['p']:.4f}" if c["p"] is not None else
             f"{pts(c['est'])} [{pts(c['lo'])}, {pts(c['hi'])}]") + f" (n {c['n_tag']}/{c['n_un']})"
    return s + (" INSUFF" if c["insufficient"] else "")


def lay_txt(lay):
    def one(m):
        if m is None:
            return "dropped"
        return {0: "4 bands", 1: "3 bands", 2: "2 bands", 3: "1 band"}[LAYOUTS.index(m)]
    return f"up {one(lay['up'])}, down {one(lay['down'])}"


def report_lines(study, used, prim, head, info):
    L = list(head)
    for span_name, lines in info:
        L.append(f"- **{span_name} data:** " + "; ".join(lines))
    L += ["", "## Primary: do breaks with the tag hold more or less often than breaks of the same direction "
          "and size without it? (STUDY 4-hour, 2 cells)", "",
          "Held = no close back inside within 18 four-hour bars. Stratified difference = held share with the tag "
          "minus without, within direction x size band, weighted by each stratum's share of breaks; 90% "
          f"week-block interval (blocks of {BLOCK['H4']} weeks). Holm m = {M_PRIMARY} at 10%. Placebo: the tag "
          f"shifted {N_PLACEBO} times by {SHIFT_MIN}+ bars; the real size must beat the {PCTL:.0%} point of the "
          "placebo sizes.", "",
          "| tag | STUDY stratified [90%] (n with/without) | Holm | placebo (beats / usable; 95th pct) | raw pooled "
          "| within up / within down (raw) | bands | USED stratified | SUPPORTED |", "|---|---|---|---|---|---|---|---|---|"]
    for p in prim:
        c, u, (ok, rank, n, thr) = p["cell"], p["used"], p["placebo"]
        L.append(f"| {p['key']} {NAMES[p['key']]} | {fmt(c)} | {'pass' if p['holm'] else '-'} | "
                 f"{'pass' if ok else 'no'} ({rank} / {n}; {pts(thr) if thr is not None else 'n/a'}) | {pts(c['raw'])} | "
                 f"{pts(c['up'])} / {pts(c['down'])} | {lay_txt(c['layout'])} | {fmt(u)} | "
                 f"{'**yes**' if p['supported'] else 'no'} |")
    sup = [p for p in prim if p["supported"]]
    L += ["", "**Reading (spec §7):** " + (
        "SUPPORTED: " + ", ".join(f"{p['key']} ({NAMES[p['key']]}, {pts(p['cell']['est'])} points)" for p in sup)
        + ". Known-ahead tags earn one trade test with costs under their own spec; same-time tags are an "
        "explanation, not a signal." if sup else
        "no tag is SUPPORTED. DESCRIPTIVE: on gold's 4-hour swing breaks, the dollar and the big trend do not "
        "change how often the break holds, once direction and size are allowed for. Scheduled releases are "
        "described against their clock-matched baseline, not tested."), ""]
    for p in prim:
        v = [x for x in p["placebo_vals"] if x is not None]
        L.append(f"- {p['key']} placebo: median {pts(pct(v, 0.5))}, 5th-95th {pts(pct(v, 0.05))} to "
                 f"{pts(pct(v, 0.95))}; SD {100 * statistics.stdev(v):.1f} "
                 f"points; a stratum left out in {p['placebo_left_out']} shifts; resamples with a stratum left out "
                 f"{p['cell']['left_out']}; T{p['key'][1:]} not computable on {p['cell']['missing']} breaks")
    ncell = 0
    nexcl = 0
    for span_name, res in (("STUDY", study), ("USED", used)):
        for tf in ("H4", "D"):
            r = res[tf]
            recs = r["recs"]
            st = Counter(x["side"] for x in recs)
            L += ["", f"## {span_name} {tf} (descriptive except the 2 cells above)", "",
                  f"Graded breaks {len(recs)} (up {st['up']}, down {st['down']}); held share "
                  f"{100 * sum(x['held'] for x in recs) / max(1, len(recs)):.1f}%.", "",
                  "| tag | stratified [90%] (n with/without) | raw pooled | within up / down (raw) | bands | "
                  "not computable | resamples with a stratum left out |", "|---|---|---|---|---|---|---|"]
            for k, c in r["cells"].items():
                L.append(f"| {k} {NAMES[k]} | {fmt(c)} | {pts(c['raw'])} | {pts(c['up'])} / {pts(c['down'])} | "
                         f"{lay_txt(c['layout'])} | {c['missing']} | {c['left_out']} |")
            for (k, side), c in r["dir"].items():
                L.append(f"| {k} {side} breaks only | {fmt(c)} | {pts(c['raw'])} | | {lay_txt(c['layout'])} | "
                         f"{c['missing']} | {c['left_out']} |")
            for (k, y), c in r["year"].items():
                L.append(f"| {k} year {y} | {fmt(c)} | {pts(c['raw'])} | {pts(c['up'])} / {pts(c['down'])} | "
                         f"{lay_txt(c['layout'])} | {c['missing']} | {c['left_out']} |")
            allc = list(r["cells"].values()) + list(r["dir"].values()) + list(r["year"].values())
            for c in allc:
                if span_name == "STUDY" and tf == "H4" and c in [r["cells"][k] for k in PRIMARY]:
                    continue
                if not c["insufficient"] and c["lo"] is not None:
                    ncell += 1
                    nexcl += c["lo"] > 0 or c["hi"] < 0
            L += ["", "**Q1: how often each tag is at a break, against its baseline.** Raw ratio = tagged breaks "
                  "/ the count expected from each tag's share of all bars (by direction). Null = the same ratio on "
                  f"{N_SHUFFLE} joint shuffles of gold's and the dollar legs' bar moves (median, 5th-95th).", "",
                  "| tag | tagged / breaks | raw ratio [90%] | shuffled-return null |", "|---|---|---|---|"]
            nl = r.get("null", {})
            for tg, (est, lo, hi, nt, n) in r["q1"].items():
                nv = nl.get(tg)
                null = (f"{pct(nv, 0.5):.2f} ({pct(nv, 0.05):.2f}-{pct(nv, 0.95):.2f})" if nv and pct(nv, 0.5)
                        else ("clock-matched below" if tg == "T1" else "n/a"))
                L.append(f"| {tg} {NAMES[tg]} | {nt} / {n} | {est:.2f} [{lo:.2f}, {hi:.2f}] | {null} |")
            cl = r["clock"]
            L += ["", f"- **T1 clock-matched (R57's method):** release bars {cl['release_bars']} with "
                  f"{cl['release_breaks']} breaks; same-weekday, same-clock bars in weeks with no release that "
                  f"weekday {cl['control_bars']} with {cl['control_breaks']} breaks; break-rate ratio "
                  + (f"{cl['ratio']:.2f} [{cl['lo']:.2f}, {cl['hi']:.2f}]" if cl["ratio"] else "n/a") + "."]
            if nl.get("held"):
                L.append(f"- **Held share with no structure** (the same shuffles): median "
                         f"{100 * pct(nl['held'], 0.5):.1f}% (5th-95th {100 * pct(nl['held'], 0.05):.1f}-"
                         f"{100 * pct(nl['held'], 0.95):.1f}%), against the real "
                         f"{100 * sum(x['held'] for x in recs) / max(1, len(recs)):.1f}%.")
            b = Counter(q3_bucket(x) for x in recs)
            bh = Counter(q3_bucket(x) for x in recs if x["held"])
            L += ["", "**Q3 split** (first bucket that fits; a tag that cannot be computed counts as not set): "
                  + "; ".join(f"{k[2:]} {100 * b[k] / len(recs):.1f}% (held {100 * bh[k] / b[k]:.0f}%)"
                              for k in sorted(b)) + "."]
            for a, c2 in (("T1", "T2"), ("T2", "T6")):
                o = overlap(recs, a, c2)
                L.append(f"- Overlap {a} x {c2}: both {o[(True, True)]}, {a} only {o[(True, False)]}, "
                         f"{c2} only {o[(False, True)]}, neither {o[(False, False)]}.")
            t2 = [x for x in recs if x["T2"] and x["legs"]]
            if t2:
                L.append("- T2 by leg (share of T2 breaks where that pair alone moved 0.5 ATR against the break): "
                         + ", ".join(f"{n} {100 * sum(bool(x['legs'][n]) for x in t2) / len(t2):.0f}%"
                                     for n, _ in LEGS) + f"; T2 not computable on {r['cells']['T2']['missing']} breaks.")
            if tf == "D":
                g0, g2 = r["ygaps"]
                L.append(f"- Real yields: {g0} sessions with no value (bond holidays and the like); {g2} changes span "
                         "more than one gold session.")
            if span_name == "STUDY" and tf == "H4" and "t1_placebo" in r:
                v = r["t1_placebo"]
                e = r["cells"]["T1"]["est"]
                L.append(f"- T1 week-shift placebo ({len(WEEK_SHIFTS)} shifts of 4-52 weeks): the real size beats "
                         f"{sum(abs(e) > abs(x) for x in v if x is not None) if e is not None else 0} of "
                         f"{sum(x is not None for x in v)}.")
    L += ["", "## Chance check", "",
          f"Descriptive cells with an interval: {ncell}. Intervals excluding zero: {nexcl}; expected by chance "
          f"about {0.10 * ncell:.0f} (cells x 0.10). Descriptive cells are not evidence.", "",
          "**Limits:** a coincidence is not a cause. Unscheduled news is not in any data on disk; T6 only flags a "
          "big move with no scheduled release. 2021-2026 (USED) has been looked at many times; a STUDY/USED "
          "mismatch for the dollar or real yields may reflect a change in how gold relates to them after 2022, "
          "not noise. Positioning data (COT, ETF flows) is not on disk."]
    return L


def full(archive, report):
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: BRK-1b runs once; refusing")
    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    started = datetime.now(PT)
    res, info = {}, []
    for span_name, span in (("STUDY", STUDY), ("USED", USED)):
        d = span_data(archive, span_name, span)
        res[span_name] = analyse(d, span)
        info.append((span_name, d["info"]))
        if span_name == "STUDY":
            h4 = res["STUDY"]["H4"]
            h4["t1_placebo"] = t1_week_placebo(h4["recs"], d["g"]["H4"], d["ev"], h4["cells"]["T1"]["layout"])
    prim = primary_cells(res["STUDY"], res["USED"])
    head = [f"# BRK-1b result (run {started:%a %d %b %Y %I:%M %p} PT)", "",
            f"Spec sha256 {SPEC_SHA}; runner sha256 {sha(os.path.abspath(__file__))}. STUDY {STUDY[0]} -> "
            f"{STUDY[1]} (primary); USED {USED[0]} -> {USED[1]} (replication, learning only). "
            "Descriptive: no trading rule.", ""]
    text = "\n".join(report_lines(res["STUDY"], res["USED"], prim, head, info)) + "\n"
    with open(report, "x") as fh:
        fh.write(text)
    print(text)


def main(argv):
    if len(argv) == 3 and argv[1] == "counts":
        counts(argv[2])
    elif len(argv) == 3 and argv[1] == "floor":
        floor(argv[2])
    elif len(argv) == 4 and argv[1] == "full":
        full(argv[2], argv[3])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
