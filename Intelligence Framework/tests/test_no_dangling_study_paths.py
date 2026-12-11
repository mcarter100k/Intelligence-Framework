"""No document points at a study file that is not there
(docs/specs/studies_reorganization_design.md §8.2). Every studies/... path
named in the logs, docs, foundation, markups, scripts, studies and the live
modules either exists, or is listed in studies/MOVED_FILES.md: under "Moved"
(old path -> new path, the 2026-12-10 reorganization) or under "Removed
earlier" (path -> the commit that removed it). Frozen specs, old log entries
and run records keep their old paths on purpose; this file is how a reader
finds where those files went."""
import glob
import os
import re

from _paths import ROOT

MOVED_FILES = os.path.join(ROOT, "studies", "MOVED_FILES.md")
LIVE_MODULES = ("gold_briefing.py", "gold_levels.py", "market_basics.py", "oanda_feed.py",
                "calendar_fetch.py", "news_gate.py", "display_time.py", "ledger_io.py",
                "release_actuals.py")
SCANNED_FOLDERS = ("docs", "foundation", "markups", "scripts", "studies")
EXCLUDED = {
    "studies/MOVED_FILES.md": "it lists the old paths by design",
    "docs/specs/studies_reorganization_design.md": "names old, example and planted paths on purpose",
    "docs/specs/studies_reorganization_plan.md": "names old, example and planted paths on purpose",
}
PATH = re.compile(r"(?<![A-Za-z0-9_])studies/[A-Za-z0-9_./*-]+")

# Every file under studies/ at faeacc9 (main before the reorganization), README.md aside.
FAEACC9_STUDY_FILES = (
    "studies/brk1_data.py",
    "studies/broker_financing_probe.py",
    "studies/candle_pattern_occurrence.py",
    "studies/candle_pattern_occurrence_result.md",
    "studies/ccd1_arrival_calibration.py",
    "studies/ccd1_arrival_calibration_result.md",
    "studies/ccd1_arrival_lastweek.py",
    "studies/ccd1_arrival_lastweek_level_break_result.md",
    "studies/ccd1_arrival_lastweek_margin_result.md",
    "studies/ccd1_arrival_lastweek_result.md",
    "studies/ccd1_gold_alert_budget.py",
    "studies/ccd1_gold_alert_budget_result.md",
    "studies/ccd1_level_break_budget.py",
    "studies/ccd1_level_break_budget_result.md",
    "studies/ccd1_prototype.py",
    "studies/ccd1_prototype_result.md",
    "studies/fomc_statement_times_2006_2013.csv",
    "studies/gold_2026_release_reactions.py",
    "studies/gold_breakout_drivers_v2_mutants.py",
    "studies/gold_breakout_drivers_v2_result.md",
    "studies/gold_breakout_drivers_v2_study.py",
    "studies/gold_breakout_report.md",
    "studies/gold_breakout_study.py",
    "studies/gold_entry_all_setups.py",
    "studies/gold_fetch_guard.py",
    "studies/gold_fib_holds_mutants.py",
    "studies/gold_fib_holds_result.md",
    "studies/gold_fib_holds_study.py",
    "studies/gold_fib_holds_v2_mutants.py",
    "studies/gold_fib_holds_v2_result.md",
    "studies/gold_fib_holds_v2_study.py",
    "studies/gold_fib_retest_mutants.py",
    "studies/gold_fib_retest_result.md",
    "studies/gold_fib_retest_study.py",
    "studies/gold_gls1_inputs.py",
    "studies/gold_gls1_volatility.py",
    "studies/gold_gls1_window_financing.py",
    "studies/gold_hourly_break_detector.py",
    "studies/gold_level_break_detector.py",
    "studies/gold_ltf_structure_result.md",
    "studies/gold_ltf_structure_study.py",
    "studies/gold_m15_study_data.py",
    "studies/gold_morning_window_result.md",
    "studies/gold_morning_window_study.py",
    "studies/gold_move_size_report.md",
    "studies/gold_move_size_study.py",
    "studies/gold_oanda_client.py",
    "studies/gold_program_screen.py",
    "studies/gold_pullback_depth_report.md",
    "studies/gold_pullback_depth_study.py",
    "studies/gold_pullback_detector.py",
    "studies/gold_pullback_fib_mutants.py",
    "studies/gold_pullback_fib_result.md",
    "studies/gold_pullback_fib_study.py",
    "studies/gold_pullback_tf_mutants.py",
    "studies/gold_pullback_tf_result.md",
    "studies/gold_pullback_tf_study.py",
    "studies/gold_release_window_result.md",
    "studies/gold_release_window_study.py",
    "studies/gold_round_levels_result.md",
    "studies/gold_round_levels_study.py",
    "studies/gold_rule_costs.py",
    "studies/gold_session_data.py",
    "studies/gold_session_report.md",
    "studies/gold_session_runner.py",
    "studies/gold_session_study.py",
    "studies/gold_spread_windows.py",
    "studies/gold_structure_entry_mutants.py",
    "studies/gold_structure_entry_result.md",
    "studies/gold_structure_entry_study.py",
    "studies/gold_subhourly_probe.py",
    "studies/gold_subhourly_study_data.py",
    "studies/gold_subhourly_used_data.py",
    "studies/history_study_convert.py",
    "studies/leg_data_report.md",
    "studies/markup_swings.py",
    "studies/metals_availability_probe.py",
    "studies/timing_claims_sweep.py",
    "studies/us_events_2005_2013.csv",
    "studies/us_events_2021_2026.csv",
    "studies/us_events_2026.csv",
    "studies/us_events_sources.json",
)


def _scanned_files():
    out = [os.path.join(ROOT, f) for f in ("validation_log.md", "README.md", "AGENTS.md") + LIVE_MODULES]
    for top in SCANNED_FOLDERS:
        for d, dirs, files in os.walk(os.path.join(ROOT, top)):
            dirs[:] = [x for x in dirs if x != "__pycache__"]
            out += [os.path.join(d, f) for f in files if f.endswith((".md", ".py", ".sh"))]
    return [p for p in out if os.path.relpath(p, ROOT) not in EXCLUDED]


FILE_ENDINGS = (".py", ".md", ".csv", ".json", ".txt", ".sh")


def _as_file(path):
    """`studies/shared_tools/gold_rule_costs.held_nights` names a function in
    studies/shared_tools/gold_rule_costs.py."""
    name = path.rsplit("/", 1)[-1]
    if "." in name and "*" not in name and not name.endswith(FILE_ENDINGS):
        return path.rsplit("/", 1)[0] + "/" + name.split(".", 1)[0] + ".py"
    return path


def _named_paths():
    found = {}
    for p in _scanned_files():
        for m in PATH.findall(open(p, encoding="utf-8").read()):
            path = _as_file(m.rstrip(".,)`'\""))
            found.setdefault(path, os.path.relpath(p, ROOT))
    return found


def _tables():
    moved, removed, section = {}, {}, None
    for line in open(MOVED_FILES, encoding="utf-8"):
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        cells = re.findall(r"`([^`]+)`", line)
        if section == "Moved" and len(cells) == 2:
            moved[cells[0]] = cells[1]
        elif section == "Removed earlier" and len(cells) >= 1 and line.startswith("|"):
            removed[cells[0]] = line
    return moved, removed


def _exists(path):
    if "*" in path:
        return bool(glob.glob(os.path.join(ROOT, path)))
    return os.path.exists(os.path.join(ROOT, path))


def test_every_named_study_path_exists_or_is_listed():
    moved, removed = _tables()
    dangling = sorted((path, where) for path, where in _named_paths().items()
                      if not _exists(path) and path not in moved and path not in removed)
    assert dangling == []


def test_every_moved_to_path_exists():
    moved, _ = _tables()
    assert len(moved) >= 89
    assert sorted(new for new in moved.values() if not _exists(new)) == []


def test_no_listed_old_path_still_exists():
    moved, removed = _tables()
    assert sorted(p for p in list(moved) + list(removed) if _exists(p)) == []


def test_every_file_that_moved_is_listed():
    moved, _ = _tables()
    assert len(FAEACC9_STUDY_FILES) == 82
    gone = [p for p in FAEACC9_STUDY_FILES if not os.path.exists(os.path.join(ROOT, p))]
    assert sorted(p for p in gone if p not in moved) == []


def _paths_that_do_not_exist(text):
    return sorted({p for p in (_as_file(m.rstrip(".,)`'\"")) for m in PATH.findall(text))
                   if not _exists(p)})


def test_study_docstrings_name_paths_that_exist():
    """A study's docstring is how it is run and read: its usage lines and the
    files it names use the paths as they are now, not paths listed as moved.
    (Body lines, such as a printed label, keep their words: §4.2.)"""
    import ast
    bad = []
    for p in glob.glob(os.path.join(ROOT, "studies", "**", "*.py"), recursive=True):
        doc = ast.get_docstring(ast.parse(open(p, encoding="utf-8").read())) or ""
        bad += [(os.path.relpath(p, ROOT), q) for q in _paths_that_do_not_exist(doc)]
    assert sorted(bad) == []


def test_tests_name_study_paths_that_exist():
    """Tests cite the study they pin by its current path. This file is left
    out: its list of every study file before the reorganization names old
    paths by design."""
    bad = []
    for p in glob.glob(os.path.join(ROOT, "tests", "*.py")):
        if os.path.basename(p) == "test_no_dangling_study_paths.py":
            continue
        bad += [(os.path.basename(p), q)
                for q in _paths_that_do_not_exist(open(p, encoding="utf-8").read())]
    assert sorted(bad) == []
