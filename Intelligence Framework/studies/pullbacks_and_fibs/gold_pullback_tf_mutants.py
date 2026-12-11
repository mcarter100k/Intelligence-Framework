"""gold_pullback_tf_mutants.py — GPF-2 spec §8: apply each named mutant to a scratch copy of
studies/pullbacks_and_fibs/gold_pullback_tf_study.py and run tests/test_gold_pullback_tf.py against it.
usage: python3 studies/pullbacks_and_fibs/gold_pullback_tf_mutants.py   (exit code = number of survivors)"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
WT = study_paths.PROJECT_ROOT
TARGET = study_paths.find("gold_pullback_tf_study.py")   # the study file the tests import
REL = os.path.relpath(TARGET, WT)       # the same file inside the scratch copy of the project
PY = sys.executable
SRC = open(TARGET).read()
M = {
 "T1 timeframe switch does nothing": ("    G.Q = timedelta(minutes=minutes)\n", "    pass\n"),
 "T2 Sidak over two cells": ("ALPHA6 = 1 - (1 - 0.05) ** (1 / 6)", "ALPHA6 = 1 - (1 - 0.05) ** (1 / 2)"),
 "T3 REFUTED line 0.15": ("REFUTE_LINE, MIN_N = 0.05, 20", "REFUTE_LINE, MIN_N = 0.15, 20"),
 "T4 without-largest condition dropped": ("if s[\"lower\"] > 0 and s[\"no_best\"] > 0:", "if s[\"lower\"] > 0:"),
 "T5 waiting order fills on the next bar": ("status, w = G.enter_l(bars, ti, lv)", "status, w = G.enter_l(bars, ti + 1, lv)"),
 "T6 D sign flipped": ('return [t["r"] - r for t, r in pairs]', 'return [r - t["r"] for t, r in pairs]'),
 "T7 waiting order exit time at the bar open": ("    t_out = q_times[res[0]] + G.Q\n", "    t_out = q_times[res[0]]\n"),
 "T8 waiting order managed from the next bar": ("res = F.manage(bars, ti, w[\"entry\"], w[\"stop\"], lv[2], xi, True, lv[0])", "res = F.manage(bars, ti, w[\"entry\"], w[\"stop\"], lv[2], xi, False, lv[0])"),
 "T9 1-hour read as 30 minutes": ('return {"M5": 5, "M15": 15, "M30": 30, "H1": 60}[tf]', 'return {"M5": 5, "M15": 15, "M30": 30, "H1": 30}[tf]'),
 "T10 MIN_N 10": ("REFUTE_LINE, MIN_N = 0.05, 20", "REFUTE_LINE, MIN_N = 0.05, 10"),
 "T11 upper bound at 95%": ("CONF_LOWER, CONF_UPPER = 1 - ALPHA6, 0.90", "CONF_LOWER, CONF_UPPER = 1 - ALPHA6, 0.95"),
 "T12 waiting order without the target": ("res = F.manage(bars, ti, w[\"entry\"], w[\"stop\"], lv[2], xi,", "res = F.manage(bars, ti, w[\"entry\"], w[\"stop\"], lv[3], xi,"),
 "T13 waiting order financing from entry close": ("fin = F.financing(s[\"side\"], w[\"entry\"], q_times[ti], t_out, rates)", "fin = 0.0"),
 "T14 unpaired setups dropped silently": ("        else:\n            why[st] += 1", "        else:\n            pass"),
 "T15 bar-spacing check removed": ("    if got != timedelta(minutes=minutes):", "    if False:"),
 "T16 5-minute file skips the spacing check": ('            check_spacing(bars, minutes_of(tf), f"{era} {tf}")', '            check_spacing(bars, minutes_of(tf), f"{era} {tf}") if tf != "M5" else None'),
 "T17 counts leaves the bar length set": ("            print()\n    finally:\n        use_tf(15)", "            print()\n    finally:\n        pass"),
 "T18 full leaves the bar length set": ("            lines += report_era(data[era], era, rates, events)\n    finally:\n        use_tf(15)", "            lines += report_era(data[era], era, rates, events)\n    finally:\n        pass"),
 "T19 split ignores a difference": ('    if a != b:\n        return "differ"', '    if False:\n        return "differ"'),
 "T20 gap exits not folded in": ('    return how.split("_")[0]', "    return how"),
 "T21 verdict on the 15-minute reference row": ('            if era == "STUDY" and not ref:', '            if era == "STUDY":'),
 "T22 verdict on the learning data": ('            if era == "STUDY" and not ref:', "            if not ref:"),
 "T23 split counted on unpaired setups too": ('            out.append((t, r))\n            split[split_name(t["how"], det["how"])] += 1\n        else:\n            why[st] += 1',
     '            out.append((t, r))\n        else:\n            why[st] += 1\n        split["differ"] += 1'),
 "T24 waiting order from the touch bar after": ('    status, w = G.enter_l(bars, ti, lv)', '    status, w = G.enter_l(bars, ti, lv)\n    ti = ti + 1 if status == "entered" and ti + 1 < len(bars) else ti'),
}
bad = 0
for name, (a, b) in M.items():
    assert SRC.count(a) == 1, name
    d = tempfile.mkdtemp()
    shutil.copytree(WT, os.path.join(d, "p"), ignore=shutil.ignore_patterns("venv", ".git", "__pycache__", "logs", "backups"))
    open(os.path.join(d, "p", REL), "w").write(SRC.replace(a, b))
    r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_pullback_tf.py"],
                       cwd=os.path.join(d, "p"), capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    caught = r.returncode != 0
    first = next((l for l in r.stdout.splitlines() if l.startswith("FAILED")), "")
    print(f"{'CAUGHT' if caught else 'SURVIVED'}  {name}  {first[:100]}")
    bad += not caught
    shutil.rmtree(d)
print(f"\n{len(M) - bad} of {len(M)} mutants caught")
sys.exit(bad)
