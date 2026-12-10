"""
test_calendar_fetch.py

Pins the calendar auto-fetcher (docs/specs/calendar_autofetch_spec.md):
happy path writes the calendar.csv schema with high-impact US events only;
malformed feed or an unreadable US row preserves the old file; a feed with
no US event is rejected; network failure exits 0 with a loud note.

Run: pytest tests/test_calendar_fetch.py
"""
import csv
import json
from datetime import datetime, timedelta, timezone

import pytest

import calendar_fetch
from calendar_fetch import fetch_calendar

NOW = datetime(2026, 7, 31, 12, 0, tzinfo=timezone.utc)
_OLD_CONTENT = ("time,currency,event,actual,forecast,previous,impact\n"
                "2026-04-01 12:30,USD,Old Manual Row,,0.3%,0.2%,High\n")


def _feed(events):
    return json.dumps(events)


def _event(hours_ahead, country="USD", impact="High", title="CPI m/m"):
    dt = (NOW + timedelta(hours=hours_ahead)).astimezone(timezone.utc)
    return {"title": title, "country": country,
            "date": dt.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
            "impact": impact, "forecast": "0.3%", "previous": "0.2%"}


def _old_file(tmp_path):
    p = tmp_path / "calendar.csv"
    p.write_text(_OLD_CONTENT)
    return p


def test_happy_path_writes_us_events_only(tmp_path):
    p = _old_file(tmp_path)
    feed = _feed([
        _event(40, title="Non-Farm Employment Change"),
        _event(20),
        _event(30, "EUR", title="Main Refinancing Rate"),   # filtered: not USD
        _event(35, "CAD", title="Employment Change"),       # filtered: not USD
        _event(25, impact="Low", title="Crude Oil Inventories"),  # filtered: not high
        _event(24 * 20, title="FOMC Statement"),            # filtered: outside 8 days
    ])
    ok = fetch_calendar(calendar_path=str(p), now=NOW, fetcher=lambda: feed)
    assert ok is True
    rows = list(csv.DictReader(open(p)))
    # old (until 2026-12-10): the other currencies were kept as well
    assert [(r["currency"], r["event"]) for r in rows] == [
        ("USD", "CPI m/m"), ("USD", "Non-Farm Employment Change")]   # sorted by time
    assert rows[0]["impact"] == "High"
    assert rows[0]["actual"] == ""                                   # feed has no actuals
    # schema is exactly what the gold BRIEFING and week-ahead plan read
    assert list(rows[0].keys()) == ["time", "currency", "event", "actual",
                                    "forecast", "previous", "impact"]
    # and the gold BRIEFING itself reads the file
    import gold_briefing
    got, problem = gold_briefing.read_calendar(str(p))
    assert problem == "" and len(got) == len(rows)


def test_malformed_feed_preserves_old_file(tmp_path, capsys):
    p = _old_file(tmp_path)
    ok = fetch_calendar(calendar_path=str(p), now=NOW,
                        fetcher=lambda: "<html>not json</html>")
    assert ok is False
    assert p.read_text() == _OLD_CONTENT                 # untouched
    assert "REJECTED" in capsys.readouterr().out


@pytest.mark.parametrize("bad", [
    {"date": "not-a-date"},
    {"date": "2026-08-01T08:30:00"},        # no UTC offset: never read as local time
    {"title": 123},                          # non-text title
])
def test_an_unreadable_us_row_preserves_old_file(tmp_path, capsys, bad):
    """Since 2026-12-10 the US rows are the calendar, so one that cannot be
    read fails closed (until then it was skipped as display-only)."""
    p = _old_file(tmp_path)
    feed = _feed([_event(20), dict(_event(30, title="Retail Sales m/m"), **bad)])
    ok = fetch_calendar(calendar_path=str(p), now=NOW, fetcher=lambda: feed)
    assert ok is False
    assert p.read_text() == _OLD_CONTENT
    assert "malformed" in capsys.readouterr().out.lower()


def test_an_unreadable_non_us_row_is_ignored(tmp_path):
    p = _old_file(tmp_path)
    feed = _feed([_event(20), {"title": "X", "country": "EUR",
                               "date": "not-a-date", "impact": "High"}])
    assert fetch_calendar(calendar_path=str(p), now=NOW, fetcher=lambda: feed) is True
    assert [r["currency"] for r in csv.DictReader(open(p))] == ["USD"]


@pytest.mark.parametrize("raw", [
    "[]",
    _feed([_event(20, "EUR", title="Main Refinancing Rate")]),   # no US event at all
])
def test_a_feed_without_a_us_event_is_rejected(tmp_path, capsys, raw):
    p = _old_file(tmp_path)
    ok = fetch_calendar(calendar_path=str(p), now=NOW, fetcher=lambda: raw)
    assert ok is False
    assert p.read_text() == _OLD_CONTENT
    assert "0 high-impact US events" in capsys.readouterr().out


def test_network_failure_exit0_and_loud_note(tmp_path, capsys, monkeypatch):
    p = _old_file(tmp_path)

    def _boom(*a, **k):
        raise ConnectionError("dns down")

    monkeypatch.setattr(calendar_fetch, "_fetch_raw", _boom)
    monkeypatch.setattr(calendar_fetch, "_CALENDAR_FILE", str(p))
    rc = calendar_fetch.main()
    assert rc == 0                                        # exit-0 discipline
    assert p.read_text() == _OLD_CONTENT
    out = capsys.readouterr().out
    assert "CALENDAR FETCH FAILED" in out
    assert "the BRIEFING shows where it ends" in out


def test_a_write_that_cannot_happen_keeps_the_old_file(tmp_path, capsys):
    """Holds before and after the 2026-10-18 switch to ledger_io's atomic
    write (code_hygiene_spec B6): a valid feed whose write fails leaves the
    old calendar byte-identical and says so."""
    import os
    p = _old_file(tmp_path)
    os.chmod(tmp_path, 0o555)                   # nothing new can be created here
    try:
        ok = fetch_calendar(calendar_path=str(p), now=NOW,
                            fetcher=lambda: _feed([_event(20)]))
    finally:
        os.chmod(tmp_path, 0o755)
    assert ok is False
    assert p.read_text() == _OLD_CONTENT
    assert "CALENDAR WRITE FAILED" in capsys.readouterr().out
