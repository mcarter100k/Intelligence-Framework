"""gold_fib_holds_mutants.py — GFH-1 spec §7: apply each named mutant of the full step to a scratch
copy of studies/pullbacks_and_fibs/gold_fib_holds_study.py and run tests/test_gold_fib_holds.py against it.
usage: python3 studies/pullbacks_and_fibs/gold_fib_holds_mutants.py   (exit code = number of survivors)"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
WT = study_paths.PROJECT_ROOT
TARGET = study_paths.find("gold_fib_holds_study.py")   # the study file the tests import
REL = os.path.relpath(TARGET, WT)       # the same file inside the scratch copy of the project
PY = sys.executable
SRC = open(TARGET).read()
M = {
 "F1 touch-bar high counts as a hold": [('    if bars[t][3] <= dn_px:\n        return "ambiguous" if bars[t][2] >= up_px else "break"\n    last',
                                          '    if bars[t][2] >= up_px and bars[t][3] > dn_px:\n        return "hold"\n    if bars[t][3] <= dn_px:\n        return "ambiguous" if bars[t][2] >= up_px else "break"\n    last')],
 "F2 touch bar reaching both = break": [('    if bars[t][3] <= dn_px:\n        return "ambiguous" if bars[t][2] >= up_px else "break"\n    last',
                                          '    if bars[t][3] <= dn_px:\n        return "break"\n    last')],
 "F3 later bar reaching both = hold": [('        if up and dn:\n            return "ambiguous"', '        if False:\n            return "ambiguous"')],
 "F4 barrier at 6 points": [("D_BAR = 8.0 ", "D_BAR = 6.0 ")],
 "F5 gap check removed": [('rec = {"t": t, "gap": bars[t][1] <= px}', 'rec = {"t": t, "gap": False}')],
 "F6 gap needs an open beyond the line": [('rec = {"t": t, "gap": bars[t][1] <= px}', 'rec = {"t": t, "gap": bars[t][1] < px}')],
 "F7 pooled control rate": [('out["diff"] = rates[0] - (rates[1] + rates[2]) / 2',
                             'out["diff"] = rates[0] - sum(v for _, v in groups[1] + groups[2]) / (len(groups[1]) + len(groups[2]))')],
 "F8 matched legs off": [('if not e["r"] or any(r is None for r in recs):', 'if not e["r"] or recs[0] is None:'),
                         ('if rec["t"] is None or (pred', 'if rec is None or rec["t"] is None or (pred')],
 "F9 close checked before the high": [('        if bars[j][2] >= up_px:\n            return "hold"\n        if bars[j][4] <= dn_px:\n            return "break"',
                                       '        if bars[j][4] <= dn_px:\n            return "break"\n        if bars[j][2] >= up_px:\n            return "hold"')],
 "F10 close version breaks on wicks": [('        if bars[j][4] <= dn_px:\n            return "break"', '        if bars[j][3] <= dn_px:\n            return "break"')],
 "F11 lower bars start one bar early": [("i = bisect.bisect_left(ltf_times, bars[t][0])", "i = max(0, bisect.bisect_left(ltf_times, bars[t][0]) - 1)")],
 "F12 lower span one higher bar long": [("t_end = bars[t + WINDOW + 1][0] if t + WINDOW + 1 < len(bars) else None",
                                        "t_end = bars[t + WINDOW + 2][0] if t + WINDOW + 2 < len(bars) else None")],
 "F13 lower start ignores the line": [("q = next((q for q in range(i, j) if ltf[q][3] <= px), None)", "q = next((q for q in range(i, j)), None)")],
 "F14 Q1 band closed at the top": [("1 if v - W <= e[field] < v + W else 0", "1 if v - W <= e[field] <= v + W else 0")],
 "F15 Q1 uses E's low": [('e["d"] = ratio_of(leg, min(bars[j][3] for j in range(leg["b"] + 1, end)))',
                          'e["d"] = ratio_of(leg, min(bars[j][3] for j in range(leg["b"] + 1, end + 1)))')],
 "F16 blocks of one week always": [("bl = np.array([w // self.block for w, _ in g], dtype=np.int64)",
                                    "bl = np.array([min(w, self.nb - 1) for w, _ in g], dtype=np.int64)")],
 "F17 one-sided p": [("2 * min((ok <= 0).mean(), (ok >= 0).mean())", "(ok <= 0).mean()")],
 "F18 Holm m not fixed": [("if p <= alpha / (m - rank):", "if p <= alpha / (len(order) - rank):")],
 "F19 INSUFFICIENT placebos compared": [('usable = [c for c in placebos if c["diff"] is not None and not c["insufficient"]]',
                                         'usable = [c for c in placebos if c["diff"] is not None]')],
 "F20 USED replication ignored": [('and used["diff"] is not None and not used["insufficient"] and used["diff"] > 0)', "and True)")],
 "F21 no usable placebo passes": [("and compared > 0 and beaten == compared", "and beaten == compared")],
 "F22 MIN_WEEKS 19": [("MIN_WEEKS = 20", "MIN_WEEKS = 19")],
 "F23 INSUFFICIENT counts records": [("wk = weeks if weeks is not None else [len({w for w, _ in g}) for g in groups]",
                                      "wk = weeks if weeks is not None else [len(g) for g in groups]")],
 "F24 week of the extreme bar": [('conf = bars[min(leg["b"] + k, len(bars) - 1)][0]', 'conf = bars[leg["b"]][0]')],
 "F25 release window ignores the bar length": [("rel[i] < t0 + BAR[tf] + RELEASE_PAD", "rel[i] < t0 + RELEASE_PAD")],
 "F26 morning to 9 AM": [("4 <= t0.astimezone(PT).hour < 8", "4 <= t0.astimezone(PT).hour < 9")],
 "F27 other seed": [("N_BOOT, SEED, CONF = 10_000, 20261209, 0.90", "N_BOOT, SEED, CONF = 10_000, 20261208, 0.90")],
 "F28 +-8 sensitivity at +-6": [('cell(("pm8", x), x, OFFSET_SENS)', 'cell(("pm8", x), x, OFFSET)')],
 "F29 2-ATR legs at 1 ATR": [('cell(("atr2", x), x, sub=[e for e in ent if e["atr_mult"] >= 2.0])', 'cell(("atr2", x), x, sub=[e for e in ent if e["atr_mult"] >= 1.0])')],
 "F30 rally and fall labels swapped": [('(("rally", bars, ltf), ("fall", mirror(bars), mirror(ltf) if ltf else None))',
                                        '(("fall", bars, ltf), ("rally", mirror(bars), mirror(ltf) if ltf else None))')],
 "F31 falls use unmirrored lower bars": [('("fall", mirror(bars), mirror(ltf) if ltf else None)', '("fall", mirror(bars), ltf)')],
 "F32 INSUFFICIENT primary cell keeps its p": [('ps = [None if c["insufficient"] else c["p"] for c in cs]', 'ps = [c["p"] for c in cs]')],
 "F33 Q1 weeks override dropped": [('cells[("q1", field, f)] = boot.diff(g, weeks=[len({w for w, v in gg if v}) for gg in g])',
                                    'cells[("q1", field, f)] = boot.diff(g)')],
 "F34 sha check removed": [("if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:\n        raise SystemExit(\"spec not frozen", "if SPEC_SHA is None:\n        raise SystemExit(\"spec not frozen")],
 "F35 run-once check removed": [('    if os.path.exists(report):\n        raise SystemExit(f"{report} exists: GFH-1', '    if False:\n        raise SystemExit(f"{report} exists: GFH-1')],
 "F36 pre-confirmation window one bar short": [("pre = [bars[j][3] for j in range(b + 1, min(b + k, end) + 1)]", "pre = [bars[j][3] for j in range(b + 1, min(b + k - 1, end) + 1)]")],
 "F37 touch one bar early": [("t = b + k + 1 + i", "t = b + k + i")],
 "F38 new-extreme break at 8": [('rec["newx"] = barrier(bars, t, leg["hb"] + 1, price_at(leg, v + NEWX_BRK))', 'rec["newx"] = barrier(bars, t, leg["hb"] + 1, price_at(leg, v + D_BAR))')],
 "F39 bounce target at 8": [("barrier(bars, t, price_at(leg, v - BOUNCE)", "barrier(bars, t, price_at(leg, v - D_BAR)")],
 "F40 unscheduled releases kept": [('if r.get("scheduled", "true") == "true" and r["time_et"]:\n                d = date.fromisoformat(r["date"])\n                h, m = map(int, r["time_et"].split(":"))\n                out.append(datetime(d.year, d.month, d.day, h, m, tzinfo=NY)',
                                    'if r["time_et"]:\n                d = date.fromisoformat(r["date"])\n                h, m = map(int, r["time_et"].split(":"))\n                out.append(datetime(d.year, d.month, d.day, h, m, tzinfo=NY)')],
 "F41 close version same-TF window one bar short": [('rec["close"] = close_barrier(bars, t, up, dn, last + 1,', 'rec["close"] = close_barrier(bars, t, up, dn, last,')],
 "F42 placebo tie beats": [('return sum(level["diff"] > c["diff"] for c in usable)', 'return sum(level["diff"] >= c["diff"] for c in usable)')],
}
bad = 0
for name, subs in M.items():
    src = SRC
    for a, b in subs:
        assert src.count(a) == 1, name
        src = src.replace(a, b)
    assert src != SRC, name
    d = tempfile.mkdtemp()
    try:
        shutil.copytree(WT, os.path.join(d, "p"), ignore=shutil.ignore_patterns("venv", ".git", "__pycache__", "logs", "backups"))
        open(os.path.join(d, "p", REL), "w").write(src)
        r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_fib_holds.py"],
                           cwd=os.path.join(d, "p"), capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    caught = r.returncode != 0
    first = next((l for l in r.stdout.splitlines() if l.startswith("FAILED")), "")
    print(f"{'CAUGHT' if caught else 'SURVIVED'}  {name}  {first[:100]}", flush=True)
    bad += not caught
print(f"{len(M) - bad} of {len(M)} caught")
sys.exit(bad)
