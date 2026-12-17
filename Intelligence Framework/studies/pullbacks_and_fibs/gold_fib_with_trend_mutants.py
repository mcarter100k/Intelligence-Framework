"""gold_fib_with_trend_mutants.py — GPF-4 spec §2.8: plant each named fault in a scratch copy of the project and run
tests/test_gold_fib_with_trend.py against it. The clean copy must pass first and last.
usage: python3 studies/pullbacks_and_fibs/gold_fib_with_trend_mutants.py   (exit code = number of survivors)"""
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
ROOT = study_paths.PROJECT_ROOT
TARGET = study_paths.find("gold_fib_with_trend_study.py")   # the study file the tests import
REL = os.path.relpath(TARGET, ROOT)     # the same file inside the scratch copy of the project
SRC = open(TARGET).read()
M = {
    "T1 side starts a day late": ("datetime.combine(day, time(14), PT)", "datetime.combine(day + timedelta(days=1), time(14), PT)"),
    "T2 side starts at 1 PM": ("time(14)", "time(13)"),
    "T3 side at its start moment still the old one": ("bisect.bisect_right(sides, t, key", "bisect.bisect_left(sides, t, key"),
    "T4 unknown before the first month treated as long": ("return sides[k][1] if k >= 0 else 0", "return sides[k][1] if k >= 0 else 1"),
    "T5 next change is the next month even on the same side": ("if when > t and s != side)", "if when > t)"),
    "T6 unknown month does not count as a change": ("if when > t and s != side)", "if when > t and s == -side)"),
    "T7 last month dropped": (" + [(two_pm(rows[-1].leave), T.direction(ends, bills, last))]", ""),
    "T8 last month uses the month before's reading": ("T.direction(ends, bills, last))]", "T.direction(ends, bills, T.step(last, -1)))]"),
    "T9 spread forgotten": ("    return flat if flat is not None else pct * abs(px)", "    return 0.0"),
    "T10 spread sign on sells": ("pct * abs(px)", "pct * px"),
    "T11 Way 2 stop without its gap": ("stop, target = A - P.STOP_BUF_ATR * atr, FAR", "stop, target = A, FAR"),
    "T12 Way 2 keeps the target": ("stop, target = A - P.STOP_BUF_ATR * atr, FAR", "stop = A - P.STOP_BUF_ATR * atr"),
    "T13 1:3 rule removed": ("    elif (target - Z - spread) / (Z - stop + spread) < F.MIN_RR:", "    elif False:"),
    "T14 1:3 rule on Way 2": ("    if way == 2:\n        stop, target", "    if way == 2 and (target - Z - spread) / (Z - stop + spread) < F.MIN_RR:\n        return (\"below 1:3\",)\n    if way == 2:\n        stop, target"),
    "T15 gap through the stop taken": ("    if bar[1] <= stop:", "    if False:"),
    "T16 always filled at the line": ("min(bar[1], Z), stop, target, Z - stop", "Z, stop, target, Z - stop"),
    "T17 risk from the fill": ("min(bar[1], Z), stop, target, Z - stop", "min(bar[1], Z), stop, target, min(bar[1], Z) - stop"),
    "T18 Way 2 held 120 hours": ("HOLD = {1: 120, 2: 480}", "HOLD = {1: 120, 2: 120}"),
    "T19 time exit an hour early": ("- 1 + HOLD[way]", "- 2 + HOLD[way]"),
    "T20 side change ignored by Way 2": ("if way == 2 and change <= q_times[-1] + Q:", "if False:"),
    "T21 side change closes Way 1 too": ("if way == 2 and change <= q_times[-1] + Q:", "if change <= q_times[-1] + Q:"),
    "T22 side change closes a bar late": ("c = bisect.bisect_right(q_times, change - Q) - 1", "c = bisect.bisect_right(q_times, change) - 1"),
    "T23 filter removed": ("            if not trend or trend != (-own if against else own):", "            if not trend:"),
    "T24 filter the wrong way round": ("(-own if against else own)", "(own if against else -own)"),
    "T25 unknown side traded": ("            if not trend or trend != (-own if against else own):", "            if trend and trend != (-own if against else own):"),
    "T26 waiting order survives a side change": ("touch_deadline=min(s[\"touch_deadline\"], change)", "touch_deadline=s[\"touch_deadline\"]"),
    "T27 one position at a time removed": ("if mode != \"most\" and busy is not None", "if False and busy is not None"),
    "T28 slot freed at entry": ("        busy = t[\"t_out\"]\n", "        busy = t[\"t_in\"]\n"),
    "T29 entry bar not checked for the stop": ("res = F.manage(bars, i, entry, stop, target, xi, True, lv[0])", "res = F.manage(bars, i, entry, stop, target, xi, False, lv[0])"),
    "T30 overnight charge dropped": ("F.r_value(t[\"gross\"], t[\"spread\"], t[\"fin\"], risk)", "F.r_value(t[\"gross\"], t[\"spread\"], 0.0, risk)"),
    "T31 overnight charge always a buy's": ("F.financing(s[\"side\"], entry, t[\"t_in\"]", "F.financing(\"long\", entry, t[\"t_in\"]"),
    "T32 random entries may be the trade itself": ("range(tr[\"fi\"] + 1, ", "range(tr[\"fi\"], "),
    "T33 random entries on any side of the trend": (" if side_at(sides, q_times[i] + Q) == own]", "]"),
    "T34 random entries from before the fill": ("range(tr[\"fi\"] + 1, ", "range(max(0, tr[\"fi\"] - 500), "),
    "T35 random entries pay no spread": ("F.r_value(res[1] - entry, spread_of(entry), fin, tr[\"risk\"])", "F.r_value(res[1] - entry, 0.0, fin, tr[\"risk\"])"),
    "T36 random entries pay no overnight charge": ("F.r_value(res[1] - entry, spread_of(entry), fin, tr[\"risk\"])", "F.r_value(res[1] - entry, spread_of(entry), 0.0, tr[\"risk\"])"),
    "T37 random entries managed from their own bar": ("tr[\"target\"] - tr[\"entry\"], xi, False)", "tr[\"target\"] - tr[\"entry\"], xi, True, entry)"),
    "T38 random draws not seeded": ("rng, q = random.Random(seed)", "rng, q = random.Random()"),
    "T39 Way 2 judged on Way 1's line": ("LINE = {1: 0.20, 2: 0.25}", "LINE = {1: 0.20, 2: 0.20}"),
    "T40 decided on the average, not the top of the range": ("\"STOP\" if top < LINE[way]", "\"STOP\" if statistics.fmean(rs) < LINE[way]"),
    "T41 too-few rule off by one": ("if len(rs) < MIN_N:\n        return \"TOO FEW\"", "if len(rs) <= MIN_N:\n        return \"TOO FEW\""),
    "T42 decided on the first span only": ("    ts = [t for era in ERAS for t in by_era[era][0]]", "    ts = [t for era in ERAS[:1] for t in by_era[era][0]]"),
    "T43 range at 95%": ("CONF, MIN_N, RANDOM_N = 20000, 7, 0.90", "CONF, MIN_N, RANDOM_N = 20000, 7, 0.95"),
    "T44 weekend rule not applied": ("**{tf: conv[tf][1] for tf in conv}", "**{tf: raw[tf] for tf in conv}"),
    "T45 daily bars not converted": ("rows = {\"D\": conv[\"H4\"][0]", "rows = {\"D\": raw[\"D\"]"),
    "T46 bars after the end kept": ("if start <= t < LAST[era]]", "if start <= t]"),
    "T47 runs without a freeze": ("    if SPEC_SHA is None or H.sha(SPEC) != SPEC_SHA:", "    if False:"),
    "T48 runs twice": ("        if os.path.exists(p):", "        if False:"),
    "T49 code pins not checked": ("    if CODE_SHA is None or code_now() != CODE_SHA:", "    if False:"),
    "T50 data pins not checked": ("    if DATA_SHA is None or data_now(archive) != DATA_SHA:", "    if False:"),
    "T51 counts read outcomes": ("        if mode != \"full\":\n            busy", "        F.manage(bars, i, entry, stop, target, xi, True, lv[0])\n        if mode != \"full\":\n            busy"),
    "T52 repricing keeps the old spread": ("F.r_value(t[\"gross\"], spread_of(t[\"entry\"], flat, pct)", "F.r_value(t[\"gross\"], t[\"spread\"]"),
    "T53 random entries ignore a side change": ("xi, _ = last_bar(way, i, q_times, h1_times, next_change(sides, t_in, own))", "xi, _ = last_bar(way, i, q_times, h1_times, F.NEVER)"),
    "R1 side-change cancel holds the slot to the old deadline": ("busy = (wait[\"touch_deadline\"] if got", "busy = (s[\"touch_deadline\"] if got"),
    "R2 slot freed when a trade is still open at the end": ("ends\"] += 1\n            busy = F.NEVER", "ends\"] += 1\n            busy = None"),
    "R3 random stop from the fill's distance": ("entry - tr[\"risk\"], entry", "entry - (tr[\"entry\"] - tr[\"stop\"]), entry"),
    "R4 side read a bar before the order": ("trend = side_at(sides, s[\"order_t\"])", "trend = side_at(sides, s[\"order_t\"] - Q)"),
    "R5 random entries always charged as buys": ("fin = F.financing(tr[\"side\"]", "fin = F.financing(\"long\""),
    "R6 1:3 rule on the default spread": ("sp = spread_of(lv[0], spread)", "sp = spread_of(lv[0])"),
    "R7 the two spans' files swapped": ("f\"leg_data/study/XAU", "f\"leg_data/modern/XAU"),
    "R8 the other spread ten times too big": ("(\"$0.50 flat\", 0.50, None)", "(\"$0.50 flat\", 5.0, None)"),
    "R9 range ends swapped": ("(F.bootstrap_lower_bound, F.bootstrap_upper_bound))", "(F.bootstrap_upper_bound, F.bootstrap_lower_bound))"),
    "R10 buys and sells swapped": ("((\"Buys\", \"long\"), (\"Sells\", \"short\"))", "((\"Buys\", \"short\"), (\"Sells\", \"long\"))"),
    "R11 the against line shows the with trades": ("for t in others[era][0]])}\"]", "for t in by_era[era][0]])}\"]"),
    "R12 random entries kept past the data": ("if xi < len(q) else None", "if True else None"),
    "R13 no marker left": ("    with open(MARKER, \"x\") as fh:\n        json.dump(stamp, fh, indent=1)\n", ""),
    "R14 one span's side used for both": ("mine = {era: run_way(data[era], way, rates, sides[era])", "mine = {era: run_way(data[era], way, rates, sides[\"STUDY\"])"),
    "R15 the spans' sides swapped": ("{\"STUDY\": \"B1\", \"USED\": \"B2\"}", "{\"STUDY\": \"B2\", \"USED\": \"B1\"}"),
    "R16 minus random the wrong way round": ("diff = [a - b for a, b in d]", "diff = [b - a for a, b in d]"),
    "R17 first span ends a year early": ("\"STUDY\": datetime(2013, 12, 31, 23", "\"STUDY\": datetime(2012, 12, 31, 23"),
    "R18 least count forgets the deadline": ("or mode == \"least\" else F.NEVER", "else F.NEVER"),
    "R19 spread on the risk, not the price": ("spread=spread_of(entry, spread))", "spread=spread_of(risk, spread))"),
    "R20 days held in hours": ("/ 86400 for t", "/ 3600 for t"),
    "R21 overnight charge from the fill bar's close": ("entry, t[\"t_in\"], t[\"t_out\"], rates)", "entry, t[\"t_in\"] + Q, t[\"t_out\"], rates)"),
    "R22 random entries charged from their bar's open": ("F.financing(tr[\"side\"], entry, t_in,", "F.financing(tr[\"side\"], entry, q_times[i],"),
    "R23 a change after the last price closes the trade": ("if way == 2 and change <= q_times[-1] + Q:", "if way == 2 and change != F.NEVER:"),
    "R24 random window 120 hours": ("WINDOW = 480", "WINDOW = 120"),
    "R25 random window one hour long": ("tr[\"t_in\"]) - 1 + WINDOW", "tr[\"t_in\"]) + WINDOW"),
    "T54 a power file left out of the pins": ("                           \"foundation/tools/power_check.py\"}))", "                           }))"),
}


def run(root):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_fib_with_trend.py"],
                       cwd=root, env=env, capture_output=True, text=True)
    return r.returncode, (r.stdout.strip().splitlines() or ["no output"])[-1]


def main():
    alive = []
    with tempfile.TemporaryDirectory() as d:
        root = os.path.join(d, "p")
        shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("venv", ".git", "__pycache__", "logs", "backups"))
        target = os.path.join(root, REL)
        code, last = run(root)
        print("clean copy first:", last)
        assert code == 0, "the clean copy fails; nothing below would mean anything"
        for name, (old, new) in M.items():
            assert SRC.count(old) >= 1 and old != new, f"{name}: text not found"
            with open(target, "w") as fh:
                fh.write(SRC.replace(old, new, 1))
            code, last = run(root)
            if code == 0:
                alive.append(name)
            print(("SURVIVED " if code == 0 else "caught   ") + name + ("" if code in (0, 1) else f"  [pytest code {code}: {last}]"), flush=True)
        with open(target, "w") as fh:
            fh.write(SRC)
        code, last = run(root)
        print("clean copy last:", last)
        assert code == 0
    print(f"{len(M)} faults, {len(alive)} survived")
    return len(alive)


if __name__ == "__main__":
    sys.exit(main())
