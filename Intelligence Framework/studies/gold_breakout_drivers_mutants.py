"""gold_breakout_drivers_mutants.py — BRK-1 spec §6: apply each named mutant of the counts step to a
scratch copy of studies/gold_breakout_drivers_study.py and run tests/test_gold_breakout_drivers.py.
usage: python3 studies/gold_breakout_drivers_mutants.py   (exit code = number of survivors)"""
import os, shutil, subprocess, sys, tempfile
WT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
SRC = open(os.path.join(WT, "studies/gold_breakout_drivers_study.py")).read()
M = {
 "C1 a wick counts as a break": [("            if not (c > level if up else c < level):", "            if not ((bars[d][2] > level) if up else (bars[d][3] < level)):")],
 "C2 swing usable one bar early": [("while p < len(conf) and conf[p][0] <= d - 1:", "while p < len(conf) and conf[p][0] <= d:")],
 "C3 failure window one bar short": [("for x in range(d + 1, d + fail_n + 1))", "for x in range(d + 1, d + fail_n))")],
 "C4 a level breaks more than once": [("if latest[kind] is None or (kind, latest[kind][1]) in used:", "if latest[kind] is None:")],
 "C5 4-hour window 6 bars": [('FAIL_N = {"D": 3, "H4": 18}', 'FAIL_N = {"D": 3, "H4": 6}')],
 "C6 T1 without the hour before": [("i = bisect.bisect_left(rel, t - timedelta(hours=1))", "i = bisect.bisect_left(rel, t)")],
 "C7 T1 daily on the calendar date": [("return any(session_of(r) == s for r in rel[i:i + 40])", "return any(r.date() == t.date() for r in rel[i:i + 40])")],
 "C8 EUR/USD sign flipped": [('("EUR_USD", -1)', '("EUR_USD", +1)')],
 "C9 dollar ATR at the same bar": [("tot += sign * (lb[j][4] - lb[j - 1][4]) / atr[j - 1]", "tot += sign * (lb[j][4] - lb[j - 1][4]) / atr[j]")],
 "C10 T2 threshold strict": [('return move <= -thr if side == "up" else move >= thr', 'return move < -thr if side == "up" else move > thr')],
 "C11 trend lookback one short": [("    d = bars[i][4] - bars[i - n][4]", "    d = bars[i][4] - bars[i - n + 1][4]")],
 "C12 New York to 2 PM": [("    if h < 14:\n        return \"New York\"", "    if h < 15:\n        return \"New York\"")],
 "C13 T6 on the current ATR": [("return tr >= BIG_TR * atr[i - 1] and not rel_flag", "return tr >= BIG_TR * atr[i] and not rel_flag")],
 "C14 T6 ignores releases": [("return tr >= BIG_TR * atr[i - 1] and not rel_flag", "return tr >= BIG_TR * atr[i - 1]")],
 "C15 yield holiday not skipped": [("    while j >= 0 and vals[j] is None:\n        j -= 1", "    pass")],
 "C16 T7 threshold strict": [('return chg <= -YIELD_BP if side == "up" else chg >= YIELD_BP', 'return chg < -YIELD_BP if side == "up" else chg > YIELD_BP')],
 "C17 both sealed checks removed": [("            if SEALED[0] <= session_of(t) <= SEALED[1]:\n                raise SystemExit", "            if False:\n                raise SystemExit"),
                                    ("        if SEALED[0] <= s <= SEALED[1]:\n            raise SystemExit", "        if False:\n            raise SystemExit")],
 "C18 forward bars kept": [("        if s > span[1]:\n            after += 1\n            continue", "        if False:\n            after += 1\n            continue")],
 "C19 graded when the window runs off": [("elif d + fail_n >= len(bars):", "elif d + fail_n > len(bars):")],
 "C20 hourly close may fall after the bar": [("j = bisect.bisect_left(h1_times, t1)", "j = len(h1_times)")],
 "C21 quiet lookback includes the break bar": [("w = bars[i - QUIET_N:i]", "w = bars[i - QUIET_N + 1:i + 1]")],
 "C22 weekend rule skipped": [('    d1c, h4c, _ = C.convert(raw["D"], raw["H4"])\n    _, h1c, _ = C.convert(raw["D"], raw["H1"])',
                               '    d1c, h4c, h1c = raw["D"], raw["H4"], raw["H1"]')],
}
EQUIVALENT = {"C2 swing usable one bar early"}   # a close beyond a swing on its confirmation bar cancels the swing
bad = 0
for name, subs in M.items():
    src = SRC
    for a, b in subs:
        assert src.count(a) == 1, name
        src = src.replace(a, b)
    d = tempfile.mkdtemp()
    try:
        shutil.copytree(WT, os.path.join(d, "p"), ignore=shutil.ignore_patterns("venv", ".git", "__pycache__", "logs", "backups"))
        open(os.path.join(d, "p/studies/gold_breakout_drivers_study.py"), "w").write(src)
        r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_breakout_drivers.py"],
                           cwd=os.path.join(d, "p"), capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    caught = r.returncode != 0
    first = next((l for l in r.stdout.splitlines() if l.startswith("FAILED")), "")
    print(f"{'CAUGHT' if caught else 'SURVIVED'}  {name}  {first[:90]}", flush=True)
    bad += not caught
print(f"{len(M) - bad} of {len(M)} caught")
sys.exit(bad)
