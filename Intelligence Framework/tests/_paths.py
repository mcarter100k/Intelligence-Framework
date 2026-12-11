"""Where the project is, for the tests. The tests live in tests/; the code,
scripts and ledgers they check are one level up. A wrong root would make
some tests skip or collect nothing, so it is asserted, not assumed."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.path.join(ROOT, "tests", "fixtures")
assert os.path.isfile(os.path.join(ROOT, "gold_briefing.py")), f"not the project root: {ROOT}"

STUDIES = os.path.join(ROOT, "studies")


def use_studies():
    """Put every study folder on the import path, the way the studies do it
    themselves (studies/shared_tools/study_paths.py), and return study_paths."""
    import sys
    shared = os.path.join(STUDIES, "shared_tools")
    if shared not in sys.path:
        sys.path.insert(0, shared)
    import study_paths
    return study_paths


STUDY_DIRS = tuple(os.path.join(STUDIES, f) for f in use_studies().STUDY_FOLDERS)
