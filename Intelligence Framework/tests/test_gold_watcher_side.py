"""
test_gold_watcher_side.py — GW-1's side in force (docs/specs/gold_watcher_spec.md §2.1, §2.5;
pullback_record_spec.md §2.1 "The side"), plan Task 2.

The side is the trend record's line for the month, in force from that month's entry close (2:00 PM PT on
its first day of trading; 9:00 AM on Labor Day). Before the first line exists, and only then, a PRACTICE
side comes from the trend record's own frozen rule, trend_record.decide, called with prices handed in.
Prices here are invented; nothing is fetched.
"""
import os
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from _plain_english import BANNED, BANNED_RAW
import gold_watcher as W
import trend_record as T

PT = ZoneInfo("America/Los_Angeles")
DEC, JAN, FEB = (2026, 12), (2027, 1), (2027, 2)


def pt(y, mo, d, h=12, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=PT)


def line(month, side="long", status="OK", note=""):
    """A trend record line, as trend_record.read gives it."""
    return dict.fromkeys(T.RECORD_FIELDS, "") | {"id": T.ID, "month": T.key(month), "side": side,
                                                 "size": "0.5000", "status": status, "note": note}


def book(*lines):
    return {tuple(int(v) for v in r["month"].split("-")): r for r in lines}


def closes(first=date(2025, 6, 2), last=date(2026, 12, 16), growth=0.0012):
    """Daily closes on the days gold trades: a steady climb (or fall) with a small zigzag."""
    out, d, i = [], first, 0
    while d <= last:
        if T.gold_trades(d):
            out.append((d, round(3000.0 * (1 + growth) ** i * (1 + 0.003 * (-1) ** i), 3)))
            i += 1
        d += timedelta(days=1)
    return out


def rates(first=date(2025, 1, 2), last=date(2026, 12, 16)):
    out, d = [], first
    while d <= last:
        if d.weekday() < 5:
            out.append((d, 3.9))
        d += timedelta(days=1)
    return out[::-1]                                       # newest first, as bill_rates gives it


# ── the record: the 2:00 PM PT edge ─────────────────────────────────────────

def test_winter_edge_one_minute_before_and_at_the_entry_close():
    """Mon 1 Feb 2027 (PST): January's side until 1:59 PM, February's from 2:00 PM."""
    rows = book(line(JAN, "long"), line(FEB, "short"))
    assert W.side_in_force(pt(2027, 2, 1, 13, 59), rows)[:2] == ("long", "RECORD")
    assert W.side_in_force(pt(2027, 2, 1, 14, 0), rows)[:2] == ("short", "RECORD")
    assert W.side_in_force(pt(2027, 2, 1, 14, 1), rows)[:2] == ("short", "RECORD")
    # the same instants given in UTC: 2:00 PM PST is 10:00 PM UTC
    assert W.side_in_force(datetime(2027, 2, 1, 21, 59, tzinfo=timezone.utc), rows)[0] == "long"
    assert W.side_in_force(datetime(2027, 2, 1, 22, 0, tzinfo=timezone.utc), rows)[0] == "short"


def test_summer_edge_one_minute_before_and_at_the_entry_close():
    """Thu 1 Jul 2027 (PDT): June's side until 1:59 PM, July's from 2:00 PM (9:00 PM UTC, not 10:00)."""
    rows = book(line((2027, 6), "short"), line((2027, 7), "long"))
    assert W.side_in_force(pt(2027, 7, 1, 13, 59), rows)[:2] == ("short", "RECORD")
    assert W.side_in_force(pt(2027, 7, 1, 14, 0), rows)[:2] == ("long", "RECORD")
    assert W.side_in_force(datetime(2027, 7, 1, 20, 59, tzinfo=timezone.utc), rows)[0] == "short"
    assert W.side_in_force(datetime(2027, 7, 1, 21, 0, tzinfo=timezone.utc), rows)[0] == "long"


def test_on_labor_day_the_side_changes_at_9_am_the_trend_records_own_entry_close():
    """Mon 1 Sep 2031 is Labor Day and September's first day of trading: gold stops early."""
    rows = book(line((2031, 8), "long"), line((2031, 9), "short"))
    assert T.entry_close((2031, 9)) == pt(2031, 9, 1, 9, 0)
    assert W.side_in_force(pt(2031, 9, 1, 8, 59), rows)[0] == "long"
    assert W.side_in_force(pt(2031, 9, 1, 9, 0), rows)[0] == "short"


# ── the record: month boundaries ────────────────────────────────────────────

def test_last_months_side_carries_over_until_the_new_months_entry_close():
    """Sat 1 May 2027 is no trading day; May's first is Mon 3 May. April's side holds until 2:00 PM that day."""
    rows = book(line((2027, 4), "long"), line((2027, 5), "short"))
    assert T.first_day((2027, 5)) == date(2027, 5, 3)
    for t in (pt(2027, 4, 30, 23, 59), pt(2027, 5, 1, 0, 0), pt(2027, 5, 2, 15), pt(2027, 5, 3, 4), pt(2027, 5, 3, 13, 59)):
        assert W.side_in_force(t, rows)[:2] == ("long", "RECORD"), t
    assert W.side_in_force(pt(2027, 5, 3, 14), rows)[:2] == ("short", "RECORD")
    assert W.side_in_force(pt(2027, 5, 31, 23, 59), rows)[0] == "short"


def test_a_late_line_with_a_side_still_sets_the_side():
    """pullback_record_spec §2.1: a line with a side counts, written late or not."""
    rows = book(line(JAN, "long"), line(FEB, "short", status=T.LATE))
    side, source, reason = W.side_in_force(pt(2027, 2, 10), rows)
    assert (side, source) == ("short", "RECORD")
    assert "late" in reason


# ── the record: no side ─────────────────────────────────────────────────────

@pytest.mark.parametrize("filled", ["", "long", "short"])
def test_a_no_data_line_gives_no_side(filled):
    """A NO DATA month has no side, whatever is in the side column."""
    rows = book(line(JAN, "long"), line(FEB, filled, status=T.NO_DATA, note="no Treasury bill rate [timeout]"))
    side, source, reason = W.side_in_force(pt(2027, 2, 10), rows)
    assert (side, source) == (None, "NONE")
    assert "February 2027" in reason and "timeout" not in reason


def test_a_missing_month_gives_no_side_and_never_borrows_a_neighbour():
    rows = book(line(JAN, "long"), line((2027, 3), "short"))
    side, source, reason = W.side_in_force(pt(2027, 2, 10), rows)
    assert (side, source) == (None, "NONE")
    assert "February 2027" in reason


@pytest.mark.parametrize("status, side", [("", "long"), ("OK?", "long"), (T.OK, ""), (T.OK, "LONG"), (T.OK, "up")])
def test_a_damaged_line_gives_no_side(status, side):
    rows = book(line(JAN, "long"), line(FEB, side, status=status))
    assert W.side_in_force(pt(2027, 2, 10), rows)[:2] == (None, "NONE")


def test_the_rows_from_trend_records_own_reader_work(tmp_path):
    path = tmp_path / "record.csv"
    with open(path, "w", newline="") as f:
        import csv
        w = csv.DictWriter(f, fieldnames=T.RECORD_FIELDS)
        w.writeheader()
        w.writerows([line(JAN, "long"), line(FEB, "short")])
    rows = T.read(str(path))
    assert W.side_in_force(pt(2027, 2, 10), rows)[:2] == ("short", "RECORD")


def test_a_time_without_a_zone_is_refused():
    with pytest.raises(ValueError):
        W.side_in_force(datetime(2027, 2, 10, 12), book(line(FEB)))


# ── practice ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("growth, want", [(0.0012, "long"), (-0.0012, "short")])
def test_practice_before_the_first_line_is_the_trend_records_own_rule(growth, want):
    px, rt = closes(growth=growth), rates()
    side, source, reason = W.side_in_force(pt(2026, 12, 17), {}, px, rt)
    assert (side, source) == (want, "PRACTICE")
    assert side == T.decide(px, rt, DEC)["side"]
    assert "December 2026" in reason and "practice" in reason.lower()


def test_practice_follows_the_same_entry_close_edge():
    """Tue 1 Dec 2026, 1:59 PM PT: November is still the month in force, so practice asks the rule about November."""
    px, rt = closes(last=date(2026, 11, 30)), rates(last=date(2026, 11, 30))
    side, source, reason = W.side_in_force(pt(2026, 12, 1, 13, 59), {}, px, rt)
    assert (side, source) == (T.decide(px, rt, (2026, 11))["side"], "PRACTICE")
    assert "November 2026" in reason
    # at 2:00 PM December is in force; these prices hold November's last close, so the rule names December
    at_close = W.side_in_force(pt(2026, 12, 1, 14), {}, px, rt)
    assert (at_close[0], at_close[1]) == (T.decide(px, rt, DEC)["side"], "PRACTICE")
    assert "December 2026" in at_close[2]


@pytest.mark.parametrize("given", [(None, None), ("closes", None), (None, "rates"), ([], [])])
def test_practice_without_its_prices_gives_no_side_yet(given):
    px = closes() if given[0] else given[0]
    rt = rates() if given[1] else given[1]
    side, source, reason = W.side_in_force(pt(2026, 12, 17), {}, px, rt)
    assert (side, source) == (None, "NONE")
    assert reason.lower().startswith("no side yet")


def test_practice_when_the_rule_cannot_name_a_side_says_why_without_the_technical_part():
    px = closes(last=date(2026, 11, 20))                     # November's last close is missing
    side, source, reason = W.side_in_force(pt(2026, 12, 17), {}, px, rates())
    assert (side, source) == (None, "NONE")
    assert reason.lower().startswith("no side yet") and "Mon 30 Nov 2026" in reason and "[" not in reason


def test_practice_is_never_used_once_any_line_exists():
    """Mon 4 Jan 2027, 10 AM PT: January's line is written (4 AM) but not in force until 2 PM. December has no
    line, so there is no side; practice is not brought back, even with its prices to hand."""
    px, rt = closes(), rates()
    rows = book(line(JAN, "short"))
    side, source, reason = W.side_in_force(pt(2027, 1, 4, 10), rows, px, rt)
    assert (side, source) == (None, "NONE")
    assert "December 2026" in reason
    # and a line for any month at all, even one long past, ends practice
    assert W.side_in_force(pt(2026, 12, 17), book(line((2026, 6), "long")), px, rt)[1] == "NONE"
    assert W.side_in_force(pt(2027, 1, 4, 14), rows, px, rt)[:2] == ("short", "RECORD")


def test_practice_is_not_used_once_the_first_records_month_is_in_force_even_with_no_line():
    """After 2:00 PM PT Mon 4 Jan 2027 the record should have January's line. An empty record then is a missing
    month, never practice that would hide a record that did not run."""
    px, rt = closes(last=date(2027, 1, 1)), rates(last=date(2027, 1, 1))
    assert W.side_in_force(pt(2027, 1, 4, 13, 59), {}, px, rt)[1] == "PRACTICE"     # December still in force
    side, source, reason = W.side_in_force(pt(2027, 1, 4, 14), {}, px, rt)
    assert (side, source) == (None, "NONE")
    assert "January 2027" in reason


def test_practice_writes_nothing_and_fetches_nothing(tmp_path, monkeypatch):
    """trend_record.decide is called as it is: no file appears, and neither source is asked."""
    def no(*a, **k):
        raise AssertionError("side_in_force must not fetch or write")
    monkeypatch.setattr(T, "gold_closes", no)
    monkeypatch.setattr(T, "bill_rates", no)
    monkeypatch.setattr(T.ledger_io, "append_row", no)
    monkeypatch.setattr(T.ledger_io, "atomic_write_rows", no)
    assert os.getcwd() == str(tmp_path)
    before = sorted(os.listdir(tmp_path))
    for t in (pt(2026, 12, 17), pt(2026, 12, 1, 13, 59)):
        assert W.side_in_force(t, {}, closes(), rates())[1] == "PRACTICE"
    W.side_in_force(pt(2026, 12, 17), {}, None, None)
    W.side_in_force(pt(2027, 2, 10), book(line(FEB)))
    assert sorted(os.listdir(tmp_path)) == before
    assert not os.path.exists(T.RECORD) and not os.path.exists(T.PAGE)


# ── what the page will say ──────────────────────────────────────────────────

def test_every_reason_is_plain_english():
    px, rt = closes(), rates()
    rows = book(line(JAN, "long"), line(FEB, "short", status=T.LATE), line((2027, 3), "", status=T.NO_DATA,
                note="gold's prices could not be read [HTTP 503]"), line((2027, 5), "long", status="bad"))
    cases = [W.side_in_force(t, rows) for t in (pt(2027, 1, 20), pt(2027, 2, 10), pt(2027, 3, 10),
                                                 pt(2027, 4, 10), pt(2027, 5, 10))]
    cases += [W.side_in_force(pt(2026, 12, 17), {}, px, rt),
              W.side_in_force(pt(2026, 12, 17), {}, closes(growth=-0.0012), rt),
              W.side_in_force(pt(2026, 12, 17), {}, None, None),
              W.side_in_force(pt(2026, 12, 17), {}, closes(last=date(2026, 11, 20)), rt),
              W.side_in_force(pt(2027, 1, 4, 10), book(line(JAN)), px, rt)]
    reasons = [r for _, _, r in cases]
    assert len(set(reasons)) == len(reasons)
    for reason in reasons:
        assert reason and reason[0].isupper() and reason.endswith("."), reason
        assert not BANNED.search(reason) and not BANNED_RAW.search(reason), reason
        assert "NO DATA" not in reason and "None" not in reason and "[" not in reason, reason
