"""
test_desk_rules_history_data.py — the history fetch for the desk-rules test:
when each futures report became known, and refusal of the sealed years
(docs/specs/desk_rules_history_spec.md §3).
"""
import json
import os
import sys
from datetime import date

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies", "shared_tools"))
import study_paths  # noqa: E402,F401
import desk_rules_history_data as H  # noqa: E402

BULK = "2022-08-01T18:54:00.000Z"


def _reply(*rows):
    return json.dumps([{"report_date_as_yyyy_mm_dd": d + "T00:00:00.000", ":created_at": c,
                        "m_money_positions_long_all": "30", "m_money_positions_short_all": "10",
                        "open_interest_all": "100", "futonly_or_combined": "FutOnly"} for d, c in rows])


@pytest.mark.parametrize("report,published", [
    ("2012-05-15", "2012-05-18"),      # an ordinary week: Friday
    ("2012-11-20", "2012-11-26"),      # Thanksgiving on the Thursday: Monday
    ("2012-05-29", "2012-06-01"),      # a Monday holiday before the report changes nothing
    ("2008-12-22", "2008-12-29"),      # dated Monday, Christmas on the Thursday (CFTC notice)
    ("2008-12-30", "2009-01-05"),      # New Year's Day on the Thursday (CFTC notice)
    ("2021-06-15", "2021-06-21"),      # Juneteenth kept on Friday 18 Jun 2021 (CFTC notice)
    ("2010-12-28", "2011-01-03"),      # New Year's Day kept on Friday 31 Dec 2010
    ("2024-06-18", "2024-06-24"),      # Juneteenth on the Wednesday (the CFTC table's own time)
])
def test_the_usual_publication_day(report, published):
    assert H.usual_publication(date.fromisoformat(report)) == date.fromisoformat(published)


def test_the_tables_own_time_wins_once_it_is_true():
    assert H.publication(date(2025, 10, 7), "2025-11-21T20:30:00.000Z") == (date(2025, 11, 21), "table")
    assert H.publication(date(2021, 8, 10), BULK) == (date(2021, 8, 13), "usual day")


def test_the_2013_shutdown_reports_are_late():
    assert H.publication(date(2013, 10, 1), BULK) == (date(2013, 10, 25), "shutdown schedule")
    assert H.publication(date(2013, 10, 29), BULK) == (date(2013, 11, 8), "shutdown schedule")
    assert H.publication(date(2013, 11, 5), BULK)[0] == date(2013, 11, 8)


def test_the_report_after_two_closed_days_gets_the_cautious_date():
    assert H.publication(date(2007, 1, 3), BULK) == (date(2007, 1, 8), "cautious")
    assert H.publication(date(2007, 1, 9), BULK)[0] == date(2007, 1, 12)


def test_a_sealed_or_unasked_report_is_refused():
    lo, hi = H.WINDOWS["study"]
    assert len(H.cftc_rows(_reply(("2013-12-24", BULK)), lo, hi)) == 1
    for bad in ("2013-12-31", "2014-01-07", "2021-04-20", "2021-05-04"):
        with pytest.raises(SystemExit):
            H.cftc_rows(_reply((bad, BULK)), lo, hi)
    with pytest.raises(SystemExit):
        H.cftc_rows(_reply(("2021-04-20", BULK)), date(2013, 1, 1), date(2026, 1, 1))


def test_no_request_window_touches_the_sealed_years():
    for lo, hi in H.WINDOWS.values():
        assert hi < H.BLOCK[0] or lo > H.BLOCK[1]
    assert H.RECENT_FROM.date() > H.BLOCK[1]
    assert H.BLOCK == (date(2013, 12, 31), date(2021, 4, 26))


def test_two_reports_on_one_date_are_refused():
    lo, hi = H.WINDOWS["study"]
    with pytest.raises(SystemExit):
        H.cftc_rows(_reply(("2012-05-15", BULK), ("2012-05-15", BULK)), lo, hi)


def test_an_output_folder_inside_the_project_or_an_existing_file_is_refused(tmp_path):
    with pytest.raises(Exception, match="outside the repo"):
        H._out(os.path.join(study_paths.PROJECT_ROOT, "x", "a.csv"))
    (tmp_path / "a.csv").write_text("x")
    with pytest.raises(SystemExit, match="refusing to overwrite"):
        H._out(str(tmp_path / "a.csv"))
