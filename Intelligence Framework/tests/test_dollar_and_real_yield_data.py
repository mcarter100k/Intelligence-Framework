"""BRK-1 data fetch guards (studies/getting_data/dollar_and_real_yield_data.py; gold_breakout_drivers_v2_spec.md §2)."""
import os
import sys
from datetime import date

import pytest

from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
import dollar_and_real_yield_data as B  # noqa: E402

HEAD = "observation_date,DFII10\n"


def test_fred_windows_avoid_the_sealed_block():
    for lo, hi in B.FRED_WINDOWS.values():
        assert hi < B.SEALED[0] or lo > B.SEALED[1]
    assert B.SEALED == (date(2014, 1, 1), date(2021, 4, 26))


def test_parse_fred_values_and_holidays():
    rows = B.parse_fred(HEAD + "2013-12-30,0.81\n2013-12-31,.\n", date(2005, 1, 1), date(2013, 12, 31))
    assert rows == [(date(2013, 12, 30), 0.81), (date(2013, 12, 31), None)]


def test_parse_fred_refuses_a_sealed_date_and_out_of_window():
    with pytest.raises(SystemExit, match="sealed"):
        B.parse_fred(HEAD + "2014-01-02,0.80\n", date(2005, 1, 1), date(2013, 12, 31))
    with pytest.raises(SystemExit, match="sealed"):
        B.parse_fred(HEAD + "2021-04-26,0.80\n", date(2021, 4, 27), date(2026, 9, 9))
    with pytest.raises(SystemExit, match="outside"):
        B.parse_fred(HEAD + "2026-09-10,1.0\n", date(2021, 4, 27), date(2026, 9, 9))


def test_parse_fred_refuses_an_unexpected_header():
    with pytest.raises(SystemExit, match="header"):
        B.parse_fred("date,GS10\n2013-12-30,2.9\n", date(2005, 1, 1), date(2013, 12, 31))


def test_fetches_refuse_a_directory_inside_the_repo():
    repo = os.path.dirname(os.path.dirname(os.path.abspath(B.__file__)))
    with pytest.raises(Exception, match="outside the repo"):
        B.cmd_fred(os.path.join(repo, "x_fred"))
    with pytest.raises(Exception, match="outside the repo"):
        B.cmd_eurusd(os.path.join(repo, "x_legs"))
