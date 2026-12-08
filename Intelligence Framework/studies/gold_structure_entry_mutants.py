"""gold_structure_entry_mutants.py — GPF-3 spec §8: apply each named mutant to a scratch copy of
studies/gold_structure_entry_study.py and run tests/test_gold_structure_entry.py against it.
usage: python3 studies/gold_structure_entry_mutants.py   (exit code = number of survivors)"""
import os, shutil, subprocess, sys, tempfile
WT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
SRC = open(os.path.join(WT, "studies/gold_structure_entry_study.py")).read()
# Equivalent mutant, not run: "swing high usable on its confirming bar" (sh + K <= i). The
# confirming bar's high is below the swing high (strict swing), so it can never close above it.
M = {
 "S1 higher-low trigger removed": ("            if j > ti and q[j][3] > min(b[3] for b in q[ti:j]):", "            if False:"),
 "S2 an equal low counts as higher": ("q[j][3] > min(b[3] for b in q[ti:j])", "q[j][3] >= min(b[3] for b in q[ti:j])"),
 "S3 the bottom counts as a higher low": ("            if j > ti and q[j][3] > min(b[3] for b in q[ti:j]):", "            if j > ti:"),
 "S4 higher low known one bar early": ("while r < len(sl) and sl[r] + K <= i:", "while r < len(sl) and sl[r] + K - 1 <= i:"),
 "S5 pre-touch swing low used": ("            if j < ti:\n                continue", "            if j < ti:\n                pass"),
 "S6 stop under the pullback's bottom": ("        struct = min(b[3] for b in q[anchor:i + 1])", "        struct = min(b[3] for b in q[ti:i + 1])"),
 "S7 lower lows after the swing low ignored": ("        struct = min(b[3] for b in q[anchor:i + 1])", "        struct = q[anchor][3]"),
 "S8 no buffer": ("STRUCT_BUF_ATR = 0.05 ", "STRUCT_BUF_ATR = 0.0 "),
 "S9 stop floor removed": ("        st = min(struct - buf * atr, entry - G.MIN_STOP_ATR * atr)", "        st = struct - buf * atr"),
 "S10 too-wide check removed": ("        if risk > F.MAX_STOP_ATR * atr:", "        if False:"),
 "S11 1:3 removed": ("        if rr < G.MIN_RR:", "        if False:"),
 "S12 a used swing high stays armed": ("            line = None                               # this swing high is used", "            pass                                      # this swing high is used"),
 "S14 spent-swing rule removed": ("    if cur is not None and all(q[j][4] <= q[cur][2] for j in range(cur + 1, ti)):", "    if cur is not None:"),
 "S15 50%-line death removed": ('        if lo <= stop50:\n            return "killed_stop_line"', '        if False:\n            return "killed_stop_line"'),
 "S16 target death removed": ('        if h >= target:\n            return "cancel_tp"', '        if False:\n            return "cancel_tp"'),
 "S17 window ignored": ('        if t >= deadline:\n            return "cancel_window"', '        if False:\n            return "cancel_window"'),
 "S18 entry at the bar's open": ("        entry = c\n", "        entry = o\n"),
 "S19 entry time at the bar's open": ("        entry_t = q_times[i] + G.Q\n", "        entry_t = q_times[i]\n"),
 "S20 managed from the signal bar": ('res = F.manage(bars, i, w["entry"], w["stop"], target, xi, False, Z)', 'res = F.manage(bars, i, w["entry"], w["stop"], target, xi, True, Z)'),
 "S21 one-slot rule removed": ('if mode != "counts" and busy_until is not None and s["order_t"] < busy_until:', "if False:"),
 "S22 swing lows from the highs": ("F.swing_highs([-b[3] for b in bars], K)", "F.swing_highs([-b[2] for b in bars], K)"),
 "S23 anchor never moves": ("            anchor = j\n", "            pass\n"),
 "S24 Sidak over six cells": ("ALPHA2 = 1 - (1 - 0.05) ** (1 / 2)", "ALPHA2 = 1 - (1 - 0.05) ** (1 / 6)"),
 "S25 without-largest condition dropped": ('    if s["lower"] > 0 and s["no_best"] > 0:', '    if s["lower"] > 0:'),
 "S26 REFUTED line 0.15": ("REFUTE_LINE, MIN_N = 0.05, 20", "REFUTE_LINE, MIN_N = 0.15, 20"),
 "S27 verdict on the learning data": ('        if era == "STUDY":\n            lines.append(f"  - **VERDICT', '        if True:\n            lines.append(f"  - **VERDICT'),
 "S28 counts leaves the bar length set": ("            print()\n    finally:\n        T.use_tf(15)", "            print()\n    finally:\n        pass"),
 "S29 full leaves the bar length set": ("            lines += report_era(data[era], era, rates, events)\n    finally:\n        T.use_tf(15)", "            lines += report_era(data[era], era, rates, events)\n    finally:\n        pass"),
 "S30 swing k = 3": ("K = 4 ", "K = 3 "),
}
bad = 0
for name, (a, b) in M.items():
    assert SRC.count(a) == 1, name
    d = tempfile.mkdtemp()
    shutil.copytree(WT, os.path.join(d, "p"), ignore=shutil.ignore_patterns("venv", ".git", "__pycache__", "logs", "backups"))
    open(os.path.join(d, "p/studies/gold_structure_entry_study.py"), "w").write(SRC.replace(a, b))
    r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_structure_entry.py"],
                       cwd=os.path.join(d, "p"), capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    caught = r.returncode != 0
    first = next((l for l in r.stdout.splitlines() if l.startswith("FAILED")), "")
    print(f"{'CAUGHT' if caught else 'SURVIVED'}  {name}  {first[:100]}")
    bad += not caught
    shutil.rmtree(d)
print(f"\n{len(M) - bad} of {len(M)} mutants caught")
sys.exit(bad)
