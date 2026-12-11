"""gold_structure_entry_study.py — GPF-3, the owner's structure entry with a
structure stop, against the waiting order (docs/specs/gold_structure_entry_spec.md).

usage:
  python3 -I gold_structure_entry_study.py counts <legs_archive_dir> <sub_study_dir> <m15_study_dir> <sub_used_dir> <fred_dir>
  python3 -I gold_structure_entry_study.py full   <legs_archive_dir> <sub_study_dir> <m15_study_dir> <sub_used_dir> <fred_dir> <report_md>

The setup (4-hour break, Fibonacci from the bottom of the move, touch of
38.2%, target, windows, exits, slot) is GPF-1's, imported unchanged; the
5- and 30-minute data, the timeframe switch and the paired waiting order are
GPF-2's, imported unchanged. New here: signal S (§3) and its stop.
counts prints entries with NO R; full runs once on the frozen spec.
Every rule is written for a BUY; a SELL runs on mirrored prices.
"""
import bisect
import os
import statistics
import sys
from collections import Counter
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
ROOT = study_paths.PROJECT_ROOT
import gold_pullback_tf_study as T  # noqa: E402  (frozen GPF-2 runner, imported unchanged)

G, F = T.G, T.F
PT = G.PT
SPEC = os.path.join(ROOT, "docs", "specs", "gold_structure_entry_spec.md")
SPEC_SHA = "0c8c79b7552d9039d5b3bc10974e356b4143a9d8e359bfd65d440e122241cabb"  # owner sign-off Tue 8 Dec 2026
TFS = ("M5", "M30")                               # verdict cells (§4; the owner's "5- or 30-minute")
K = 4                                             # swing k on the signal timeframe (R50, GPF-1/2)
STRUCT_BUF_ATR = 0.05                             # K3: 0.05 daily ATR beyond the structure
ALPHA2 = 1 - (1 - 0.05) ** (1 / 2)                # Šidák, family of two (0.0253)
CONF_LOWER, CONF_UPPER = 1 - ALPHA2, 0.90
REFUTE_LINE, MIN_N = 0.05, 20
SIDE_BUFFERS = (0.0, 0.10)                        # §7 side results only


# ── signal S and its stop (§3) ───────────────────────────────────────────────

def swings(bars):
    """(swing-high indices, swing-low indices) of one space, strict, k = K."""
    return (F.swing_highs([b[2] for b in bars], K), F.swing_highs([-b[3] for b in bars], K))


def wait_structure(q, ti, deadline, lv, atr, sh, sl, cnt=None, buf=STRUCT_BUF_ATR):
    """S from the touch bar to the deadline: the first of (1) a higher low
    confirmed and (2) a close above the last unspent swing high (GPF-1's C).
    Entry at that bar's close; stop buf daily ATR under the structure low
    (the lowest low from the latest swing low confirmed since the touch, or
    from the touch if none, through the entry bar). GPF-1's deaths before
    entry, stop floor, too-wide and 1:3 passes apply."""
    Z, stop50, target, _ = lv
    p = bisect.bisect_left(sh, ti - K)                # C's line, exactly as GPF-1 (sh + K < bar)
    cur = sh[p - 1] if p > 0 else None
    line = None
    if cur is not None and all(q[j][4] <= q[cur][2] for j in range(cur + 1, ti)):
        line = q[cur][2]
    r = bisect.bisect_left(sl, ti - K)                # swing lows not yet confirmed at bar ti - 1
    anchor = ti                                       # structure low runs from here
    for i in range(ti, len(q)):
        t, o, h, lo, c = q[i]
        if t >= deadline:
            return "cancel_window", {"i": i}
        if lo <= stop50:
            return "killed_stop_line", {"i": i}
        if h >= target:
            return "cancel_tp", {"i": i}
        while p < len(sh) and sh[p] + K < i:
            line = q[sh[p]][2]
            p += 1
        higher_low = False
        while r < len(sl) and sl[r] + K <= i:         # swing low confirmed at the close of bar sl + K
            j = sl[r]
            r += 1
            if j < ti:
                continue                              # formed before the touch: not this pullback's
            anchor = j
            if j > ti and q[j][3] > min(b[3] for b in q[ti:j]):
                higher_low = True
        broke = line is not None and c > line
        if not (higher_low or broke):
            continue
        if broke:
            line = None                               # this swing high is used, taken or passed
        trig = "both" if higher_low and broke else "higher_low" if higher_low else "break"
        entry = c
        struct = min(b[3] for b in q[anchor:i + 1])
        st = min(struct - buf * atr, entry - G.MIN_STOP_ATR * atr)
        risk = entry - st
        if risk > F.MAX_STOP_ATR * atr:
            if cnt is not None:
                cnt["signal_passed_too_wide"] += 1
            continue
        rr = (target - entry - G.SPREAD) / (risk + G.SPREAD)
        if rr < G.MIN_RR:
            if cnt is not None:
                cnt["signal_passed_1to3"] += 1
            continue
        return "entered", {"i": i, "entry": entry, "stop": st, "risk": risk, "rr": rr, "on_bar": False,
                           "trigger": trig, "struct": struct}
    return "end_of_data", {"i": len(q)}


# ── one era, one timeframe (GPF-1's run_cell, signal S in place of A / C) ────

def run_cell_s(era_data, rates, events=(), mode="full", signal=None, buf=STRUCT_BUF_ATR, controls=True):
    """GPF-1 run_cell with the signal function swapped; everything else is its
    code path. signal(bars, ti, deadline, lv, atr, side, cnt) -> (status, w);
    default S. Returns (trades, counts)."""
    h4, h1, dd, q = era_data["H4"], era_data["H1"], era_data["D"], era_data["M15"]
    sess = F.session_table(dd)
    spaces = {"long": q, "short": F.mirror(q)}
    sw = {k: swings(v) for k, v in spaces.items()}
    if signal is None:
        def signal(bars, ti, deadline, lv, atr, side, cnt):
            return wait_structure(bars, ti, deadline, lv, atr, sw[side][0], sw[side][1], cnt, buf)
    q_times = [b[0] for b in q]
    h1_times = [b[0] for b in h1]
    h4_times = [b[0] for b in h4]
    cnt = Counter()
    trades = []
    busy_until = None
    for s in G.build_setups(h4, sess):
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
        st, ti, B = G.wait_touch(bars, start, s)
        if st != "touch":
            cnt[f"pre_{st}"] += 1
            busy_until = (s["touch_deadline"] if st == "cancel_window" or mode == "floor"
                          else G.NEVER if st == "end_of_data" else q_times[ti] + G.Q)
            continue
        cnt["touch"] += 1
        lv = G.levels(s["A"], B, s["atr"])
        deadline = G.signal_deadline(h4_times, q_times[ti])
        status, w = signal(bars, ti, deadline, lv, s["atr"], s["side"], cnt)
        cnt[status] += 1
        i = w["i"]
        if status != "entered":
            busy_until = (deadline if status == "cancel_window" or mode == "floor"
                          else G.NEVER if status == "end_of_data" else q_times[i] + G.Q)
            continue
        cnt[f"entered_{s['side']}"] += 1
        cnt[f"trigger_{w.get('trigger')}"] += 1
        xi = G.time_exit_index(q_times, h1_times, i)
        entry_t = q_times[i] + G.Q
        if mode == "counts":
            continue
        if mode == "floor":
            busy_until = q_times[xi] + G.Q if xi < len(q_times) else G.NEVER
            trades.append({"rr": w["rr"], "risk_atr": w["risk"] / s["atr"]})
            continue
        Z, _, target, _ = lv
        res = F.manage(bars, i, w["entry"], w["stop"], target, xi, False, Z)
        if res is None:
            cnt["open_at_end"] += 1
            busy_until = G.NEVER
            continue
        ei, epx, how, _ = res
        t_out = q_times[ei] + G.Q
        fin = F.financing(s["side"], w["entry"], entry_t, t_out, rates)
        gross = epx - w["entry"]
        trades.append({"key": (s["side"], s["order_t"]), "side": s["side"], "t_in": entry_t, "t_out": t_out,
                       "entry": w["entry"], "stop": w["stop"], "A": s["A"], "B": B, "Z": Z, "target": target,
                       "rr": w["rr"], "risk": w["risk"], "risk_atr": w["risk"] / s["atr"], "exit": epx, "how": how,
                       "r": F.r_value(gross, G.SPREAD, fin, w["risk"]), "atr": s["atr"], "fi": i, "ei": ei, "ti": ti,
                       "trigger": w.get("trigger"), "fin": fin, "gross": gross})
        busy_until = t_out
    if mode == "full" and controls:
        G.add_controls(trades, spaces, q_times, h1_times, rates, F.SEED)
    return trades, cnt


# ── costs in R (§7) ──────────────────────────────────────────────────────────

def costs_in_r(ed, pairs, rates):
    """[(S's costs in R, L's costs in R)] per pair: (spread + financing) over
    planned risk. R + its costs = the move over the planned risk, before costs.
    L is regraded with GPF-2's own function; its risk is Z - the 50%-line stop."""
    sess = F.session_table(ed["D"])
    setups = {(s["side"], s["order_t"]): s for s in G.build_setups(ed["H4"], sess)}
    q_times = [b[0] for b in ed["M15"]]
    out = []
    for t, r_l in pairs:
        s = setups[t["key"]]
        _, _, det = T.l_on_setup(ed, s, rates)
        lv = G.levels(s["A"], t["B"], s["atr"])
        risk_l = lv[0] - lv[1]
        fin_l = F.financing(s["side"], det["entry"], q_times[det["ti"]], det["t_out"], rates)
        out.append(((G.SPREAD + t["fin"]) / t["risk"], (G.SPREAD + fin_l) / risk_l))
    return out


# ── statistics and verdict (§4) ──────────────────────────────────────────────

def diff_stats(d):
    n = len(d)
    s = {"n": n}
    if n == 0:
        return s
    s.update(mean=statistics.fmean(d), median=statistics.median(d), sd=statistics.stdev(d) if n > 1 else 0.0,
             no_best=statistics.fmean(sorted(d)[:-1]) if n > 1 else None)
    if n >= MIN_N:
        s["lower"] = F.bootstrap_lower_bound(d, conf=CONF_LOWER, iters=F.RESAMPLES, seed=F.SEED)
        s["upper"] = F.bootstrap_upper_bound(d, conf=CONF_UPPER, iters=F.RESAMPLES, seed=F.SEED)
    return s


def verdict(s):
    """§4, in order: INSUFFICIENT, SUPPORTED, REFUTED, INCONCLUSIVE."""
    if s["n"] < MIN_N:
        return "INSUFFICIENT"
    if s["lower"] > 0 and s["no_best"] > 0:
        return "SUPPORTED"
    if s["upper"] < REFUTE_LINE:
        return "REFUTED"
    return "INCONCLUSIVE"


def fmt_d(s):
    if s["n"] < 2:
        return f"N {s['n']}"
    out = (f"N {s['n']} pairs; mean D {s['mean']:+.3f}R; median {s['median']:+.3f}R; SD {s['sd']:.3f}R; "
           f"mean without largest {s['no_best']:+.3f}R")
    if "lower" in s:
        out += f"; {100 * CONF_LOWER:.2f}% lower {s['lower']:+.3f}R; 90% upper {s['upper']:+.3f}R"
    return out


# ── modes ────────────────────────────────────────────────────────────────────

def quartiles(xs):
    if len(xs) < 4:
        return "n/a"
    q = statistics.quantiles(xs, n=4)
    return f"{q[0]:.2f}-{q[2]:.2f}"


def counts(arch, dirs, fred):
    data = T.load_all(arch, dirs)
    rates = F.load_rates(fred)
    print("GPF-3 counts: no R, no outcome.\n")
    try:
        for era in F.ERAS:
            print(f"== {era}")
            for tf in TFS:
                T.use_tf(T.minutes_of(tf))
                ed = data[era][tf]
                _, cnt = run_cell_s(ed, rates, mode="counts")
                fl, cf = run_cell_s(ed, rates, mode="floor")
                risk = sorted(x["risk_atr"] for x in fl)
                print(f"  {tf}: entries no slot {cnt['entered']}, slot floor {cf['entered']}; touches {cnt['touch']}; "
                      f"triggers {cnt['trigger_higher_low']} higher low / {cnt['trigger_break']} break / "
                      f"{cnt['trigger_both']} both; passed 1:3 {cnt['signal_passed_1to3']}, too wide "
                      f"{cnt['signal_passed_too_wide']}; killed at the 50% line {cnt['killed_stop_line']}; "
                      f"floor-trade risk median {statistics.median(risk) if risk else float('nan'):.3f} ATR; "
                      f"planned reward:risk median {statistics.median(x['rr'] for x in fl) if fl else float('nan'):.2f}, "
                      f"quartiles {quartiles([x['rr'] for x in fl])}")
            print()
    finally:
        T.use_tf(15)


def report_era(eras_tf, era, rates, events):
    lines = [f"## {era}" + (" (verdict data)" if era == "STUDY" else " (learning only, no verdict)")]
    for tf in TFS:
        T.use_tf(T.minutes_of(tf))
        ed = eras_tf[tf]
        trades, _ = run_cell_s(ed, rates, events)
        pairs, why, split = T.paired(ed, trades, rates)
        d = T.diffs(pairs)
        s = diff_stats(d)
        lines += ["", f"### {tf}", f"- **S**: {fmt_d(s)}"]
        if era == "STUDY":
            lines.append(f"  - **VERDICT {tf}-S: {verdict(s)} ({F.SUFFIX})**")
        lines.append(f"  - S on the pairs: {F.fmt(F.stats([t['r'] for t, _ in pairs]))}")
        lines.append(f"  - waiting order on the pairs: {F.fmt(F.stats([r for _, r in pairs]))}")
        ctl = [t["r_control"] for t in trades if t["r_control"] is not None]
        lines.append(f"  - S, all its trades: {F.fmt(F.stats([t['r'] for t in trades]))}"
                     + (f"; random control mean {statistics.fmean(ctl):+.3f}R" if ctl else ""))
        lines.append("  - exits on the pairs: " + ", ".join(
            f"{k} {split[k]}" for k in ("both target", "both stopped", "both timed out", "differ")))
        lines.append(f"  - unpaired (waiting order did not enter or the data ended): {dict(why)}; "
                     f"D > 0: {sum(x > 0 for x in d)}, D < 0: {sum(x < 0 for x in d)}, D = 0: {sum(x == 0 for x in d)}")
        cr = costs_in_r(ed, pairs, rates)
        if cr:
            cs, cl = statistics.fmean(x for x, _ in cr), statistics.fmean(y for _, y in cr)
            lines.append(f"  - costs in R on the pairs (spread + financing over planned risk): S mean {cs:.3f}R, "
                         f"waiting order mean {cl:.3f}R; mean D before costs {statistics.fmean(d) + cs - cl:+.3f}R")
        for trig in ("higher_low", "break", "both"):
            dt = [t["r"] - r for t, r in pairs if t["trigger"] == trig]
            lines.append(f"  - trigger {trig}: {len(dt)} pairs" + (f", mean D {statistics.fmean(dt):+.3f}R" if dt else ""))
        ra = sorted(t["risk_atr"] for t in trades)
        if ra:
            lines.append(f"  - S planned risk, daily ATR: median {statistics.median(ra):.3f}, "
                         f"floor-bound {sum(x <= G.MIN_STOP_ATR + 1e-9 for x in ra)} of {len(ra)}")
        for b in SIDE_BUFFERS:
            tb, _ = run_cell_s(ed, rates, events, buf=b, controls=False)
            pb, _, _ = T.paired(ed, tb, rates)
            lines.append(f"  - side, buffer {b:.2f} ATR: {fmt_d(diff_stats(T.diffs(pb)))}")
    lines.append("")
    return lines


def full(arch, dirs, fred, report):
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: GPF-3 runs once; refusing")
    if SPEC_SHA is None or F.sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    data = T.load_all(arch, dirs)
    rates = F.load_rates(fred)
    events = ()                                   # no news line in GPF-3 (review 2026-12-08)
    lines = [f"# GPF-3 result (run {datetime.now(PT):%a %d %b %Y %I:%M %p} PT)", "",
             f"Spec sha256 {SPEC_SHA}; runner sha256 {F.sha(os.path.abspath(__file__))}. D = R(S) - R(waiting order) on the same setup. Šidák family of two, "
             f"lower bound {100 * CONF_LOWER:.2f}%. {F.SUFFIX}.", ""]
    try:
        for era in F.ERAS:
            lines += report_era(data[era], era, rates, events)
    finally:
        T.use_tf(15)
    text = "\n".join(lines) + "\n"
    with open(report, "x") as fh:
        fh.write(text)
    print(text)


if __name__ == "__main__":
    a = sys.argv
    if len(a) >= 7:
        dirs = {"sub_study": a[3], "m15_study": a[4], "sub_used": a[5]}
    if len(a) == 7 and a[1] == "counts":
        counts(a[2], dirs, a[6])
    elif len(a) == 8 and a[1] == "full":
        full(a[2], dirs, a[6], a[7])
    else:
        raise SystemExit(__doc__)
