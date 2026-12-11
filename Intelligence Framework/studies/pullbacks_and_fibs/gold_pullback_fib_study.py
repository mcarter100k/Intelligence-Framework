"""gold_pullback_fib_study.py — GPF-1, gold pullback into the Fibonacci with a
15-minute entry (docs/specs/gold_pullback_fib_spec.md).

usage:
  python3 -I gold_pullback_fib_study.py counts <legs_archive_dir> <m15_study_dir> <m15_used_dir> <fred_dir>
  python3 -I gold_pullback_fib_study.py full   <legs_archive_dir> <m15_study_dir> <m15_used_dir> <fred_dir> <report_md>

counts prints, per cell and era, setups, touches, signals, passes on 1:3,
entries and deaths with NO R and NO outcome: once without the one-slot rule
(an upper bound on N), and once with the slot held by every setup to its
deadline and every entry to its time exit (an outcome-free lower bound).
full runs once: it refuses if the report file exists, if the spec's bytes are
not the frozen ones, or if any data or rate file's sha256 differs.

Every rule is written for a BUY. A SELL runs the same code on mirrored prices
(gold_fib_retest_study.mirror), and a hand-built SELL test checks the mirror.
The frozen FRT-1 runner is imported for loading, swings, ATR, costs, exits and
statistics; nothing in it is changed.
"""
import bisect
import csv
import os
import random
import statistics
import sys
from collections import Counter
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
ROOT = study_paths.PROJECT_ROOT
import gold_fib_retest_study as F  # noqa: E402  (frozen FRT-1 runner, imported unchanged)

C, PT, UTC = F.C, F.PT, F.UTC
SPEC = os.path.join(ROOT, "docs", "specs", "gold_pullback_fib_spec.md")
# 2026-12-10 owner ruling (gold only): spec background lines removed, no rule changed;
# old -> new: 9f71ed77d2588885b3e99534f614bcedd99b896045dfabecf31f854717d74a44 (as frozen and run; git 9e97244) -> 5fe9cbcf1fd826568d575201b5af1ab3bf314e0f2b18c066b4728e5728a89117
SPEC_SHA = "5fe9cbcf1fd826568d575201b5af1ab3bf314e0f2b18c066b4728e5728a89117"  # frozen 2026-12-07 (owner sign-off)
M15 = {"STUDY": ("XAU_USD_M15_STUDY.csv", "0af8f2e7e0b68695168ce7e617c15dfecdeddf80e6cc29e8c8076c605f13bb59"),
       "USED": ("XAU_USD_M15_USED.csv", "ccc62418068d6f80fde399643b756638750fdd33c05a78bb9f1d882761ddc7f3")}

ZONE, HALF = 0.382, 0.5       # §3.3 zone line and the stop's Fibonacci line
STOP_BUF_ATR = 0.05           # G3: stop 0.05 daily ATR under the 50% line
TP_OFF_ATR = 0.02             # G4: target 0.02 daily ATR before the -0.27 line
MIN_STOP_ATR = 0.10           # §3.5 stop never nearer the entry than 0.10 ATR
K4, K15 = 4, 4                # §3.1 swing k on 4-hour and 15-minute bars
WINDOW_H4 = 30                # §3.4 / G5 windows, in 4-hour bars
HOLD_H1 = 120                 # §3.6 time exit, in archive 1-hour bars
Q = timedelta(minutes=15)
H4BAR = timedelta(hours=4)
CELLS = ("L", "A", "C")       # L reference; A and C the verdict cells (§4)
TIGHT = ("A", "C")            # §7 precise-stop side cells
SPREAD, MIN_RR, NEVER = F.SPREAD, F.MIN_RR, F.NEVER


# ── data ─────────────────────────────────────────────────────────────────────

def load_m15(path, want, era):
    """[(utc time, o, h, l, c)] of one era's 15-minute file, from GOLD_START;
    a row in the sealed span is refused."""
    if want:
        F.check(path, want)
    out = []
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            t = r["time_utc"]
            if F.EXAM[0] <= t[:10] <= F.EXAM[1]:
                raise SystemExit(f"{path}: row {t} lies in the sealed span; refusing")
            if t < F.GOLD_START:
                continue
            out.append((datetime.fromisoformat(t), float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"])))
    out.sort()
    if era == "STUDY" and out and out[-1][0].year > 2013:
        raise SystemExit(f"{path}: STUDY file runs past 2013; refusing")
    return out


# ── the setup (§3.2–3.3), long space, on 4-hour bars ─────────────────────────

def levels(A, B, atr):
    """(zone Z, stop, target, stretch) from the frozen A and B."""
    span = B - A
    return (B - ZONE * span, B - HALF * span - STOP_BUF_ATR * atr,
            B + F.TP1 * span - TP_OFF_ATR * atr, B + F.TP2 * span - TP_OFF_ATR * atr)


def target_of(A, B, atr):
    return B + F.TP1 * (B - A) - TP_OFF_ATR * atr


def build_setups(h4, sess):
    """Every 4-hour break of both sides (long space per side) with A at the
    bottom of the move (G2), order time, ATR and touch deadline; sorted by
    order time, long first on a tie."""
    out = []
    for side, bars in (("long", h4), ("short", F.mirror(h4))):
        L = [b[3] for b in bars]
        lows = F.swing_highs([-x for x in L], K4)
        for s in F.find_setups(bars, K4):
            k = bisect.bisect_left(lows, s["level_i"]) - 1
            s["A"] = min(L[lows[k]:s["break_i"] + 1]) if k >= 0 else None
            s["side"] = side
            s["order_t"] = bars[s["break_i"]][0] + H4BAR
            s["atr"] = F.atr_before(sess, C.session_day(s["order_t"]))
            d = s["break_i"] + WINDOW_H4
            s["touch_deadline"] = bars[d][0] + H4BAR if d < len(bars) else NEVER
            out.append(s)
    out.sort(key=lambda s: (s["order_t"], s["side"]))
    return out


# ── the pullback and the entry (§3.4–3.5), long space, on 15-minute bars ─────

def wait_touch(q, start, s):
    """From the order time: the first bar reaching Z from the running B (B
    frozen from the bars before it), or dying. Returns (status, index, B)."""
    A, B, atr = s["A"], s["B0"], s["atr"]
    for i in range(start, len(q)):
        t, o, h, lo, c = q[i]
        if t >= s["touch_deadline"]:
            return "cancel_window", i, B
        if lo <= B - ZONE * (B - A):
            return "touch", i, B
        if h >= target_of(A, B, atr):
            return "cancel_tp", i, B
        B = max(B, h)
    return "end_of_data", len(q), B


def enter_l(q, ti, lv):
    """L: a buy order waiting at Z, filled on the touch bar."""
    Z, stop, target, _ = lv
    rr = (target - Z - SPREAD) / (Z - stop + SPREAD)
    if rr < MIN_RR:
        return "below_1to3", {"i": ti, "rr": rr}
    o = q[ti][1]
    if o <= stop:
        return "gap_through_stop", {"i": ti}
    return "entered", {"i": ti, "entry": min(o, Z), "stop": stop, "risk": Z - stop, "rr": rr, "on_bar": True}


def wait_signal(q, ti, deadline, lv, atr, kind, sh, tight=False, cnt=None):
    """A or C from the touch bar to the deadline. sh: the space's 15-minute
    swing-high indices. A signal failing 1:3, or with risk over 1.5 ATR, is
    passed (counted in cnt) and the
    next armed one can be taken. tight: the §7 precise stop."""
    Z, stop, target, _ = lv
    low_i, line, rlow = None, None, None
    p = bisect.bisect_left(sh, ti - K15)              # swings confirmed before bar ti: sh + K15 < ti
    cur = sh[p - 1] if p > 0 else None
    if kind == "C" and cur is not None and all(q[j][4] <= q[cur][2] for j in range(cur + 1, ti)):
        line = q[cur][2]                               # unspent: no close above it before the touch
    for i in range(ti, len(q)):
        t, o, h, lo, c = q[i]
        if t >= deadline:
            return "cancel_window", {"i": i}
        if lo <= stop:
            return "killed_stop_line", {"i": i}
        if h >= target:
            return "cancel_tp", {"i": i}
        rlow = lo if rlow is None else min(rlow, lo)
        if kind == "A":
            if low_i is None or lo < q[low_i][3]:
                low_i = i
                line = max(h, q[i - 1][2]) if i > 0 else h
        else:
            while p < len(sh) and sh[p] + K15 < i:
                line = q[sh[p]][2]
                p += 1
        if line is None or c <= line:
            continue
        line = None                                    # this signal is used, taken or passed
        entry = c
        st = rlow - STOP_BUF_ATR * atr if tight else stop
        st = min(st, entry - MIN_STOP_ATR * atr)
        risk = entry - st
        if risk > F.MAX_STOP_ATR * atr:                # passed like a 1:3 failure (review finding 1)
            if cnt is not None:
                cnt["signal_passed_too_wide"] += 1
            continue
        rr = (target - entry - SPREAD) / (risk + SPREAD)
        if rr < MIN_RR:
            if cnt is not None:
                cnt["signal_passed_1to3"] += 1
            continue
        return "entered", {"i": i, "entry": entry, "stop": st, "risk": risk, "rr": rr, "on_bar": False}
    return "end_of_data", {"i": len(q)}


def signal_deadline(h4_times, touch_t):
    """Close of the 30th 4-hour bar after the one holding the touch."""
    j = bisect.bisect_right(h4_times, touch_t) - 1
    d = j + WINDOW_H4
    return h4_times[d] + H4BAR if d < len(h4_times) else NEVER


def time_exit_index(q_times, h1_times, fi):
    """Last 15-minute bar ending by the close of the 120th archive 1-hour bar
    after the hour holding the entry bar; len(q) if the archive ends first."""
    hi = bisect.bisect_right(h1_times, q_times[fi]) - 1
    if hi + HOLD_H1 >= len(h1_times):
        return len(q_times)
    end = h1_times[hi + HOLD_H1] + F.H1BAR
    return bisect.bisect_right(q_times, end - Q) - 1


# ── one era, one cell ────────────────────────────────────────────────────────

def run_cell(era_data, cell, rates, events=(), mode="full", tight=False, rng_seed=F.SEED):
    """mode "full": the slot rule, trades with R and side results. "counts":
    no slot, no exit, no R. "floor": the slot held by every setup to its
    deadline and every entry to its time exit (outcome-free lower bound).
    Returns (trades, counts)."""
    h4, h1, dd, q = era_data["H4"], era_data["H1"], era_data["D"], era_data["M15"]
    sess = F.session_table(dd)
    spaces = {"long": q, "short": F.mirror(q)}
    sh = {k: F.swing_highs([b[2] for b in v], K15) for k, v in spaces.items()}
    q_times = [b[0] for b in q]
    h1_times = [b[0] for b in h1]
    h4_times = [b[0] for b in h4]
    cnt = Counter()
    trades = []
    busy_until = None
    for s in build_setups(h4, sess):
        cnt["setups"] += 1
        if s["atr"] is None or s["A"] is None or s["order_t"] < q_times[0]:
            cnt["no_atr_or_A_or_data"] += 1
            continue
        if mode != "counts" and busy_until is not None and s["order_t"] < busy_until:
            cnt["skip_slot"] += 1
            continue
        cnt["watched"] += 1
        bars = spaces[s["side"]]
        start = bisect.bisect_left(q_times, s["order_t"])
        st, ti, B = wait_touch(bars, start, s)
        if st != "touch":
            cnt[f"pre_{st}"] += 1
            busy_until = (s["touch_deadline"] if st == "cancel_window" or mode == "floor"
                          else NEVER if st == "end_of_data" else q_times[ti] + Q)
            continue
        cnt["touch"] += 1
        lv = levels(s["A"], B, s["atr"])
        deadline = signal_deadline(h4_times, q_times[ti])
        if cell == "L":
            status, w = enter_l(bars, ti, lv)
        else:
            status, w = wait_signal(bars, ti, deadline, lv, s["atr"], cell, sh[s["side"]], tight, cnt)
        cnt[status] += 1
        i = w["i"]
        if status != "entered":
            busy_until = (deadline if status == "cancel_window" or mode == "floor"
                          else NEVER if status == "end_of_data" else q_times[i] + Q)
            continue
        cnt[f"entered_{s['side']}"] += 1
        xi = time_exit_index(q_times, h1_times, i)
        entry_t = q_times[i] if w["on_bar"] else q_times[i] + Q
        if mode == "counts":
            continue
        if mode == "floor":
            busy_until = q_times[xi] + Q if xi < len(q_times) else NEVER
            trades.append({"rr": w["rr"], "risk_atr": w["risk"] / s["atr"]})
            continue
        Z, _, target, stretch = lv
        res = F.manage(bars, i, w["entry"], w["stop"], target, xi, w["on_bar"], Z)
        if res is None:
            cnt["open_at_end"] += 1
            busy_until = NEVER
            continue
        ei, epx, how, _ = res
        t_out = q_times[ei] + Q
        fin = F.financing(s["side"], w["entry"], entry_t, t_out, rates)
        gross = epx - w["entry"]
        tr = {"key": (s["side"], s["order_t"]), "side": s["side"], "t_in": entry_t, "t_out": t_out,
              "entry": w["entry"], "stop": w["stop"], "A": s["A"], "B": B, "Z": Z, "target": target,
              "rr": w["rr"], "risk": w["risk"], "exit": epx, "how": how, "gross": gross, "fin": fin,
              "r": F.r_value(gross, SPREAD, fin, w["risk"]), "atr": s["atr"], "fi": i, "on_bar": w["on_bar"],
              "wait_h": (entry_t - q_times[ti]).total_seconds() / 3600, "ei": ei, "ti": ti, "B0": s["B0"],
              "touch_t": q_times[ti], "touch_deadline": s["touch_deadline"], "start": start}
        busy_until = t_out
        tr["r_stress"] = F.r_value(gross, F.SPREAD_STRESS, fin, w["risk"])
        tr["r_pct"] = F.r_value(gross, F.SPREAD_PCT * abs(w["entry"]), fin, w["risk"])
        res2 = F.manage(bars, i, w["entry"], w["stop"], stretch, xi, w["on_bar"], Z)
        tr["r_stretch"] = (F.r_value(res2[1] - w["entry"], SPREAD,
                                     F.financing(s["side"], w["entry"], entry_t, q_times[res2[0]] + Q, rates),
                                     w["risk"]) if res2 else None)
        tr["trend"] = F.trend_before(sess, C.session_day(s["order_t"]))
        if tr["trend"] is not None and s["side"] == "short":
            tr["trend"] = -tr["trend"]
        tr["news"] = any(entry_t <= ev < t_out for ev in events)
        tr["pt_hour"] = entry_t.astimezone(PT).hour
        trades.append(tr)
    if mode == "full":
        add_controls(trades, spaces, q_times, h1_times, rates, rng_seed)
    return trades, cnt


def add_controls(trades, spaces, q_times, h1_times, rates, seed):
    """§4: same side, same planned risk and target distance in dollars, same
    time exit and costs, entered at the close of a random 15-minute bar of the
    same calendar month (not the trade's own entry bar)."""
    rng = random.Random(seed)
    by_month = {}
    for i, t in enumerate(q_times):
        by_month.setdefault((t.year, t.month), []).append(i)
    for tr in trades:
        bars = spaces[tr["side"]]
        pool = [i for i in by_month[(tr["t_in"].year, tr["t_in"].month)] if i != tr["fi"] and i + 1 < len(bars)]
        tr["r_control"] = None
        while pool:
            r_i = pool.pop(rng.randrange(len(pool)))
            entry = bars[r_i][4]
            entry_t = q_times[r_i] + Q
            stop, target = entry - tr["risk"], entry + (tr["target"] - tr["entry"])
            xi = time_exit_index(q_times, h1_times, r_i)
            res = F.manage(bars, r_i, entry, stop, target, xi, on_bar=False)
            if res is None:
                continue
            fin = F.financing(tr["side"], entry, entry_t, q_times[res[0]] + Q, rates)
            tr["r_control"] = F.r_value(res[1] - entry, SPREAD, fin, tr["risk"])
            tr["control_i"] = r_i
            break


# ── reports ──────────────────────────────────────────────────────────────────

def load_era_data(arch, m15_dirs):
    data = F.load_all(arch)
    out = {}
    for era in F.ERAS:
        name, want = M15[era]
        out[era] = {"H4": data["H4"][era], "H1": data["H1"][era], "D": data["D"][era],
                    "M15": load_m15(os.path.join(m15_dirs[era], name), want, era)}
    return out


def paired_line(lab, a_trades, l_trades):
    lr = {t["key"]: t["r"] for t in l_trades}
    d = [t["r"] - lr[t["key"]] for t in a_trades if t["key"] in lr]
    if len(d) < F.MIN_N:
        return f"- {lab}: {len(d)} shared setups (under {F.MIN_N}: no interval)" + (
            f"; mean {statistics.fmean(d):+.3f}R" if d else "")
    lo = F.bootstrap_lower_bound(d, conf=0.95, iters=F.RESAMPLES, seed=F.SEED)
    hi = F.bootstrap_upper_bound(d, conf=0.95, iters=F.RESAMPLES, seed=F.SEED)
    return f"- {lab}: {len(d)} shared setups; mean {statistics.fmean(d):+.3f}R; 90% interval {lo:+.3f} to {hi:+.3f}R"


def side_lines(trades):
    fmt, st = F.fmt, F.stats
    lines = []
    for side in ("long", "short"):
        sub = [t for t in trades if t["side"] == side]
        c2 = [t["r_control"] for t in sub if t["r_control"] is not None]
        lines.append(f"- {side}: {fmt(st([t['r'] for t in sub]))}"
                     + (f"; control mean {statistics.fmean(c2):+.3f}R" if c2 else ""))
    for lab, key in (("stretch (-0.618) exit, same entries", "r_stretch"), ("spread $1.00", "r_stress"),
                     ("spread 0.012% of price", "r_pct")):
        lines.append(f"- {lab}: {fmt(st([t[key] for t in trades if t[key] is not None]))}")
    for lab, f in (("news in hold", lambda t: t["news"]), ("no news in hold", lambda t: not t["news"]),
                   ("with 13-week direction", lambda t: t["trend"] == 1),
                   ("against 13-week direction", lambda t: t["trend"] == -1)):
        lines.append(f"- {lab}: {fmt(st([t['r'] for t in trades if f(t)]))}")
    for lab, hrs in (("3-9 PM PT", range(15, 21)), ("9 PM-3 AM PT", (21, 22, 23, 0, 1, 2)),
                     ("3-9 AM PT", range(3, 9)), ("9 AM-3 PM PT", range(9, 15))):
        lines.append(f"- entries {lab}: {fmt(st([t['r'] for t in trades if t['pt_hour'] in hrs]))}")
    if trades:
        lines.append(f"- hours from touch to entry: median {statistics.median(t['wait_h'] for t in trades):.1f}; "
                     f"reward:risk at entry median {statistics.median(t['rr'] for t in trades):.2f}; exits "
                     + ", ".join(f"{k} {v}" for k, v in sorted(Counter(t['how'] for t in trades).items())))
    return lines


def counts(arch, m15_dirs, fred):
    data = load_era_data(arch, m15_dirs)
    rates = F.load_rates(fred)
    print("GPF-1 counts: no R, no outcome.\n")
    for era in F.ERAS:
        ed = data[era]
        q = ed["M15"]
        print(f"== {era}: M15 {len(q)} bars, {q[0][0]:%Y-%m-%d} -> {q[-1][0]:%Y-%m-%d}")
        for cell in CELLS:
            _, cnt = run_cell(ed, cell, rates, mode="counts")
            print(f"  cell {cell}, no slot (upper bound): " + "; ".join(f"{k} {v}" for k, v in sorted(cnt.items())))
            fl, cf = run_cell(ed, cell, rates, mode="floor")
            print(f"  cell {cell}, slot held to every deadline and time exit (lower bound): entries {cf['entered']}")
            if len(fl) >= 4:
                rr = [t["rr"] for t in fl]
                ra = [t["risk_atr"] for t in fl]
                qr, qa = statistics.quantiles(rr, n=4), statistics.quantiles(ra, n=4)
                print(f"    reward:risk at entry p25 {qr[0]:.2f}, median {qr[1]:.2f}, p75 {qr[2]:.2f}, mean "
                      f"{statistics.fmean(rr):.2f}; risk in daily ATR p25 {qa[0]:.2f}, median {qa[1]:.2f}, "
                      f"p75 {qa[2]:.2f}")
        print()


def full(arch, m15_dirs, fred, report):
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: GPF-1 runs once; refusing")
    if SPEC_SHA is None or F.sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    data = load_era_data(arch, m15_dirs)
    rates = F.load_rates(fred)
    events = F.load_events()
    lines = [f"# GPF-1 result (run {datetime.now(PT):%a %d %b %Y %I:%M %p} PT)", "",
             f"Spec sha256 {SPEC_SHA}. Costs: spread ${SPREAD:.2f} round trip; financing longs Fed target "
             f"+ {F.MARKUP}%, shorts {F.MARKUP}%. {F.SUFFIX}.", ""]
    for era in F.ERAS:
        ed = data[era]
        lines.append(f"## {era}" + (" (verdict data)" if era == "STUDY" else " (learning only, no verdict)"))
        got = {}
        for cell in CELLS:
            trades, cnt = run_cell(ed, cell, rates, events)
            got[cell] = trades
            s = F.stats([t["r"] for t in trades])
            paired = [t for t in trades if t["r_control"] is not None]
            diffs = [t["r"] - t["r_control"] for t in paired]
            dlb = F.drift_lower(diffs)
            lines += ["", f"### Cell {cell}" + (" (reference, no verdict)" if cell == "L" else ""), "",
                      "Counts: " + "; ".join(f"{k} {v}" for k, v in sorted(cnt.items())), "",
                      f"- Target (-0.27), all trades: {F.fmt(s)}",
                      f"- Target hit: {sum(t['how'].startswith('target') for t in trades)} of {len(trades)}"]
            if paired:
                lines.append(f"- Control (random entry, same month, side and distances): N {len(paired)}; mean "
                             f"{statistics.fmean(t['r_control'] for t in paired):+.3f}R; trade minus control mean "
                             f"{statistics.fmean(diffs):+.3f}R" + (f"; 90% lower bound {dlb:+.3f}R" if dlb is not None else ""))
            if era == "STUDY" and cell != "L":
                lines.append(f"- **VERDICT {cell}: {F.verdict(s, dlb) if s['n'] else 'INSUFFICIENT'} ({F.SUFFIX})**")
            lines += ["", "Side results (never change a verdict):"] + side_lines(trades)
        lines += ["", "### Does waiting for the 15-minute signal pay? (same setups)",
                  paired_line("A minus L", got["A"], got["L"]), paired_line("C minus L", got["C"], got["L"]), "",
                  "### The precise stop (pullback low - 0.05 ATR), own slots"]
        for cell in TIGHT:
            tt, _ = run_cell(ed, cell, rates, events, tight=True)
            lines.append(f"- {cell} precise: {F.fmt(F.stats([t['r'] for t in tt]))}")
        lines.append("")
    text = "\n".join(lines) + "\n"
    with open(report, "x") as fh:
        fh.write(text)
    print(text)


if __name__ == "__main__":
    a = sys.argv
    if len(a) == 6 and a[1] == "counts":
        counts(a[2], {"STUDY": a[3], "USED": a[4]}, a[5])
    elif len(a) == 7 and a[1] == "full":
        full(a[2], {"STUDY": a[3], "USED": a[4]}, a[5], a[6])
    else:
        raise SystemExit(__doc__)
