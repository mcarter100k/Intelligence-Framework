"""
test_desks_evidence.py — the evidence desk
(docs/specs/information_desks_design.md §4.1): which tested facts apply right
now. Facts only. Every figure it shows is pinned here to the record, so the
desk cannot say more than the record: the reminders and the release windows
to their findings' rows in foundation/research_findings.md, and the
volatility cut points to R50's spec (its row does not print them).
"""
from datetime import date, datetime, timedelta, timezone
import os
import re

import pytest

from _paths import ROOT
from _plain_english import BANNED, BANNED_RAW
import desks.report as R
import desks.sources as S
from desks import evidence

NOW = datetime(2026, 12, 14, 11, 36, tzinfo=timezone.utc)          # Mon 3:36 AM PT


def _cal(time, event):
    return {"time": time, "currency": "USD", "event": event, "forecast": "", "impact": "High"}


def _flat_bars(close, day_range, n=20, end=date(2026, 12, 11)):
    """n daily bars whose true range is day_range every day."""
    return [S.Bar(end - timedelta(days=n - 1 - i), close + day_range / 2, close - day_range / 2, close)
            for i in range(n)]


_DEFAULT = object()


def _data(cal=_DEFAULT, bars=_DEFAULT, bars_problem=""):
    return {"calendar": [] if cal is _DEFAULT else cal,
            "calendar_problem": "the calendar file was not found" if cal is None else "",
            "bars": _flat_bars(1000.0, 13.0) if bars is _DEFAULT else bars,
            "bars_problem": bars_problem}


def _row(number):
    text = open(os.path.join(ROOT, "foundation", "research_findings.md"), encoding="utf-8").read()
    return next(l for l in text.splitlines() if l.startswith(f"| {number} |"))


def test_every_reminder_is_pinned_to_its_findings_row():
    numbers = [n for n, _, _ in evidence.REMINDERS]
    assert numbers == ["R49", "R58", "R53", "R56"]          # R53's sentence names R53–R55
    for number, sentence, phrases in evidence.REMINDERS:
        assert number in sentence and phrases, number
        for p in phrases:
            assert p in _row(number), (number, p)
    assert "REFUTED" in dict((n, p) for n, _, p in evidence.REMINDERS)["R49"]


def test_the_two_later_entry_studies_are_pinned_too():
    assert [n for n, _ in evidence.ALSO_CITED] == ["R54", "R55"]
    for number, phrase in evidence.ALSO_CITED:
        assert phrase in _row(number), number
    assert "R53–R55" in dict((n, s) for n, s, _ in evidence.REMINDERS)["R53"]


def test_every_reminder_is_shown_with_its_number():
    f = evidence.report(_data(), NOW).facts
    for number, sentence, _ in evidence.REMINDERS:
        assert sentence in f
    for tag in ("(R49)", "(R58)", "(R53–R55)", "(R56)"):
        assert tag in f


def test_the_release_window_figures_are_the_records():
    assert "+35 min" in _row("R57") and "+175" in _row("R57") and "No direction carry-on" in _row("R57")
    assert "−5 to at least +175 min for FOMC" in _row("R57")
    rep = evidence.report(_data(cal=[_cal("2026-12-14 13:30", "CPI m/m")]), NOW)
    assert "35 minutes" in rep.facts and "(R57)" in rep.facts and "5:30 AM PT" in rep.facts
    fed = evidence.report(_data(cal=[_cal("2026-12-14 19:00", "Federal Funds Rate")]), NOW)
    assert "5 minutes before" in fed.facts and "175 minutes" in fed.facts and "35 minutes" not in fed.facts


def test_measured_names_are_exactly_the_covered_releases():
    import release_actuals
    assert set(evidence.MEASURED) == set(release_actuals.EVENTS)
    assert {k for k, v in evidence.MEASURED.items() if v == "fed"} == {"Federal Funds Rate"}
    assert {v for v in evidence.MEASURED.values()} == {"data", "fed"}


def test_an_unmeasured_release_says_so():
    rep = evidence.report(_data(cal=[_cal("2026-12-14 13:30", "Core PPI m/m")]), NOW)
    assert "Core PPI m/m" in rep.facts and "No stand-aside window was measured" in rep.facts
    assert "(R57)" not in rep.facts


def test_releases_at_the_same_minute_share_one_window():
    """The Fed's statement comes out with its rate decision: one moment, one
    measured window, never 'measured' and 'not measured' side by side."""
    cal = [_cal("2026-12-14 19:00", "Federal Funds Rate"), _cal("2026-12-14 19:00", "FOMC Statement")]
    f = evidence.report(_data(cal=cal), NOW).facts
    assert "Federal Funds Rate and FOMC Statement are due" in f and "175 minutes" in f
    assert "No stand-aside window was measured" not in f


def test_the_wider_window_wins_when_two_kinds_share_a_minute():
    cal = [_cal("2026-12-14 19:00", "CPI m/m"), _cal("2026-12-14 19:00", "Federal Funds Rate")]
    f = evidence.report(_data(cal=cal), NOW).facts
    assert "175 minutes" in f and "35 minutes after" not in f


def test_the_window_is_twenty_four_hours():
    assert "No high-impact US release is due" in evidence.report(_data(cal=[_cal("2026-12-15 11:37", "CPI m/m")]), NOW).facts
    assert "CPI m/m" in evidence.report(_data(cal=[_cal("2026-12-15 11:36", "CPI m/m")]), NOW).facts
    assert "CPI m/m" not in evidence.report(_data(cal=[_cal("2026-12-14 11:35", "CPI m/m")]), NOW).facts


def test_an_unreadable_calendar_is_said_in_words_not_as_none_due():
    rep = evidence.report(_data(cal=None), NOW)
    assert "could not be read" in rep.facts and "No high-impact" not in rep.facts
    assert rep.status == R.OK                       # the volatility third and reminders still stand


@pytest.mark.parametrize("cal", [
    [_cal("2026-11-20 13:30", "CPI m/m")],           # newest event weeks old
    [_cal("2026-12-06 13:30", "CPI m/m")],           # 8 days old: the news desk's limit is 7
    [],                                               # no events at all
    [_cal("not a time", "CPI m/m")],                  # nothing with a readable time
])
def test_a_calendar_that_cannot_vouch_for_none_due_says_unknown(cal):
    """Review finding 2: the same calendar made the news desk say STALE or NO
    DATA while this desk said "none due" (AGENTS rule 9)."""
    f = evidence.report(_data(cal=cal), NOW).facts
    assert "releases due are unknown" in f and "No high-impact" not in f


def test_a_calendar_a_week_old_can_still_say_none_due():
    f = evidence.report(_data(cal=[_cal("2026-12-07 13:30", "CPI m/m")]), NOW).facts
    assert "No high-impact US release is due in the next 24 hours." in f


def test_old_candles_are_stale_and_name_no_third():
    """Review finding 2: candles ending weeks ago gave OK and a third."""
    old = _flat_bars(1000.0, 13.0, end=date(2026, 12, 9))            # 5 days before the run
    rep = evidence.report(_data(bars=old), NOW)
    assert rep.status == R.STALE and rep.data_as_of == "2026-12-09"
    assert "third is unknown today" in rep.facts and "(R50)" not in rep.facts and "(R49)" in rep.facts
    assert evidence.report(_data(bars=_flat_bars(1000.0, 13.0, end=date(2026, 12, 10))), NOW).status == R.OK


def test_the_cut_points_are_r50s():
    """R50 is the GLS-1 study; its row in the findings table does not print
    the cut points. They are recorded in that study's spec, and the briefing
    uses the same two numbers. (Review finding 4.)"""
    import gold_briefing
    assert evidence.THIRD_CUTS == gold_briefing.TERCILE_CUTS == (1.206, 1.480)
    spec = open(os.path.join(ROOT, "docs", "specs", "gold_ltf_structure_spec.md"), encoding="utf-8").read()
    assert "**1.206% / 1.480%**" in spec
    assert "GLS-1" in _row("R50") and "gold_ltf_structure_spec.md" in _row("R50")
    assert "gold_ltf_structure_spec.md" in evidence.__doc__


@pytest.mark.parametrize("range_pct,third", [(1.205, "low"), (1.206, "middle"), (1.480, "middle"), (1.481, "high")])
def test_the_volatility_third_and_its_boundaries(range_pct, third):
    assert evidence.volatility_third(_flat_bars(close=1000.0, day_range=range_pct * 10))[0] == third


def test_the_range_is_the_true_range_of_the_last_fourteen_days():
    bars = _flat_bars(1000.0, 10.0)
    bars[0] = S.Bar(bars[0].closed, 5000, 100, 1000)        # older than the 14: must not count
    assert evidence.volatility_third(bars) == ("low", 1.0)
    # a gap: yesterday closed at 1000, today trades 1020-1030 -> true range 30, not 10
    bars[-1] = S.Bar(bars[-1].closed, 1030, 1020, 1025)
    third, pct = evidence.volatility_third(bars)
    assert pct == round((13 * 10 + 30) / 14 / 1025 * 100, 3)


def test_the_third_is_shown_with_its_figure():
    rep = evidence.report(_data(), NOW)
    assert "1.30% of price" in rep.facts and "middle third" in rep.facts and "(R50)" in rep.facts
    assert rep.data_as_of == "2026-12-11"


def test_no_candles_is_no_data_and_the_reminders_still_show():
    rep = evidence.report(_data(bars=None, bars_problem="request timed out"), NOW)
    assert rep.status == R.NO_DATA and "request timed out" in rep.note and "(R49)" in rep.facts
    assert "third is unknown today" in rep.facts and "(R50)" not in rep.facts


def test_too_few_candles_is_no_data():
    rep = evidence.report(_data(bars=_flat_bars(1000.0, 13.0, n=14)), NOW)
    assert rep.status == R.NO_DATA and "history" in rep.note and "(R58)" in rep.facts


def test_fetch_gathers_the_calendar_and_twenty_gold_bars(tmp_path, monkeypatch):
    asked = []
    def fake(pair, count):
        asked.append((pair, count))
        return _flat_bars(1000.0, 13.0)
    monkeypatch.setattr(S, "daily_bars", fake)
    data = evidence.fetch(NOW)
    assert asked == [("XAU_USD", 20)] and len(data["bars"]) == 20 and data["bars_problem"] == ""
    assert data["calendar"] is None and data["calendar_problem"]


def test_fetch_turns_a_failed_candle_read_into_words(monkeypatch):
    def boom(pair, count): raise S.SourceError("request timed out")
    monkeypatch.setattr(S, "daily_bars", boom)
    data = evidence.fetch(NOW)
    assert data["bars"] is None and data["bars_problem"] == "request timed out"


def test_it_never_gives_a_lean_or_a_direction_word():
    for data in (_data(), _data(cal=[_cal("2026-12-14 13:30", "CPI m/m")]), _data(cal=None),
                 _data(bars=None, bars_problem="request timed out")):
        rep = evidence.report(data, NOW)
        assert rep.lean == "" and rep.rule_id == "EVIDENCE_FACTS_v1" and rep.reason == ""
        assert not re.search(r"\b(buy|sell|long|short)\b", rep.facts, re.I)
        assert not BANNED.search(rep.facts) and not BANNED_RAW.search(rep.facts)
