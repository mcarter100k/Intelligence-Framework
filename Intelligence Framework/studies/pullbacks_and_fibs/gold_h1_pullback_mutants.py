"""gold_h1_pullback_mutants.py — GPF-7 spec §2.9 item 3: plant each named fault in a scratch copy of the project and run
tests/test_gold_h1_pullback.py against it. The clean copy must pass first and last. Each fault's text must appear exactly
once in the study file, so the fault planted is the one named.
usage: python3 studies/pullbacks_and_fibs/gold_h1_pullback_mutants.py   (exit code = number of survivors)"""
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
ROOT = study_paths.PROJECT_ROOT
TARGET = study_paths.find("gold_h1_pullback_study.py")    # the study file the tests import
REL = os.path.relpath(TARGET, ROOT)     # the same file inside the scratch copy of the project
SRC = open(TARGET).read()
M = {
    # the twelve the plan names
    "H1 swing k 5 -> 4": ("\"H1\": Chart(\"H1\", 5,", "\"H1\": Chart(\"H1\", 4,"),
    "H1 wait 30 -> 29": ("timedelta(hours=1), 30, 30, 120)", "timedelta(hours=1), 29, 30, 120)"),
    "H1 hold 30 -> 31": ("timedelta(hours=1), 30, 30, 120)", "timedelta(hours=1), 30, 31, 120)"),
    "H1 random window 120 -> 480": ("timedelta(hours=1), 30, 30, 120)", "timedelta(hours=1), 30, 30, 480)"),
    "H1 bar length 1 hour -> 4 hours": ("Chart(\"H1\", 5, timedelta(hours=1)", "Chart(\"H1\", 5, timedelta(hours=4)"),
    "1:3 rule removed": ("status, *fill = W.place(bars[i], 1, s[\"A\"], lv, s[\"atr\"], sp)",
                         "status, *fill = (\"gap through the stop\",) if bars[i][1] <= lv[1] else (\"entered\", min(bars[i][1], lv[0]), lv[1], lv[2], lv[0] - lv[1])"),
    "line floor 0.10 removed": ("return max(0.10, round(0.5 * 2.1 / math.sqrt(trades_a_year), 2))", "return round(0.5 * 2.1 / math.sqrt(trades_a_year), 2)"),
    "line 0.5 -> 0.4": ("round(0.5 * 2.1 /", "round(0.4 * 2.1 /"),
    "MIXED never returned": ("return (\"MIXED\" if any(", "return (\"GO ON\" if any("),
    "span check >= 0 where it should be > 0": ("statistics.fmean(rs) <= 0 for rs", "statistics.fmean(rs) < 0 for rs"),
    "overlap ignores the side": ("for a, b in wins.get(s[\"side\"], ())", "for v in wins.values() for a, b in v"),
    "TOO FEW at 19 in the decision": ("    if len(allr) < MIN_TRADES:", "    if len(allr) < 19:"),
    "TOO FEW at 19 in the counts": ("    if tot[\"least\"] < MIN_TRADES:", "    if tot[\"least\"] < 19:"),
    "sells too few at 19 in the counts": ("    if tot[\"least sells\"] < MIN_TRADES:", "    if tot[\"least sells\"] < 19:"),
    # the chart setting used where the code reads it, not only in the table
    "swing k fixed at 4 in the setups": ("for s in F.find_setups(bs, ch.k):", "for s in F.find_setups(bs, 4):"),
    "hold fixed at 30 in the exit": ("- 1 + ch.hold", "- 1 + 30"),
    "random window fixed at 120": ("- 1 + ch.window", "- 1 + 120"),
    "order time a 4-hour bar after the break": ("s[\"order_t\"] = bs[s[\"break_i\"]][0] + ch.bar", "s[\"order_t\"] = bs[s[\"break_i\"]][0] + timedelta(hours=4)"),
    "exit read on the 4-hour hold": ("xi, why = last_bar(i, q_times, h1_times, ch)", "xi, why = last_bar(i, q_times, h1_times, CHART[\"H4\"])"),
    # the counts step
    "trades a year from the least only": ("mid = (tot[\"least\"] + tot[\"most\"]) / 2", "mid = tot[\"least\"]"),
    "years counted in 365-day years": ("/ timedelta(days=365.25) for era", "/ timedelta(days=365) for era"),
    "overlap window includes the deadline": ("a <= s[\"order_t\"] < b", "a <= s[\"order_t\"] <= b"),
    "least sells counts buys": ("tot[\"least sells\"] += sum(t[\"side\"] == \"short\"", "tot[\"least sells\"] += sum(t[\"side\"] == \"long\""),
    # the real-price check
    "check compares nothing": ("        same = a == b", "        same = True"),
    "check compares the number of trades only": ("        same = a == b", "        same = len(a) == len(b)"),
    "check ignores the counts": ("        ok = ok and same and mc == tc", "        ok = ok and same"),
    "check runs the 1-hour settings": ("mine, mc = run(data[era], CHART[\"H4\"], rates, sides[era])", "mine, mc = run(data[era], CHART[\"H1\"], rates, sides[era])"),
    "check gives GPF-4 no sides": ("theirs, tc = W.run_way(data[era], 1, rates, sides[era])", "theirs, tc = W.run_way(data[era], 1, rates, None)"),
    "check key leaves out the result": ("t.get(\"how\"), round(t.get(\"r\", 0), 9)) for t in ts]", "t.get(\"how\")) for t in ts]"),
    # the spot printout, for the hand check
    "spot rows from the swing, not the prior swing": ("first = max(0, s[\"A_i\"] - ch.k)", "first = max(0, s[\"level_i\"] - ch.k)"),
    "spot rows rounded to cents": ("\" \".join(show(x) for x in b[1:5])", "\" \".join(f\"{x:.2f}\" for x in b[1:5])"),
    "spot Z rounded to cents": ("Z {show(px(t['Z']), 4)}", "Z {px(t['Z']):.2f}"),
    "prior swing one swing too early": ("s[\"A_i\"] = lows[k] if k >= 0 else None", "s[\"A_i\"] = lows[k - 1] if k >= 1 else None"),
    # the counts' bars and years
    "span years from the other span": ("years of setups {span_years[era]:.2f}", "years of setups {span_years[W.ERAS[0]]:.2f}"),
    # final fix pass (26 Dec 2026): the sealed years
    "loader without the sealed check": ("    return W.load_bars(archive)", "    W.H.refuse = lambda d, what: None\n    return W.load_bars(archive)"),
    # the report's own figures
    "random pool ignores the side": ("bisect.bisect_right(q_times, end - Q)) if W.side_at(sides, q_times[i] + Q) == own]",
                                     "bisect.bisect_right(q_times, end - Q))]"),
    "random entries on the 4-hour chart": ("add_random(mine[era], data[era], CHART[\"H1\"], rates", "add_random(mine[era], data[era], CHART[\"H4\"], rates"),
    "overlap of the 1-hour trades with themselves": ("overlap_share(ts, all4)", "overlap_share(ts, ts)"),
    "by month with the 1-hour trades twice": ("by_month(ts, all4)", "by_month(ts, ts)"),
    "by year prints the range as gold's change": ("gold {facts[y][0]:+.1f}%", "gold {facts[y][1]:+.1f}%"),
    "4-hour comparison against the trend": ("h4 = {era: run(data[era], CHART[\"H4\"], rates, sides[era])[0]",
                                            "h4 = {era: run(data[era], CHART[\"H4\"], rates, sides[era], against=True)[0]"),
    # full: the line, the folder, the hand-check trades
    "full decides on a fixed 0.10": ("lines = report_lines(data, rates, sides, LINE, head)", "lines = report_lines(data, rates, sides, 0.10, head)"),
    "full makes no run folder": ("        os.makedirs(d, exist_ok=True)", "        pass"),
    "hand-check trades only printed": ("        fh.write(\"\\n\".join([\"\", \"## Five trades to check by hand\", \"\"] + spot) + \"\\n\")", "        pass"),
    # the counts' wiring
    "counts overlap of the 1-hour setups with themselves": ("{overlapping(h1, h4)} of {len(h1)}", "{overlapping(h1, h1)} of {len(h1)}"),
    "median leg over one setup's ATR": ("mid_atr = statistics.median(l / s[\"atr\"] for l, s in zip(legs, h1)) if legs",
                                        "mid_atr = mid / h1[0][\"atr\"] if legs"),
    "least mode holds the 4-hour chart's deadline": ("busy = signal_deadline(tf_times, q_times[i], ch) if mode == \"least\"",
                                                     "busy = signal_deadline(tf_times, q_times[i], CHART[\"H4\"]) if mode == \"least\""),
}


def run(root):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_gold_h1_pullback.py"],
                       cwd=root, env=env, capture_output=True, text=True)
    return r.returncode, (r.stdout.strip().splitlines() or ["no output"])[-1]


def main():
    alive = []
    for name, (old, new) in M.items():
        assert SRC.count(old) == 1 and old != new, f"{name}: the text appears {SRC.count(old)} times, not once"
    with tempfile.TemporaryDirectory() as d:
        root = os.path.join(d, "p")
        shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("venv", ".git", "__pycache__", "logs", "backups"))
        target = os.path.join(root, REL)
        code, last = run(root)
        print("clean copy first:", last)
        assert code == 0, "the clean copy fails; nothing below would mean anything"
        for name, (old, new) in M.items():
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
