"""
test_display_time.py
────────────────────
Pins docs/specs/display_timezone_spec.md: Pacific labelled PT all year
(addendum 2026-11-18; was PST/PDT by date), other zones by date, env override,
and no bare "UTC" in rendered prose.

Run: pytest tests/test_display_time.py
"""
from datetime import datetime, timedelta, timezone

import pytest

import display_time as dtm
from display_time import to_display


@pytest.fixture(autouse=True)
def _default_zone(monkeypatch):
    monkeypatch.delenv("DISPLAY_TZ", raising=False)


# ── the helper: Pacific is "PT" on both sides of a DST change ──────────────────
# Old -> new 2026-11-18 (owner directive, spec addendum): "PST"/"PDT" -> "PT".
# The DST-correct hour is still pinned on each side.

def test_winter_date_renders_pt():
    assert to_display(datetime(2026, 1, 15, 17, 7, tzinfo=timezone.utc)) == \
        "Thu 15 Jan 2026 9:07 AM PT"

def test_summer_date_renders_pt():
    assert to_display(datetime(2026, 7, 15, 4, 7, tzinfo=timezone.utc)) == \
        "Tue 14 Jul 2026 9:07 PM PT"

def test_styles_pinned():
    dt = datetime(2026, 9, 11, 6, 0, tzinfo=timezone.utc)   # UK GDP instant
    assert to_display(dt, style="time") == "11:00 PM PT"
    assert to_display(datetime(2026, 9, 13, 21, 0), style="day_time") == \
        "Sun 2:00 PM PT"                                    # naive = UTC

def test_env_override(monkeypatch):
    monkeypatch.setenv("DISPLAY_TZ", "America/New_York")
    assert to_display(datetime(2026, 1, 15, 17, 7,
                               tzinfo=timezone.utc)).endswith("12:07 PM EST")

def test_iso_string_and_garbage():
    assert to_display("2026-09-11T06:00:00Z", style="time") == "11:00 PM PT"
    assert to_display("not a time") == ""
    assert to_display(None) == ""


# ── news gate: identical UTC instant across display zones ──────────────────────

# ── rendered prose carries no bare UTC ─────────────────────────────────────────

def test_market_closed_note_in_display_zone():
    from market_basics import _market_status
    st = _market_status(_now=datetime(2026, 9, 12, 23, 0,
                                      tzinfo=timezone.utc))   # Saturday
    assert st["open"] is False
    assert st["note"] == ("Market closed — analysis based on last close. "
                          "Next open Sun 3:00 PM PT.")
    # AF-1 (17 Dec 2026), old -> new: "Sun 2:00 PM PT" / T21:00:00Z was the FX week's
    # 5 PM New York open; gold's first candle is 6 PM New York (spec §1).
    assert st["next_open_utc"] == "2026-09-13T22:00:00Z"      # machine field


def test_no_bare_utc_in_rendered_prose():
    import re
    from market_basics import _market_status
    texts = [
        to_display(datetime(2026, 9, 10, 12, 0, tzinfo=timezone.utc)),
        _market_status(_now=datetime(2026, 9, 12, 23, 0,
                                     tzinfo=timezone.utc))["note"],
    ]
    for t in texts:
        assert not re.search(r"\bUTC\b", t), t
