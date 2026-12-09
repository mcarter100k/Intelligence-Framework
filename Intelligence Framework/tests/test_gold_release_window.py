"""GRW-1 counts step (docs/specs/gold_release_window_spec.md §2, §3, §7)."""
import os
import sys
from datetime import date, datetime, timedelta, timezone

import pytest

STUDIES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies")
sys.path.insert(0, STUDIES)
import gold_release_window_study as W  # noqa: E402

UTC = timezone.utc


def test_constants_pinned():
    assert (W.BASE_DAYS, W.BASE_RANGE, W.BASE_MIN, W.MIN_N) == (10, 15, 5, 20)
    assert W.FOMC_OK == {"SOURCED", "DERIVED", "SOURCED_SECONDARY", "POSTED_TIME"}
    assert W.SPANS["STUDY"] == (date(2006, 3, 21), date(2013, 12, 30))


def test_release_time_follows_daylight_saving():
    assert W.release_utc(date(2024, 7, 5), "08:30") == datetime(2024, 7, 5, 12, 30, tzinfo=UTC)
    assert W.release_utc(date(2024, 1, 5), "08:30") == datetime(2024, 1, 5, 13, 30, tzinfo=UTC)
    assert W.release_utc(date(2024, 3, 20), "14:00") == datetime(2024, 3, 20, 18, 0, tzinfo=UTC)


def test_study_fomc_uses_only_meetings_with_a_usable_time():
    ev = W.events_study()
    fomc = [t for e, t in ev if e == "FOMC"]
    assert len(fomc) == 19
    assert {e for e, _ in ev} == {"NFP", "CPI", "FOMC"}
    assert all(W.SPANS["STUDY"][0] <= t.date() <= W.SPANS["STUDY"][1] for _, t in ev)


def _weekday_bars(start, n_days, hhmm=(12, 30)):
    out, d = set(), start
    while len(out) < n_days:
        if d.weekday() < 5:
            out.add(datetime(d.year, d.month, d.day, *hhmm, tzinfo=UTC))
        d += timedelta(days=1)
    return out


def test_baseline_takes_the_nearest_ten_non_release_days():
    times = _weekday_bars(date(2024, 6, 3), 40)          # summer: 12:30 UTC = 8:30 ET
    by_clock = W.dates_by_clock(times)
    t = datetime(2024, 7, 5, 12, 30, tzinfo=UTC)
    events = {date(2024, 7, 5), date(2024, 7, 3)}
    got = W.baseline_days(t, by_clock, events)
    assert len(got) == 10
    assert date(2024, 7, 3) not in got and date(2024, 7, 5) not in got
    assert date(2024, 7, 8) in got and date(2024, 7, 2) in got


def test_baseline_ignores_days_without_a_bar_at_that_clock():
    times = _weekday_bars(date(2024, 6, 3), 40) - {datetime(2024, 7, 8, 12, 30, tzinfo=UTC)}
    got = W.baseline_days(datetime(2024, 7, 5, 12, 30, tzinfo=UTC), W.dates_by_clock(times), {date(2024, 7, 5)})
    assert date(2024, 7, 8) not in got


def test_counts_mark_missing_release_bars_and_thin_baselines():
    times = _weekday_bars(date(2024, 6, 3), 8)
    evs = [("NFP", datetime(2024, 6, 7, 12, 30, tzinfo=UTC)),       # bar present, 7 baseline days
           ("CPI", datetime(2024, 6, 12, 13, 0, tzinfo=UTC))]       # no bar at 13:00
    rows, overlap = W.count_span("X", evs, times)
    assert rows["NFP"]["release_bar"] == 1 and rows["NFP"]["usable"] == 1
    assert rows["CPI"]["no_release_bar"] == 1 and rows["CPI"]["usable"] == 0
    times4 = _weekday_bars(date(2024, 6, 3), 5)                      # 4 baseline days < 5
    rows, _ = W.count_span("X", evs[:1], times4)
    assert rows["NFP"]["usable"] == 0


def test_same_day_releases_are_listed():
    t = datetime(2024, 6, 12, 12, 30, tzinfo=UTC)
    _, overlap = W.count_span("X", [("CPI", t), ("FOMC", t + timedelta(hours=5, minutes=30))], {t})
    assert overlap == [date(2024, 6, 12)]


def test_2026_check_fails_on_a_planted_difference(tmp_path):
    good = tmp_path / "new.csv"
    ref = tmp_path / "ref.csv"
    ref.write_text("date,event,time_et,source\n2026-01-09,NFP,08:30,x\n")
    good.write_text("date,event,time_et,scheduled,source_id\n2025-12-05,NFP,08:30,true,y\n2026-01-09,NFP,08:30,true,y\n")
    assert W.check_2026(str(good), str(ref)) == (1, [])
    bad = tmp_path / "bad.csv"
    bad.write_text("date,event,time_et,scheduled,source_id\n2026-01-09,NFP,08:31,true,y\n")
    with pytest.raises(SystemExit, match="differ"):
        W.check_2026(str(bad), str(ref))


def test_exactly_five_normal_days_is_usable():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    rows, _ = W.count_span("X", [("NFP", t)], _weekday_bars(date(2024, 6, 3), 6))   # 5 others
    assert rows["NFP"]["usable"] == 1


def test_2026_check_lists_rows_after_the_price_span_and_still_fails_inside_it(tmp_path):
    ref = tmp_path / "ref.csv"
    ref.write_text("date,event,time_et,source\n2026-01-09,NFP,08:30,x\n2026-11-06,NFP,08:30,x\n")
    new = tmp_path / "new.csv"
    new.write_text("date,event,time_et,scheduled,source_id\n2026-01-09,NFP,08:30,true,y\n")
    assert W.check_2026(str(new), str(ref)) == (1, [("2026-11-06", "NFP", "08:30")])
    ref.write_text("date,event,time_et,source\n2026-01-09,NFP,08:30,x\n2026-09-04,NFP,08:30,x\n")
    with pytest.raises(SystemExit, match="inside the price span"):
        W.check_2026(str(new), str(ref))
