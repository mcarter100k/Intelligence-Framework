"""gold_fib_retest_study.py — FRT-1, gold break-and-retest with Fibonacci
extension targets (docs/specs/gold_fib_retest_spec.md).

usage:
  python3 -I gold_fib_retest_study.py counts <legs_archive_dir> <fred_dir>
  python3 -I gold_fib_retest_study.py full <legs_archive_dir> <fred_dir> <report_md>

counts prints, per cell and era, breaks, orders, entries, cancels and kills
with NO R and NO outcome: once without the one-slot rule (an upper bound on
N), and once with the slot held by every order to its deadline and every
entry to its time exit (an outcome-free lower bound on N). full runs once: it
refuses if the report file exists, if the spec's bytes are not the frozen
ones, or if any data or rate file's sha256 differs.

Every rule is written for a BUY. A SELL runs the same code on mirrored prices
(every price negated, high and low swapped), so the two sides cannot drift
apart; a hand-built SELL test checks the mirror independently.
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
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
ROOT = study_paths.PROJECT_ROOT
sys.path.insert(0, os.path.join(ROOT, "foundation", "tools"))
import history_study_convert as C  # noqa: E402
from gold_rule_costs import held_nights  # noqa: E402
from power_check import bootstrap_lower_bound, bootstrap_upper_bound  # noqa: E402

PT, NY, UTC = ZoneInfo("America/Los_Angeles"), ZoneInfo("America/New_York"), timezone.utc
SPEC = os.path.join(ROOT, "docs", "specs", "gold_fib_retest_spec.md")
# 2026-12-10 owner ruling (gold only): spec background lines removed, no rule changed;
# old -> new: 7e9f46d9fa7b0da888f875c636cbd45848f18d58e0fb1bed84bac86e48d5d152 (as frozen and run; git 9e97244) -> 58fd73396af041e9876381c2df7a12e44ead563a7d8f2d4a448a711885674e0e
SPEC_SHA = "58fd73396af041e9876381c2df7a12e44ead563a7d8f2d4a448a711885674e0e"                 # frozen 2026-12-06 (owner sign-off)
DATA = {"D": ("XAU_USD_D.csv", "6202a13d86459d2d3453c31ea9ddf40a3aca44243a6d4ff75bf3d0c165d0e3ca"),
        "H4": ("XAU_USD_H4.csv", "e101117de1af589820a10eb4b5e65b30a4f294e9ee7683ac1baf8a8c02f0011c"),
        "H1": ("XAU_USD_H1.csv", "eabec6652e055540b256aa743971a1a5aa5cbb459e94b4887da6f28b8e02a4be")}
FRED = (("fred_DFEDTAR.csv", "323b6d9fb014cdd8b39eab02025bb37111e9497c75fdd24ea1731ed3f360376c"),
        ("fred_DFEDTARU.csv", "8bf90ca4b8af7803315cec97a19bc1547e3369212d5dadcb01f4021eda4e8080"))
EVENTS = os.path.join(study_paths.EVENT_TABLES, "us_events_2005_2013.csv")
FOMC = os.path.join(study_paths.EVENT_TABLES, "fomc_statement_times_2006_2013.csv")
ERAS = ("STUDY", "USED")
EXAM = ("2014-01-01", "2021-04-25")
GOLD_START = "2006-03-20T22:00"

SPREAD = 0.50                 # §2 round trip, dollars (placeholder; no venue, J5)
SPREAD_STRESS, SPREAD_PCT = 1.00, 0.00012          # §7 side results (GMW-1's values)
MARKUP = 2.5                  # §2 financing markup, % a year
STOP_ATR = 0.30               # §3.4 S stop = level - 0.30 daily ATR
D_BUFFER_ATR = 0.05           # §3.5 D stop = retest low - 0.05 daily ATR ...
D_MIN_STOP_ATR = 0.10         # ... never nearer the entry than 0.10 daily ATR
MAX_STOP_ATR = 1.5            # §3.5 D skipped if its stop is farther than 1.5 daily ATR
MIN_RR = 3.0                  # §3.4 the owner's 1:3 rule
TP1, TP2 = 0.27, 0.618        # §3.3 extension beyond B, in units of (B - A)
ATR_N, TREND_N = 14, 65       # ATR sessions; §7 13-week direction in sessions
CELLS = {"S": {"tf": "H4", "k": 4, "bar": timedelta(hours=4), "window_bars": 30, "hold_bars": 120},
         "D": {"tf": "H1", "k": 5, "bar": timedelta(hours=1), "window": timedelta(hours=24),
               "hold": timedelta(hours=24)}}
ALPHA = 1 - (1 - 0.05) ** 0.5                     # Šidák, family of two (0.025321)
CONF_LOWER, CONF_UPPER, CONF_DRIFT = 1 - ALPHA, 0.90, 0.90
REFUTE_LINE, MIN_N = 0.05, 20
RESAMPLES, SEED = 20000, 7
SUFFIX = "placeholder costs; no venue (J5)"
H1BAR = timedelta(hours=1)
NEVER = datetime.max.replace(tzinfo=UTC)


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
    """UTC times of US jobs, CPI and Fed statements (§7)."""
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
    """+1 / -1 / 0: the last completed session's close vs TREND_N sessions before it."""
    days, closes, _ = sess
    k = bisect.bisect_left(days, sday)
    if k - 1 - TREND_N < 0:
        return None
    d = closes[k - 1] - closes[k - 1 - TREND_N]
    return 1 if d > 0 else -1 if d < 0 else 0


# ── structure (§3.1–3.2), long space ─────────────────────────────────────────

def swing_highs(H, k):
    """Indices i whose high is strictly above the k highs on each side.
    Swing i is known only from the close of bar i + k."""
    return [i for i in range(k, len(H) - k)
            if all(H[i] > H[j] for j in range(i - k, i + k + 1) if j != i)]


def find_setups(bars, k):
    """Breaks of the latest confirmed swing high, long space: level, level_i,
    break_i, A (lowest low from the level's swing bar to the break bar), B0
    (the break bar's high). Each setup is decided at the break bar's close and
    reads no later bar (the truncation test proves it)."""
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
        out.append({"level": H[level_i], "level_i": level_i, "break_i": j,
                    "A": min(L[level_i:j + 1]), "B0": H[j]})
    return out


def tp(B, A, x):
    return B + x * (B - A)


# ── waiting for the retest (§3.4 S, §3.5 D), long space, on 1-hour bars ──────

def wait_s(h1, start, deadline, s, atr, off=0.0):
    """S: a buy limit at the level from the break close. The extreme B runs
    (highest high of the bars before the current one) until the entry and is
    then frozen. A touch enters only if TP1 from that B gives 1:3; otherwise
    the order waits, and dies if price trades through the stop line.
    off: half spread for the literal bid/ask side result (0 for the verdict)."""
    level, A = s["level"], s["A"]
    stop = level - STOP_ATR * atr
    B = s["B0"]
    for i in range(start, len(h1)):
        t, o, h, lo, c = h1[i]
        if t >= deadline:
            return "cancel_window", {"i": i}
        tp1 = tp(B, A, TP1)
        if lo <= level - off:
            rr = (tp1 - level - SPREAD) / (level - stop + SPREAD)
            if rr >= MIN_RR:
                if o <= stop + off:
                    return "gap_through_stop", {"i": i}
                return "entered", {"i": i, "entry": min(o + off, level), "stop": stop, "B": B,
                                   "risk": level - stop, "rr": rr, "on_bar": True}
            if lo <= stop:
                return "killed_stop_line", {"i": i}
        elif h >= tp1 + off:
            return "cancel_tp", {"i": i}
        B = max(B, h)
    return "end_of_data", {"i": len(h1)}


def wait_d(h1, start, deadline, s, atr, off=0.0):
    """D: after the break, wait for a touch of the level (B frozen at the touch,
    from the bars before it); track the retest low; enter at the close of the
    first bar closing back above the level. Stop = retest low - 0.05 ATR, never
    nearer the entry than 0.10 ATR. Killed if price trades at or below the
    impulse origin A before entry."""
    level, A = s["level"], s["A"]
    B, rlow = s["B0"], None
    for i in range(start, len(h1)):
        t, o, h, lo, c = h1[i]
        if t >= deadline:
            return "cancel_window", {"i": i}
        if rlow is None:
            if lo <= level:
                rlow = lo
            elif h >= tp(B, A, TP1):
                return "cancel_tp", {"i": i}
            else:
                B = max(B, h)
                continue
        rlow = min(rlow, lo)
        if lo <= A:
            return "killed_origin", {"i": i}
        if c > level + off:
            entry = c + off
            stop = min(rlow - D_BUFFER_ATR * atr, entry - D_MIN_STOP_ATR * atr)
            if entry - stop > MAX_STOP_ATR * atr:
                return "stop_too_wide", {"i": i}
            rr = (tp(B, A, TP1) - entry - SPREAD) / (entry - stop + SPREAD)
            if rr < MIN_RR:
                return "below_1to3", {"i": i, "rr": rr}
            return "entered", {"i": i, "entry": entry, "stop": stop, "B": B, "risk": entry - stop,
                               "rr": rr, "on_bar": False}
    return "end_of_data", {"i": len(h1)}


# ── managing the trade (§3.6), long space ────────────────────────────────────

def manage(h1, fi, entry, stop, target, xi, on_bar, level=None, off=0.0):
    """Exit after an entry at bar fi. on_bar: the entry happened inside bar fi
    (S limit), so bar fi is checked too; otherwise management starts at fi+1
    (D and controls, entered at fi's close). xi = index of the time-exit bar.
    Returns (exit index, exit price, how, highest high) or None if the data ends."""
    mfe = entry
    if on_bar:
        t, o, h, lo, c = h1[fi]
        mfe = h
        if lo <= stop + off:
            return fi, stop, "stop", mfe
        if o <= level - off and h >= target + off:
            return fi, target, "target", mfe
        if fi >= xi:
            return fi, c - off, "time", mfe
    for j in range(fi + 1, len(h1)):
        t, o, h, lo, c = h1[j]
        if o <= stop + off:
            return j, o - off, "stop_gap", mfe
        if lo <= stop + off:
            return j, stop, "stop", mfe
        if o >= target + off:
            return j, o - off, "target_gap", max(mfe, h)
        if h >= target + off:
            return j, target, "target", max(mfe, h)
        mfe = max(mfe, h)
        if j >= xi:
            return j, c - off, "time", mfe
    return None


def time_exit_index(times, fi, cell, entry_t):
    """S: the 120th 1-hour bar after the entry bar. D: the last bar closing at
    or before entry + 24 hours."""
    if cell == "S":
        return fi + CELLS["S"]["hold_bars"]
    return bisect.bisect_right(times, entry_t + CELLS["D"]["hold"] - H1BAR) - 1


# ── costs ────────────────────────────────────────────────────────────────────

def financing(side, entry_px, t_in, t_out, rates):
    n = held_nights(t_in, t_out)
    if n == 0:
        return 0.0
    pct = (rate_on(rates, t_in.astimezone(NY).date()) + MARKUP) if side == "long" else MARKUP
    return abs(entry_px) * pct / 100 / 365 * n


def r_value(gross, spread, fin, risk):
    """R on the PLANNED risk: position size is fixed when the order is set."""
    return (gross - spread - fin) / risk


# ── one era, one cell ────────────────────────────────────────────────────────

def build_setups(sbars, cell, sess):
    """Every break of both sides with its order time, ATR and deadline (long
    space per side), sorted by order time; long before short on a tie."""
    cfg = CELLS[cell]
    out = []
    for side, bars in (("long", sbars), ("short", mirror(sbars))):
        for s in find_setups(bars, cfg["k"]):
            s["side"] = side
            s["order_t"] = bars[s["break_i"]][0] + cfg["bar"]
            s["atr"] = atr_before(sess, C.session_day(s["order_t"]))
            if cell == "S":
                d = s["break_i"] + cfg["window_bars"]
                s["deadline"] = bars[d][0] + cfg["bar"] if d < len(bars) else NEVER
            else:
                s["deadline"] = s["order_t"] + cfg["window"]
            out.append(s)
    out.sort(key=lambda s: (s["order_t"], s["side"]))
    return out


def run_cell(h1, sbars, dbars, cell, rates, events=(), mode="full", rng_seed=SEED):
    """mode "full": the slot rule, trades with R and side results. mode
    "counts": no slot, waits only (no exit, no R). mode "floor": the slot held
    by every order to its deadline and every entry to its time exit (an
    outcome-free lower bound on N; no exit, no R). Returns (trades, counts)."""
    sess = session_table(dbars)
    h1m = mirror(h1)
    times = [b[0] for b in h1]
    cnt = Counter()
    trades = []
    busy_until = None
    waiter = wait_s if cell == "S" else wait_d
    for s in build_setups(sbars, cell, sess):
        cnt["breaks"] += 1
        if s["atr"] is None:
            cnt["no_atr"] += 1
            continue
        if mode != "counts" and busy_until is not None and s["order_t"] < busy_until:
            cnt["skip_slot"] += 1
            continue
        cnt["orders"] += 1
        bars = h1 if s["side"] == "long" else h1m
        start = bisect.bisect_left(times, s["order_t"])
        status, w = waiter(bars, start, s["deadline"], s, s["atr"])
        cnt[status] += 1
        i = w["i"]
        if status != "entered":
            if status == "cancel_window" or mode == "floor":
                busy_until = s["deadline"]
            elif status == "end_of_data":
                busy_until = NEVER
            else:
                busy_until = times[i] + H1BAR
            continue
        cnt[f"entered_{s['side']}"] += 1
        if w["on_bar"] and bars[i][1] < s["level"]:
            cnt["gap_fills"] += 1
        entry_t = times[i] if w["on_bar"] else times[i] + H1BAR
        xi = time_exit_index(times, i, cell, entry_t)
        if mode == "counts":
            continue
        if mode == "floor":
            busy_until = times[xi] + H1BAR if xi < len(times) else NEVER
            trades.append({"rr": w["rr"]})
            continue
        stop, B = w["stop"], w["B"]
        tp1, tp2 = tp(B, s["A"], TP1), tp(B, s["A"], TP2)
        res = manage(bars, i, w["entry"], stop, tp1, xi, w["on_bar"], s["level"])
        if res is None:
            cnt["open_at_end"] += 1
            busy_until = NEVER
            continue
        ei, epx, how, _ = res
        t_out = times[ei] + H1BAR
        fin = financing(s["side"], w["entry"], entry_t, t_out, rates)
        gross = epx - w["entry"]
        tr = {"side": s["side"], "t_in": entry_t, "t_out": t_out, "entry": w["entry"], "stop": stop,
              "level": s["level"], "A": s["A"], "B": B, "tp1": tp1, "tp2": tp2, "rr": w["rr"],
              "risk": w["risk"], "exit": epx, "how": how, "gross": gross, "fin": fin,
              "r": r_value(gross, SPREAD, fin, w["risk"]), "atr": s["atr"], "fi": i, "on_bar": w["on_bar"],
              "wait_h": (entry_t - s["order_t"]).total_seconds() / 3600}
        busy_until = t_out
        tr["r_stress"] = r_value(gross, SPREAD_STRESS, fin, w["risk"])
        tr["r_pct"] = r_value(gross, SPREAD_PCT * abs(w["entry"]), fin, w["risk"])
        res2 = manage(bars, i, w["entry"], stop, tp2, xi, w["on_bar"], s["level"])
        tr["r_tp2"] = (r_value(res2[1] - w["entry"], SPREAD,
                               financing(s["side"], w["entry"], entry_t, times[res2[0]] + H1BAR, rates),
                               w["risk"]) if res2 else None)
        tr["r_bidask"] = bidask_r(bars, times, s, cell, rates, start, waiter)
        res3 = manage(bars, i, w["entry"], stop, float("inf"), xi, w["on_bar"], s["level"])
        tr["run_fib"] = (res3[3] - B) / (B - s["A"]) if res3 else None
        tr["trend"] = trend_before(sess, C.session_day(s["order_t"]))
        if tr["trend"] is not None and s["side"] == "short":
            tr["trend"] = -tr["trend"]
        tr["news"] = any(entry_t <= ev < t_out for ev in events)
        tr["pt_hour"] = entry_t.astimezone(PT).hour
        trades.append(tr)
    if mode == "full":
        add_controls(trades, h1, h1m, times, cell, rates, rng_seed)
    return trades, cnt


def bidask_r(bars, times, s, cell, rates, start, waiter):
    """§7 side result: literal bid/ask triggers with a constant half spread (a
    buy fills when the ask reaches the line, a sell exit when the bid does); no
    separate spread charge. None if the setup does not enter under it."""
    off = SPREAD / 2
    status, w = waiter(bars, start, s["deadline"], s, s["atr"], off=off)
    if status != "entered":
        return None
    i = w["i"]
    entry_t = times[i] if w["on_bar"] else times[i] + H1BAR
    xi = time_exit_index(times, i, cell, entry_t)
    res = manage(bars, i, w["entry"], w["stop"], tp(w["B"], s["A"], TP1), xi, w["on_bar"], s["level"], off=off)
    if res is None:
        return None
    fin = financing(s["side"], w["entry"], entry_t, times[res[0]] + H1BAR, rates)
    return r_value(res[1] - w["entry"], 0.0, fin, w["risk"])


def add_controls(trades, h1, h1m, times, cell, rates, seed):
    """§4.3: same side, same planned risk and target distance in dollars, same
    time-exit rule and costs, entered at the close of a random 1-hour bar in
    the same calendar month (not the trade's own entry bar)."""
    rng = random.Random(seed)
    by_month = {}
    for i, b in enumerate(h1):
        by_month.setdefault((b[0].year, b[0].month), []).append(i)
    for tr in trades:
        bars = h1 if tr["side"] == "long" else h1m
        pool = [i for i in by_month[(tr["t_in"].year, tr["t_in"].month)] if i != tr["fi"] and i + 1 < len(bars)]
        tr["r_control"] = None
        while pool:
            r_i = pool.pop(rng.randrange(len(pool)))
            entry = bars[r_i][4]
            entry_t = times[r_i] + H1BAR
            stop, target = entry - tr["risk"], entry + (tr["tp1"] - tr["entry"])
            xi = time_exit_index(times, r_i, cell, entry_t)
            res = manage(bars, r_i, entry, stop, target, xi, on_bar=False)
            if res is None:
                continue
            ei, epx = res[0], res[1]
            fin = financing(tr["side"], entry, entry_t, times[ei] + H1BAR, rates)
            tr["r_control"] = r_value(epx - entry, SPREAD, fin, tr["risk"])
            tr["control_i"] = r_i
            break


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


def drift_lower(diffs):
    """One-sided 90% lower bound on the mean of (trade - control); None under MIN_N."""
    return bootstrap_lower_bound(diffs, conf=CONF_DRIFT, iters=RESAMPLES, seed=SEED) if len(diffs) >= MIN_N else None


def verdict(s, drift_lb):
    """§4.4, in order: INSUFFICIENT, SUPPORTED, REFUTED, INCONCLUSIVE."""
    if s["n"] < MIN_N:
        return "INSUFFICIENT"
    if s["lower"] > 0 and s["no_best"] > 0 and drift_lb is not None and drift_lb > 0:
        return "SUPPORTED"
    if s["upper"] < REFUTE_LINE:
        return "REFUTED"
    return "INCONCLUSIVE"


def fmt(s):
    if s["n"] == 0:
        return "N 0"
    if s["n"] == 1:
        return f"N 1; R {s['mean']:+.3f}"
    out = (f"N {s['n']}; mean {s['mean']:+.3f}R; median {s['median']:+.3f}R; SD {s['sd']:.3f}R; "
           f"win {s['win']:.1%}; mean without best {s['no_best']:+.3f}R; max drawdown {s['maxdd']:.1f}R")
    if "lower" in s:
        out += f"; 97.47% lower {s['lower']:+.3f}R; 90% upper {s['upper']:+.3f}R"
    return out


# ── modes ────────────────────────────────────────────────────────────────────

def load_all(arch):
    return {tf: load(os.path.join(arch, name), want) for tf, (name, want) in DATA.items()}


def counts(arch, fred):
    data = load_all(arch)
    rates = load_rates(fred)
    print("FRT-1 counts: no R, no outcome.\n")
    for era in ERAS:
        h1, dd = data["H1"][era], data["D"][era]
        print(f"== {era}: H1 {len(h1)} bars, {h1[0][0]:%Y-%m-%d} -> {h1[-1][0]:%Y-%m-%d}")
        for cell in CELLS:
            sb = data[CELLS[cell]["tf"]][era]
            _, cnt = run_cell(h1, sb, dd, cell, rates, mode="counts")
            print(f"  cell {cell}, no slot (upper bound): " + "; ".join(f"{k} {v}" for k, v in sorted(cnt.items())))
            fl, cf = run_cell(h1, sb, dd, cell, rates, mode="floor")
            print(f"  cell {cell}, slot held to every deadline and time exit (lower bound): entries {cf['entered']}")
            rr = [t["rr"] for t in fl]
            if len(rr) >= 4:
                q = statistics.quantiles(rr, n=4)
                print(f"    reward:risk at entry (lower-bound set): p25 {q[0]:.2f}, median {q[1]:.2f}, p75 {q[2]:.2f}, "
                      f"mean {statistics.fmean(rr):.2f}; zero-edge SD if every trade ends at stop or target "
                      f"= sqrt(mean) {statistics.fmean(rr) ** 0.5:.2f}R (time exits shrink it)")
        print()


def side_lines(trades):
    lines = ["Side results (never change a verdict):"]
    for side in ("long", "short"):
        sub = [t for t in trades if t["side"] == side]
        c2 = [t["r_control"] for t in sub if t["r_control"] is not None]
        lines.append(f"- {side}: {fmt(stats([t['r'] for t in sub]))}"
                     + (f"; control mean {statistics.fmean(c2):+.3f}R" if c2 else ""))
    for lab, key in (("TP2 (-0.618) stretch exit, same entries", "r_tp2"), ("spread $1.00", "r_stress"),
                     ("spread 0.012% of price", "r_pct"), ("literal bid/ask triggers (own entries)", "r_bidask")):
        lines.append(f"- {lab}: {fmt(stats([t[key] for t in trades if t[key] is not None]))}")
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
        lines.append(f"- hours from order to entry: median {statistics.median(t['wait_h'] for t in trades):.0f}; "
                     f"reward:risk at entry median {statistics.median(t['rr'] for t in trades):.2f}; exits "
                     + ", ".join(f"{k} {v}" for k, v in sorted(Counter(t['how'] for t in trades).items())))
    return lines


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
            s = stats([t["r"] for t in trades])
            paired = [t for t in trades if t["r_control"] is not None]
            diffs = [t["r"] - t["r_control"] for t in paired]
            dlb = drift_lower(diffs)
            lines += ["", f"### Cell {cell}", "", "Counts: " + "; ".join(f"{k} {v}" for k, v in sorted(cnt.items())),
                      "", f"- TP1 (-0.27), all trades: {fmt(s)}",
                      f"- TP1 hit: {sum(t['how'].startswith('target') for t in trades)} of {len(trades)}"]
            if paired:
                lines.append(f"- Control (random entry, same month, side and distances): N {len(paired)}; mean "
                             f"{statistics.fmean(t['r_control'] for t in paired):+.3f}R; trade minus control mean "
                             f"{statistics.fmean(diffs):+.3f}R" + (f"; 90% lower bound {dlb:+.3f}R" if dlb is not None else ""))
            if era == "STUDY":
                lines.append(f"- **VERDICT {cell}-TP1: {verdict(s, dlb) if s['n'] else 'INSUFFICIENT'} ({SUFFIX})**")
            lines += [""] + side_lines(trades)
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
