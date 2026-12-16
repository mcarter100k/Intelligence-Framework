"""
test_desks_news.py — the news desk (docs/specs/information_desks_design.md
§4): the latest US release figures and the releases due before the next
briefing. Facts only: it never gives a lean (R57 found no direction carry-on
after releases).
"""
from datetime import datetime, timezone
import csv

import pytest

from _plain_english import BANNED, BANNED_RAW
import desks.report as R
from desks import news

CAL = [{"time": "2026-12-14 13:30", "currency": "USD", "event": "Core PPI m/m", "forecast": "0.2%", "previous": "0.3%", "impact": "High"},
       {"time": "2026-12-15 13:30", "currency": "USD", "event": "Retail Sales m/m", "forecast": "0.4%", "previous": "0.1%", "impact": "High"}]
REL = [{"release_time_utc": "2026-12-10 13:30", "event": "Core CPI m/m", "status": "GOT IT", "actual": "0.3%", "forecast": "0.2%", "surprise": "+0.1"},
       {"release_time_utc": "2026-12-10 13:30", "event": "CPI y/y", "status": "GOT IT", "actual": "2.9%", "forecast": "2.9%", "surprise": "0.0"},
       {"release_time_utc": "2026-12-04 13:30", "event": "Unemployment Rate", "status": "GOT IT", "actual": "4.4%", "forecast": "4.4%", "surprise": "0.0"},
       {"release_time_utc": "2026-12-11 13:30", "event": "Some Other", "status": "NOT COVERED", "actual": "", "forecast": "", "surprise": ""}]
MON = datetime(2026, 12, 14, 11, 36, tzinfo=timezone.utc)


def _d(cal=CAL, rel=REL, problem=""):
    return {"calendar": cal, "calendar_problem": problem, "releases": rel}


def test_it_never_gives_a_lean():
    rep = news.report(_d(), MON)
    assert (rep.status, rep.lean, rep.rule_id) == (R.OK, "", "NEWS_FACTS_v1")
    assert rep.desk == "news" and rep.data_as_of == "2026-12-10"


def test_the_latest_release_is_the_newest_one_that_got_its_figures():
    f = news.report(_d(), MON).facts
    assert "Core CPI m/m" in f and "0.3%" in f and "+0.1" in f and "CPI y/y" in f
    assert "Thu 10 Dec" in f and "5:30 AM PT" in f
    assert "Unemployment Rate" not in f and "Some Other" not in f


def test_due_means_before_the_next_briefing():
    f = news.report(_d(), MON).facts
    assert "Core PPI m/m" in f and "Mon 5:30 AM PT" in f   # today, Mon 5:30 AM PT
    assert "Retail Sales" not in f                         # Tue 5:30 AM PT is after Tue's 3:45 AM briefing


def test_a_release_already_out_is_not_due():
    later = datetime(2026, 12, 14, 13, 30, tzinfo=timezone.utc)     # exactly at the release time
    f = news.report(_d(), later).facts
    assert "Core PPI m/m" not in f and "No high-impact US release is due before the next briefing." in f


def test_a_release_exactly_at_the_next_briefing_is_due():
    cal = CAL + [{"time": "2026-12-15 11:45", "event": "Early Figure", "forecast": ""}]
    assert "Early Figure" in news.report(_d(cal=cal), MON).facts


def test_next_briefing_skips_the_weekend_and_closed_days():
    fri = datetime(2026, 12, 18, 11, 36, tzinfo=timezone.utc)
    assert news.next_briefing(MON) == datetime(2026, 12, 15, 3, 45, tzinfo=R.PT)
    assert news.next_briefing(fri) == datetime(2026, 12, 21, 3, 45, tzinfo=R.PT)
    assert news.next_briefing(datetime(2026, 12, 24, 11, 36, tzinfo=timezone.utc)) == datetime(2026, 12, 28, 3, 45, tzinfo=R.PT)


def test_an_empty_record_and_a_missing_record_read_differently():
    a = news.report(_d(rel=[]), MON)
    b = news.report(_d(rel=None), MON)
    assert a.status == b.status == R.OK and a.facts != b.facts and "does not exist yet" in b.facts
    assert "No release figures are recorded yet." in a.facts and a.data_as_of == ""


def test_a_record_with_no_finished_release_reads_as_none_recorded():
    f = news.report(_d(rel=[REL[3]]), MON).facts
    assert "No release figures are recorded yet." in f and "Some Other" not in f


def test_an_unreadable_calendar_is_no_data():
    rep = news.report(_d(cal=None, problem="file not found"), MON)
    assert (rep.status, rep.lean) == (R.NO_DATA, "") and "file not found" in rep.note


def test_a_calendar_with_no_events_is_no_data():
    rep = news.report(_d(cal=[]), MON)
    assert rep.status == R.NO_DATA and "no events" in rep.note
    assert news.report(_d(cal=[{"time": "not a time", "event": "x"}]), MON).status == R.NO_DATA


def test_a_calendar_a_week_out_of_date_is_stale():
    old = [dict(CAL[0], time="2026-12-06 13:30")]                   # 8 days before the run
    rep = news.report(_d(cal=old), MON)
    assert (rep.status, rep.lean) == (R.STALE, "")
    assert news.report(_d(cal=[dict(CAL[0], time="2026-12-07 13:30")]), MON).status == R.OK


def _write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def test_fetch_reads_both_files_from_the_working_folder_and_writes_nothing(tmp_path):
    _write(tmp_path / "calendar.csv", CAL)
    _write(tmp_path / "release_actuals_log.csv", REL)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    data = news.fetch(MON)
    assert data["calendar"] == CAL and data["releases"] == REL and data["calendar_problem"] == ""
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before


def test_fetch_with_no_files_reports_instead_of_raising(tmp_path):
    data = news.fetch(MON)
    assert data["calendar"] is None and data["calendar_problem"] and data["releases"] is None
    assert not BANNED_RAW.search(data["calendar_problem"])


def test_the_words_are_plain():
    for data in (_d(), _d(rel=[]), _d(rel=None), _d(cal=[dict(CAL[0], time="2026-12-06 13:30")])):
        rep = news.report(data, MON)
        assert rep.facts and not BANNED.search(rep.facts) and not BANNED_RAW.search(rep.facts)
        assert "NEWS" not in rep.facts and rep.reason == ""
