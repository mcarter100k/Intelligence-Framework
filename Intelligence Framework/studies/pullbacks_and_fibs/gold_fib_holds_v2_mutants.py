"""gold_fib_holds_v2_mutants.py — GFH-2 spec §4: apply each named mutant to a scratch copy of
studies/pullbacks_and_fibs/gold_fib_holds_v2_study.py and run tests/test_gold_fib_holds_v2.py against it.
usage: python3 studies/pullbacks_and_fibs/gold_fib_holds_v2_mutants.py   (exit code = number of survivors)"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
WT = study_paths.PROJECT_ROOT
TARGET = study_paths.find("gold_fib_holds_v2_study.py")   # the study file the tests import
REL = os.path.relpath(TARGET, WT)       # the same file inside the scratch copy of the project
PY = sys.executable
SRC = open(TARGET).read()
M = {
 "V1 weekend rule skipped": [("        d1c, xc, lg = C.convert(raw[\"D\"], raw[tf])", "        d1c, xc, lg = raw[\"D\"], raw[tf], {}")],
 "V2 daily bars unconverted": [('            conv["D"] = d1c', '            conv["D"] = raw["D"]')],
 "V3 15- and 5-minute unconverted": [('INTRADAY = ("H4", "H1", "M15", "M5")', 'INTRADAY = ("H4", "H1")')],
 "V4 GFH-1 runner check removed": [("if sha(G.__file__) != GFH1_RUNNER_SHA or G.SPEC_SHA != GFH1_SPEC_SHA:", "if False:")],
 "V5 spec sha check removed": [("if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:", "if SPEC_SHA is None:")],
 "V6 run-once check removed": [('    if os.path.exists(report):\n        raise SystemExit(f"{report} exists: GFH-2', '    if False:\n        raise SystemExit(f"{report} exists: GFH-2')],
 "V7 sealed check removed": [("            if G.SEALED[0] <= s <= G.SEALED[1]:", "            if False:")],
 "V8 forward bars kept": [("        if s > span[1]:\n            skipped += 1\n            continue", "        if False:\n            skipped += 1\n            continue")],
 "V9 bars before the span kept": [("        if s < span[0]:\n            raise SystemExit", "        if False:\n            raise SystemExit")],
 "V10 weekly from the unconverted daily": [('    data["W"] = G.weekly(data["D"])', '    data["W"] = G.weekly(cut(raw["D"], span)[0])')],
}
bad = 0
for name, subs in M.items():
    src = SRC
    for a, b in subs:
        assert src.count(a) == 1, name
        src = src.replace(a, b)
    d = tempfile.mkdtemp()
    try:
        shutil.copytree(WT, os.path.join(d, "p"), ignore=shutil.ignore_patterns("venv", ".git", "__pycache__", "logs", "backups"))
        open(os.path.join(d, "p", REL), "w").write(src)
        r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_fib_holds_v2.py"],
                           cwd=os.path.join(d, "p"), capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    caught = r.returncode != 0
    first = next((l for l in r.stdout.splitlines() if l.startswith("FAILED")), "")
    print(f"{'CAUGHT' if caught else 'SURVIVED'}  {name}  {first[:90]}", flush=True)
    bad += not caught
print(f"{len(M) - bad} of {len(M)} caught")
sys.exit(bad)
