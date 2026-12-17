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


# ── the page ─────────────────────────────────────────────────────────────────

def _rows(**override):
    reps = [R.DeskReport("rates", "RATES_v1", R.OK, R.UP, "Rates facts.", "Rates reason.", "2026-12-11", "s"),
            R.DeskReport("dollar", "DOLLAR_v1", R.OK, R.NO_VIEW, "Dollar facts.", "Dollar reason.", "2026-12-11", "s"),
            R.no_data("positioning", "POSITIONING_v1", "s", override.get("note", "request timed out")),
            R.DeskReport("chart", "CHART_v1", R.STALE, "", "Chart facts.", "", "2026-12-08", "s"),
            R.DeskReport("news", "NEWS_FACTS_v1", R.OK, "", "News facts.", "", "2026-12-10", "s"),
            R.DeskReport("evidence", "EVIDENCE_FACTS_v1", R.OK, "", "Evidence facts.", "", "2026-12-11", "s")]
    return [R.to_row(r, T, override.get("price", 3726.25)) for r in reps]


def test_the_page_passes_the_plain_english_floor():
    page = R.render_page(_rows())
    assert not BANNED.search(page) and not BANNED_RAW.search(page)
    for hidden in ("RATES_v1", "DOLLAR_v1", "POSITIONING_v1", "CHART_v1", "FACTS", "XAU", "USD"):
        assert hidden not in page


def test_the_page_shows_the_run_time_in_twelve_hour_pt_and_the_price():
    page = R.render_page(_rows())
    assert page.splitlines()[0] == "GOLD INFORMATION DESKS — Mon 14 Dec 2026 3:36 AM PT"
    assert "$3,726.25" in page


def test_an_ok_lean_desk_shows_its_lean_facts_and_reason():
    block = R.render_page(_rows()).split("RATES")[1].split("DOLLAR")[0]
    assert "lean: up" in block and "Rates facts." in block and "Why: Rates reason." in block


def test_a_failed_desk_reads_as_failed_and_never_as_no_view():
    page = R.render_page(_rows())
    block = page.split("POSITIONING")[1].split("CHART")[0]
    assert "NO DATA" in block and "request timed out" in block and "no view" not in block and "lean" not in block
    stale = page.split("CHART")[1].split("NEWS")[0]
    assert "STALE" in stale and "lean" not in stale and "Chart facts." in stale


def test_a_technical_error_note_is_shown_without_codes_or_raw_names():
    note = ("request timed out (D XAU_USD, 3 attempts); url "
            "daily_treasury_real_yield_curve EUR_USD USD_JPY AUD_USD")
    page = R.render_page(_rows(note=note))
    assert not BANNED_RAW.search(page) and "XAU" not in page and "USD" not in page
    assert "request timed out (D gold, 3 attempts)" in page
    # BANNED_RAW only sees a name with ONE underscore; a longer raw name
    # (daily_treasury_real_yield_curve) passes it, so the page is checked directly.
    assert "_" not in page and "daily treasury real yield curve" in page


def test_a_very_long_error_note_is_cut_short_on_the_page():
    page = R.render_page(_rows(note="x" * 1000))
    assert "x" * 301 not in page and "x" * 200 in page


def test_a_failed_desk_that_still_has_facts_shows_them():
    rows = _rows()
    rows[5] = R.to_row(R.DeskReport("evidence", "EVIDENCE_FACTS_v1", R.NO_DATA, "", "Reminders.", "",
                                    "", "s", "request timed out"), T, 3726.25)
    block = R.render_page(rows).split("EVIDENCE")[1]
    assert "NO DATA" in block and "Reminders." in block and "facts only" not in block


def test_no_view_is_shown_only_for_a_desk_that_looked():
    assert "DOLLAR — lean: no view" in R.render_page(_rows())


def test_fact_desks_say_facts_only_and_the_page_ends_with_the_warning():
    page = R.render_page(_rows())
    assert "NEWS — facts only" in page and page.rstrip().endswith(R.CLOSING)
    assert "not a recommendation" in R.CLOSING
    assert "did not predict gold's next move" in R.CLOSING and "untested" not in R.CLOSING       # R62


def test_a_missing_price_is_said_in_words():
    page = R.render_page(_rows(price=None))
    assert "Gold's price could not be read when this was written." in page and "$" not in page


def test_a_desk_with_no_row_is_named():
    assert "EVIDENCE — no report today" in R.render_page(_rows()[:5])


def test_desks_appear_in_the_fixed_order_whatever_order_the_rows_are_in():
    page = R.render_page(list(reversed(_rows())))
    spots = [page.index(R.NAMES[d] + " —") for d in R.DESKS]
    assert spots == sorted(spots)


def test_a_page_with_no_rows_says_so():
    page = R.render_page([])
    assert "no report today" in page and page.rstrip().endswith(R.CLOSING)


def test_write_page_makes_its_folder(tmp_path):
    p = tmp_path / "logs" / "desks" / "latest.txt"
    R.write_page("x\n", str(p))
    assert p.read_text() == "x\n"
