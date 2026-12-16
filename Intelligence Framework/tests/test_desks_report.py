"""
test_desks_report.py — the information desks' row format, ledger writer and
page (docs/specs/information_desks_design.md §6).

Gate 1, controlled inputs. Every test runs in its own temp folder (conftest),
so the relative ledger path lands there.
"""
from datetime import date, datetime, timedelta, timezone
import csv
import os
import re

import pytest

from _paths import ROOT
from _plain_english import BANNED, BANNED_RAW
import desks.report as R

T = datetime(2026, 12, 14, 11, 36, 2, tzinfo=timezone.utc)      # Mon 3:36 AM PT


def _ok(desk="rates", lean=R.UP):
    return R.DeskReport(desk, "RATES_v1", R.OK, lean, "facts.", "reason.", "2026-12-11", "US Treasury")


def test_fields_are_the_specs_eleven_columns():
    assert R.FIELDS == ["run_time_utc", "desk", "rule_id", "status", "lean", "facts",
                        "reason", "data_as_of", "source", "gold_price", "note"]


@pytest.mark.parametrize("status", [R.STALE, R.NO_DATA])
def test_a_lean_is_refused_unless_the_status_is_ok(status):
    with pytest.raises(ValueError):
        R.DeskReport("rates", "RATES_v1", status, R.NO_VIEW, "f", "r", "", "s")


def test_a_fact_desk_cannot_carry_a_lean():
    with pytest.raises(ValueError):
        R.DeskReport("news", "NEWS_FACTS_v1", R.OK, R.UP, "f", "r", "", "s")


def test_an_ok_lean_desk_must_say_up_down_or_no_view():
    with pytest.raises(ValueError):
        R.DeskReport("rates", "RATES_v1", R.OK, "", "f", "r", "", "s")


def test_an_unknown_status_or_lean_is_refused():
    with pytest.raises(ValueError):
        R.DeskReport("rates", "RATES_v1", "FINE", "", "f", "r", "", "s")
    with pytest.raises(ValueError):
        R.DeskReport("rates", "RATES_v1", R.OK, "sideways", "f", "r", "", "s")


def test_no_data_carries_the_note_and_no_lean():
    rep = R.no_data("rates", "RATES_v1", "US Treasury", "request timed out")
    assert (rep.status, rep.lean, rep.note, rep.source) == (R.NO_DATA, "", "request timed out", "US Treasury")


def test_stale_is_strictly_more_than_the_limit():
    assert R.is_stale(date(2026, 12, 10), date(2026, 12, 14), 4) is False
    assert R.is_stale(date(2026, 12, 9), date(2026, 12, 14), 4) is True


def test_rows_are_written_once_per_pt_day(tmp_path):
    p = str(tmp_path / R.LEDGER)
    assert R.write_reports([_ok()], T, 3726.25, p) is True
    assert R.write_reports([_ok()], T + timedelta(hours=2), 3730.0, p) is False
    rows = R.read_ledger(p)
    assert len(rows) == 1 and rows[0]["gold_price"] == "3726.25"
    assert rows[0]["run_time_utc"] == "2026-12-14T11:36:02Z"


def test_today_is_the_pt_date_not_the_utc_date(tmp_path):          # Review Focus 5
    p = str(tmp_path / R.LEDGER)
    late = datetime(2026, 12, 15, 1, 0, tzinfo=timezone.utc)        # Mon 5:00 PM PT
    nxt = datetime(2026, 12, 15, 11, 35, tzinfo=timezone.utc)       # Tue 3:35 AM PT
    assert R.write_reports([_ok()], late, None, p) is True
    assert R.write_reports([_ok()], nxt, None, p) is True
    assert len(R.rows_for(R.read_ledger(p), date(2026, 12, 14))) == 1
    assert len(R.rows_for(R.read_ledger(p), date(2026, 12, 15))) == 1


def test_a_row_with_an_unreadable_time_counts_as_not_today(tmp_path):  # Review Focus 4
    rows = [dict.fromkeys(R.FIELDS, "") | {"run_time_utc": "garbage"}]
    assert R.rows_for(rows, date(2026, 12, 14)) == []


def test_a_missing_ledger_reads_as_no_rows(tmp_path):
    assert R.read_ledger(str(tmp_path / "absent.csv")) == []


def test_the_header_on_disk_is_fields(tmp_path):
    p = str(tmp_path / R.LEDGER)
    R.write_reports([_ok()], T, None, p)
    with open(p, newline="") as f:
        assert next(csv.reader(f)) == R.FIELDS
    assert R.read_ledger(p)[0]["gold_price"] == ""


def test_the_writer_uses_ledger_io_only():
    src = open(os.path.join(ROOT, "desks", "report.py")).read()
    assert "append_row" in src and "locked(" in src
    assert not re.search(r"open\([^)]*[\"'][wa]\+?[\"']", src.split("def write_page")[0])


def test_a_date_is_said_in_words():
    assert R.say_day(date(2026, 12, 11)) == "Fri 11 Dec" and R.say_day(date(2026, 12, 4)) == "Fri 4 Dec"
