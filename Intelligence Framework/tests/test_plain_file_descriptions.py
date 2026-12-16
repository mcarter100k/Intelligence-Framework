"""Every study and script opens with a plain description of what it does
(docs/specs/studies_reorganization_design.md §8.3): the first line of its
docstring, after an optional leading "name.py —", has at least five words and
none of the chart jargon in tests/_plain_english.py's BANNED pattern. File and
function names are allowed there (AGENTS rule 4 keeps technical names in code),
so BANNED_RAW is not applied."""
import ast
import os
import re

from _paths import ROOT
from _plain_english import BANNED

FOLDERS = ("studies", "scripts", "desks")     # desks added 2026-12-14


def first_line_problem(src):
    """None if the file opens with a plain description, else what is wrong."""
    doc = ast.get_docstring(ast.parse(src), clean=True)
    if not doc or not doc.strip():
        return "no docstring"
    first = doc.strip().splitlines()[0]
    rest = re.sub(r"^\S+\.py\s*[—-]\s*", "", first)
    if len(re.findall(r"\b[A-Za-z]{2,}\b", rest)) < 5:
        return f"first line has fewer than five words: {first!r}"
    if BANNED.search(rest):
        return f"first line uses chart jargon: {first!r}"
    return None


def _python_files():
    for top in FOLDERS:
        for d, dirs, files in os.walk(os.path.join(ROOT, top)):
            dirs[:] = [x for x in dirs if x != "__pycache__"]
            for f in files:
                if f.endswith(".py"):
                    yield os.path.join(d, f)


def test_every_file_opens_with_a_plain_description():
    problems = []
    for p in _python_files():
        why = first_line_problem(open(p, encoding="utf-8").read())
        if why:
            problems.append((os.path.relpath(p, ROOT), why))
    assert problems == []


def test_the_check_sees_jargon_short_lines_and_missing_docstrings():
    assert first_line_problem('"""x.py — ADX pivot check on hourly bars today."""') is not None
    assert first_line_problem('"""x.py — owner ruling N4 (2026-11-17). Report-only."""') is not None
    assert first_line_problem("import os\n") == "no docstring"
    assert first_line_problem('"""x.py — counts how often gold reaches each level."""') is None
