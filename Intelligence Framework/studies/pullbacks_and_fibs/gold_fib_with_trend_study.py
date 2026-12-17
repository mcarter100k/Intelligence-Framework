"""gold_fib_with_trend_study.py — are the owner's pullback entries worth trading on the 12-month trend's side?

GPF-4 (docs/specs/gold_fib_with_trend_spec.md). GPF-1's setup and its order resting at 38.2%, taken only when
the trade's side is GST-1's monthly side. Way 1: the owner's stop and target. Way 2: a stop under the bottom of
the move, no target, up to 480 hours or until the side changes. A screen: STOP, GO ON or TOO FEW, nothing more.

usage (<archive_dir> is ~/intel_study_archives):
  python3 gold_fib_with_trend_study.py check <archive_dir>    GPF-1's resting order again, trade for trade (R53, already published)
  python3 gold_fib_with_trend_study.py counts <archive_dir>   trades with the trend; no results
  python3 gold_fib_with_trend_study.py full <archive_dir>     the frozen run, once

Every rule is written for a BUY; a SELL runs the same code on mirrored prices. GPF-1's, FRT-1's and GST-1's
runners are imported and not edited. The sealed years 2014-2021 are refused by every reader used here.
"""
import bisect
import json
import os
import random
import statistics
import sys
from collections import Counter
from datetime import datetime, time, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import gold_pullback_fib_study as P  # noqa: E402  GPF-1: the setup, the touch, the levels
import gold_slow_trend_study as T  # noqa: E402  GST-1: the monthly side

F, H, PT, UTC, Q = P.F, T.H, P.PT, P.UTC, P.Q
ROOT = study_paths.PROJECT_ROOT
SPEC = os.path.join(ROOT, "docs", "specs", "gold_fib_with_trend_spec.md")
SPEC_SHA = "6234da8d3350bdb59af9aee2bcdef70660327aa8e284e115963f7cd743f1ecbd"   # frozen Thu 17 Dec 2026, after review
DATA_SHA = {
    "desk_rules_history/recent_XAU_USD_D.csv":
        "7a48170b75001dc2f773e6a46bd146f2d9aafab90300800f30ce4fa3d3d2bd87",
    "gold_m15_study/XAU_USD_M15_STUDY.csv":
        "0af8f2e7e0b68695168ce7e617c15dfecdeddf80e6cc29e8c8076c605f13bb59",
    "gold_slow_trend/gold_usd_1975_2005.csv":
        "01c334a531815306bcb3021f1d84d620b994fa6075ba44712f57aac501a72299",
    "gold_slow_trend/source/tbill_monthly.csv":
        "cd90d6955a67d481e0a6cab3a8e89fefb68ec90ed583efda73918340cd4ef3ab",
    "gold_subhourly_used/XAU_USD_M15_USED.csv":
        "ccc62418068d6f80fde399643b756638750fdd33c05a78bb9f1d882761ddc7f3",
    "leg_data/modern/XAU_USD_D.csv":
        "3f78111011d647aa223e51984249e805534747cdf9ecfe12c0fd74f4e0493f0a",
    "leg_data/modern/XAU_USD_H1.csv":
        "f57466f89b9e1ee8f5bb4f85967ab018a0a57b6ec325df2271afc0579fac2ef0",
    "leg_data/modern/XAU_USD_H4.csv":
        "4b47947d319735a068560e2e20411426cbeb286fdb751e2e5e57a10c39a96892",
    "leg_data/study/XAU_USD_D.csv":
        "fddf38296c7dbc81ac01d6c89d88ad87232d995d25a9daf16317e79ca12d78f7",
    "leg_data/study/XAU_USD_H1.csv":
        "fc99aa0d6965daf55ecf182244b5d345641579f3f75ae0acd351001b792cddd6",
    "leg_data/study/XAU_USD_H4.csv":
        "6653f34f6f2894e7eef1fb9df754cda9d05e86289db1b3013cc99a94b165d4c3",
    "us_events_2005_2013/raw/fred/fred_DFEDTAR.csv":
        "323b6d9fb014cdd8b39eab02025bb37111e9497c75fdd24ea1731ed3f360376c",
    "us_events_2005_2013/raw/fred/fred_DFEDTARU.csv":
        "8bf90ca4b8af7803315cec97a19bc1547e3369212d5dadcb01f4021eda4e8080",
}
CODE_SHA = {
    "desks/__init__.py":
        "53199c4a37e05fa8eeb8d115cdbf2f65af8976592b497896bbf79fd39df7f28b",
    "desks/chart.py":
        "319f5e2a7d505c464870c255e011752aa8a8a1adb537eba07d5f624b4a870e7c",
    "desks/dollar.py":
        "1d65ca7a2d604ccb7a2a1d0e135a862461aa3b8e8222a8be03e0084603f0ad63",
    "desks/positioning.py":
        "a58a3b61b34b69915b92999bb213a0f2b88e1ca8657c56f26560c2e25b6b9681",
    "desks/rates.py":
        "a55ee6b9322842159af2a934f3abfe84f7f1f12e936da8dff3e9e185f07c11b9",
    "desks/report.py":
        "15cb74cf8dc9f92a18565b3edec1e245de68d910af549dff4bf9d0badcec8653",
    "desks/sources.py":
        "ee2fe4569790c6f166f559d4ab592e88a6773732462e1f9130aba6de37b0fa43",
    "display_time.py":
        "e25d24d839fd80e22b7e542214e9e73e61fbbfd78c4fffce7f2841458fa775b3",
    "foundation/tools/power_check.py":
        "dd4faa85a36a0ce4da71addc2902ec2986fe750523cf6d6d7fb797f6f2ba8145",
    "ledger_io.py":
        "8f73c449cde8b1e6cdd8305433b8ab4a89ad89a6892315df57c6af76fbb4ca05",
    "oanda_feed.py":
        "f965b9b4a9dd686bfee75bb0559a1f07e8b8acd34e71cf02f81091938878e7c9",
    "studies/pullbacks_and_fibs/gold_fib_retest_study.py":
        "afa2c1ce67f01c72d12d989afbcfa5299d6c8dd73177a4b68e6cd273dcce1f3a",
    "studies/pullbacks_and_fibs/gold_pullback_fib_study.py":
        "cbf592eb6232bb7c26fa286c1715d4ee66f94969bec748ae247577c502b7af90",
    "studies/rule_screens/desk_rules_history_study.py":
        "181b71c90f31fe88f12105a7fe02149cefe0dd1227a5260c2bec770d128b8d24",
    "studies/rule_screens/gold_slow_trend_study.py":
        "1de99cd45b18b1f96a1972f19d449089f900b3c846ff83170e4074f903377c49",
    "studies/shared_tools/gold_rule_costs.py":
        "eb0e1f87460112f56703068b78f201c8d7c86c146ef82e8fc912e1b38b4fd817",
    "studies/shared_tools/history_study_convert.py":
        "584ff76da113d3ab8d8eae277f95b6596981badfb8923634063b87de044ea553",
    "studies/shared_tools/study_paths.py":
        "ee54af98a6cae13b4c6ccd0e9145d9225905df695c6c82d576b186eeb53b9ba6",
}
RUN_DIR = os.path.join(os.path.expanduser("~"), "intel_study_archives", "gold_fib_with_trend")
MARKER, REPORT = os.path.join(RUN_DIR, "gpf4_run_started.json"), os.path.join(RUN_DIR, "gpf4_result.md")
BARS = {("STUDY", "M15"): "gold_m15_study/XAU_USD_M15_STUDY.csv", ("USED", "M15"): "gold_subhourly_used/XAU_USD_M15_USED.csv",
        **{("STUDY", tf): f"leg_data/study/XAU_USD_{tf}.csv" for tf in ("D", "H4", "H1")},
        **{("USED", tf): f"leg_data/modern/XAU_USD_{tf}.csv" for tf in ("D", "H4", "H1")}}
FRED_DIR = "us_events_2005_2013/raw/fred"
DATA_FILES = tuple(sorted({*BARS.values(), *T.DATA_FILES, *(f"{FRED_DIR}/{n}" for n, _ in F.FRED)}))
CODE_FILES = tuple(sorted({*T.CODE_FILES, "studies/rule_screens/gold_slow_trend_study.py", "studies/pullbacks_and_fibs/gold_pullback_fib_study.py",
                           "studies/pullbacks_and_fibs/gold_fib_retest_study.py", "studies/shared_tools/gold_rule_costs.py",
                           "foundation/tools/power_check.py"}))

ERAS, SPAN_OF = ("STUDY", "USED"), {"STUDY": "B1", "USED": "B2"}
TITLE = {"STUDY": "2006-2013", "USED": "2022-2026"}
LAST = {"STUDY": datetime(2013, 12, 31, 23, tzinfo=UTC), "USED": datetime(2026, 9, 9, 22, tzinfo=UTC)}     # the last bar GPF-1 read is before these
WAYS = (1, 2)
HOLD = {1: 120, 2: 480}                             # archive 1-hour bars after the entry hour
LINE = {1: 0.20, 2: 0.25}                           # the average R a trade worth having would make
SPREAD_PCT = 0.0002                                 # of price, round trip
OTHER_SPREADS = (("$0.50 flat", 0.50, None), ("0.013% of price", None, 0.00013))
DRAWS, SEED, CONF, MIN_N, RANDOM_N = 20000, 7, 0.90, 20, 200
WINDOW = 480                                        # random entries: this many 1-hour bars after the fill
FAR = 1e9                                           # Way 2 has no target


# ── Loading ──────────────────────────────────────────────────────────────────

def load_bars(archive):
    """{span: {timeframe: [(open time, o, h, l, c)]}} with the approved weekend rule applied."""
    start, out = datetime.fromisoformat(F.GOLD_START + "+00:00"), {}
    for era in ERAS:
        raw = {tf: H.read_bars(os.path.join(archive, BARS[era, tf])) for tf in ("D", "H4", "H1", "M15")}
        conv = {tf: P.C.convert(raw["D"], raw[tf]) for tf in ("H4", "H1", "M15")}
        rows = {"D": conv["H4"][0], **{tf: conv[tf][1] for tf in conv}}
        out[era] = {tf: [(t, *map(float, b)) for t, b in sorted(r.items()) if start <= t < LAST[era]] for tf, r in rows.items()}
    return out


def load_sides(archive):
    spans, bills = T.load(archive)
    return {era: switches(*spans[SPAN_OF[era]], bills) for era in ERAS}


# ── The monthly side ─────────────────────────────────────────────────────────

def two_pm(day):
    return datetime.combine(day, time(14), PT).astimezone(UTC)


def switches(px, ends, bills):
    """[(moment it starts, side)]: GST-1's months, and the one after them, whose result GST-1 could not score."""
    rows = T.months(px, ends, bills)
    last = (rows[-1].enter.year, rows[-1].enter.month)
    return [(two_pm(r.enter), r.side) for r in rows] + [(two_pm(rows[-1].leave), T.direction(ends, bills, last))]


def side_at(sides, t):
    k = bisect.bisect_right(sides, t, key=lambda x: x[0]) - 1
    return sides[k][1] if k >= 0 else 0


def next_change(sides, t, side):
    """When the side stops being `side`, after t."""
    return next((when for when, s in sides if when > t and s != side), F.NEVER)


# ── One trade, long space ────────────────────────────────────────────────────

def spread_of(px, flat=None, pct=SPREAD_PCT):
    return flat if flat is not None else pct * abs(px)


def place(bar, way, A, lv, atr, spread):
    """The order resting at 38.2%, filled on the touch bar. Returns (status, entry, stop, target, risk)."""
    Z, stop, target, _ = lv
    if way == 2:
        stop, target = A - P.STOP_BUF_ATR * atr, FAR
    elif (target - Z - spread) / (Z - stop + spread) < F.MIN_RR:
        return ("below 1:3",)
    if bar[1] <= stop:
        return ("gap through the stop",)
    return "entered", min(bar[1], Z), stop, target, Z - stop


def last_bar(way, i, q_times, h1_times, change):
    """(index of the bar whose close ends the trade at the latest, why). Past the end of the data: len(q_times)."""
    k = bisect.bisect_right(h1_times, q_times[i]) - 1 + HOLD[way]
    xi = bisect.bisect_right(q_times, h1_times[k] + F.H1BAR - Q) - 1 if k < len(h1_times) else len(q_times)
    if way == 2 and change <= q_times[-1] + Q:          # a change after the last price is not known to have been reached
        c = bisect.bisect_right(q_times, change - Q) - 1
        if i <= c < xi:
            return c, "side change"
    return xi, "time"


def reprice(t, flat=None, pct=SPREAD_PCT):
    return F.r_value(t["gross"], spread_of(t["entry"], flat, pct), t["fin"], t["risk"])


# ── One span, one way ────────────────────────────────────────────────────────

def run_way(ed, way, rates, sides, spread=None, against=False, mode="full"):
    """(trades, counts). sides None: no filter. against: the trades on the other side of the trend instead.
    spread: a flat dollar spread in place of the share of price. mode "most": every setup, no exits; "least":
    each setup and trade holds the slot as long as it could, no exits."""
    q, h4_times = ed["M15"], [b[0] for b in ed["H4"]]
    q_times, h1_times = [b[0] for b in q], [b[0] for b in ed["H1"]]
    spaces = {"long": q, "short": F.mirror(q)}
    trades, cnt, busy = [], Counter(), None
    for s in P.build_setups(ed["H4"], F.session_table(ed["D"])):
        if s["atr"] is None or s["A"] is None or s["order_t"] < q_times[0]:
            cnt["no range or swing yet"] += 1
            continue
        own, change = 1 if s["side"] == "long" else -1, F.NEVER
        if sides is not None:
            trend = side_at(sides, s["order_t"])
            cnt["side unknown" if not trend else "with" if trend == own else "against"] += 1
            if not trend or trend != (-own if against else own):
                continue
            change = next_change(sides, s["order_t"], trend)
        if mode != "most" and busy is not None and s["order_t"] < busy:
            cnt["busy"] += 1
            continue
        wait = dict(s, touch_deadline=min(s["touch_deadline"], change))
        bars = spaces[s["side"]]
        got, i, B = P.wait_touch(bars, bisect.bisect_left(q_times, s["order_t"]), wait)
        if got != "touch":
            cut = got == "cancel_window" and change < s["touch_deadline"]
            cnt["cancelled, side changed" if cut else {"cancel_window": "no pullback in time", "cancel_tp": "left without a pullback"}.get(got, got)] += 1
            busy = (wait["touch_deadline"] if got == "cancel_window" or mode == "least" else F.NEVER if got == "end_of_data" else q_times[i] + Q)
            continue
        lv = P.levels(s["A"], B, s["atr"])
        sp = spread_of(lv[0], spread)
        status, *fill = place(bars[i], way, s["A"], lv, s["atr"], sp)
        cnt[status] += 1
        if status != "entered":
            busy = P.signal_deadline(h4_times, q_times[i]) if mode == "least" else q_times[i] + Q
            continue
        entry, stop, target, risk = fill
        xi, why = last_bar(way, i, q_times, h1_times, change)
        t = {"order_t": s["order_t"], "t_in": q_times[i], "side": s["side"], "fi": i, "entry": entry, "stop": stop, "target": target, "risk": risk}
        if mode != "full":
            busy = q_times[xi] + Q if xi < len(q) else F.NEVER
            trades.append(t)
            continue
        res = F.manage(bars, i, entry, stop, target, xi, True, lv[0])
        if res is None:
            cnt["still open when the data ends"] += 1
            busy = F.NEVER
            continue
        ei, px, how, _ = res
        t.update(ei=ei, t_out=q_times[ei] + Q, exit=px, how=why if how == "time" else how, gross=px - entry, spread=spread_of(entry, spread))
        t["fin"] = F.financing(s["side"], entry, t["t_in"], t["t_out"], rates)
        t["r"] = F.r_value(t["gross"], t["spread"], t["fin"], risk)
        trades.append(t)
        busy = t["t_out"]
    return trades, cnt


def add_random(trades, ed, way, rates, sides, n=RANDOM_N, seed=SEED):
    """t["random"]: the average result of n entries at random 15-minute closes in the WINDOW hours after the trade's fill,
    while the side was the trade's own, with the trade's stop and target distances, exits and costs. Never before the
    fill: those days are known to hold a rise that fell back, which is no fair comparison (spec 2.9.6)."""
    rng, q = random.Random(seed), ed["M15"]
    q_times, h1_times = [b[0] for b in q], [b[0] for b in ed["H1"]]
    spaces = {"long": q, "short": F.mirror(q)}
    for tr in trades:
        own, bars, got = 1 if tr["side"] == "long" else -1, spaces[tr["side"]], []
        end = h1_times[min(bisect.bisect_right(h1_times, tr["t_in"]) - 1 + WINDOW, len(h1_times) - 1)] + F.H1BAR
        pool = [i for i in range(tr["fi"] + 1, bisect.bisect_right(q_times, end - Q)) if side_at(sides, q_times[i] + Q) == own]
        for i in pool if n >= len(pool) else rng.sample(pool, n):
            entry, t_in = bars[i][4], q_times[i] + Q
            xi, _ = last_bar(way, i, q_times, h1_times, next_change(sides, t_in, own))
            res = F.manage(bars, i, entry, entry - tr["risk"], entry + tr["target"] - tr["entry"], xi, False) if xi < len(q) else None
            if res:
                fin = F.financing(tr["side"], entry, t_in, q_times[res[0]] + Q, rates)
                got.append(F.r_value(res[1] - entry, spread_of(entry), fin, tr["risk"]))
        tr["random"] = statistics.fmean(got) if got else None


# ── The decision and the report ──────────────────────────────────────────────

def decide(rs, way):
    """(word, the top of the range): STOP when even that top is below the line."""
    if len(rs) < MIN_N:
        return "TOO FEW", None
    top = F.bootstrap_upper_bound(rs, conf=CONF, iters=DRAWS, seed=SEED)
    return ("STOP" if top < LINE[way] else "GO ON"), top


def brief(rs):
    if len(rs) < 2:
        return f"{len(rs)} trades"
    return (f"{len(rs)} trades, average {statistics.fmean(rs):+.3f}R, winners {sum(r > 0 for r in rs) / len(rs):.0%}, "
            f"without the best {statistics.fmean(sorted(rs)[:-1]):+.3f}R, worst drop {F.max_drawdown(rs):.1f}R")


def way_lines(way, by_era, others, random_n):
    ts = [t for era in ERAS for t in by_era[era][0]]
    rs = [t["r"] for t in ts]
    word, top = decide(rs, way)
    L = ["", f"## Way {way}", ""]
    if word == "TOO FEW":
        return L + [f"**Way {way}: TOO FEW** ({len(rs)} trades; {MIN_N} needed)"]
    L += [f"**Way {way}: {word}** (line {LINE[way]:+.2f}R). Average {statistics.fmean(rs):+.3f}R over {len(rs)} trades, top of the range {top:+.3f}R; "
          f"median {statistics.median(rs):+.3f}R, spread of results {statistics.stdev(rs):.2f}R.", "", f"- All: {brief(rs)}; {sum(t['side'] == 'long' for t in ts) / len(ts):.0%} are buys"]
    L += [f"- {TITLE[era]}: {brief([t['r'] for t in by_era[era][0]])}" for era in ERAS]
    L += [f"- {name}: {brief([t['r'] for t in ts if t['side'] == side])}" for name, side in (("Buys", "long"), ("Sells", "short"))]
    L += [f"- Against the trend instead: {brief([t['r'] for era in ERAS for t in others[era][0]])}"]
    L += [f"- Spread {name}: average {statistics.fmean(reprice(t, flat, pct) for t in ts):+.3f}R" for name, flat, pct in OTHER_SPREADS]
    L += [f"- Average cost {statistics.fmean((t['spread'] + t['fin']) / t['risk'] for t in ts):.3f}R; days held, median "
          f"{statistics.median((t['t_out'] - t['t_in']).total_seconds() / 86400 for t in ts):.1f}; ended by "
          + ", ".join(f"{k} {v}" for k, v in sorted(Counter(t["how"] for t in ts).items()))]
    d = [(t["r"], t["random"]) for t in ts if t["random"] is not None]
    diff = [a - b for a, b in d]
    if len(diff) >= MIN_N:
        lo, hi = (f(diff, conf=0.95, iters=DRAWS, seed=SEED) for f in (F.bootstrap_lower_bound, F.bootstrap_upper_bound))
        L += [f"- Random entries on the same side in the next {WINDOW} hours of trading ({random_n} a trade): average {statistics.fmean(b for _, b in d):+.3f}R; the pullback minus random "
              f"{statistics.fmean(diff):+.3f}R (90% range {lo:+.3f} to {hi:+.3f}R, {len(d)} trades)"]
    years = sorted({t["t_in"].year for t in ts})
    L += ["- By year: " + ", ".join(f"{y} {statistics.fmean(v):+.2f}R ({len(v)})" for y in years for v in [[t["r"] for t in ts if t["t_in"].year == y]])]
    return L + [f"- Counts {TITLE[era]}: " + "; ".join(f"{k} {v}" for k, v in sorted(by_era[era][1].items())) for era in ERAS]


def report_lines(data, rates, sides, head, random_n=RANDOM_N):
    L = ["# GPF-4 result: pullback entries on the 12-month trend's side", "", *head, "",
         "STOP means the average a trade would need to be worth having is unlikely. GO ON means only that it is not ruled out: these prices were "
         "seen before, so nothing here can show that the setup works. Costs are placeholders.", "",
         "Way 1 is too weak a test to prove anything (M41); the owner allowed it as a screen. From results already published, GO ON was its likely "
         "answer before the run, so a GO ON for Way 1 is little news (spec, Part 1)."]
    for way in WAYS:
        mine = {era: run_way(data[era], way, rates, sides[era]) for era in ERAS}
        for era in ERAS:
            add_random(mine[era][0], data[era], way, rates, sides[era], random_n)
        L += way_lines(way, mine, {era: run_way(data[era], way, rates, sides[era], against=True) for era in ERAS}, random_n)
    return L


# ── Modes ────────────────────────────────────────────────────────────────────

def load_rates(archive):
    return F.load_rates(os.path.join(archive, FRED_DIR))


def check(archive):
    """GPF-1's own files, no filter, its $0.50: Way 1 must be its resting order, trade for trade."""
    rates = load_rates(archive)
    data = P.load_era_data(os.path.join(archive, "research_archive_legs"), {"STUDY": os.path.join(archive, "gold_m15_study"), "USED": os.path.join(archive, "gold_subhourly_used")})
    for era in ERAS:
        ours, _ = run_way(data[era], 1, rates, None, spread=F.SPREAD)
        theirs, _ = P.run_cell(data[era], "L", rates)
        same = [(a["t_in"], a["t_out"], a["how"], round(a["r"], 9)) for a in ours] == [(b["t_in"], b["t_out"], b["how"], round(b["r"], 9)) for b in theirs]
        print(f"{era}: {len(ours)} trades, average {statistics.fmean(t['r'] for t in ours):+.3f}R; same as GPF-1's, trade for trade: {same}")


def counts(archive):
    data, sides = load_bars(archive), load_sides(archive)
    for era in ERAS:
        print(f"{TITLE[era]}: bars " + ", ".join(f"{tf} {len(b)}" for tf, b in data[era].items()) + f"; side known from {sides[era][0][0].astimezone(PT):%d %b %Y}, "
              f"last change dated {sides[era][-1][0].astimezone(PT):%d %b %Y}")
        for way in WAYS:
            for mode in ("most", "least"):
                ts, c = run_way(data[era], way, (), sides[era], mode=mode)
                print(f"  Way {way}, {mode}: {len(ts)} trades ({sum(t['side'] == 'long' for t in ts)} buys); " + "; ".join(f"{k} {v}" for k, v in sorted(c.items())))


def code_now():
    return {f: H.sha(os.path.join(ROOT, f)) for f in CODE_FILES}


def data_now(archive):
    return {f: H.sha(os.path.join(archive, f)) for f in DATA_FILES}


def full(archive):
    if SPEC_SHA is None or H.sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or the file differs); refusing")
    for p in (MARKER, REPORT):
        if os.path.exists(p):
            raise SystemExit(f"{p} exists: this study runs once; refusing")
    if CODE_SHA is None or code_now() != CODE_SHA:
        raise SystemExit("a file this study uses differs from the freeze; refusing")
    if DATA_SHA is None or data_now(archive) != DATA_SHA:
        raise SystemExit("a data file differs from the freeze; refusing")
    now = datetime.now(PT)
    stamp = {"spec": SPEC_SHA, "runner": H.sha(os.path.abspath(__file__)), "data": DATA_SHA, "started": now.isoformat(timespec="seconds")}
    with open(MARKER, "x") as fh:
        json.dump(stamp, fh, indent=1)
    head = [f"Spec sha256 `{SPEC_SHA}`; runner sha256 `{stamp['runner']}`. {DRAWS:,} resamples, seed {SEED}. Run {now:%d %b %Y %I:%M %p} PT."]
    lines = report_lines(load_bars(archive), load_rates(archive), load_sides(archive), head)
    with open(REPORT, "x") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def main(argv):
    if len(argv) == 3 and argv[1] in ("check", "counts", "full"):
        {"check": check, "counts": counts, "full": full}[argv[1]](argv[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
