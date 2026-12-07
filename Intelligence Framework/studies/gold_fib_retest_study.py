"""gold_fib_retest_study.py — FRT-1, gold break-and-retest with Fibonacci
extension targets (docs/specs/gold_fib_retest_spec.md).

usage:
  python3 -I gold_fib_retest_study.py counts <legs_archive_dir> <fred_dir>
  python3 -I gold_fib_retest_study.py full <legs_archive_dir> <fred_dir> <report_md>

counts prints, per cell and era, breaks, voids, 1:3 skips, orders, fills and
cancels with NO R and NO outcome, and without the one-slot rule (the number of
trades after that rule depends on how long trades last, so it is not printed).
full runs once: it refuses if the report file exists, if the spec's bytes are
not the frozen ones, or if any data or rate file's sha256 differs.

Every rule is written for a BUY. A SELL runs the same code on mirrored prices
(every price negated, high and low swapped), so the two sides cannot drift
apart; prices are mapped back only for costs and the report.
"""
import bisect
import csv
import hashlib
import os
import random
import statistics
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "foundation", "tools"))
import history_study_convert as C  # noqa: E402
from gold_rule_costs import held_nights  # noqa: E402
from power_check import bootstrap_lower_bound, bootstrap_upper_bound  # noqa: E402

PT, NY, UTC = ZoneInfo("America/Los_Angeles"), ZoneInfo("America/New_York"), timezone.utc
SPEC = os.path.join(ROOT, "docs", "specs", "gold_fib_retest_spec.md")
SPEC_SHA = None                                   # set at the freeze commit; full refuses while None
DATA = {"D": ("XAU_USD_D.csv", "6202a13d86459d2d3453c31ea9ddf40a3aca44243a6d4ff75bf3d0c165d0e3ca"),
        "H4": ("XAU_USD_H4.csv", "e101117de1af589820a10eb4b5e65b30a4f294e9ee7683ac1baf8a8c02f0011c"),
        "H1": ("XAU_USD_H1.csv", "eabec6652e055540b256aa743971a1a5aa5cbb459e94b4887da6f28b8e02a4be")}
FRED = (("fred_DFEDTAR.csv", "323b6d9fb014cdd8b39eab02025bb37111e9497c75fdd24ea1731ed3f360376c"),
        ("fred_DFEDTARU.csv", "8bf90ca4b8af7803315cec97a19bc1547e3369212d5dadcb01f4021eda4e8080"))
EVENTS = os.path.join(HERE, "us_events_2005_2013.csv")
FOMC = os.path.join(HERE, "fomc_statement_times_2006_2013.csv")
ERAS = ("STUDY", "USED")
EXAM = ("2014-01-01", "2021-04-25")
GOLD_START = "2006-03-20T22:00"

SPREAD = 0.50                 # §2 round trip, dollars (placeholder; no venue, J5)
MARKUP = 2.5                  # §2 financing markup, % a year
STOP_ATR = 0.30               # §3.4 stop = level - 0.30 daily ATR
MIN_RR = 3.0                  # §3.4 the owner's 1:3 rule
TP1, TP2 = 0.27, 0.618        # §3.3 extension beyond B, in units of (B - A)
ATR_N, TREND_N = 14, 65       # §3.4 ATR sessions; §7.6 13-week direction in sessions
CELLS = {"S": {"tf": "H4", "k": 4, "bar": timedelta(hours=4), "window": 30, "hold": 120},
         "D": {"tf": "H1", "k": 5, "bar": timedelta(hours=1)}}
ALPHA = 1 - (1 - 0.05) ** 0.5                     # Šidák, family of two (0.025321)
CONF_LOWER, CONF_UPPER = 1 - ALPHA, 0.90
REFUTE_LINE, MIN_N = 0.05, 20
RESAMPLES, SEED = 20000, 7
SUFFIX = "placeholder costs; no venue (J5)"
H1BAR = timedelta(hours=1)


# ── data ─────────────────────────────────────────────────────────────────────

def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def check(path, want):
    got = sha(path)
    if got != want:
        raise SystemExit(f"{path}: sha256 {got} is not the pinned {want}; refusing")


def load(path, want=None):
    """{era: [(utc time, o, h, l, c), ...] sorted}. FORWARD rows and rows before
    GOLD_START are skipped; any row dated in the sealed span is refused."""
    if want:
        check(path, want)
    out = {e: [] for e in ERAS}
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            t = r["time_utc"]
            if EXAM[0] <= t[:10] <= EXAM[1]:
                raise SystemExit(f"{path}: row {t} lies in the sealed span {EXAM}; refusing")
            if r["span"] not in out or t < GOLD_START:
                continue
            out[r["span"]].append((datetime.fromisoformat(t), float(r["o"]), float(r["h"]),
                                   float(r["l"]), float(r["c"])))
    for e in out:
        out[e].sort()
    return out


def load_rates(fred_dir, pins=FRED):
    """Sorted [(date, % rate)]: the Fed target to 2008-12-15, the upper bound after."""
    rows = []
    for name, want in pins:
        p = os.path.join(fred_dir, name)
        if want:
            check(p, want)
        with open(p, newline="") as fh:
            for r in csv.reader(fh):
                if r[0] == "observation_date" or not r[1] or r[1] == ".":
                    continue
                rows.append((datetime.fromisoformat(r[0]).date(), float(r[1])))
    rows.sort()
    return rows


def rate_on(rates, day):
    k = bisect.bisect_right(rates, (day, float("inf"))) - 1
    if k < 0:
        raise SystemExit(f"no Fed rate on or before {day}")
    return rates[k][1]


def load_events():
    """UTC times of US jobs, CPI and Fed statements (§7.4)."""
    out = []
    with open(EVENTS, newline="") as fh:
        for r in csv.DictReader(fh):
            if r["event"] in ("NFP", "CPI"):
                hh, mm = (r["time_et"] or "08:30").split(":")
                d = datetime.fromisoformat(r["date"])
                out.append(datetime(d.year, d.month, d.day, int(hh), int(mm), tzinfo=NY).astimezone(UTC))
    with open(FOMC, newline="") as fh:
        for r in csv.DictReader(fh):
            hh, mm = (r["time_et"] or "14:15").split(":")
            d = datetime.fromisoformat(r["date"])
            out.append(datetime(d.year, d.month, d.day, int(hh), int(mm), tzinfo=NY).astimezone(UTC))
    return sorted(out)


def mirror(bars):
    """Every price negated, high and low swapped: a SELL becomes a BUY."""
    return [(t, -o, -l, -h, -c) for t, o, h, l, c in bars]


# ── sessions and ATR ─────────────────────────────────────────────────────────

def session_table(dbars):
    """(session days, closes, true ranges with TR[0] None) of one era's D bars."""
    days = [C.session_day(b[0]) for b in dbars]
    closes = [b[4] for b in dbars]
    trs = [None] + [max(dbars[k][2] - dbars[k][3], abs(dbars[k][2] - closes[k - 1]),
                        abs(dbars[k][3] - closes[k - 1])) for k in range(1, len(dbars))]
    return days, closes, trs


def atr_before(sess, sday):
    """Simple mean true range of the ATR_N sessions completed before sday."""
    days, _, trs = sess
    k = bisect.bisect_left(days, sday)
    return statistics.fmean(trs[k - ATR_N:k]) if k - ATR_N >= 1 else None


def trend_before(sess, sday):
    days, closes, _ = sess
    k = bisect.bisect_left(days, sday)
    if k - 1 - TREND_N < 0:
        return None
    d = closes[k - 1] - closes[k - 1 - TREND_N]
    return 1 if d > 0 else -1 if d < 0 else 0


def session_close(t):
    """17:00 New York at the end of the session holding instant t."""
    d = C.session_day(t)
    return datetime(d.year, d.month, d.day, 17, 0, tzinfo=NY).astimezone(UTC)


# ── structure (§3.1–3.3), long space ─────────────────────────────────────────

def swing_highs(H, k):
    """Indices i whose high is strictly above the k highs on each side.
    Swing i is known only from the close of bar i + k."""
    return [i for i in range(k, len(H) - k)
            if all(H[i] > H[j] for j in range(i - k, i + k + 1) if j != i)]


def find_setups(bars, k):
    """Breaks of the latest confirmed swing high, long space. Each setup:
    level, level_i, break_i, B_i, conf_i, A, B, void (None or a reason).
    Uses bars up to conf_i only (§8; the truncation test proves it)."""
    H = [b[2] for b in bars]
    L = [b[3] for b in bars]
    Cl = [b[4] for b in bars]
    hs = swing_highs(H, k)
    out = []
    p, level_i, broken = 0, None, True
    for j in range(len(bars)):
        while p < len(hs) and hs[p] + k < j:          # confirmed before bar j
            level_i, broken = hs[p], False
            p += 1
        if level_i is None or broken or Cl[j] <= H[level_i]:
            continue
        broken = True
        level = H[level_i]
        s = {"level": level, "level_i": level_i, "break_i": j, "void": None}
        if p >= len(hs):                              # no later swing high in the data
            s["void"] = "no_extreme_in_data"
            out.append(s)
            continue
        bi = hs[p]                                    # first swing confirmed at or after bar j
        s.update(B_i=bi, conf_i=bi + k, B=H[bi], A=min(L[level_i:bi + 1]))
        if s["B"] <= level:
            s["void"] = "extreme_not_above_level"
        else:
            for m in range(j + 1, bi + k + 1):
                if Cl[m] < level:
                    s["void"] = "failed_break"
                    break
        s["min_low_to_conf"] = min(L[j + 1:bi + k + 1]) if bi + k > j else None
        out.append(s)
    return out


def targets(s):
    leg = s["B"] - s["A"]
    return s["B"] + TP1 * leg, s["B"] + TP2 * leg


# ── execution on 1-hour bars (§3.4–3.5), long space ──────────────────────────

def fill(h1, start, deadline, level, stop, tp1):
    """Wait for the retest. Returns (status, index): filled / cancel_tp /
    cancel_window / gap_through_stop / end_of_data."""
    i = start
    while i < len(h1):
        t, o, h, lo, c = h1[i]
        if t >= deadline:
            return "cancel_window", i
        if lo <= level:
            if o <= stop:
                return "gap_through_stop", i
            return "filled", i
        if h >= tp1:
            return "cancel_tp", i
        i += 1
    return "end_of_data", i


def manage(h1, fi, entry, level, stop, target, xi, track=False):
    """Exit after a fill at bar fi. xi = index of the time-exit bar.
    Returns (exit index, exit price, how, max high) or None if the data ends."""
    t, o, h, lo, c = h1[fi]
    mfe = h
    if lo <= stop:
        return fi, stop, "stop", mfe
    if o <= level and h >= target:
        return fi, target, "target", mfe
    if fi >= xi:
        return fi, c, "time", mfe
    for j in range(fi + 1, len(h1)):
        t, o, h, lo, c = h1[j]
        if o <= stop:
            return j, o, "stop_gap", mfe
        if lo <= stop:
            return j, stop, "stop", mfe
        if o >= target:
            return j, o, "target_gap", max(mfe, h) if track else mfe
        if h >= target:
            return j, target, "target", max(mfe, h) if track else mfe
        mfe = max(mfe, h)
        if j >= xi:
            return j, c, "time", mfe
    return None


def time_exit_index(h1, times, fi, cell):
    if cell == "S":
        return fi + CELLS["S"]["hold"]
    close = session_close(h1[fi][0])
    return bisect.bisect_left(times, close) - 1      # last bar opening before the roll


# ── one era, one cell ────────────────────────────────────────────────────────

def build_orders(sbars, cell, sess):
    """Every setup of both sides with its order (or skip reason), in order-time
    order. Prices in each side's own long space."""
    cfg = CELLS[cell]
    orders = []
    for side, bars in (("long", sbars), ("short", mirror(sbars))):
        for s in find_setups(bars, cfg["k"]):
            s["side"] = side
            if s["void"]:
                orders.append(s)
                continue
            s["order_t"] = bars[s["conf_i"]][0] + cfg["bar"]
            atr = atr_before(sess, C.session_day(s["order_t"]))
            if atr is None:
                s["void"] = "no_atr"
                orders.append(s)
                continue
            s["atr"] = atr
            s["stop"] = s["level"] - STOP_ATR * atr
            if s["min_low_to_conf"] is not None and s["min_low_to_conf"] <= s["stop"]:
                s["void"] = "stop_before_order"
                orders.append(s)
                continue
            s["tp1"], s["tp2"] = targets(s)
            s["rr"] = (s["tp1"] - s["level"] - SPREAD) / (s["level"] - s["stop"] + SPREAD)
            if s["rr"] < MIN_RR:
                s["void"] = "below_1to3"
            if cell == "S":
                s["deadline"] = bars[min(s["conf_i"] + cfg["window"], len(bars) - 1)][0] + cfg["bar"]
                if s["conf_i"] + cfg["window"] >= len(bars):
                    s["deadline"] = datetime.max.replace(tzinfo=UTC)
            else:
                s["deadline"] = session_close(s["order_t"])
            orders.append(s)
    orders.sort(key=lambda s: (s.get("order_t") or sbars[s["break_i"]][0], s["break_i"], s["side"]))
    return orders


def financing(side, entry_px, t_in, t_out, rates):
    n = held_nights(t_in, t_out)
    if n == 0:
        return 0.0
    pct = (rate_on(rates, t_in.astimezone(NY).date()) + MARKUP) if side == "long" else MARKUP
    return abs(entry_px) * pct / 100 / 365 * n


def r_value(side, entry, exit_px, stop, t_in, t_out, rates):
    fin = financing(side, entry, t_in, t_out, rates)
    return (exit_px - entry - SPREAD - fin) / (entry - stop), fin


def run_cell(h1, sbars, dbars, cell, rates, events=(), slot=True, rng_seed=SEED, rr_out=None):
    """Returns (trades, counts). With slot=False, every non-void order is
    simulated for its fill only (counts mode: no exit, no R)."""
    sess = session_table(dbars)
    h1m = mirror(h1)
    times = [b[0] for b in h1]
    cnt = Counter()
    trades = []
    busy_until = None
    for s in build_orders(sbars, cell, sess):
        cnt["breaks"] += 1
        cnt[f"breaks_{s['side']}"] += 1
        if s["void"]:
            cnt["void_" + s["void"]] += 1
            continue
        if slot and busy_until is not None and s["order_t"] < busy_until:
            cnt["skip_slot"] += 1
            continue
        cnt["orders"] += 1
        bars = h1 if s["side"] == "long" else h1m
        start = bisect.bisect_left(times, s["order_t"])
        status, fi = fill(bars, start, s["deadline"], s["level"], s["stop"], s["tp1"])
        cnt[status] += 1
        if status != "filled":
            if status == "cancel_window":
                busy_until = s["deadline"]
            elif status == "end_of_data":
                busy_until = datetime.max.replace(tzinfo=UTC)
            else:
                busy_until = times[fi] + H1BAR
            continue
        cnt[f"filled_{s['side']}"] += 1
        if not slot:
            if rr_out is not None:
                rr_out.append(s["rr"])
            continue
        entry = min(bars[fi][1], s["level"])
        xi = time_exit_index(bars, times, fi, cell)
        res = manage(bars, fi, entry, s["level"], s["stop"], s["tp1"], xi)
        if res is None:
            cnt["open_at_end"] += 1
            busy_until = datetime.max.replace(tzinfo=UTC)
            continue
        ei, epx, how, _ = res
        t_in, t_out = bars[fi][0], bars[ei][0] + H1BAR
        r, fin = r_value(s["side"], entry, epx, s["stop"], t_in, t_out, rates)
        busy_until = t_out
        tr = {"side": s["side"], "t_in": t_in, "t_out": t_out, "entry": entry, "stop": s["stop"],
              "level": s["level"], "A": s["A"], "B": s["B"], "tp1": s["tp1"], "tp2": s["tp2"],
              "rr": s["rr"], "exit": epx, "how": how, "r": r, "fin": fin, "atr": s["atr"],
              "wait_h": (t_in - s["order_t"]).total_seconds() / 3600}
        res2 = manage(bars, fi, entry, s["level"], s["stop"], s["tp2"], xi)
        tr["r_tp2"] = (r_value(s["side"], entry, res2[1], s["stop"], t_in, bars[res2[0]][0] + H1BAR, rates)[0]
                       if res2 else None)
        res3 = manage(bars, fi, entry, s["level"], s["stop"], float("inf"), xi, track=True)
        leg = s["B"] - s["A"]
        tr["run_fib"] = (res3[3] - s["B"]) / leg if res3 else None
        tr["trend"] = trend_before(sess, C.session_day(s["order_t"]))
        if tr["trend"] is not None and s["side"] == "short":
            tr["trend"] = -tr["trend"]
        tr["news"] = any(t_in <= ev < t_out for ev in events)
        tr["pt_hour"] = t_in.astimezone(PT).hour
        trades.append(tr)
    add_controls(trades, h1, h1m, times, cell, rates, rng_seed)
    return trades, cnt


def add_controls(trades, h1, h1m, times, cell, rates, seed):
    """§4.3: same side, distances, time exit and costs, entered at the close of
    a random 1-hour bar in the same calendar month."""
    rng = random.Random(seed)
    by_month = {}
    for i, b in enumerate(h1):
        by_month.setdefault((b[0].year, b[0].month), []).append(i)
    for tr in trades:
        bars = h1 if tr["side"] == "long" else h1m
        fi = bisect.bisect_left(times, tr["t_in"])
        pool = [i for i in by_month[(tr["t_in"].year, tr["t_in"].month)] if i != fi and i + 1 < len(bars)]
        if cell == "D":
            pool = [i for i in pool if session_close(times[i] + H1BAR) > times[i] + H1BAR
                    and C.session_day(times[i] + H1BAR) == C.session_day(times[i + 1])]
        tr["r_control"] = None
        while pool:
            r_i = pool.pop(rng.randrange(len(pool)))
            entry = bars[r_i][4]
            d = tr["entry"] - tr["stop"]
            stop, target = entry - d, entry + (tr["tp1"] - tr["entry"])
            xi = r_i + CELLS["S"]["hold"] if cell == "S" else time_exit_index(bars, times, r_i + 1, "D")
            res = manage_from_close(bars, r_i, stop, target, xi)
            if res is None:
                continue
            ei, epx = res
            tr["r_control"] = r_value(tr["side"], entry, epx, stop, times[r_i] + H1BAR,
                                      times[ei] + H1BAR, rates)[0]
            break


def manage_from_close(bars, r_i, stop, target, xi):
    for j in range(r_i + 1, len(bars)):
        t, o, h, lo, c = bars[j]
        if o <= stop:
            return j, o
        if lo <= stop:
            return j, stop
        if o >= target:
            return j, o
        if h >= target:
            return j, target
        if j >= xi:
            return j, c
    return None


# ── statistics and verdicts (§4) ─────────────────────────────────────────────

def max_drawdown(rs):
    peak = cum = dd = 0.0
    for r in rs:
        cum += r
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return dd


def stats(rs):
    n = len(rs)
    s = {"n": n}
    if n == 0:
        return s
    s.update(mean=statistics.fmean(rs), median=statistics.median(rs),
             sd=statistics.stdev(rs) if n > 1 else 0.0, win=sum(r > 0 for r in rs) / n,
             no_best=statistics.fmean(sorted(rs)[:-1]) if n > 1 else None, maxdd=max_drawdown(rs))
    if n >= MIN_N:
        s["lower"] = bootstrap_lower_bound(rs, conf=CONF_LOWER, iters=RESAMPLES, seed=SEED)
        s["upper"] = bootstrap_upper_bound(rs, conf=CONF_UPPER, iters=RESAMPLES, seed=SEED)
    return s


def verdict(s, control_mean):
    if s["n"] < MIN_N:
        return "INSUFFICIENT"
    if s["lower"] > 0 and s["no_best"] > 0 and control_mean is not None and s["mean"] > control_mean:
        return "SUPPORTED"
    if s["upper"] < REFUTE_LINE:
        return "REFUTED"
    return "INCONCLUSIVE"


def fmt(s):
    if s["n"] == 0:
        return "N 0"
    out = (f"N {s['n']}; mean {s['mean']:+.3f}R; median {s['median']:+.3f}R; SD {s['sd']:.3f}R; "
           f"win {s['win']:.1%}; mean without best {s['no_best']:+.3f}R; max drawdown {s['maxdd']:.1f}R"
           if s["n"] > 1 else f"N 1; R {s['mean']:+.3f}")
    if "lower" in s:
        out += f"; 97.47% lower {s['lower']:+.3f}R; 90% upper {s['upper']:+.3f}R"
    return out


# ── modes ────────────────────────────────────────────────────────────────────

def load_all(arch):
    return {tf: load(os.path.join(arch, name), want) for tf, (name, want) in DATA.items()}


def counts(arch, fred):
    data = load_all(arch)
    rates = load_rates(fred)
    print("FRT-1 counts: no R, no outcome, no one-slot rule.\n")
    for era in ERAS:
        h1, dd = data["H1"][era], data["D"][era]
        print(f"== {era}: H1 {len(h1)} bars, {h1[0][0]:%Y-%m-%d} -> {h1[-1][0]:%Y-%m-%d}")
        for cell in CELLS:
            sb = data[CELLS[cell]["tf"]][era]
            rr = []
            _, cnt = run_cell(h1, sb, dd, cell, rates, slot=False, rr_out=rr)
            print(f"  cell {cell}: " + "; ".join(f"{k} {v}" for k, v in sorted(cnt.items())))
            if len(rr) >= 4:
                q = statistics.quantiles(rr, n=4)
                print(f"    reward:risk at order, filled orders: p25 {q[0]:.2f}, median {q[1]:.2f}, p75 {q[2]:.2f}, "
                      f"mean {statistics.fmean(rr):.2f}; zero-edge SD if every trade ends at stop or target "
                      f"= sqrt(mean) {statistics.fmean(rr) ** 0.5:.2f}R (an upper figure: time exits shrink it)")
        print()


def full(arch, fred, report):
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: FRT-1 runs once; refusing")
    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    data = load_all(arch)
    rates = load_rates(fred)
    events = load_events()
    lines = [f"# FRT-1 result (run {datetime.now(PT):%a %d %b %Y %I:%M %p} PT)", "",
             f"Spec sha256 {SPEC_SHA}. Costs: spread ${SPREAD:.2f} round trip; financing longs Fed target "
             f"+ {MARKUP}%, shorts {MARKUP}%. {SUFFIX}.", ""]
    for era in ERAS:
        h1, dd = data["H1"][era], data["D"][era]
        lines.append(f"## {era}" + (" (verdict data)" if era == "STUDY" else " (learning only, no verdict)"))
        for cell in CELLS:
            trades, cnt = run_cell(h1, data[CELLS[cell]["tf"]][era], dd, cell, rates, events)
            rs = [t["r"] for t in trades]
            ctl = [t["r_control"] for t in trades if t["r_control"] is not None]
            s = stats(rs)
            cm = statistics.fmean(ctl) if ctl else None
            lines += ["", f"### Cell {cell}", "", "Counts: " + "; ".join(f"{k} {v}" for k, v in sorted(cnt.items())),
                      "", f"- TP1 (-0.27), all trades: {fmt(s)}",
                      f"- TP1 hit: {sum(t['how'].startswith('target') for t in trades)} of {len(trades)}"]
            if ctl:
                diffs = [t["r"] - t["r_control"] for t in trades if t["r_control"] is not None]
                lines.append(f"- Control (random entry, same month/side/distances): N {len(ctl)}; mean {cm:+.3f}R; "
                             f"trade minus control mean {statistics.fmean(diffs):+.3f}R"
                             + (f", 90% interval [{bootstrap_lower_bound(diffs, 0.95, RESAMPLES, SEED):+.3f}, "
                                f"{bootstrap_upper_bound(diffs, 0.95, RESAMPLES, SEED):+.3f}]" if len(diffs) >= MIN_N else ""))
            if era == "STUDY":
                lines.append(f"- **VERDICT {cell}-TP1: {verdict(s, cm) if s['n'] else 'INSUFFICIENT'} ({SUFFIX})**")
            lines.append("")
            lines.append("Side results (never change a verdict):")
            for side in ("long", "short"):
                sub = [t for t in trades if t["side"] == side]
                c2 = [t["r_control"] for t in sub if t["r_control"] is not None]
                lines.append(f"- {side}: {fmt(stats([t['r'] for t in sub]))}"
                             + (f"; control mean {statistics.fmean(c2):+.3f}R" if c2 else ""))
            t2 = [t["r_tp2"] for t in trades if t["r_tp2"] is not None]
            lines.append(f"- TP2 (-0.618) stretch exit, same fills: {fmt(stats(t2))}")
            runs = [t["run_fib"] for t in trades if t["run_fib"] is not None]
            if runs:
                lines.append("- Ran beyond B before the stop or time exit: "
                             + "; ".join(f"{lab} {sum(x >= v for x in runs) / len(runs):.1%}"
                                         for lab, v in (("-0.27", TP1), ("-0.618", TP2), ("-1.0", 1.0))))
            for lab, f in (("news in hold", lambda t: t["news"]), ("no news in hold", lambda t: not t["news"]),
                           ("with 13-week direction", lambda t: t["trend"] == 1),
                           ("against 13-week direction", lambda t: t["trend"] == -1)):
                lines.append(f"- {lab}: {fmt(stats([t['r'] for t in trades if f(t)]))}")
            for lab, hrs in (("3-9 PM PT", range(15, 21)), ("9 PM-3 AM PT", (21, 22, 23, 0, 1, 2)),
                             ("3-9 AM PT", range(3, 9)), ("9 AM-3 PM PT", range(9, 15))):
                lines.append(f"- entries {lab}: {fmt(stats([t['r'] for t in trades if t['pt_hour'] in hrs]))}")
            if trades:
                lines.append(f"- hours from order to fill: median {statistics.median(t['wait_h'] for t in trades):.0f}; "
                             f"reward:risk at order median {statistics.median(t['rr'] for t in trades):.2f}; "
                             f"exits " + ", ".join(f"{k} {v}" for k, v in Counter(t['how'] for t in trades).items()))
        lines.append("")
    text = "\n".join(lines) + "\n"
    with open(report, "x") as fh:
        fh.write(text)
    print(text)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "counts":
        counts(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 5 and sys.argv[1] == "full":
        full(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        raise SystemExit(__doc__)
