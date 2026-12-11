"""Pins studies/timing_and_move_size/gold_session_study.py to docs/specs/gold_session_study_spec.md:
only the named inputs are rebound, and gold's complete day is the FX day
minus exactly the 17:00 New York hour. Restores every rebinding afterwards."""
import os
import sys
from datetime import date
from zoneinfo import ZoneInfo

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
import gold_session_study as G  # noqa: E402
import gold_session_data as D  # noqa: E402
import gold_session_runner as M  # noqa: E402

NY = ZoneInfo("America/New_York")


def _saved():
    return (M.PAIRS, M.PIP, dict(M.EXPECTED_HASHES), D.STUDY_FIRST_DAY, D.STUDY_LAST_DAY, D.expected_hours)


def _restore(s):
    M.PAIRS, M.PIP, M.EXPECTED_HASHES, D.STUDY_FIRST_DAY, D.STUDY_LAST_DAY, D.expected_hours = s


def test_gold_day_drops_only_the_break_hour():
    s = _saved()
    fx = D.expected_hours
    try:
        G.configure()
        for day in (date(2024, 7, 10), date(2024, 1, 10), date(2024, 1, 8), date(2024, 7, 12)):
            f, g = fx(day), D.expected_hours(day)
            dropped = [t for t in f if t not in g]
            assert all(t.astimezone(NY).hour == 17 for t in dropped)
            assert len(dropped) == sum(1 for t in f if t.astimezone(NY).hour == 17)
            assert [t for t in f if t.astimezone(NY).hour != 17] == g
        assert len(D.expected_hours(date(2024, 7, 10))) == 23           # mid-week: 24 FX hours minus the break
    finally:
        _restore(s)


def test_only_named_inputs_are_rebound():
    s = _saved()
    other = {k: v for k, v in vars(M).items() if k not in ("PAIRS", "PIP", "EXPECTED_HASHES")}
    try:
        G.configure()
        assert M.PAIRS == ("XAU_USD",) and M.PIP == {"XAU_USD": 1.0}
        assert M.EXPECTED_HASHES == G.GOLD_HASHES
        assert (D.STUDY_FIRST_DAY, D.STUDY_LAST_DAY) == (date(2021, 4, 27), date(2026, 9, 9))
        assert {k: v for k, v in vars(M).items() if k not in ("PAIRS", "PIP", "EXPECTED_HASHES")} == other
    finally:
        _restore(s)
    assert D.expected_hours is s[5] and M.PAIRS == s[0]


def test_code_pins_still_hold():
    G.check_code_pins()


def test_code_pins_refuse_a_changed_runner(tmp_path):
    for name in G.CODE_PINS:
        src = open(use_studies().find(name), "rb").read()
        (tmp_path / name).write_bytes(src)
    G.check_code_pins(str(tmp_path))
    with open(tmp_path / "gold_session_runner.py", "ab") as fh:
        fh.write(b"\n")
    with pytest.raises(SystemExit, match="gold_session_runner.py differs"):
        G.check_code_pins(str(tmp_path))
