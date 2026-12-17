"""desk_rules_history_study.py — do the four live desk rules say where gold goes next, on history since 2006?

DRH-1 (docs/specs/desk_rules_history_spec.md). Calls the live rules in desks/ as they are, on
2006-2013 (the test) and 2021-2026 (the repeat). The sealed years 2014-2021 are refused.

usage:
  python3 desk_rules_history_study.py counts <archive_dir>              how often each rule leans; no outcomes
  python3 desk_rules_history_study.py full <archive_dir>                the frozen run, once

<archive_dir> is ~/intel_study_archives. `full` refuses unless the spec, the live rules and every
data file match the sha256 values set at the freeze. Before it computes anything it leaves a marker
at MARKER; while that marker exists no second run is possible. The result goes to REPORT.
"""
import csv
import hashlib
import json
import os
import sys
from bisect import bisect_left
from collections import Counter, namedtuple
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import history_study_convert as C  # noqa: E402  the approved weekend-candle rule

sys.path.insert(0, study_paths.PROJECT_ROOT)
from desks import chart, dollar, positioning, rates, sources  # noqa: E402  the live rules under test
from desks.report import DOWN, OK, UP  # noqa: E402

PT, NY = ZoneInfo("America/Los_Angeles"), ZoneInfo("America/New_York")
SPEC = os.path.join(study_paths.PROJECT_ROOT, "docs", "specs", "desk_rules_history_spec.md")
SPEC_SHA = "dfb041ff07c79bc870f4aefffba2b7437bae49e8d832a0f29568ee52da033180"   # frozen Wed 16 Dec 2026, rev 2
DATA_SHA = {
    "desk_rules_history/cftc_gold_study.csv":
        "d300a85f4e02786b3d71a5c3b1587da156ddfd2578706ca0f1554aa902ba2f2c",
    "desk_rules_history/cftc_gold_used.csv":
        "1bd00ed328acc3c461318a59273031de11a9f0134414367a7b84ec810f8f82a5",
    "desk_rules_history/recent_AUD_USD_D.csv":
        "08bf827b1b67c3aab7605e02d68212e85af88b91c4d2e010c743069bc016538a",
    "desk_rules_history/recent_EUR_USD_D.csv":
        "f3c2a18640d88bada307835ea1df6ee9d7bf280729d7d3aa1c108474eb2bd816",
    "desk_rules_history/recent_USD_JPY_D.csv":
        "6253a11dc1fe69435bd5328ff972c46653d1ab4b4ea04feac2bc7d0f04e47727",
    "desk_rules_history/recent_XAU_USD_D.csv":
        "7a48170b75001dc2f773e6a46bd146f2d9aafab90300800f30ce4fa3d3d2bd87",
    "desk_rules_history/recent_XAU_USD_M15.csv":
        "b3afe65190e13929dbd22e1f7c2f0bc98acf4604b1fa4af1662f75dbe9314fd4",
    "desk_rules_history/treasury_real_2026.csv":
        "97e324283b7b4deade27ac916d094de6cc093cb9069384f3d88200d6565256af",
    "fred/DFII10_study.csv":
        "2afde544553e010340d49db32ed452eafd4c4d2678b0e56291f8d6ea72b9ebeb",
    "fred/DFII10_used.csv":
        "6b946f596912295c502f048d3649b526e89af37538c896ec77e96227f17b179c",
    "gold_m15_study/XAU_USD_M15_STUDY.csv":
        "0af8f2e7e0b68695168ce7e617c15dfecdeddf80e6cc29e8c8076c605f13bb59",
    "gold_subhourly_used/XAU_USD_M15_USED.csv":
        "ccc62418068d6f80fde399643b756638750fdd33c05a78bb9f1d882761ddc7f3",
    "leg_data/modern/AUD_USD_D.csv":
        "3425372a7f63332adb7d581e9cf5911bf9b7b6a890ef36644cc8329950204a8f",
    "leg_data/modern/AUD_USD_H4.csv":
        "c7e118710764935bd04df77a3a24e68b2bbab232374d13b2664a05d908fb37db",
    "leg_data/modern/EUR_USD_D.csv":
        "8872f96e2127f6ea5d09fcadc431f8cb898c4044634042fd0f95b1a5b316dae7",
    "leg_data/modern/EUR_USD_H4.csv":
        "7ee352bc42c9773c843a057e1ce8fc35ccfc42b4b8158fef16ee00112e2ff7ff",
    "leg_data/modern/USD_JPY_D.csv":
        "e7c894a31cda67be703cae21a7ff1eb6f760f62035e70fb6689e492521776171",
    "leg_data/modern/USD_JPY_H4.csv":
        "2f3bffaf93c10ea5c36894840076bccce746be3696180b22c2a9fba442296f92",
    "leg_data/modern/XAU_USD_D.csv":
        "3f78111011d647aa223e51984249e805534747cdf9ecfe12c0fd74f4e0493f0a",
    "leg_data/modern/XAU_USD_H4.csv":
        "4b47947d319735a068560e2e20411426cbeb286fdb751e2e5e57a10c39a96892",
    "leg_data/study/AUD_USD_D.csv":
        "d9b6773988d316ff43c07d8f114f777b878da981fe1e3eb480d36a28bec6d821",
    "leg_data/study/AUD_USD_H4.csv":
        "2a373c0a9aa55dfcc591c45adc322616dde4a549c5114c6e93079a2324414023",
    "leg_data/study/EUR_USD_D.csv":
        "d79e0cf7cfc0d3125964f54b8eca1db6937e3e7ab1fe6a358f8526d312c3d6d9",
    "leg_data/study/EUR_USD_H4.csv":
        "f7d3eb4f60467887dcf4725548619d814a3967aef978184f90f487e7f0110133",
    "leg_data/study/USD_JPY_D.csv":
        "d6a88e17a8003c5f9c24909105e770b816a23ea4586806fc3246d2fa310aac3a",
    "leg_data/study/USD_JPY_H4.csv":
        "93e6abe7d1cbd388c719a90de5656c0fee5174fe021b0497cc3a393bb4bf239f",
    "leg_data/study/XAU_USD_D.csv":
        "fddf38296c7dbc81ac01d6c89d88ad87232d995d25a9daf16317e79ca12d78f7",
    "leg_data/study/XAU_USD_H4.csv":
        "6653f34f6f2894e7eef1fb9df754cda9d05e86289db1b3013cc99a94b165d4c3",
}
# The live rules and the weekend rule, as tested.
CODE_SHA = {
    "desks/rates.py":
        "a55ee6b9322842159af2a934f3abfe84f7f1f12e936da8dff3e9e185f07c11b9",
    "desks/dollar.py":
        "1d65ca7a2d604ccb7a2a1d0e135a862461aa3b8e8222a8be03e0084603f0ad63",
    "desks/positioning.py":
        "a58a3b61b34b69915b92999bb213a0f2b88e1ca8657c56f26560c2e25b6b9681",
    "desks/chart.py":
        "319f5e2a7d505c464870c255e011752aa8a8a1adb537eba07d5f624b4a870e7c",
    "desks/report.py":
        "d4c74d205813d9202c61a1eae0d3dfcad0f47eecc4c34e232a1f87f1ba2192bb",
    "desks/sources.py":
        "ee2fe4569790c6f166f559d4ab592e88a6773732462e1f9130aba6de37b0fa43",
    "studies/shared_tools/history_study_convert.py":
        "584ff76da113d3ab8d8eae277f95b6596981badfb8923634063b87de044ea553",
}
CODE_FILES = tuple(f"desks/{n}.py" for n in ("rates", "dollar", "positioning", "chart", "report", "sources")) + \
    ("studies/shared_tools/history_study_convert.py",)
RUN_DIR = os.path.join(os.path.expanduser("~"), "intel_study_archives", "desk_rules_history")
MARKER, REPORT = os.path.join(RUN_DIR, "drh1_run_started.json"), os.path.join(RUN_DIR, "drh1_result.md")

BLOCK = (date(2013, 12, 31), date(2021, 4, 26))     # sealed years and the buffer day before them
RULES = ("rates", "dollar", "positioning", "chart")
IDS = {"rates": "RATES_v1", "dollar": "DOLLAR_v1", "positioning": "POSITIONING_v1", "chart": "CHART_v1"}
DAILY = ("rates", "dollar", "chart")                # positioning is judged by week (spec §4)
PRICE_BAR = time(3, 15)                             # the 15-minute bar closing at 3:30 AM PT
RUN_AT = time(3, 35)
MAX_GAP = 4                                         # days to the next morning (a holiday weekend)
ATR_N = 14
DRAWS, SEED, ALPHA = 10_000, 20261216, 0.05
BLOCK_LEN = {"day": 20, "week": 4}
MIN_SHIFT = {"day": 60, "week": 8}
RULED_OUT = {"day": 0.07, "week": 0.35}             # ATR; REFUTED means an edge this big is ruled out
BEST_OUT = 5
SMALL_N = 20                                        # fewer leans than this is INSUFFICIENT

Span = namedtuple("Span", "name first last m15 daily_dir daily_name yields cftc")
D = "desk_rules_history/"
SPANS = {
    "stage 1": Span("stage 1", date(2006, 6, 1), date(2013, 12, 30), "gold_m15_study/XAU_USD_M15_STUDY.csv",
                    "leg_data/study/", "{}_D.csv", "fred/DFII10_study.csv", D + "cftc_gold_study.csv"),
    "stage 2": Span("stage 2", date(2021, 4, 28), date(2026, 9, 9), "gold_subhourly_used/XAU_USD_M15_USED.csv",
                    "leg_data/modern/", "{}_D.csv", "fred/DFII10_used.csv", D + "cftc_gold_used.csv"),
    "stage 2b": Span("stage 2b", date(2026, 9, 10), date(2026, 12, 16), D + "recent_XAU_USD_M15.csv",
                     D, "recent_{}_D.csv", D + "treasury_real_2026.csv", D + "cftc_gold_used.csv"),
}
PAIRS = ("XAU_USD",) + tuple(p for p, _, _ in dollar.PAIRS)

Morning = namedtuple("Morning", "day price atr move leans")          # move in ATR to the next morning, or None


def data_files():
    out = []
    for s in SPANS.values():
        out += [s.m15, s.yields, s.cftc] + [s.daily_dir + s.daily_name.format(p) for p in PAIRS]
        if s.name != "stage 2b":                                     # the weekend rule needs the 4-hour bars
            out += [s.daily_dir + f"{p}_H4.csv" for p in PAIRS]
    return sorted(set(out))


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# ── Loading, with the seal ───────────────────────────────────────────────────

def refuse(d, what):
    if BLOCK[0] <= d <= BLOCK[1]:
        raise SystemExit(f"{what} dated {d} is in the sealed 2014-2021 block; refusing")


def read_bars(path):
    """{open time: (o, h, l, c)}; refuses a bar whose gold session is sealed."""
    rows = {}
    with open(path) as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["time_utc"])
            refuse((t.astimezone(NY) + timedelta(hours=7)).date(), os.path.basename(path) + " bar")
            rows[t] = tuple(float(r[k]) for k in "ohlc")
    return rows


def read_daily(archive, span, pair):
    d1 = read_bars(os.path.join(archive, span.daily_dir, span.daily_name.format(pair)))
    if span.name != "stage 2b":
        d1, _, _ = C.convert(d1, read_bars(os.path.join(archive, span.daily_dir, f"{pair}_H4.csv")))
    return [sources.Bar((t + timedelta(hours=24)).astimezone(PT).date(), v[1], v[2], v[3])
            for t, v in sorted(d1.items())]


def read_yields(path):
    """[(day, real rate)], oldest first. The saved study file also holds the buffer day
    31 Dec 2013: that one day is dropped, any other sealed day is refused."""
    out = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            d = date.fromisoformat(r["date"])
            if d == BLOCK[0]:
                continue
            refuse(d, "real rate")
            if r["dfii10"]:
                out.append((d, float(r["dfii10"])))
    return sorted(out)


def read_cftc(path):
    """[(day published, Week)], by report date."""
    out = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            d = date.fromisoformat(r["report_date"])
            refuse(d, "CFTC report")
            out.append((date.fromisoformat(r["published"]),
                        sources.Week(d, int(r["long"]), int(r["short"]), int(r["open_interest"]))))
    return sorted(out, key=lambda x: x[1].report_date)


# ── One morning: what each live rule would have said ─────────────────────────

def lean_value(rep):
    return {UP: 1, DOWN: -1}.get(rep.lean, 0) if rep.status == OK else 0


def leans_on(day, gold, fx, ylds, cftc):
    """{rule: (value, status)}, from figures dated (or, for the CFTC, published) before `day`."""
    now = datetime.combine(day, RUN_AT, PT)
    before = lambda bars: bars[:bisect_left(bars, day, key=lambda b: b.closed)]
    known = [w for pub, w in cftc if pub < day][-6:]
    reps = {
        "rates": rates.report({"real": ylds[:bisect_left(ylds, day, key=lambda r: r[0])][-30:], "two_year": []}, now),
        "dollar": dollar.report({p: before(b)[-dollar.BARS:] for p, b in fx.items()}, now),
        "positioning": positioning.report(known, now),
        "chart": chart.report(before(gold)[-chart.BARS:], now)}
    return {k: (lean_value(r), r.lean if r.status == OK else r.status) for k, r in reps.items()}


def price_mornings(m15, first, last):
    """[(day, gold at 3:30 AM PT)] for the weekdays of the span that have that bar."""
    out = []
    for t, v in m15.items():
        lt = t.astimezone(PT)
        if lt.time() == PRICE_BAR and lt.weekday() < 5 and first <= lt.date() <= last:
            out.append((lt.date(), v[3]))
    return sorted(out)


def build(m15, gold, fx, ylds, cftc, first, last):
    px = price_mornings(m15, first, last)
    out = []
    for i, (d, p) in enumerate(px):
        past = gold[:bisect_left(gold, d, key=lambda b: b.closed)][-ATR_N:]
        if len(past) < ATR_N:
            continue
        atr = sum(b.high - b.low for b in past) / ATR_N
        nxt = px[i + 1] if i + 1 < len(px) else None
        move = (nxt[1] - p) / atr if nxt and (nxt[0] - d).days <= MAX_GAP else None
        out.append(Morning(d, p, atr, move, leans_on(d, gold, fx, ylds, cftc)))
    return out


def load(archive, span):
    gold = read_daily(archive, span, "XAU_USD")
    fx = {p: read_daily(archive, span, p) for p in PAIRS[1:]}
    ylds, cftc = read_yields(os.path.join(archive, span.yields)), read_cftc(os.path.join(archive, span.cftc))
    ms = build(read_bars(os.path.join(archive, span.m15)), gold, fx, ylds, cftc, span.first, span.last)
    return ms, gold, fx, ylds


def by_week(ms):
    """[(day, weekly move in ATR, positioning lean)]: from each week's first morning to the next week's."""
    firsts = {}
    for m in ms:
        firsts.setdefault(m.day - timedelta(days=m.day.weekday()), m)
    out = []
    for monday, m in sorted(firsts.items()):
        nxt = firsts.get(monday + timedelta(days=7))
        if nxt:
            out.append((m.day, (nxt.price - m.price) / m.atr, m.leans["positioning"][0]))
    return out


def series(ms, rule):
    """(days, moves, leans, unit) that `rule` is judged on."""
    if rule == "positioning":
        rows, unit = by_week(ms), "week"
    else:
        rows, unit = [(m.day, m.move, m.leans[rule][0]) for m in ms if m.move is not None], "day"
    return [r[0] for r in rows], np.array([r[1] for r in rows]), np.array([r[2] for r in rows]), unit


# ── The edge and its tests (spec §5, §6) ─────────────────────────────────────

def edge(m, s):
    """Average move in the leaned direction after taking out gold's average move."""
    n = np.count_nonzero(s)
    return float(np.sum(s * (m - m.mean())) / n) if n else float("nan")


def boot(m, s, block, draws=DRAWS, seed=SEED):
    """Edges of `draws` resamples made of circular blocks of `block` neighbouring rows."""
    rng, n = np.random.default_rng(seed), len(m)
    k, out = -(-n // block), []
    for done in range(0, draws, 500):
        c = min(500, draws - done)
        idx = ((rng.integers(0, n, (c, k, 1)) + np.arange(block)) % n).reshape(c, -1)[:, :n]
        mm, ss = m[idx], s[idx]
        out.append((ss * (mm - mm.mean(axis=1, keepdims=True))).sum(axis=1) / np.maximum(np.count_nonzero(ss, axis=1), 1))
    return np.concatenate(out)


def two_sided_p(draws):
    n = len(draws)
    return min(1.0, 2 * min((np.count_nonzero(draws <= 0) + 1) / (n + 1), (np.count_nonzero(draws >= 0) + 1) / (n + 1)))


def holm(ps, alpha=ALPHA):
    """{name: passes}, Holm's step-down over all the names."""
    out, ok = {}, True
    for i, (k, p) in enumerate(sorted(ps.items(), key=lambda x: x[1])):
        ok = ok and p <= alpha / (len(ps) - i)
        out[k] = ok
    return out


def shifted_share(m, s, min_shift):
    """The rule's own leans moved in time by every shift of at least `min_shift` rows: the share
    of those copies the real edge is more extreme than, on its own side of zero; and how many."""
    e, n = edge(m, s), len(m)
    es = [edge(m, np.roll(s, k)) for k in range(min_shift, n - min_shift + 1)]
    return sum((x < e) if e > 0 else (x > e) for x in es) / len(es), len(es)


def without_best(m, s, k=BEST_OUT):
    """The edge without the k rows that help it most: the best for an edge above zero, the
    worst for one below."""
    c = np.sort((s * (m - m.mean()))[s != 0])
    if len(c) <= k:
        return float("nan")
    return float((c[:-k] if edge(m, s) > 0 else c[k:]).mean())


def measure(ms, rule):
    days, m, s, unit = series(ms, rule)
    draws = boot(m, s, BLOCK_LEN[unit])
    beat, n_shift = shifted_share(m, s, MIN_SHIFT[unit])
    nz = s != 0
    hit, chance = hit_and_chance(m, s)
    return dict(rule=rule, unit=unit, days=days, m=m, s=s, n=int(nz.sum()), up=int((s > 0).sum()), down=int((s < 0).sum()),
                edge=edge(m, s), lo=float(np.percentile(draws, 2.5)), hi=float(np.percentile(draws, 97.5)),
                p=two_sided_p(draws), beat=beat, n_shift=n_shift, no_best=without_best(m, s),
                hit=hit, chance=chance, raw=float(np.mean(s[nz] * m[nz])), median=float(np.median(s[nz] * m[nz])))


def verdict(one, holm_pass, stage2_edge):
    """Spec §6, in this order."""
    side = 1 if one["edge"] > 0 else -1
    if holm_pass:
        if one["beat"] >= 0.95 and side * one["no_best"] > 0 and side * stage2_edge > 0:
            return "SUPPORTED" if side > 0 else "BACKWARDS"
        if side > 0:
            return "INCONCLUSIVE"
    return "REFUTED" if one["hi"] < RULED_OUT[one["unit"]] else "INCONCLUSIVE"


def judge(one, two):
    """{rule: (verdict, passes Holm)} from the two stages' {rule: measure()}. Holm is on stage 1."""
    passes = holm({r: one[r]["p"] for r in RULES})
    return {r: (verdict(one[r], passes[r], two[r]["edge"]), passes[r]) for r in RULES}


# ── Testing the diagnosis (spec §5, described only) ──────────────────────────

def corr(x, y):
    x, y = np.asarray(x), np.asarray(y)
    return float(np.corrcoef(x, y)[0, 1]), len(x)


def lead_lag(gold, fx, ylds, first, last):
    """Correlation of gold's daily change with the driver's change the same day, the day before,
    and over the five days before. Days are those with a close for gold and all three pairs."""
    g = {b.closed: b.close for b in gold}
    f = {p: {b.closed: b.close for b in bars} for p, bars in fx.items()}
    y = dict(ylds)
    out = {}
    for name, days, value in (
            ("the dollar", sorted(set(g).intersection(*f.values())),
             lambda a, b: sum(s * np.log(f[p][b] / f[p][a]) for p, s, _ in dollar.PAIRS) / len(dollar.PAIRS)),
            ("the real rate", sorted(set(g) & set(y)), lambda a, b: y[b] - y[a])):
        days = [d for d in days if first <= d <= last]
        rows = [(np.log(g[days[i]] / g[days[i - 1]]), value(days[i - 1], days[i]), value(days[i - 2], days[i - 1]),
                 value(days[i - 6], days[i - 1])) for i in range(6, len(days))]
        gold_move = [r[0] for r in rows]
        out[name] = [corr(gold_move, [r[k] for r in rows]) for k in (1, 2, 3)]
    return out


def mean_se_n(c):
    """(average, its standard error, count)."""
    return (float(c.mean()), float(c.std(ddof=1) / len(c) ** 0.5), len(c)) if len(c) > 1 else (float("nan"), float("nan"), len(c))


def first_and_later(m, s):
    """The edge on the first row of a lean and on its later rows, same average taken out. A lean
    that drops to "no view" for one row and comes back counts as starting again."""
    c, first = s * (m - m.mean()), np.r_[True, s[1:] != s[:-1]]
    return mean_se_n(c[(s != 0) & first]), mean_se_n(c[(s != 0) & ~first])


def hit_and_chance(m, s):
    """(hit rate, the rate the same mix of up and down leans would get by luck)."""
    nz = s != 0
    return float(np.mean(s[nz] * m[nz] > 0)), float(np.mean(np.where(s[nz] > 0, np.mean(m > 0), np.mean(m < 0))))


def agreement(ms):
    """(moves, leans) with a lean only where three or more rules lean the same way."""
    rows = [(m.move, sum(v for v, _ in m.leans.values()), [v for v, _ in m.leans.values()]) for m in ms if m.move is not None]
    mv = np.array([r[0] for r in rows])
    s = np.array([1 if r[2].count(1) >= 3 else -1 if r[2].count(-1) >= 3 else 0 for r in rows])
    return mv, s


# ── Output ───────────────────────────────────────────────────────────────────

def count_lines(name, ms):
    L = [f"{name}: {ms[0].day} to {ms[-1].day}, {len(ms)} mornings, {sum(m.move is not None for m in ms)} with a next morning"]
    for r in RULES:
        c = Counter(m.leans[r][1] for m in ms)
        L.append(f"  {IDS[r]:15} " + ", ".join(f"{k} {c[k]}" for k in ("up", "down", "no view", "STALE", "NO DATA")))
    w = [x[2] for x in by_week(ms)]
    L.append(f"  positioning by week: {len(w)} weeks, up {w.count(1)}, down {w.count(-1)}, none {w.count(0)}")
    return L


def counts(archive):
    for s in SPANS.values():
        print("\n".join(count_lines(s.name, load(archive, s)[0])))


def per_year(x):
    out = []
    c = x["s"] * (x["m"] - x["m"].mean())
    for yr in sorted({d.year for d in x["days"]}):
        k = np.array([d.year == yr for d in x["days"]]) & (x["s"] != 0)
        out.append(f"{yr} {c[k].mean():+.2f} ({k.sum()})" if k.any() else f"{yr} none")
    return ", ".join(out)


def table(rows):
    L = ["| Rule | Leans (up / down) | Edge, ATR | 95% range | p | Hit rate | Chance | Raw average | Median | More extreme than shifted copies | Without its 5 strongest |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in rows:
        L.append(f"| {IDS[x['rule']]}, per {x['unit']} | {x['n']} ({x['up']} / {x['down']}) | {x['edge']:+.3f} | "
                 f"{x['lo']:+.3f} to {x['hi']:+.3f} | {x['p']:.4f} | {x['hit']:.1%} | {x['chance']:.1%} | {x['raw']:+.3f} | "
                 f"{x['median']:+.3f} | {x['beat']:.1%} of {x['n_shift']} | {x['no_best']:+.3f} |")
    return L


def report_lines(loaded, head):
    res = {n: {r: measure(loaded[n][0], r) for r in RULES} for n in ("stage 1", "stage 2")}
    judged = judge(res["stage 1"], res["stage 2"])
    L = ["# DRH-1 result: do the four desk rules say where gold goes next?", "", *head, "", "## Verdicts", "",
         "REFUTED means an edge of 0.07 ATR a day or more (positioning: 0.35 a week) is ruled out; a smaller one is not. "
         "A rule with no edge still points the right way in stage 2 half the time.", "",
         "| Rule | Verdict | Stage 1 edge | Holm | Stage 2 edge |", "|---|---|---|---|---|"]
    for r in RULES:
        a, b = res["stage 1"][r], res["stage 2"][r]
        L.append(f"| {IDS[r]} | **{judged[r][0]}** | {a['edge']:+.3f} ATR a {a['unit']} | "
                 f"{'passes' if judged[r][1] else 'does not pass'} | {b['edge']:+.3f} |")
    for n in ("stage 1", "stage 2"):
        ms, gold, fx, ylds = loaded[n]
        L += ["", f"## {n.capitalize()}", "", "```", *count_lines(n, ms), "```", "", *table(res[n].values()), "", "Edge by year (leans):", ""]
        L += [f"- {IDS[r]}: {per_year(res[n][r])}" for r in RULES]
        L += ["", "Up leans and down leans apart (edge, count):", ""]
        for r in RULES:
            x = res[n][r]
            c = x["s"] * (x["m"] - x["m"].mean())
            L.append(f"- {IDS[r]}: up {c[x['s'] > 0].mean():+.3f} ({x['up']}), down {c[x['s'] < 0].mean():+.3f} ({x['down']})")
        L += ["", "**Same time or ahead?** Correlation of gold's daily change with the driver's change, close to close "
              "(about 2 PM PT), so this is not the rules' own 3:30 AM outcome:", "",
              "| Driver | Same day | The day before | The five days before | Days | Two standard errors |", "|---|---|---|---|---|---|"]
        for k, v in lead_lag(gold, fx, ylds, SPANS[n].first, SPANS[n].last).items():
            L.append(f"| {k} | {v[0][0]:+.3f} | {v[1][0]:+.3f} | {v[2][0]:+.3f} | {v[0][1]} | {2 / v[0][1] ** .5:.3f} |")
        L += ["", "**Old news?** Edge on a lean's first row against its later ones (± one standard error):", ""]
        for r in RULES:
            a, b = first_and_later(res[n][r]["m"], res[n][r]["s"])
            L.append(f"- {IDS[r]}: first {a[0]:+.3f} ± {a[1]:.3f} ({a[2]}), later {b[0]:+.3f} ± {b[1]:.3f} ({b[2]})")
        m, s = agreement(ms)
        c, (h, ch) = mean_se_n((s * (m - m.mean()))[s != 0]), hit_and_chance(m, s)
        L += ["", f"**Agreement** (three or more rules lean one way): edge {c[0]:+.3f} ± {c[1]:.3f} on {c[2]} mornings "
                  f"({(s > 0).sum()} up, {(s < 0).sum()} down), hit rate {h:.1%} against {ch:.1%} by chance. Not a signal."]
    ms = loaded["stage 2b"][0]
    L += ["", "## Stage 2b (no verdict: partly examined before the spec)", "", "```", *count_lines("stage 2b", ms), "```", ""]
    for r in RULES:
        _, m, s, unit = series(ms, r)
        n = np.count_nonzero(s)
        L.append(f"- {IDS[r]}: edge {edge(m, s):+.3f} ATR a {unit} on {n} leans{' (INSUFFICIENT: fewer than 20)' if n < SMALL_N else ''}")
    return L


def full(archive):
    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or the file differs); refusing")
    for p in (MARKER, REPORT):
        if os.path.exists(p):
            raise SystemExit(f"{p} exists: this study runs once; refusing")
    code = {f: sha(os.path.join(study_paths.PROJECT_ROOT, f)) for f in CODE_FILES}
    if CODE_SHA is None or code != CODE_SHA:
        raise SystemExit("a live rule or the weekend rule differs from the freeze; refusing")
    have = {f: sha(os.path.join(archive, f)) for f in data_files()}
    if DATA_SHA is None or have != DATA_SHA:
        raise SystemExit("a data file differs from the freeze; refusing")
    stamp = {"spec": SPEC_SHA, "runner": sha(os.path.abspath(__file__)), "code": code, "started": datetime.now(PT).isoformat(timespec="seconds")}
    with open(MARKER, "x") as fh:
        json.dump(stamp, fh, indent=1)
    head = [f"Spec sha256 `{SPEC_SHA}`; runner sha256 `{stamp['runner']}`. "
            f"{DRAWS:,} resamples, seed {SEED}. Run {datetime.now(PT):%d %b %Y %I:%M %p} PT.", "",
            "Rules tested (sha256): " + ", ".join(f"`{f}` {h[:12]}" for f, h in code.items()) + "."]
    lines = report_lines({n: load(archive, s) for n, s in SPANS.items()}, head)
    with open(REPORT, "x") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def main(argv):
    if len(argv) == 3 and argv[1] == "counts":
        counts(argv[2])
    elif len(argv) == 3 and argv[1] == "full":
        full(argv[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
