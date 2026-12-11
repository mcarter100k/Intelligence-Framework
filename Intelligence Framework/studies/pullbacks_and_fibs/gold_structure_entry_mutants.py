"""gold_structure_entry_mutants.py — GPF-3 spec §8: apply each named mutant to a scratch copy of
studies/pullbacks_and_fibs/gold_structure_entry_study.py and run tests/test_gold_structure_entry.py against it.
usage: python3 studies/pullbacks_and_fibs/gold_structure_entry_mutants.py   (exit code = number of survivors)"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
WT = study_paths.PROJECT_ROOT
TARGET = study_paths.find("gold_structure_entry_study.py")   # the study file the tests import
REL = os.path.relpath(TARGET, WT)       # the same file inside the scratch copy of the project
PY = sys.executable
SRC = open(TARGET).read()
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
 "S13 swing high usable on its confirming bar": ("        while p < len(sh) and sh[p] + K < i:", "        while p < len(sh) and sh[p] + K <= i:"),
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
 "S31 entry bar's low left out of the structure": ("        struct = min(b[3] for b in q[anchor:i + 1])", "        struct = min(b[3] for b in q[anchor:i])"),
 "S32 a higher low stays armed": ("        higher_low = False\n        while r < len(sl)", "        higher_low = higher_low if i > ti else False\n        while r < len(sl)"),
 "S33 a passed higher low uses up the break line": ("        if broke:\n            line = None", "        if True:\n            line = None"),
 "S34 break on an equal close": ("        broke = line is not None and c > line", "        broke = line is not None and c >= line"),
 "S35 time exit from the touch bar": ("        xi = G.time_exit_index(q_times, h1_times, i)", "        xi = G.time_exit_index(q_times, h1_times, ti)"),
 "S36 50%-line death only below the line": ("        if lo <= stop50:", "        if lo < stop50:"),
 "S37 target death only above the target": ("        if h >= target:\n            return \"cancel_tp\"", "        if h > target:\n            return \"cancel_tp\""),
 "S38 buffer side runs ignore the buffer": ("            tb, _ = run_cell_s(ed, rates, events, buf=b, controls=False)", "            tb, _ = run_cell_s(ed, rates, events, controls=False)"),
 "S39 floor-bound count wrong": ("floor-bound {sum(x <= G.MIN_STOP_ATR + 1e-9 for x in ra)}", "floor-bound {sum(x < G.MIN_STOP_ATR - 1e-9 for x in ra)}"),
 "S40 mean D by trigger sign flipped": ('            dt = [t["r"] - r for t, r in pairs if t["trigger"] == trig]', '            dt = [r - t["r"] for t, r in pairs if t["trigger"] == trig]'),
 "S41 waiting order's cost on S's risk": ("        risk_l = lv[0] - lv[1]", "        risk_l = t[\"risk\"]"),
}
# Equivalent for trades (checked below on synthetic waits, not run against the tests):
EQUIV = {
 "E1 a passed higher low uses up the break line (trades only; the passed count differs, S33)":
     ("        if broke:\n            line = None", "        if True:\n            line = None"),
 "E2 only higher lows move the structure anchor":
     ("            anchor = j\n            if j > ti and q[j][3] > min(b[3] for b in q[ti:j]):\n                higher_low = True",
      "            if j > ti and q[j][3] > min(b[3] for b in q[ti:j]):\n                higher_low = True\n                anchor = j"),
}
CONTROLS = {   # positive controls on the paths E1 and E2 touch: each must show mismatches
 "C1 anchor never moves (S23; the anchor path, E2)": ("            anchor = j\n", "            pass\n"),
 "C2 a 1:3 pass ends the setup (the pass path, E1)":
     ("                cnt[\"signal_passed_1to3\"] += 1\n            continue",
      "                cnt[\"signal_passed_1to3\"] += 1\n            return \"passed\", {\"i\": i}"),
}
bad = 0
for name, (a, b) in M.items():
    assert SRC.count(a) == 1, name
    d = tempfile.mkdtemp()
    shutil.copytree(WT, os.path.join(d, "p"), ignore=shutil.ignore_patterns("venv", ".git", "__pycache__", "logs", "backups"))
    open(os.path.join(d, "p", REL), "w").write(SRC.replace(a, b))
    r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_structure_entry.py"],
                       cwd=os.path.join(d, "p"), capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    caught = r.returncode != 0
    first = next((l for l in r.stdout.splitlines() if l.startswith("FAILED")), "")
    print(f"{'CAUGHT' if caught else 'SURVIVED'}  {name}  {first[:100]}")
    bad += not caught
    shutil.rmtree(d)
print(f"\n{len(M) - bad} of {len(M)} mutants caught")


def equivalence(src_mut, waits):
    """Decisions of a mutated wait_structure that differ from the original: (status, bar, entry, stop)."""
    ns = {"__name__": "mut", "__file__": TARGET}
    exec(compile(src_mut, "mut", "exec"), ns)
    sys.path.insert(0, os.path.dirname(TARGET))
    import gold_structure_entry_study as S0
    bad_n = 0
    for args in waits:
        a = S0.wait_structure(*args)
        b = ns["wait_structure"](*args)
        if (a[0], a[1].get("i"), a[1].get("entry"), a[1].get("stop")) != (b[0], b[1].get("i"), b[1].get("entry"), b[1].get("stop")):
            bad_n += 1
    return bad_n


def synthetic_waits(n_walks=40):
    """Every touch of every setup, both sides, on n_walks synthetic 15-minute walks."""
    sys.path.insert(0, os.path.join(WT, "tests"))
    sys.path.insert(0, os.path.dirname(TARGET))
    import test_gold_pullback_fib as P
    import gold_structure_entry_study as S0
    G, F = S0.G, S0.F
    out = []
    for k in range(n_walks):
        ed = P.era_of(P.rw_q(70 * 96, 100 + k, drift=(-0.03, 0.0, 0.03)[k % 3], vol=(0.6, 0.8, 1.1)[k % 3]))
        sess = F.session_table(ed["D"])
        h4t = [b[0] for b in ed["H4"]]
        for side, q in (("long", ed["M15"]), ("short", F.mirror(ed["M15"]))):
            qt = [b[0] for b in q]
            sh, sl = S0.swings(q)
            for s in G.build_setups(ed["H4"], sess):
                if s["side"] != side or s["A"] is None or s["atr"] is None or s["order_t"] < qt[0]:
                    continue
                st, ti, B = G.wait_touch(q, G.bisect.bisect_left(qt, s["order_t"]), s)
                if st == "touch":
                    out.append((q, ti, G.signal_deadline(h4t, qt[ti]), G.levels(s["A"], B, s["atr"]), s["atr"], sh, sl))
    return out


waits = synthetic_waits()
print(f"\nequivalence on {len(waits)} synthetic waits (decision mismatches; 0 = equivalent):")
eq_bad = False
for name, (a, b) in CONTROLS.items():
    assert SRC.count(a) == 1, name
    c = equivalence(SRC.replace(a, b), waits)
    print(f"  {c:5d}  {name}  (must be > 0)")
    eq_bad |= c == 0
for name, (a, b) in EQUIV.items():
    assert SRC.count(a) == 1, name
    m = equivalence(SRC.replace(a, b), waits)
    print(f"  {m:5d}  {name}")
    eq_bad |= m != 0
sys.exit(bad + eq_bad)
