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


# ---- review rev 1 (M1, M3, M6, LOW) ----

def _weekdays(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def test_good_friday_dates():
    for d in (date(2007, 4, 6), date(2010, 4, 2), date(2012, 4, 6), date(2023, 4, 7), date(2026, 4, 3)):
        assert W.good_friday(d.year) == d


def test_good_friday_releases_are_excluded_and_counted():
    t = datetime(2010, 4, 2, 12, 30, tzinfo=UTC)                      # bar present on Good Friday
    rows, _ = W.count_span("X", [("NFP", t)], _weekday_bars(date(2010, 3, 22), 15))
    assert rows["NFP"]["good_friday"] == 1 and rows["NFP"]["release_bar"] == 0 and rows["NFP"]["usable"] == 0


def test_baseline_excludes_every_table_date_not_only_the_releases_used():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    times = _weekday_bars(date(2024, 6, 3), 6)                        # exactly 5 other days
    other = {date(2024, 6, 7): {"NFP"}, date(2024, 6, 4): {"FOMC"}}   # an untimed meeting on 4 Jun
    rows, _ = W.count_span("X", [("NFP", t)], times, table=other)
    assert rows["NFP"]["usable"] == 0                                  # 4 days left < 5


def test_study_table_holds_unscheduled_and_untimed_rows():
    tab = W.table_events("STUDY")
    for d in (date(2008, 1, 22), date(2007, 8, 17), date(2008, 10, 8), date(2006, 3, 28)):
        assert "FOMC" in tab[d]
    assert {"CPI", "FOMC"} <= tab[date(2008, 9, 16)]


def test_early_close_days_are_kept_out_of_baselines():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    times = _weekday_bars(date(2024, 6, 3), 6)
    rows, _ = W.count_span("X", [("NFP", t)], times, exclude={date(2024, 6, 4)})
    assert rows["NFP"]["usable"] == 0
    full = {datetime(2024, 6, 3, 20, 55, tzinfo=UTC)}                 # Mon last bar 4:55 PM ET
    early = {datetime(2024, 6, 4, 18, 25, tzinfo=UTC)}                # Tue last bar 2:25 PM ET
    weekend = {datetime(2024, 6, 8, 12, 0, tzinfo=UTC)}               # Sat
    assert W.early_close_dates(full | early | weekend) == {date(2024, 6, 4)}


def test_used_events_keep_only_scheduled_rows_inside_the_span(tmp_path):
    p = tmp_path / "e.csv"
    p.write_text("date,event,time_et,scheduled,source_id\n"
                 "2021-04-02,NFP,08:30,true,x\n2021-05-07,NFP,08:30,true,x\n"
                 "2021-05-12,CPI,08:30,false,x\n2026-09-11,CPI,08:30,true,x\n")
    assert W.events_used(str(p)) == [("NFP", datetime(2021, 5, 7, 12, 30, tzinfo=UTC))]


def test_baseline_stays_within_fifteen_trading_days():
    days = _weekdays(date(2024, 1, 1), 61)
    d0 = days[30]
    events = {d0} | {days[30 + k] for k in range(-12, 13)}            # +-1..12 all hold releases
    times = {datetime.combine(d, datetime.min.time(), tzinfo=W.NY).replace(hour=8, minute=30).astimezone(UTC)
             for d in days}
    t = datetime.combine(d0, datetime.min.time(), tzinfo=W.NY).replace(hour=8, minute=30).astimezone(UTC)
    got = W.baseline_days(t, W.dates_by_clock(times), events)
    assert sorted(got) == sorted(days[30 + k] for k in (-15, -14, -13, 13, 14, 15))


def test_baseline_tie_breaks_to_the_earlier_day():
    days = _weekdays(date(2024, 1, 1), 61)
    d0 = days[30]
    events = {d0, days[35]} | {days[30 + k] for k in (-4, -3, -2, -1, 1, 2, 3, 4)}
    times = {datetime.combine(d, datetime.min.time(), tzinfo=W.NY).replace(hour=8, minute=30).astimezone(UTC)
             for d in days}
    t = datetime.combine(d0, datetime.min.time(), tzinfo=W.NY).replace(hour=8, minute=30).astimezone(UTC)
    got = W.baseline_days(t, W.dates_by_clock(times), events)
    assert days[20] in got and days[40] not in got                     # -10 kept, +10 dropped


def test_missing_horizon_window_and_atr_history_are_counted():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    times = _weekday_bars(date(2024, 6, 3), 6)
    times |= {t + k * W.STEP for k in range(-12, 36)} - {t + 2 * W.STEP}  # window, minus the +15 bar
    times.add(datetime(2024, 6, 7, 19, 55, tzinfo=UTC))                     # 3:55 PM ET bar present
    sessions = sorted({W.session_of(x) for x in times})
    rows, _ = W.count_span("X", [("NFP", t)], times, sessions=sessions)
    c = rows["NFP"]
    assert c["usable"] == 1 and c["missing_h2"] == 1 and c["missing_h0"] == 0 and c["missing_h11"] == 0
    assert c["missing_1pm"] == 0 and c["window_incomplete"] == 1 and c["atr_short"] == 1


def test_2026_check_lists_duplicate_differences(tmp_path):
    ref = tmp_path / "ref.csv"
    ref.write_text("date,event,time_et,source\n2026-01-09,NFP,08:30,x\n")
    new = tmp_path / "new.csv"
    new.write_text("date,event,time_et,scheduled,source_id\n2026-01-09,NFP,08:30,true,y\n2026-01-09,NFP,08:30,true,y\n")
    with pytest.raises(SystemExit, match=r"new table only \[\('2026-01-09'"):
        W.check_2026(str(new), str(ref))


def test_2026_check_does_not_list_post_span_rows_found_in_both_files(tmp_path):
    ref = tmp_path / "ref.csv"
    ref.write_text("date,event,time_et,source\n2026-01-09,NFP,08:30,x\n2026-11-06,NFP,08:30,x\n")
    new = tmp_path / "new.csv"
    new.write_text("date,event,time_et,scheduled,source_id\n2026-01-09,NFP,08:30,true,y\n2026-11-06,NFP,08:30,true,y\n")
    assert W.check_2026(str(new), str(ref)) == (1, [])


def test_window_runs_from_bar_minus_12_to_bar_plus_35_inclusive():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    base = _weekday_bars(date(2024, 6, 3), 6) | {datetime(2024, 6, 7, 19, 55, tzinfo=UTC)}
    full = base | {t + k * W.STEP for k in range(-12, 36)}
    for gone, expect in ((None, 0), (35, 1), (-12, 1), (36, 0), (-13, 0)):
        times = full - ({t + gone * W.STEP} if gone is not None else set())
        times |= {t + 36 * W.STEP, t - 13 * W.STEP} - ({t + gone * W.STEP} if gone in (36, -13) else set())
        rows, _ = W.count_span("X", [("NFP", t)], times)
        assert rows["NFP"]["window_incomplete"] == expect, gone
