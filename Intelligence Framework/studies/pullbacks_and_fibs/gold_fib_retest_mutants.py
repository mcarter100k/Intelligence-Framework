"""gold_fib_retest_mutants.py — FRT-1 spec §9: apply each named mutant to a scratch copy of
studies/pullbacks_and_fibs/gold_fib_retest_study.py and run tests/test_gold_fib_retest.py against it.
usage: python3 studies/pullbacks_and_fibs/gold_fib_retest_mutants.py   (exit code = number of survivors)"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
WT = study_paths.PROJECT_ROOT
TARGET = study_paths.find("gold_fib_retest_study.py")   # the study file the tests import
REL = os.path.relpath(TARGET, WT)       # the same file inside the scratch copy of the project
PY = sys.executable
SRC = open(TARGET).read()
M = {
 "M1a swing used as a level before confirmed": ("while p < len(hs) and hs[p] + k < j:", "while p < len(hs) and hs[p] < j:"),
 "M1b setup reads one bar past the break": ('"A": min(L[level_i:j + 1])', '"A": min(L[level_i:j + 2])'),
 "M2 break on the high": ("or Cl[j] <= H[level_i]:", "or H[j] <= H[level_i]:"),
 "M3 target first on both-touch": ('        if lo <= stop + off:\n            return j, stop, "stop", mfe', '        if lo <= stop + off and h < target + off:\n            return j, stop, "stop", mfe'),
 "M4 gap exits at stop price": ('return j, o - off, "stop_gap", mfe', 'return j, stop, "stop_gap", mfe'),
 "M5a S 1:3 filter removed": ("            if rr >= MIN_RR:\n                if o <= stop + off:", "            if True:\n                if o <= stop + off:"),
 "M5b D 1:3 filter removed": ('            if rr < MIN_RR:\n                return "below_1to3"', '            if False:\n                return "below_1to3"'),
 "M6 mirror without high/low swap": ("return [(t, -o, -l, -h, -c) for t, o, h, l, c in bars]", "return [(t, -o, -h, -l, -c) for t, o, h, l, c in bars]"),
 "M7 spread dropped": ("return (gross - spread - fin) / risk", "return (gross - fin) / risk"),
 "M8 Wednesday counted once": ("n = held_nights(t_in, t_out)", "n = min(held_nights(t_in, t_out), 1)"),
 "M9 overlapping trades allowed": ('if mode != "counts" and busy_until is not None and s["order_t"] < busy_until:', "if False:"),
 "M10 sealed-span check removed": ("if EXAM[0] <= t[:10] <= EXAM[1]:", "if False:"),
 "M11 S no cancel on TP1": ('        elif h >= tp1 + off:\n            return "cancel_tp"', '        elif False:\n            return "cancel_tp"'),
 "M12 fill-bar target without a gap open": ("if o <= level - off and h >= target + off:", "if h >= target + off:"),
 "M13 R on actual (gap) risk": ('"risk": level - stop', '"risk": min(o + off, level) - stop'),
 "M14 gap fill booked at the level": ('"entry": min(o + off, level)', '"entry": level'),
 "M15 order at the break bar's open": ('s["order_t"] = bars[s["break_i"]][0] + cfg["bar"]', 's["order_t"] = bars[s["break_i"]][0]'),
 "M16 ATR includes the order's session": ("    k = bisect.bisect_left(days, sday)\n    return statistics.fmean", "    k = bisect.bisect_right(days, sday)\n    return statistics.fmean"),
 "M17 trend reads the current session": ("    k = bisect.bisect_left(days, sday)\n    if k - 1 - TREND_N < 0:", "    k = bisect.bisect_right(days, sday)\n    if k - 1 - TREND_N < 0:"),
 "M18 D window 48h": ('s["deadline"] = s["order_t"] + cfg["window"]', 's["deadline"] = s["order_t"] + 2 * cfg["window"]'),
 "M19 S running B reads the current bar": ("        tp1 = tp(B, A, TP1)\n        if lo <= level - off:", "        B = max(B, h)\n        tp1 = tp(B, A, TP1)\n        if lo <= level - off:"),
 "M20 D B includes the touch bar": ("            if lo <= level:\n                rlow = lo\n", "            if lo <= level:\n                rlow = lo\n                B = max(B, h)\n"),
 "M21 D stop floor removed": ("stop = min(rlow - D_BUFFER_ATR * atr, entry - D_MIN_STOP_ATR * atr)", "stop = rlow - D_BUFFER_ATR * atr"),
 "M22 D origin kill removed": ('        if lo <= A:\n            return "killed_origin"', '        if False:\n            return "killed_origin"'),
 "M23 D entry at the level, not the close": ("            entry = c + off\n", "            entry = level + off\n"),
 "M24 control from any month": ('pool = [i for i in by_month[(tr["t_in"].year, tr["t_in"].month)] if', 'pool = [i for i in range(len(h1)) if'),
 "M25 control hold x10": ("            xi = time_exit_index(times, r_i, cell, entry_t)\n            res = manage(bars, r_i,", "            xi = 10 * time_exit_index(times, r_i, cell, entry_t)\n            res = manage(bars, r_i,"),
 "M26 control entered at the open": ("            entry = bars[r_i][4]\n", "            entry = bars[r_i][1]\n"),
 "M27 trade exit time at the bar's open": ("        t_out = times[ei] + H1BAR\n", "        t_out = times[ei]\n"),
 "M28 verdict drift condition removed": (" and drift_lb is not None and drift_lb > 0", ""),
 "M29 REFUTED line 0.15": ("REFUTE_LINE, MIN_N = 0.05, 20", "REFUTE_LINE, MIN_N = 0.15, 20"),
 "M30 lower bound at 90%": ("CONF_LOWER, CONF_UPPER, CONF_DRIFT = 1 - ALPHA, 0.90, 0.90", "CONF_LOWER, CONF_UPPER, CONF_DRIFT = 0.90, 0.90, 0.90"),
 "M31 D no cancel on TP1": ('            elif h >= tp(B, A, TP1):\n                return "cancel_tp"', '            elif False:\n                return "cancel_tp"'),
 "M32 S stop-line kill removed": ('            if lo <= stop:\n                return "killed_stop_line"', '            if False:\n                return "killed_stop_line"'),
 "M33 D time exit 48h": ('"hold": timedelta(hours=24)}}', '"hold": timedelta(hours=48)}}'),
 "M34 S time exit 30 bars": ('"window_bars": 30, "hold_bars": 120}', '"window_bars": 30, "hold_bars": 30}'),
}
bad = 0
for name, (a, b) in M.items():
    assert SRC.count(a) == 1, name
    d = tempfile.mkdtemp()
    shutil.copytree(WT, os.path.join(d, "p"), ignore=shutil.ignore_patterns("venv", ".git", "__pycache__", "logs", "backups"))
    open(os.path.join(d, "p", REL), "w").write(SRC.replace(a, b))
    r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_fib_retest.py"],
                       cwd=os.path.join(d, "p"), capture_output=True, text=True)
    caught = r.returncode != 0
    first = next((l for l in r.stdout.splitlines() if l.startswith("FAILED")), "")
    print(f"{'CAUGHT' if caught else 'SURVIVED'}  {name}  {first[:100]}")
    bad += not caught
    shutil.rmtree(d)
print(f"\n{len(M) - bad} of {len(M)} mutants caught")
sys.exit(bad)
