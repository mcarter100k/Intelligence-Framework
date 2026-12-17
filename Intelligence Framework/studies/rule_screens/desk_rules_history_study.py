"""desk_rules_history_study.py — do the four live desk rules say where gold goes next, on history since 2006?

DRH-1 (docs/specs/desk_rules_history_spec.md). Calls the live rules in desks/ as they are, on
2006-2013 (the test) and 2021-2026 (the repeat). The sealed years 2014-2021 are refused.

usage:
  python3 desk_rules_history_study.py counts <archive_dir>              how often each rule leans; no outcomes
  python3 desk_rules_history_study.py full <archive_dir> <report.md>    the frozen run, once

<archive_dir> is ~/intel_study_archives. `full` refuses unless the spec's sha256 matches SPEC_SHA,
the data files match DATA_SHA and the report does not exist yet.
"""
import csv
import hashlib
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
SPEC_SHA = None            # set at the freeze
DATA_SHA = None            # {file: sha256}, set at the freeze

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
USEFUL = {"day": 0.07, "week": 0.35}                # ATR; a smaller edge is called REFUTED
BEST_OUT = 5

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
    """Share of the rule's own leans, moved in time by every shift of at least `min_shift`
    rows, whose edge is below the real one; and how many shifts that is."""
    e, n = edge(m, s), len(m)
    es = [edge(m, np.roll(s, k)) for k in range(min_shift, n - min_shift + 1)]
    return sum(x < e for x in es) / len(es), len(es)


def without_best(m, s, k=BEST_OUT):
    """The edge without its k best rows."""
    c = np.sort((s * (m - m.mean()))[s != 0])
    return float(c[:-k].mean()) if len(c) > k else float("nan")


def measure(ms, rule):
    days, m, s, unit = series(ms, rule)
    draws = boot(m, s, BLOCK_LEN[unit])
    beat, n_shift = shifted_share(m, s, MIN_SHIFT[unit])
    up = float(np.mean(m > 0))
    nz = s != 0
    chance = float(np.mean(np.where(s[nz] > 0, up, np.mean(m < 0))))
    hit = float(np.mean(s[nz] * m[nz] > 0))
    return dict(rule=rule, unit=unit, days=days, m=m, s=s, n=int(nz.sum()), up=int((s > 0).sum()), down=int((s < 0).sum()),
                edge=edge(m, s), lo=float(np.percentile(draws, 2.5)), hi=float(np.percentile(draws, 97.5)),
                p=two_sided_p(draws), beat=beat, n_shift=n_shift, no_best=without_best(m, s),
                hit=hit, chance=chance, raw=float(np.mean(s[nz] * m[nz])), median=float(np.median(s[nz] * m[nz])))


def verdict(one, holm_pass, stage2_edge):
    """Spec §6, in this order."""
    if one["edge"] > 0 and holm_pass and one["beat"] >= 0.95 and one["no_best"] > 0 and stage2_edge > 0:
        return "SUPPORTED"
    if one["edge"] < 0 and holm_pass:
        return "BACKWARDS"
    if one["hi"] < USEFUL[one["unit"]]:
        return "REFUTED"
    return "INCONCLUSIVE"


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


def first_and_later(m, s):
    """(edge on a lean's first morning, edge on its later mornings), same average taken out."""
    c, first = s * (m - m.mean()), np.r_[True, s[1:] != s[:-1]]
    a, b = c[(s != 0) & first], c[(s != 0) & ~first]
    return (float(a.mean()), len(a)), (float(b.mean()), len(b))


def agreement(ms):
    """(edge, mornings, hit rate) when three or more rules lean one way and no more than one the other."""
    rows = [(m.move, sum(v for v, _ in m.leans.values()), [v for v, _ in m.leans.values()]) for m in ms if m.move is not None]
    mv = np.array([r[0] for r in rows])
    s = np.array([1 if r[2].count(1) >= 3 else -1 if r[2].count(-1) >= 3 else 0 for r in rows])
    nz = s != 0
    return edge(mv, s), int(nz.sum()), float(np.mean(s[nz] * mv[nz] > 0)) if nz.any() else float("nan")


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
    L = ["| Rule | Leans (up / down) | Edge, ATR | 95% range | p | Hit rate | Chance | Raw average | Median | Beats shifted copies | Without 5 best |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in rows:
        L.append(f"| {IDS[x['rule']]}, per {x['unit']} | {x['n']} ({x['up']} / {x['down']}) | {x['edge']:+.3f} | "
                 f"{x['lo']:+.3f} to {x['hi']:+.3f} | {x['p']:.4f} | {x['hit']:.1%} | {x['chance']:.1%} | {x['raw']:+.3f} | "
                 f"{x['median']:+.3f} | {x['beat']:.1%} of {x['n_shift']} | {x['no_best']:+.3f} |")
    return L


def report_lines(loaded, head):
    res = {n: {r: measure(loaded[n][0], r) for r in RULES} for n in ("stage 1", "stage 2")}
    passes = holm({r: res["stage 1"][r]["p"] for r in RULES})
    L = ["# DRH-1 result: do the four desk rules say where gold goes next?", "", *head, "", "## Verdicts", "",
         "| Rule | Verdict | Stage 1 edge | Holm | Stage 2 edge |", "|---|---|---|---|---|"]
    for r in RULES:
        a, b = res["stage 1"][r], res["stage 2"][r]
        L.append(f"| {IDS[r]} | **{verdict(a, passes[r], b['edge'])}** | {a['edge']:+.3f} ATR a {a['unit']} | "
                 f"{'passes' if passes[r] else 'does not pass'} | {b['edge']:+.3f} |")
    for n in ("stage 1", "stage 2"):
        ms, gold, fx, ylds = loaded[n]
        L += ["", f"## {n.capitalize()}", "", "```", *count_lines(n, ms), "```", "", *table(res[n].values()), "", "Edge by year (leans):", ""]
        L += [f"- {IDS[r]}: {per_year(res[n][r])}" for r in RULES]
        L += ["", "Up leans and down leans apart (edge, count):", ""]
        for r in RULES:
            x = res[n][r]
            c = x["s"] * (x["m"] - x["m"].mean())
            L.append(f"- {IDS[r]}: up {c[x['s'] > 0].mean():+.3f} ({x['up']}), down {c[x['s'] < 0].mean():+.3f} ({x['down']})")
        L += ["", "**Same time or ahead?** Correlation of gold's daily change with the driver's change:", "",
              "| Driver | Same day | The day before | The five days before | Days | Two standard errors |", "|---|---|---|---|---|---|"]
        for k, v in lead_lag(gold, fx, ylds, SPANS[n].first, SPANS[n].last).items():
            L.append(f"| {k} | {v[0][0]:+.3f} | {v[1][0]:+.3f} | {v[2][0]:+.3f} | {v[0][1]} | {2 / v[0][1] ** .5:.3f} |")
        L += ["", "**Old news?** Edge on a lean's first row against its later ones:", ""]
        for r in RULES:
            a, b = first_and_later(res[n][r]["m"], res[n][r]["s"])
            L.append(f"- {IDS[r]}: first {a[0]:+.3f} ({a[1]}), later {b[0]:+.3f} ({b[1]})")
        e, k, h = agreement(ms)
        L += ["", f"**Agreement** (three or more rules lean one way): edge {e:+.3f} on {k} mornings, hit rate {h:.1%}. Not a signal."]
    ms = loaded["stage 2b"][0]
    L += ["", "## Stage 2b (no verdict: partly examined before the spec)", "", "```", *count_lines("stage 2b", ms), "```", ""]
    for r in RULES:
        _, m, s, unit = series(ms, r)
        L.append(f"- {IDS[r]}: edge {edge(m, s):+.3f} ATR a {unit} on {np.count_nonzero(s)} leans")
    return L


def full(archive, report):
    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or the file differs); refusing")
    if os.path.exists(report):
        raise SystemExit("the report exists: this study runs once; refusing")
    have = {f: sha(os.path.join(archive, f)) for f in data_files()}
    if DATA_SHA is None or have != DATA_SHA:
        raise SystemExit("a data file differs from the freeze; refusing")
    head = [f"Spec sha256 `{SPEC_SHA}`; runner sha256 `{sha(os.path.abspath(__file__))}`. "
            f"{DRAWS:,} resamples, seed {SEED}. Run {datetime.now(PT):%d %b %Y %I:%M %p} PT."]
    lines = report_lines({n: load(archive, s) for n, s in SPANS.items()}, head)
    with open(report, "x") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def main(argv):
    if len(argv) == 3 and argv[1] == "counts":
        counts(argv[2])
    elif len(argv) == 4 and argv[1] == "full":
        full(argv[2], argv[3])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
