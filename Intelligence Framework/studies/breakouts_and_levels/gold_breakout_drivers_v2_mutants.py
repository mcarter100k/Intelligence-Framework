"""gold_breakout_drivers_v2_mutants.py — BRK-1b spec §6: apply each named mutant of the counts step to a
scratch copy of studies/breakouts_and_levels/gold_breakout_drivers_v2_study.py and run tests/test_gold_breakout_drivers_v2.py and tests/test_gold_breakout_drivers_v2_full.py.
usage: python3 studies/breakouts_and_levels/gold_breakout_drivers_v2_mutants.py   (exit code = number of survivors)"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
WT = study_paths.PROJECT_ROOT
TARGET = study_paths.find("gold_breakout_drivers_v2_study.py")   # the study file the tests import
REL = os.path.relpath(TARGET, WT)       # the same file inside the scratch copy of the project
PY = sys.executable
SRC = open(TARGET).read()
M = {
 "C1 a wick counts as a break": [("            if not (c > level if up else c < level):", "            if not ((bars[d][2] > level) if up else (bars[d][3] < level)):")],
 "C2 swing usable one bar early": [("while p < len(conf) and conf[p][0] <= d - 1:", "while p < len(conf) and conf[p][0] <= d:")],
 "C3 failure window one bar short": [("for x in range(d + 1, d + fail_n + 1))", "for x in range(d + 1, d + fail_n))")],
 "C4 a level breaks more than once": [("if latest[kind] is None or (kind, latest[kind][1]) in used:", "if latest[kind] is None:")],
 "C5 4-hour window 6 bars": [('FAIL_N = {"D": 3, "H4": 18}', 'FAIL_N = {"D": 3, "H4": 6}')],
 "C6 T1 without the hour before": [("i = bisect.bisect_left(rel, t - timedelta(hours=1))", "i = bisect.bisect_left(rel, t)")],
 "C7 T1 daily on the calendar date": [("return any(session_of(r) == s for r in rel[i:i + 40])", "return any(r.date() == t.date() for r in rel[i:i + 40])")],
 "C8 EUR/USD sign flipped": [('("EUR_USD", -1)', '("EUR_USD", +1)')],
 "C9 dollar ATR at the same bar": [("out[name] = sign * (lb[j][4] - lb[jp][4]) / atr[jp]", "out[name] = sign * (lb[j][4] - lb[jp][4]) / atr[j]")],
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
 # full step (spec rev 1)
 "F1 strata ignore direction": [('out.append(((r["side"], lay[r["side"]][r["band"]]), bool(tg), r["held"]))', 'out.append((("all", lay[r["side"]][r["band"]]), bool(tg), r["held"]))')],
 "F2 strata weighted equally": [("        w = nt + nu\n        num += w", "        w = 1\n        num += w")],
 "F3 empty side not left out": [("        if nt == 0 or nu == 0:\n            out += 1", "        if False:\n            out += 1")],
 "F4 thin-cell minimum 4": [("MIN_SIDE = 5 ", "MIN_SIDE = 4 ")],
 "F5 merge order swapped": [("           {0: 0, 1: 0, 2: 1, 3: 2},             # < 0.25 into 0.25-0.5", "           {0: 0, 1: 1, 2: 2, 3: 2},             # < 0.25 into 0.25-0.5")],
 "F6 layout counts untaggable breaks as untagged": [('        rs = [r for r in recs if r["side"] == side and r[key] is not None]\n        lay[side] = None', '        rs = [r for r in recs if r["side"] == side]\n        lay[side] = None')],
 "F7 resample weights tagged only": [("            w = np.where(valid, NT + NU, 0.0)", "            w = np.where(valid, NT, 0.0)")],
 "F8 resamples left out not counted": [("        return est, int((~valid).any(axis=1).sum())", "        return est, 0")],
 "F9 one-sided p": [("        p = float(min(1.0, 2 * min((ok <= 0).mean(), (ok >= 0).mean())))", "        p = float(min(1.0, (ok <= 0).mean()))")],
 "F10 80% interval": [("        q = (1 - CONF) / 2\n        p = float", "        q = (1 - CONF)\n        p = float")],
 "F11 Holm strict": [("        if p <= alpha / (m - rank):", "        if p < alpha / (m - rank):")],
 "F12 Holm m not fixed": [("        if p <= alpha / (m - rank):", "        if p <= alpha / (len(order) - rank):")],
 "F13 shift ignores direction": [('    return [bt[(r["i"] + s) % n][(key, r["side"])] for r in recs]', '    return [bt[(r["i"] + s) % n][(key, "up")] for r in recs]')],
 "F14 shift without wrap": [('    return [bt[(r["i"] + s) % n][(key, r["side"])] for r in recs]', '    return [bt[min(r["i"] + s, n - 1)][(key, r["side"])] for r in recs]')],
 "F15 shifts from 0": [("rng.integers(SHIFT_MIN, n_bars - SHIFT_MIN + 1, size=N_PLACEBO)", "rng.integers(0, n_bars - SHIFT_MIN + 1, size=N_PLACEBO)")],
 "F16 placebo tie passes": [("    return abs(est) > thr, sum(abs(est) > x for x in sizes), len(sizes), thr", "    return abs(est) >= thr, sum(abs(est) > x for x in sizes), len(sizes), thr")],
 "F17 placebo on signed values": [("    sizes = sorted(abs(v) for v in vals if v is not None)", "    sizes = sorted(v for v in vals if v is not None)")],
 "F18 placebo keeps untaggable breaks": [("    recs = [r for r in recs if r[key] is not None]\n    vals, lo = [], 0", "    vals, lo = [], 0")],
 "F19 week shift in UTC": [("    loc = t.astimezone(NY).replace(tzinfo=None) + timedelta(weeks=k)\n    return loc.replace(tzinfo=NY).astimezone(UTC)", "    return t + timedelta(weeks=k)")],
 "F20 controls on release days": [('        elif key(b[0]) in keys and session_of(b[0]) not in rel_days:', '        elif key(b[0]) in keys:')],
 "F21 hour-before counted as inside": [("        if ev[i][0] >= t:\n            inside = True", "        if True:\n            inside = True")],
 "F22 legs not shuffled with gold": [("            x = loff[name][src]", "            x = loff[name][pos]")],
 "F23 Q1 base not by direction": [('        k = (tg, side) if tg in ("T2", "T3") else tg\n        v = [bool(r[k])', '        k = (tg, "up") if tg in ("T2", "T3") else tg\n        v = [bool(r[k])')],
 "F24 SUPPORTED ignores the placebo": [("    return bool(holm_pass and plc[0] and e is not None", "    return bool(holm_pass and e is not None")],
 "F25 SUPPORTED ignores the raw sign": [("                and cell[\"raw\"] is not None and cell[\"raw\"] != 0 and (cell[\"raw\"] > 0) == (e > 0))", "                )")],
 "F26 SUPPORTED ignores USED INSUFFICIENT": [('and used["est"] is not None and not used["insufficient"] and', 'and used["est"] is not None and')],
 "F27 run-once check removed": [("    if os.path.exists(report):\n        raise SystemExit(f\"{report} exists: BRK-1", "    if False:\n        raise SystemExit(f\"{report} exists: BRK-1")],
 "F28 spec sha check removed": [("    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:\n        raise SystemExit(\"spec not frozen", "    if SPEC_SHA is None:\n        raise SystemExit(\"spec not frozen")],
 "F29 INSUFFICIENT at 20 weeks": [('    out["insufficient"] = min(out["weeks"]) < MIN_WEEKS or', '    out["insufficient"] = min(out["weeks"]) <= MIN_WEEKS or')],
 "F30 INSUFFICIENT keeps its p": [('    if out["insufficient"]:\n        out["p"] = None', '    if False:\n        out["p"] = None')],
 "F31 dollar from the leg's own previous bar": [("        j, jp = idx.get(t), idx.get(tp)", "        j = idx.get(t)\n        jp = None if j is None or j == 0 else j - 1")],
 "F32 EUR/USD-alone uses USD/JPY": [('dollar_tag(r["mv"]["EUR_USD"], side)', 'dollar_tag(r["mv"]["USD_JPY"], side)')],
 "F33 week from the UTC date": [('"dist": e["distance_atr"], "week": week_index(s, span[0])', '"dist": e["distance_atr"], "week": week_index(bars[i][0].date(), span[0])')],
 "F34 clock ratio inverted": [('"control_breaks": sum(ctl_n), "ratio": (rr / cr) if', '"control_breaks": sum(ctl_n), "ratio": (cr / rr) if')],
 "F35 Holm alpha from 1 - CONF": [("def holm(ps, m=M_PRIMARY, alpha=ALPHA):", "def holm(ps, m=M_PRIMARY, alpha=1 - CONF):")],
 # BRK-1b (Thu 10 Dec 2026): the three-pair basket
 "C23 basket divided by four": [("    return None if mv is None else sum(mv.values()) / len(LEGS)", "    return None if mv is None else sum(mv.values()) / 4")],
 "C24 a fourth pair in the basket": [('LEGS = (("USD_JPY", +1), ("EUR_USD", -1), ("AUD_USD", -1))', 'LEGS = (("USD_JPY", +1), ("EUR_USD", -1), ("AUD_USD", -1), ("USD_CAD", +1))')],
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
        open(os.path.join(d, "p", REL), "w").write(src)
        r = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_breakout_drivers_v2.py", "tests/test_gold_breakout_drivers_v2_full.py"],
                           cwd=os.path.join(d, "p"), capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    caught = r.returncode != 0
    first = next((l for l in r.stdout.splitlines() if l.startswith("FAILED")), "")
    print(f"{'CAUGHT' if caught else 'SURVIVED'}  {name}  {first[:90]}", flush=True)
    bad += not caught
print(f"{len(M) - bad} of {len(M)} caught")
sys.exit(bad)
