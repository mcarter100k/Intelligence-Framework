"""gold_slow_trend_study.py — does gold's own 12-month direction pay, after costs?

GST-1 (docs/specs/gold_slow_trend_spec.md). Once a month: long if gold beat Treasury bills over the
past 12 months, short if it did not, sized to equal risk. 1976-2005 is the test; 2006-2013 and
2022-2026 are a light check. The sealed years 2014-2021 are refused.

usage:
  python3 gold_slow_trend_study.py counts <archive_dir>    months, directions and sizes; no outcomes
  python3 gold_slow_trend_study.py full <archive_dir>      the frozen run, once

<archive_dir> is ~/intel_study_archives. `full` refuses unless the spec, the code it uses and every
data file match the sha256 values set at the freeze. Before it computes anything it leaves a marker
at MARKER; while that marker exists no second run is possible. The result goes to REPORT.
"""
import csv
import json
import os
import sys
from collections import namedtuple
from datetime import date, datetime

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import desk_rules_history_study as H  # noqa: E402  its sealed-years guard and its reader of our daily gold

SPEC = os.path.join(study_paths.PROJECT_ROOT, "docs", "specs", "gold_slow_trend_spec.md")
SPEC_SHA = "35f8932758ebe6ef926aebb66072cb29e228fae44d00731bb76e7a8c303a2315"   # frozen Thu 17 Dec 2026, rev 2
DATA_SHA = {
    "gold_slow_trend/gold_usd_1975_2005.csv":
        "01c334a531815306bcb3021f1d84d620b994fa6075ba44712f57aac501a72299",
    "gold_slow_trend/source/tbill_monthly.csv":
        "cd90d6955a67d481e0a6cab3a8e89fefb68ec90ed583efda73918340cd4ef3ab",
    "leg_data/study/XAU_USD_D.csv":
        "fddf38296c7dbc81ac01d6c89d88ad87232d995d25a9daf16317e79ca12d78f7",
    "leg_data/study/XAU_USD_H4.csv":
        "6653f34f6f2894e7eef1fb9df754cda9d05e86289db1b3013cc99a94b165d4c3",
    "leg_data/modern/XAU_USD_D.csv":
        "3f78111011d647aa223e51984249e805534747cdf9ecfe12c0fd74f4e0493f0a",
    "leg_data/modern/XAU_USD_H4.csv":
        "4b47947d319735a068560e2e20411426cbeb286fdb751e2e5e57a10c39a96892",
    "desk_rules_history/recent_XAU_USD_D.csv":
        "7a48170b75001dc2f773e6a46bd146f2d9aafab90300800f30ce4fa3d3d2bd87",
}
CODE_SHA = {
    "studies/rule_screens/desk_rules_history_study.py":
        "181b71c90f31fe88f12105a7fe02149cefe0dd1227a5260c2bec770d128b8d24",
    "studies/shared_tools/history_study_convert.py":
        "584ff76da113d3ab8d8eae277f95b6596981badfb8923634063b87de044ea553",
    "studies/shared_tools/study_paths.py":
        "ee54af98a6cae13b4c6ccd0e9145d9225905df695c6c82d576b186eeb53b9ba6",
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
    "ledger_io.py":
        "8f73c449cde8b1e6cdd8305433b8ab4a89ad89a6892315df57c6af76fbb4ca05",
    "oanda_feed.py":
        "f965b9b4a9dd686bfee75bb0559a1f07e8b8acd34e71cf02f81091938878e7c9",
}
RUN_DIR = os.path.join(os.path.expanduser("~"), "intel_study_archives", "gold_slow_trend")
MARKER, REPORT = os.path.join(RUN_DIR, "gst1_run_started.json"), os.path.join(RUN_DIR, "gst1_result.md")
OLD, BILLS = "gold_slow_trend/gold_usd_1975_2005.csv", "gold_slow_trend/source/tbill_monthly.csv"
DATA_FILES = (OLD, BILLS, "leg_data/study/XAU_USD_D.csv", "leg_data/study/XAU_USD_H4.csv", "leg_data/modern/XAU_USD_D.csv",
              "leg_data/modern/XAU_USD_H4.csv", "desk_rules_history/recent_XAU_USD_D.csv")
CODE_FILES = ("studies/rule_screens/desk_rules_history_study.py", "studies/shared_tools/history_study_convert.py",
              "studies/shared_tools/study_paths.py", "desks/__init__.py", "desks/chart.py", "desks/dollar.py",
              "desks/positioning.py", "desks/rates.py", "desks/report.py", "desks/sources.py", "display_time.py", "ledger_io.py",
              "oanda_feed.py")                       # every project file the run loads

LOOK_BACK = 12                                      # months
VOL_DAYS, RISK, CAP = 60, 0.10, 1.5                 # yearly risk aimed for; largest position, times the account
MARKUP, MARKUPS = 0.01, (0.0, 0.01, 0.025)          # a year, on the position, against you either way
TRADE_COST = 0.0005                                 # of the amount traded
MAX_GAP = 7                                         # days from a month's last price to the price traded at
HALF = 1990                                         # first half of span A ends with this year
DRAWS, SEED, ALPHA, BLOCK = 10_000, 20261217, 0.05, 12
MIN_SHIFT, BEAT, BEST_OUT = 12, 0.95, 12
RULED_OUT = 0.2                                     # yearly Sharpe; REFUTED means this much is ruled out
ONE_RISK = RISK / 12 ** 0.5                         # one month's typical move in the account

Month = namedtuple("Month", "signal enter leave side size gold bill")     # gold: its move less that month's Treasury bill return


# ── Loading ──────────────────────────────────────────────────────────────────

def read_old(path):
    """[(day, price)] 1975-2005; anything later is refused."""
    with open(path) as fh:
        out = sorted((date.fromisoformat(r["date"]), float(r["price"])) for r in csv.DictReader(fh))
    if out[-1][0] > date(2005, 12, 31):
        raise SystemExit(f"{os.path.basename(path)} holds a row dated {out[-1][0]}; refusing")
    return out


def read_bills(path):
    with open(path) as fh:
        return {(int(r["month"][:4]), int(r["month"][4:])): float(r["percent"]) / 100 for r in csv.DictReader(fh)}


def joined(a, b):
    """`a` followed by the part of `b` after it; they must agree where they overlap."""
    both = dict(a)
    for d, p in b:
        if d in both and abs(p / both[d] - 1) > 0.001:
            raise SystemExit(f"two saved files disagree on gold for {d}; refusing")
    return a + [(d, p) for d, p in b if d > a[-1][0]]


def load(archive):
    """{span: (prices to trade on, month-end prices to look back to)}, and the bills."""
    ours = {n: [(b.closed, b.close) for b in H.read_daily(archive, H.SPANS[n], "XAU_USD")] for n in ("stage 1", "stage 2", "stage 2b")}
    old = read_old(os.path.join(archive, OLD))
    new = joined(ours["stage 2"], ours["stage 2b"])
    spans = {"A": (old, month_ends(old)), "B1": (ours["stage 1"], {**month_ends(old), **month_ends(ours["stage 1"])}),
             "B2": (new, month_ends(new))}
    for px, _ in spans.values():
        for d, _ in px:
            H.refuse(d, "gold price")
    return spans, read_bills(os.path.join(archive, BILLS))


# ── The rule ─────────────────────────────────────────────────────────────────

def step(m, k):
    n = m[0] * 12 + m[1] - 1 + k
    return n // 12, n % 12 + 1


def month_ends(px):
    """{(year, month): price on its last priced weekday}."""
    return {(d.year, d.month): p for d, p in px}


def direction(ends, bills, m):
    """+1, -1, or 0 when it cannot be worked out."""
    past = [step(m, -k) for k in range(LOOK_BACK)]
    if m not in ends or step(m, -LOOK_BACK) not in ends or any(q not in bills for q in past):
        return 0
    excess = ends[m] / ends[step(m, -LOOK_BACK)] - np.prod([1 + bills[q] for q in past])
    return int(np.sign(excess))


def months(px, ends, bills):
    """One row per month held: decided on the last price of a month, entered at the next price, left
    at the first price after the following month's end."""
    days, p = [d for d, _ in px], np.array([v for _, v in px])
    last = {(d.year, d.month): i for i, d in enumerate(days)}
    out = []
    for m, i in sorted(last.items()):
        held = step(m, 1)
        if i < VOL_DAYS or held not in last or last[held] + 1 >= len(days) or held not in bills:
            continue
        a, b = i + 1, last[held] + 1
        if (days[a] - days[i]).days > MAX_GAP or (days[b] - days[b - 1]).days > MAX_GAP:
            raise SystemExit(f"a gap in prices after {days[i]} or {days[b - 1]}; refusing")
        vol = np.diff(np.log(p[i - VOL_DAYS:i + 1])).std(ddof=1) * 252 ** 0.5
        out.append(Month(days[i], days[a], days[b], direction(ends, bills, m), min(CAP, RISK / vol), p[b] / p[a] - 1 - bills[held], bills[held]))
    first = next(k for k, r in enumerate(out) if r.side)
    return out[first:]


def net(side, size, gold, markup=MARKUP):
    """Monthly return on the account above Treasury bills, after the markup and the cost of each change."""
    pos = side * size
    return pos * gold - np.abs(pos) * markup / 12 - TRADE_COST * np.abs(np.diff(pos, prepend=0.0))


def arrays(rows):
    return np.array([r.side for r in rows], float), np.array([r.size for r in rows]), np.array([r.gold for r in rows])


# ── The checks (spec §6) ─────────────────────────────────────────────────────

def sharpe(x):
    return float(x.mean() / x.std(ddof=1) * 12 ** 0.5)


def boot(x, draws=DRAWS, seed=SEED):
    """(averages, yearly Sharpes) of resamples made of circular 12-month blocks."""
    rng, n = np.random.default_rng(seed), len(x)
    idx = ((rng.integers(0, n, (draws, -(-n // BLOCK), 1)) + np.arange(BLOCK)) % n).reshape(draws, -1)[:, :n]
    y = x[idx]
    return y.mean(axis=1), y.mean(axis=1) / y.std(axis=1, ddof=1) * 12 ** 0.5


def shifted_share(side, size, gold):
    """Share of copies, the directions moved in time by a year or more, that the real order beats.
    A copy moved back by exactly 12 months is left out: its look-back would hold the month it is scored on."""
    real = net(side, size, gold).mean()
    copies = [net(np.roll(side, k), size, gold).mean() for k in range(MIN_SHIFT, len(side) - MIN_SHIFT)]
    return float(np.mean([real > c for c in copies])), len(copies)


def checks(side, size, gold, first_half, light):
    """Every number the verdict reads. `light` is span B's monthly returns."""
    x = net(side, size, gold)
    means, ratios = boot(x)
    share, copies = shifted_share(side, size, gold)
    return dict(n=len(x), mean=float(x.mean()), sharpe=sharpe(x), p=float((np.count_nonzero(means <= 0) + 1) / (len(means) + 1)),
                lo=float(np.percentile(ratios, 5)), hi=float(np.percentile(ratios, 95)),
                early=float(x[first_half].mean()), late=float(x[~first_half].mean()),
                no_best=float(np.sort(x)[:-BEST_OUT].mean()), beat=share, copies=copies, light=float(light.mean()))


def passed(c):
    return {"above zero after costs (one-sided 5%)": c["mean"] > 0 and c["p"] <= ALPHA,
            "above zero in both halves": c["early"] > 0 and c["late"] > 0,
            "above zero without its best 12 months": c["no_best"] > 0,
            "beats 95% of copies shifted in time": c["beat"] >= BEAT,
            "span B above zero": c["light"] > 0}


def verdict(c):
    if all(passed(c).values()):
        return "SUPPORTED"
    return "REFUTED" if c["hi"] < RULED_OUT else "INCONCLUSIVE"


# ── Described beside it (spec §5) ────────────────────────────────────────────

def worst_drop(x):
    """(largest fall from a high, longest run of months below an earlier high)."""
    eq = np.cumprod(1 + x)
    top = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    longest = run = 0
    for below in eq < top:
        run = run + 1 if below else 0
        longest = max(longest, run)
    return float((eq / top - 1).min()), longest


def stretches(side, x):
    """Each unbroken run in one direction, in multiples of one month's risk."""
    cuts = np.flatnonzero(np.diff(side)) + 1
    return [float(b.sum() / ONE_RISK) for a, b in zip(np.split(side, cuts), np.split(x, cuts)) if a[0]]


def line(name, x):
    drop, under = worst_drop(x)
    return (f"| {name} | {x.mean() * 12:+.1%} | {sharpe(x):+.2f} | {np.mean(x[x != 0] > 0):.0%} | "
            f"{x[x > 0].mean():+.2%} / {x[x < 0].mean():+.2%} | {drop:.0%} | {under} months |")


def described(name, rows):
    side, size, gold = arrays(rows)
    x, one = net(side, size, gold), np.ones(len(rows))
    unpaid = np.where(side < 0, size, 0) * np.array([r.bill for r in rows])
    L = ["", f"## {name}: {rows[0].enter} to {rows[-1].leave}, {len(rows)} months", "",
         "| | A year, above Treasury bills | Yearly Sharpe | Months up | Average up / down month | Worst drop | Longest below a high |",
         "|---|---|---|---|---|---|---|",
         line("**The rule, long and short**", x), line("The rule, if shorts are paid no interest", x - unpaid), line("Long or cash", net(np.maximum(side, 0), size, gold)),
         line("Always long, same sizing", net(one, size, gold)), line("Always long, one times the account", net(one, one, gold)),
         "", "Markup a year, yearly Sharpe: " + ", ".join(f"{k:.1%} {sharpe(net(side, size, gold, k)):+.2f}" for k in MARKUPS) + "."]
    for word, v in (("Long", 1), ("Short", -1)):
        k = side == v
        L.append(f"- {word} months: {k.sum()}, " + (f"average {x[k].mean():+.2%} a month." if k.any() else "none."))
    s = stretches(side, x)
    up, dn = [v for v in s if v > 0], [v for v in s if v <= 0]
    L.append(f"- Stretches in one direction: {len(s)}; {len(up)} made money" +
             (f", average {np.mean(up):+.1f} against {np.mean(dn):+.1f} for the rest (in months of typical risk)" if up and dn else "") +
             f"; median {np.median(s):+.1f}.")
    years = sorted({r.enter.year for r in rows})
    L.append("- By year: " + ", ".join(f"{y} {sum(v for v, r in zip(x, rows) if r.enter.year == y):+.0%}" for y in years) + ".")
    return L


def count_lines(name, rows):
    side, size, _ = arrays(rows)
    return [f"{name}: entered {rows[0].enter}, last left {rows[-1].leave}, {len(rows)} months: long {int((side > 0).sum())}, "
            f"short {int((side < 0).sum())}, not known {int((side == 0).sum())}; {len(stretches(side, size))} stretches; "
            f"size {size.min():.2f} to {size.max():.2f}, median {np.median(size):.2f}, at the cap {int((size == CAP).sum())}"]


def report_lines(spans, bills, head):
    rows = {n: months(px, ends, bills) for n, (px, ends) in spans.items()}
    side, size, gold = arrays(rows["A"])
    light = np.concatenate([net(*arrays(rows[n])) for n in ("B1", "B2")])
    c = checks(side, size, gold, np.array([r.enter.year <= HALF for r in rows["A"]]), light)
    L = ["# GST-1 result: does gold's own 12-month direction pay, after costs?", "", *head, "",
         f"## Verdict: {verdict(c)}", "",
         f"REFUTED means a yearly Sharpe of {RULED_OUT} or more is ruled out; a smaller one is not. Costs are placeholders.", "",
         f"- Span A, {c['n']} months: {c['mean'] * 12:+.2%} a year above Treasury bills, yearly Sharpe {c['sharpe']:+.2f} "
         f"(90% range {c['lo']:+.2f} to {c['hi']:+.2f}), one-sided p {c['p']:.4f}", "",
         "| Check | Result | Passes |", "|---|---|---|"]
    show = (f"p {c['p']:.4f}", f"{c['early'] * 12:+.2%} a year to {HALF}, {c['late'] * 12:+.2%} after", f"{c['no_best'] * 12:+.2%} a year",
            f"{c['beat']:.1%} of {c['copies']}", f"{c['light'] * 12:+.2%} a year over {len(light)} months")
    L += [f"| {k} | {s} | {'yes' if ok else 'no'} |" for (k, ok), s in zip(passed(c).items(), show)]
    L += ["", "```", *sum((count_lines(n, r) for n, r in rows.items()), []), "```"]
    for n, title in (("A", "Span A, the test"), ("B1", "Span B, first part"), ("B2", "Span B, second part")):
        L += described(title, rows[n])
    return L


def counts(archive):
    spans, bills = load(archive)
    for n, (px, ends) in spans.items():
        print("\n".join(count_lines(n, months(px, ends, bills))))


def full(archive):
    if SPEC_SHA is None or H.sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or the file differs); refusing")
    for p in (MARKER, REPORT):
        if os.path.exists(p):
            raise SystemExit(f"{p} exists: this study runs once; refusing")
    if CODE_SHA is None or {f: H.sha(os.path.join(study_paths.PROJECT_ROOT, f)) for f in CODE_FILES} != CODE_SHA:
        raise SystemExit("a file this study uses differs from the freeze; refusing")
    if DATA_SHA is None or {f: H.sha(os.path.join(archive, f)) for f in DATA_FILES} != DATA_SHA:
        raise SystemExit("a data file differs from the freeze; refusing")
    now = datetime.now(H.PT)
    stamp = {"spec": SPEC_SHA, "runner": H.sha(os.path.abspath(__file__)), "data": DATA_SHA, "started": now.isoformat(timespec="seconds")}
    with open(MARKER, "x") as fh:
        json.dump(stamp, fh, indent=1)
    head = [f"Spec sha256 `{SPEC_SHA}`; runner sha256 `{stamp['runner']}`. {DRAWS:,} resamples, seed {SEED}. "
            f"Run {now:%d %b %Y %I:%M %p} PT."]
    lines = report_lines(*load(archive), head)
    with open(REPORT, "x") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def main(argv):
    if len(argv) == 3 and argv[1] in ("counts", "full"):
        {"counts": counts, "full": full}[argv[1]](argv[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
