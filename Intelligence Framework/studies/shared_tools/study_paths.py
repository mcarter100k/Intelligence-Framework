"""study_paths.py — tells every study where the project and the other study folders are.

The studies live in topic folders under studies/ (see studies/README.md). A
study that uses another study, or a file elsewhere in the project, loads this
module first with two lines:

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
    import study_paths

Loading it puts every topic folder on the import path, so a study can still
say `import gold_breakout_study` wherever that file lives. It also gives:

PROJECT_ROOT   the project folder (the one holding gold_briefing.py)
EVENT_TABLES   the folder of US release and Fed tables several studies read
find(name)     the full path of a study file, whichever topic folder holds it

Standard library only. Never imported by the live code.
(docs/specs/studies_reorganization_design.md §7)
"""
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STUDIES_DIR = os.path.join(PROJECT_ROOT, "studies")
STUDY_FOLDERS = (
    "shared_tools",               # code other studies reuse; never a study on its own
    "event_tables",               # the US release and Fed tables
    "getting_data",               # scripts that fetch or probe data, and the data reports
    "timing_and_move_size",       # how far gold moves and when
    "pullbacks_and_fibs",         # pullback depth and the owner's fib setups
    "lower_timeframe_structure",  # 4-hour breaks entered on 30/15/5-minute charts
    "breakouts_and_levels",       # breakouts, what surrounds them, round numbers
    "news_and_releases",          # gold around CPI, jobs and Fed releases
    "candle_patterns",            # candle shapes on gold
    "briefing_alert_design",      # how the briefing's levels and alerts were designed
    "rule_screens",               # screens across several rules at once
)
EVENT_TABLES = os.path.join(STUDIES_DIR, "event_tables")


def find(name, studies_dir=STUDIES_DIR, folders=STUDY_FOLDERS):
    """The full path of the file `name` in one of the topic folders.
    Refuses (FileNotFoundError) if no folder holds it, and (ValueError) if
    more than one does, because then an import could pick the wrong one."""
    hits = [os.path.join(studies_dir, f, name) for f in folders
            if os.path.isfile(os.path.join(studies_dir, f, name))]
    if not hits:
        raise FileNotFoundError(f"{name} is in none of the study folders under {studies_dir}")
    if len(hits) > 1:
        raise ValueError(f"{name} is in more than one study folder: {hits}")
    return hits[0]


def _add_folders_to_import_path(studies_dir=STUDIES_DIR, folders=STUDY_FOLDERS):
    """Put each topic folder at the front of the import path, once, in the order listed."""
    for f in reversed(folders):
        path = os.path.join(studies_dir, f)
        while path in sys.path:
            sys.path.remove(path)
        sys.path.insert(0, path)


_add_folders_to_import_path()
