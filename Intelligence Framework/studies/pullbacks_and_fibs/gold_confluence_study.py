"""gold_confluence_study.py — CNF-1: do stacked lines turn gold more often, and more precisely,
than a single line? (docs/specs/gold_confluence_spec.md). Descriptive.

usage:
  python3 -I gold_confluence_study.py counts <archive_dir>

counts   the counts step (spec §8.1): touches by timeframe, span, level, direction and stack
         bucket, in the real world and the two shifted worlds (x - 6, x + 6), qualifying for the
         3-to-1 trade or not, and the weeks behind each primary cell. No trade, overshoot or
         hold is computed: nothing after a touch bar is read except to end a leg's window, as
         in R58.

<archive_dir> is ~/intel_study_archives. Bars are loaded as R59 (GFH-2) loads them: R58's
spans and sealed-block refusal, with the approved weekend rule applied to every intraday
timeframe together with the raw daily bars. Prices are integer milli-dollars.

Everything is computed in a direction's own frame: rallies on the bars as they are, falls on
mirrored bars (prices negated, high and low swapped). In the fall frame a fall leg is a rally
and a swing high is a swing low, so a touch only ever meets lines of its own role (spec §3.3).
"""
import bisect
import hashlib
import os
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402,F401  puts every study folder on the import path
import gold_fib_holds_study as G  # noqa: E402  (R58: swings, legs, windows, touches; imported unchanged)
import gold_fib_holds_v2_study as V  # noqa: E402  (R59: raw reading and the span cut)
import history_study_convert as C  # noqa: E402  (the approved weekend rule)

PT = ZoneInfo("America/Los_Angeles")
STUDY, USED, SEALED = G.STUDY, G.USED, G.SEALED
TFS = ("D", "H4", "H1", "M30")
INTRADAY = ("H4", "H1", "M30")
K = {"D": 3, "H4": 4, "H1": 5, "M30": 5}                         # spec §3.1
DUR = {"D": timedelta(days=1), "H4": timedelta(hours=4), "H1": timedelta(hours=1),
       "M30": timedelta(minutes=30)}
FILES = {
    "STUDY": {"D": G.FILES["STUDY"]["D"], "H4": G.FILES["STUDY"]["H4"], "H1": G.FILES["STUDY"]["H1"],
              "M30": "gold_subhourly_study/XAU_USD_M30_STUDY.csv"},
    "USED": {"D": G.FILES["USED"]["D"], "H4": G.FILES["USED"]["H4"], "H1": G.FILES["USED"]["H1"],
             "M30": "gold_subhourly_used/XAU_USD_M30_USED.csv"},
}
LEVELS = G.LEVELS                                  # F (spec §3.1)
OFFSET = 6.0
WORLDS = (0.0, -OFFSET, OFFSET)                    # real, then the two shifted worlds (spec §3.4)
TOL = 0.07                                         # tau = 0.07 x daily ATR14 (spec §3.3)
MKT_TF = ("D", "H4")                               # market levels (spec §3.2)
MKT_BARS = 60
STOP_PAD = 0.05                                    # stop past the next deeper line (spec §4.1)
TARGET_PAD = 0.02                                  # target before the -0.27 extension
EXT = 27.0
SPREAD = 500                                       # $0.50 in milli-dollars
MIN_RR = 3.0
MIN_WEEKS = 20                                     # spec §5
PRIMARY_TF = ("H4", "H1", "M30")
PRIMARY_LEVELS = (38.2, 50.0, 61.8, 78.6)
BUCKETS = ("S1", "S2", "S3+")
WORLD_NAME = {0.0: "real", -OFFSET: "x-6", OFFSET: "x+6"}


# ── data (spec §2) ───────────────────────────────────────────────────────────

def span_data(archive, files, span, log=None):
    """{tf: bars} for one span: raw files read with the sealed-block refusal, each intraday
    timeframe converted with the raw daily bars by the weekend rule, then cut to the span
    (R59's loading)."""
    raw = {tf: V.read_raw(os.path.join(archive, rel)) for tf, rel in files.items()}
    conv = {}
    for tf in INTRADAY:
        d1c, xc, lg = C.convert(raw["D"], raw[tf])
        conv[tf] = xc
        if tf == "H4":
            conv["D"] = d1c
        if log is not None:
            log[tf] = {k: v for k, v in lg.items() if k != "folds"}
    out = {}
    for tf, rows in conv.items():
        bars, skipped = V.cut(rows, span)
        out[tf] = bars
        if log is not None:
            log.setdefault("skipped", {})[tf] = skipped
    return out


# ── lines (spec §3.1, §3.2) ──────────────────────────────────────────────────

def close_times(bars, dur):
    """A bar's close: the next bar's open, or open + the bar length for the last bar. Never
    earlier than the true close, so no line is known early."""
    return [bars[i + 1][0] if i + 1 < len(bars) else bars[i][0] + dur for i in range(len(bars))]


def live_window(bars, closes, leg, k):
    """A leg's lines exist from the close of B + k to the close of its window's last bar
    (spec §3.1). `from` is None if the window ends before confirmation."""
    kind, end = G.window_end(bars, leg)
    b = leg["b"]
    frm = closes[b + k] if b + k <= end else None
    return {"kind": kind, "end": end, "from": frm, "to": closes[end]}


def is_live(lv, t):
    return lv["from"] is not None and lv["from"] <= t < lv["to"]


def key_of(leg):
    """A move is its extreme and origin: the same move found on two timeframes is one source."""
    return ("leg", leg["hb"], leg["la"])


def world_lines(leg, w):
    return [G.price_at(leg, f + w) for f in LEVELS]


def market_swings(bars, k):
    """Swing lows of the frame (support), as (index, price, index of the first later bar with a
    lower low, or len(bars))."""
    lows = [b[3] for b in bars]
    n = len(lows)
    brk, stack = [n] * n, []
    for j, lo in enumerate(lows):
        while stack and lo < lows[stack[-1]]:
            brk[stack.pop()] = j
        stack.append(j)
    return [(i, lows[i], brk[i]) for i in G.swing_highs(G.mirror(bars), k)]


def levels_at(swings, closes, k, t0):
    """Market levels known at t0: swings among the last 60 completed bars, confirmed (i + k
    completed) and not traded through by a completed bar (spec §3.2)."""
    n = bisect.bisect_right(closes, t0)
    lo = max(0, n - MKT_BARS)
    start = bisect.bisect_left(swings, (lo,))
    return [p for i, p, brk in swings[start:] if i + k <= n - 1 and brk >= n]


def frame(data):
    """One direction's frame: per timeframe its bars, closes, legs with live windows, and (daily,
    4-hour) market swings."""
    fr = {}
    for tf in TFS:
        bars = data[tf]
        closes = close_times(bars, DUR[tf])
        lg, no_atr, small = G.legs(bars, K[tf])
        fr[tf] = {"bars": bars, "closes": closes, "no_atr": no_atr, "small": small,
                  "legs": [dict(x, **live_window(bars, closes, x, K[tf])) for x in lg],
                  "swings": market_swings(bars, K[tf]) if tf in MKT_TF else []}
    fr["D"]["sessions"] = [G.session_of(b[0]) for b in data["D"]]
    return fr


def build_frames(data):
    return {"rally": frame(data), "fall": frame({tf: G.mirror(b) for tf, b in data.items()})}


def _index(ent):
    """Live legs sorted by their first live moment, rebuilt if the legs list changed."""
    if ent.get("_of") is not ent["legs"]:
        live = sorted((x for x in ent["legs"] if x["from"] is not None), key=lambda x: x["from"])
        ent["_of"], ent["_live"] = ent["legs"], live
        ent["_froms"] = [x["from"] for x in live]
        ent["_span"] = max((x["to"] - x["from"] for x in live), default=timedelta(0))
    return ent["_live"], ent["_froms"], ent["_span"]


def sources_at(fr, t0, w):
    """(live legs as (key, lines in world w), market level prices) at t0. Market levels are
    never shifted (spec §3.4)."""
    legs_live = []
    for tf in TFS:
        live, froms, span = _index(fr[tf])
        i = bisect.bisect_right(froms, t0) - 1
        while i >= 0 and froms[i] >= t0 - span:
            if is_live(live[i], t0):
                legs_live.append((key_of(live[i]), world_lines(live[i], w)))
            i -= 1
    lv = []
    for tf in MKT_TF:
        lv += levels_at(fr[tf]["swings"], fr[tf]["closes"], K[tf], t0)
    return legs_live, lv


# ── the stack count (spec §3.3) ──────────────────────────────────────────────

def stack_count(p, tau, own, legs_live, levels):
    """1 + other moves with any line within tau of p (one per move) + distinct market level
    prices within tau."""
    moves = {key for key, lines in legs_live if key != own and any(abs(x - p) <= tau for x in lines)}
    mkt = {q for q in levels if abs(q - p) <= tau}
    return 1 + len(moves) + len(mkt)


def bucket(n):
    return "S1" if n == 1 else "S2" if n == 2 else "S3+"


# ── touches and the trade's geometry (spec §4, §4.1) ─────────────────────────

def matched(bars, leg, k, x, end):
    """R58's matched-leg rule: x and both shifted lines eligible after confirmation."""
    return all(G.eligible(bars, leg, k, v, end) for v in (x - OFFSET, x, x + OFFSET))


def touch_or_gap(bars, leg, k, x, w, end):
    """('touch', j), ('gap', j) when bar j opens at or beyond the line, or None."""
    j = G.touch(bars, leg, k, x + w, end)
    if j is None:
        return None
    return ("gap", j) if bars[j][1] <= G.price_at(leg, x + w) else ("touch", j)


def geometry(leg, x, w, datr):
    """(entry, stop, target, reward-to-risk after the spread) for a resting order at x + w."""
    i = LEVELS.index(x)
    deeper = LEVELS[i + 1] + w if i + 1 < len(LEVELS) else 100.0
    e = G.price_at(leg, x + w)
    s = G.price_at(leg, deeper) - STOP_PAD * datr
    t = G.price_at(leg, -EXT) - TARGET_PAD * datr
    return e, s, t, (t - e - SPREAD) / (e - s)


def qualifies(rr):
    return rr >= MIN_RR


def daily_atr(daily, t0, sessions=None):
    """ATR14 of the daily bars completed before t0's session; None without 14 earlier bars."""
    if sessions is None:
        sessions = [G.session_of(b[0]) for b in daily]
    i = bisect.bisect_left(sessions, G.session_of(t0)) - 1
    return G.atr(daily, i) if i >= 0 else None


def touch_week(bars, leg, k):
    return G.session_of(bars[min(leg["b"] + k, len(bars) - 1)][0]).isocalendar()[:2]


def count_frame(fr, tf):
    """Touch records for one timeframe of one frame, and the exclusions."""
    bars, k = fr[tf]["bars"], K[tf]
    excl = {"gap": 0, "no_atr": 0, "ambiguous": 0, "truncated": 0, "unmatched": 0}
    recs = []
    for lg in fr[tf]["legs"]:
        if lg["kind"] in ("ambiguous", "truncated"):
            excl[lg["kind"]] += 1
            continue
        end, own, wk = lg["end"], key_of(lg), touch_week(bars, lg, k)
        for x in LEVELS:
            if not matched(bars, lg, k, x, end):
                excl["unmatched"] += 1
                continue
            for w in WORLDS:
                r = touch_or_gap(bars, lg, k, x, w, end)
                if r is None:
                    continue
                if r[0] == "gap":
                    excl["gap"] += 1
                    continue
                t0 = bars[r[1]][0]
                datr = daily_atr(fr["D"]["bars"], t0, fr["D"]["sessions"])
                if datr is None:
                    excl["no_atr"] += 1
                    continue
                tau = TOL * datr
                n = stack_count(G.price_at(lg, x + w), tau, own, *sources_at(fr, t0, w))
                rr = geometry(lg, x, w, datr)[3]
                recs.append({"tf": tf, "x": x, "world": w, "n": n, "bucket": bucket(n), "rr": rr,
                             "qual": qualifies(rr), "week": wk, "tau": tau})
    return recs, excl


# ── statistics (spec §5) ─────────────────────────────────────────────────────

def insufficient(weeks):
    """INSUFFICIENT: fewer than 20 weeks with an S3+ touch, or with an S1 touch, at any primary
    level, in any world."""
    return any(len(weeks.get((w, x, b), ())) < MIN_WEEKS
               for w in WORLDS for x in PRIMARY_LEVELS for b in ("S1", "S3+"))


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def counts(archive):
    print(f"# CNF-1 counts rev 0 (run {datetime.now(PT):%a %d %b %Y %I:%M %p} PT; "
          "no trade, overshoot or hold computed)\n")
    print("Touch: R58 §4.2 on matched legs (the level and both shifted lines eligible after "
          "confirmation), gap touches excluded. Stack count at the touch bar's open, tau = 0.07 x "
          "daily ATR14. Qualifying: reward-to-risk after a $0.50 spread at least 3 (spec §4.1).\n")
    for span_name, span in (("STUDY", STUDY), ("USED", USED)):
        print(f"## {span_name} {span[0]} -> {span[1]}\n")
        for tf, rel in FILES[span_name].items():
            print(f"- {tf} file {rel} sha256 {sha(os.path.join(archive, rel))}")
        log = {}
        data = span_data(archive, FILES[span_name], span, log)
        for tf in TFS:
            b = data[tf]
            print(f"- {tf}: {len(b)} bars, {b[0][0]:%Y-%m-%d} -> {b[-1][0]:%Y-%m-%d}, "
                  f"skipped after the span: {log['skipped'][tf]}")
        for tf in INTRADAY:
            print(f"- weekend rule with {tf}: {log[tf]}")
        print()
        frames = build_frames(data)
        recs = []
        print("| TF | direction | legs | ambiguous / truncated | unmatched level slots | gap | no daily ATR "
              "| real touches 23.6 / 38.2 / 50 / 61.8 / 78.6 |")
        print("|---|---|---|---|---|---|---|---|")
        for tf in TFS:
            for d in ("rally", "fall"):
                r, ex = count_frame(frames[d], tf)
                for x in r:
                    x["dir"] = d
                recs += r
                real = Counter(x["x"] for x in r if x["world"] == 0.0)
                print(f"| {tf} | {d} | {len(frames[d][tf]['legs'])} | {ex['ambiguous']} / {ex['truncated']} "
                      f"| {ex['unmatched']} | {ex['gap']} | {ex['no_atr']} | "
                      + " / ".join(str(real[x]) for x in LEVELS) + " |")
        print()
        taus = [x["tau"] / G.MILLS for x in recs if x["world"] == 0.0]
        if taus:
            print(f"Tolerance tau at real touches: median ${statistics.median(taus):.2f}, "
                  f"10th-90th percentile ${sorted(taus)[len(taus) // 10]:.2f} - "
                  f"${sorted(taus)[9 * len(taus) // 10]:.2f}.\n")
        print("Touches by stack bucket, rallies and falls pooled: all touches S1 / S2 / S3+ "
              "(qualifying S1 / S2 / S3+).\n")
        print("| TF | level | real | x-6 | x+6 |")
        print("|---|---|---|---|---|")
        cnt = Counter((x["tf"], x["x"], x["world"], x["bucket"], x["qual"]) for x in recs)
        for tf in TFS:
            for lv in LEVELS:
                cells = []
                for w in WORLDS:
                    a = [cnt[(tf, lv, w, b, True)] + cnt[(tf, lv, w, b, False)] for b in BUCKETS]
                    q = [cnt[(tf, lv, w, b, True)] for b in BUCKETS]
                    cells.append(" / ".join(map(str, a)) + " (" + " / ".join(map(str, q)) + ")")
                print(f"| {tf} | {lv} | " + " | ".join(cells) + " |")
        print()
        print("Weeks with a touch (week of the leg's B + k), rallies and falls pooled. A primary cell "
              "is INSUFFICIENT if any world, any of 38.2 / 50 / 61.8 / 78.6, has fewer than 20 weeks "
              "with an S1 touch or with an S3+ touch (spec §5). Q1 counts qualifying touches; Q2 all "
              "touches.\n")
        print("| TF | outcome | fewest weeks (world, level, bucket) | S3+ weeks real 38.2 / 50 / 61.8 / 78.6 "
              "| verdict |")
        print("|---|---|---|---|---|")
        for tf in TFS:
            for q, pick in (("Q1 (qualifying)", lambda x: x["qual"]), ("Q2 (all)", lambda x: True)):
                wk = defaultdict(set)
                for x in recs:
                    if x["tf"] == tf and pick(x):
                        wk[(x["world"], x["x"], x["bucket"])].add(x["week"])
                cells = [(len(wk.get((w, lv, b), ())), WORLD_NAME[w], lv, b)
                         for w in WORLDS for lv in PRIMARY_LEVELS for b in ("S1", "S3+")]
                low = min(cells)
                verdict = "INSUFFICIENT" if insufficient(wk) else "enough weeks"
                if tf not in PRIMARY_TF:
                    verdict += " (descriptive timeframe)"
                print(f"| {tf} | {q} | {low[0]} ({low[1]}, {low[2]}, {low[3]}) | "
                      + " / ".join(str(len(wk.get((0.0, lv, 'S3+'), ()))) for lv in PRIMARY_LEVELS)
                      + f" | {verdict} |")
        print()


def main(argv):
    if len(argv) == 3 and argv[1] == "counts":
        counts(argv[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
