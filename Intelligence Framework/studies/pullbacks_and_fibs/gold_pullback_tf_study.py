"""gold_pullback_tf_study.py — GPF-2, which entry timeframe beats the waiting
order (docs/specs/gold_pullback_tf_spec.md).

usage:
  python3 -I gold_pullback_tf_study.py counts <legs_archive_dir> <sub_study_dir> <m15_study_dir> <sub_used_dir> <fred_dir>
  python3 -I gold_pullback_tf_study.py full   <legs_archive_dir> <sub_study_dir> <m15_study_dir> <sub_used_dir> <fred_dir> <report_md>

GPF-1's runner (gold_pullback_fib_study, frozen) is imported unchanged; the
only switch is its bar length G.Q, set by use_tf() before each run, so every
rule is read on the cell's timeframe. counts prints entries with NO R; full
runs once on the frozen spec.
"""
import bisect
import os
import statistics
import sys
from collections import Counter
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
ROOT = study_paths.PROJECT_ROOT
import gold_pullback_fib_study as G  # noqa: E402  (frozen GPF-1 runner, imported unchanged)

F = G.F
PT = G.PT
SPEC = os.path.join(ROOT, "docs", "specs", "gold_pullback_tf_spec.md")
SPEC_SHA = "08f5ccf0541d93cbb16676720856a5fb594e7dd199e68c35e4ab7269ea5d33d6"  # frozen 2026-12-07 (owner sign-off)
TFS = {"M5": 5, "M30": 30, "H1": 60}              # verdict timeframes
REF_TF = "M15"                                    # reference row (R53), no verdict
FILES = {("STUDY", "M5"): ("sub_study", "XAU_USD_M5_STUDY.csv", "6270f137e750085205a01922229f5a5d63e26da45e8a57155059f0a108daa17b"),
         ("STUDY", "M30"): ("sub_study", "XAU_USD_M30_STUDY.csv", "359d1c6a1622482540f4c65338275a7a2a2e7f192e0b4eb22d50f8eb9c00dfc1"),
         ("STUDY", "M15"): ("m15_study", "XAU_USD_M15_STUDY.csv", G.M15["STUDY"][1]),
         ("USED", "M5"): ("sub_used", "XAU_USD_M5_USED.csv", "92c3957aa1ba9ef50b3cb18071b3a1124ace21c5d92aa228628a513779ca684b"),
         ("USED", "M30"): ("sub_used", "XAU_USD_M30_USED.csv", "3f8636bc08cbfd6e193d21cc01147066524e8ff52975ba7ea697df1f1f18a828"),
         ("USED", "M15"): ("sub_used", "XAU_USD_M15_USED.csv", G.M15["USED"][1])}
SIGNALS = ("A", "C")
ALPHA6 = 1 - (1 - 0.05) ** (1 / 6)               # Šidák, family of six (0.008512)
CONF_LOWER, CONF_UPPER = 1 - ALPHA6, 0.90
REFUTE_LINE, MIN_N = 0.05, 20


def use_tf(minutes):
    """Point GPF-1's runner at bars of this length."""
    G.Q = timedelta(minutes=minutes)


def minutes_of(tf):
    return {"M5": 5, "M15": 15, "M30": 30, "H1": 60}[tf]


# ── the paired waiting order (§2) ────────────────────────────────────────────

def spaces_of(ed):
    """(bar times, archive 1-hour times, {side: bars}) of one timeframe's data, computed once."""
    if "_spaces" not in ed:
        q = ed["M15"]
        ed["_spaces"] = ([b[0] for b in q], [b[0] for b in ed["H1"]], {"long": q, "short": F.mirror(q)})
    return ed["_spaces"]


def l_on_setup(ed, s, rates):
    """GPF-1's L on one setup, no slot: (status, R or None, detail). The bars
    are ed["M15"] (the cell's timeframe, GPF-1's key); G.Q must already be set."""
    q_times, h1_times, spaces = spaces_of(ed)
    bars = spaces[s["side"]]
    st, ti, B = G.wait_touch(bars, bisect.bisect_left(q_times, s["order_t"]), s)
    if st != "touch":
        return st, None, {}
    lv = G.levels(s["A"], B, s["atr"])
    status, w = G.enter_l(bars, ti, lv)
    if status != "entered":
        return status, None, {}
    xi = G.time_exit_index(q_times, h1_times, ti)
    res = F.manage(bars, ti, w["entry"], w["stop"], lv[2], xi, True, lv[0])
    if res is None:
        return "open_at_end", None, {}
    t_out = q_times[res[0]] + G.Q
    fin = F.financing(s["side"], w["entry"], q_times[ti], t_out, rates)
    return "entered", F.r_value(res[1] - w["entry"], G.SPREAD, fin, w["risk"]), {
        "ti": ti, "ei": res[0], "t_out": t_out, "exit": res[1], "how": res[2], "entry": w["entry"]}


def exit_kind(how):
    """target, stop or time, gaps folded in."""
    return how.split("_")[0]


def split_name(sig_how, l_how):
    """§7: both target / both stopped / both timed out / differ."""
    a, b = exit_kind(sig_how), exit_kind(l_how)
    if a != b:
        return "differ"
    return {"target": "both target", "stop": "both stopped", "time": "both timed out"}[a]


def paired(ed, trades, rates):
    """[(signal trade, L's R)] for every signal trade whose setup L enters;
    a Counter of the unpaired reasons; a Counter of the §7 exit split."""
    sess = F.session_table(ed["D"])
    setups = {(s["side"], s["order_t"]): s for s in G.build_setups(ed["H4"], sess)}
    out, why, split = [], Counter(), Counter()
    for t in trades:
        st, r, det = l_on_setup(ed, setups[t["key"]], rates)
        if st == "entered":
            out.append((t, r))
            split[split_name(t["how"], det["how"])] += 1
        else:
            why[st] += 1
    return out, why, split


# ── statistics and verdict (§4) ──────────────────────────────────────────────

def diffs(pairs):
    """D = R(signal) - R(waiting order), per pair."""
    return [t["r"] - r for t, r in pairs]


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
        out += f"; {100 * CONF_LOWER:.3f}% lower {s['lower']:+.3f}R; 90% upper {s['upper']:+.3f}R"
    return out


# ── data ─────────────────────────────────────────────────────────────────────

def check_spacing(bars, minutes, label):
    """The commonest gap between bars must be the timeframe's length: a file
    loaded under the wrong timeframe is refused."""
    gaps = Counter(b[0] - a[0] for a, b in zip(bars, bars[1:]))
    got = gaps.most_common(1)[0][0] if gaps else None
    if got != timedelta(minutes=minutes):
        raise SystemExit(f"{label}: commonest bar gap {got}, expected {minutes} minutes; refusing")


def load_all(arch, dirs):
    data = F.load_all(arch)
    out = {}
    for era in F.ERAS:
        base = {"H4": data["H4"][era], "H1": data["H1"][era], "D": data["D"][era]}
        out[era] = {}
        for tf in ("M5", "M15", "M30", "H1"):
            if tf == "H1":
                bars = base["H1"]
            else:
                key, name, want = FILES[(era, tf)]
                bars = G.load_m15(os.path.join(dirs[key], name), want, era)
            check_spacing(bars, minutes_of(tf), f"{era} {tf}")
            out[era][tf] = dict(base, M15=bars)
    return out


# ── modes ────────────────────────────────────────────────────────────────────

def counts(arch, dirs, fred):
    data = load_all(arch, dirs)
    rates = F.load_rates(fred)
    print("GPF-2 counts: no R, no outcome.\n")
    try:
        for era in F.ERAS:
            print(f"== {era}")
            for tf in ("M5", "M15", "M30", "H1"):
                use_tf(minutes_of(tf))
                ed = data[era][tf]
                print(f"  {tf}: {len(ed['M15'])} bars")
                for cell in SIGNALS:
                    _, cnt = G.run_cell(ed, cell, rates, mode="counts")
                    fl, cf = G.run_cell(ed, cell, rates, mode="floor")
                    print(f"    {cell}: entries no slot {cnt['entered']}, slot floor {cf['entered']}; touches {cnt['touch']}; "
                          f"passed 1:3 {cnt['signal_passed_1to3']}, too wide {cnt['signal_passed_too_wide']}; "
                          f"killed at stop line {cnt['killed_stop_line']}")
            print()
    finally:
        use_tf(15)


def report_era(eras_tf, era, rates, events):
    """The report lines of one era: every timeframe, both signals."""
    lines = [f"## {era}" + (" (verdict data)" if era == "STUDY" else " (learning only, no verdict)")]
    for tf in ("M5", "M15", "M30", "H1"):
        use_tf(minutes_of(tf))
        ed = eras_tf[tf]
        ref = tf == REF_TF
        lines += ["", f"### {tf}" + (" (reference: R53's data, no verdict)" if ref else "")]
        for cell in SIGNALS:
            trades, _ = G.run_cell(ed, cell, rates, events)
            pairs, why, split = paired(ed, trades, rates)
            d = diffs(pairs)
            s = diff_stats(d)
            lines.append(f"- **{cell}**: {fmt_d(s)}")
            if era == "STUDY" and not ref:
                lines.append(f"  - **VERDICT {tf}-{cell}: {verdict(s)} ({F.SUFFIX})**")
            sig = F.stats([t["r"] for t, _ in pairs])
            lr = F.stats([r for _, r in pairs])
            lines.append(f"  - signal on the pairs: {F.fmt(sig)}")
            lines.append(f"  - waiting order on the pairs: {F.fmt(lr)}")
            allr = F.stats([t["r"] for t in trades])
            ctl = [t["r_control"] for t in trades if t["r_control"] is not None]
            lines.append(f"  - signal, all its trades: {F.fmt(allr)}"
                         + (f"; random control mean {statistics.fmean(ctl):+.3f}R" if ctl else ""))
            lines.append(f"  - exits on the pairs: " + ", ".join(
                f"{k} {split[k]}" for k in ("both target", "both stopped", "both timed out", "differ")))
            lines.append(f"  - unpaired (waiting order did not enter or the data ended): {dict(why)}; "
                         f"D > 0: {sum(x > 0 for x in d)}, D < 0: {sum(x < 0 for x in d)}, D = 0: {sum(x == 0 for x in d)}")
    lines.append("")
    return lines


def full(arch, dirs, fred, report):
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: GPF-2 runs once; refusing")
    if SPEC_SHA is None or F.sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    data = load_all(arch, dirs)
    rates = F.load_rates(fred)
    events = F.load_events()
    lines = [f"# GPF-2 result (run {datetime.now(PT):%a %d %b %Y %I:%M %p} PT)", "",
             f"Spec sha256 {SPEC_SHA}. D = R(signal) - R(waiting order) on the same setup. Šidák family of six, "
             f"lower bound {100 * CONF_LOWER:.3f}%. {F.SUFFIX}.", ""]
    try:
        for era in F.ERAS:
            lines += report_era(data[era], era, rates, events)
    finally:
        use_tf(15)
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
