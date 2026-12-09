"""gold_breakout_drivers_study.py — BRK-1: what is around gold's breakouts, and does it change
whether they hold? (docs/specs/gold_breakout_drivers_spec.md). Descriptive.

usage:
  python3 -I gold_breakout_drivers_study.py counts <archive_dir>

counts   breaks per timeframe, span and direction (R45's close-break definition on the markup
         swings); held, failed, warm-up and ungraded totals; how many graded breaks carry each
         tag; each tag's base share over all bars; dollar bars matched and missing; hourly
         session found and missing; yields missing. No held share by tag (spec §9).

<archive_dir> is ~/intel_study_archives. STUDY 2006-03-19 -> 2013-12-31, USED 2021-04-27 ->
2026-09-09. The sealed 2014-01-01 -> 2021-04-26 block is refused; bars before a span's start
and after its end are skipped and counted.
"""
import bisect
import csv
import os
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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
LEGS = (("USD_JPY", +1), ("EUR_USD", -1), ("GBP_USD", -1), ("AUD_USD", -1))   # dollar up = +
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


def dollar_move(i, bars, legs):
    """The basket (r_USDJPY - r_EURUSD - r_GBPUSD - r_AUDUSD) / 4 on gold bar i, each r the pair's
    close-to-close change on the bar at the same time divided by its Wilder ATR at the previous
    bar (spec §4.1 T2). None if any pair lacks the bar, its previous bar or an ATR."""
    t = bars[i][0]
    tot = 0.0
    for name, sign in LEGS:
        lb, idx, atr = legs[name]
        j = idx.get(t)
        if j is None or j == 0 or atr[j - 1] is None:
            return None
        tot += sign * (lb[j][4] - lb[j - 1][4]) / atr[j - 1]
    return tot / len(LEGS)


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
    path = os.path.join(archive if where == "archive" else HERE, rel)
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
    print("# BRK-1 counts (no held share by tag)\n")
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


def main(argv):
    if len(argv) == 3 and argv[1] == "counts":
        counts(argv[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
