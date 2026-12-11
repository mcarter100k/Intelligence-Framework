"""gold_pullback_fib_mutants.py — GPF-1 spec §9: apply each named mutant to a scratch copy of
studies/pullbacks_and_fibs/gold_pullback_fib_study.py and run tests/test_gold_pullback_fib.py against it.
usage: python3 studies/pullbacks_and_fibs/gold_pullback_fib_mutants.py   (exit code = number of survivors)"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
WT = study_paths.PROJECT_ROOT
TARGET = study_paths.find("gold_pullback_fib_study.py")   # the study file the tests import
REL = os.path.relpath(TARGET, WT)       # the same file inside the scratch copy of the project
PY = sys.executable
SRC = open(TARGET).read()
M = {
 "G1 A = FRT-1's origin (low after the level)": ('s["A"] = min(L[lows[k]:s["break_i"] + 1]) if k >= 0 else None', 's["A"] = min(L[s["level_i"]:s["break_i"] + 1]) if k >= 0 else None'),
 "G2 swing low may come after the level": ('k = bisect.bisect_left(lows, s["level_i"]) - 1', 'k = bisect.bisect_left(lows, s["break_i"]) - 1'),
 "G3 zone at 50%": ("ZONE, HALF = 0.382, 0.5", "ZONE, HALF = 0.5, 0.5"),
 "G4 stop on the 50% line": ("STOP_BUF_ATR = 0.05 ", "STOP_BUF_ATR = 0.0 "),
 "G5 target on the -0.27 line": ("TP_OFF_ATR = 0.02 ", "TP_OFF_ATR = 0.0 "),
 "G6 touch B reads the current bar": ("        t, o, h, lo, c = q[i]\n        if t >= s[\"touch_deadline\"]:", "        t, o, h, lo, c = q[i]\n        B = max(B, h)\n        if t >= s[\"touch_deadline\"]:"),
 "G7 no death on target before the touch": ('        if h >= target_of(A, B, atr):\n            return "cancel_tp", i, B', '        if False:\n            return "cancel_tp", i, B'),
 "G8 touch window ignored": ('        if t >= s["touch_deadline"]:\n            return "cancel_window", i, B', '        if False:\n            return "cancel_window", i, B'),
 "G9 A line = the low bar's high only": ("line = max(h, q[i - 1][2]) if i > 0 else h", "line = h"),
 "G10 A equal low re-arms": ("if low_i is None or lo < q[low_i][3]:", "if low_i is None or lo <= q[low_i][3]:"),
 "G11 C swing usable one bar early": ("            while p < len(sh) and sh[p] + K15 < i:", "            while p < len(sh) and sh[p] + K15 <= i:"),
 "G12 a passed signal stays armed": ("        line = None                                    # this signal is used", "        pass                                           # this signal is used"),
 "G13 stop-line kill removed": ('        if lo <= stop:\n            return "killed_stop_line"', '        if False:\n            return "killed_stop_line"'),
 "G14 target-before-signal death removed": ('        if h >= target:\n            return "cancel_tp", {"i": i}', '        if False:\n            return "cancel_tp", {"i": i}'),
 "G15 signal 1:3 filter removed": ("        if rr < MIN_RR:\n            if cnt is not None:", "        if False:\n            if cnt is not None:"),
 "G16 L 1:3 filter removed": ('    if rr < MIN_RR:\n        return "below_1to3"', '    if False:\n        return "below_1to3"'),
 "G17 stop floor removed": ("        st = min(st, entry - MIN_STOP_ATR * atr)\n", ""),
 "G18 too-wide check removed": ("        if risk > F.MAX_STOP_ATR * atr:  ", "        if False:  "),
 "G37 too-wide ends the setup": ('                cnt["signal_passed_too_wide"] += 1\n            continue', '                cnt["signal_passed_too_wide"] += 1\n            return "stop_too_wide", {"i": i}'),
 "G38 spent-swing check removed": ("cur is not None and all(q[j][4] <= q[cur][2] for j in range(cur + 1, ti)):", "cur is not None:"),
 "G19 signal entry at the bar's open": ("        entry = c\n", "        entry = o\n"),
 "G20 L gap fill booked at Z": ('"entry": min(o, Z)', '"entry": Z'),
 "G21 L risk from the gap fill": ('"risk": Z - stop, "rr": rr, "on_bar": True', '"risk": min(o, Z) - stop, "rr": rr, "on_bar": True'),
 "G22 time exit 30 hours": ("HOLD_H1 = 120 ", "HOLD_H1 = 30 "),
 "G23 signal window counted from the break": ("        deadline = signal_deadline(h4_times, q_times[ti])\n", "        deadline = s[\"touch_deadline\"]\n"),
 "G24 overlapping trades allowed": ('if mode != "counts" and busy_until is not None and s["order_t"] < busy_until:', "if False:"),
 "G25 control from any month": ('pool = [i for i in by_month[(tr["t_in"].year, tr["t_in"].month)] if', 'pool = [i for i in range(len(q_times)) if'),
 "G26 control entered at the open": ("            entry = bars[r_i][4]\n", "            entry = bars[r_i][1]\n"),
 "G27 precise stop = the 50% stop": ("st = rlow - STOP_BUF_ATR * atr if tight else stop", "st = stop"),
 "G28 setup decided at the break bar's open": ('s["order_t"] = bars[s["break_i"]][0] + H4BAR', 's["order_t"] = bars[s["break_i"]][0]'),
 "G29 sealed-span check removed": ("            if F.EXAM[0] <= t[:10] <= F.EXAM[1]:", "            if False:"),
 "G30 STUDY past 2013 allowed": ('if era == "STUDY" and out and out[-1][0].year > 2013:', "if False:"),
 "G31 time exit from the next hour": ("hi = bisect.bisect_right(h1_times, q_times[fi]) - 1", "hi = bisect.bisect_right(h1_times, q_times[fi])"),
 "G32 control may reuse the entry bar": ('if i != tr["fi"] and i + 1 < len(bars)]', "if i + 1 < len(bars)]"),
 "G33 B includes the touch bar": ('        lv = levels(s["A"], B, s["atr"])\n', '        lv = levels(s["A"], max(B, bars[ti][2]), s["atr"])\n'),
 "G34 C swings from the wrong space": ('sh = {k: F.swing_highs([b[2] for b in v], K15) for k, v in spaces.items()}', 'sh = {k: F.swing_highs([b[2] for b in q], K15) for k in spaces}'),
 "G35 trade exit time at the bar's open": ("        t_out = q_times[ei] + Q\n", "        t_out = q_times[ei]\n"),
 "G36 spread dropped from signal 1:3": ("        rr = (target - entry - SPREAD) / (risk + SPREAD)\n", "        rr = (target - entry) / risk\n"),
}
bad = 0
for name, (a, b) in M.items():
    assert SRC.count(a) == 1, name
    d = tempfile.mkdtemp()
    shutil.copytree(WT, os.path.join(d, "p"), ignore=shutil.ignore_patterns("venv", ".git", "__pycache__", "logs", "backups"))
    open(os.path.join(d, "p", REL), "w").write(SRC.replace(a, b))
    r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_pullback_fib.py"],
                       cwd=os.path.join(d, "p"), capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    caught = r.returncode != 0
    first = next((l for l in r.stdout.splitlines() if l.startswith("FAILED")), "")
    print(f"{'CAUGHT' if caught else 'SURVIVED'}  {name}  {first[:100]}")
    bad += not caught
    shutil.rmtree(d)
print(f"\n{len(M) - bad} of {len(M)} mutants caught")
sys.exit(bad)
