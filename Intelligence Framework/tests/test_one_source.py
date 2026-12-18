"""AF-1 (docs/specs/one_source_fixes_spec.md): one answer for each shared question.

Gold's hours and holidays as observed in OANDA's 5-minute gold candles, 20 Dec 2021 - 9 Sep 2026 (spec §1):
open Sunday 6:00 PM New York, a daily break 5-6 PM New York, closed on Good Friday and on Christmas and
New Year's Day as observed (Christmas on a Saturday -> Fri 24 Dec; on a Sunday -> Mon 26 Dec; New Year's
on a Sunday -> Mon 2 Jan; on a Saturday -> no Friday closure)."""
import csv
import os
import statistics
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

import market_basics as MB

NY = ZoneInfo("America/New_York")
UTC = timezone.utc
ARCHIVE_M5 = os.path.expanduser("~/intel_study_archives/gold_subhourly_used/XAU_USD_M5_USED.csv")


def ny(y, mo, d, h, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=NY).astimezone(UTC)


# ── 2.2 the calendar ─────────────────────────────────────────────────────────

GOLD_CLOSED = [date(2022, 4, 15), date(2023, 4, 7), date(2024, 3, 29), date(2025, 4, 18), date(2026, 4, 3),   # Good Friday
               date(2021, 12, 24), date(2027, 12, 24), date(2032, 12, 24),                                    # Christmas on a Saturday
               date(2022, 12, 26), date(2033, 12, 26),                                                        # Christmas on a Sunday
               date(2023, 1, 2), date(2034, 1, 2),                                                            # New Year's on a Sunday
               date(2026, 12, 25), date(2027, 1, 1), date(2029, 3, 30)]
GOLD_OPEN = [date(2021, 12, 31), date(2027, 12, 31),          # Friday before a New Year's Day on a Saturday
             date(2026, 12, 24), date(2026, 12, 31), date(2027, 12, 23), date(2027, 12, 27),
             date(2022, 4, 14), date(2022, 4, 18), date(2023, 1, 3), date(2022, 12, 27)]


@pytest.mark.parametrize("d", GOLD_CLOSED)
def test_gold_holidays_are_not_trading_days(d):
    assert not MB.is_trading_day(d)


@pytest.mark.parametrize("d", GOLD_OPEN)
def test_days_around_the_holidays_are_trading_days(d):
    assert MB.is_trading_day(d)


@pytest.mark.skipif(not os.path.exists(ARCHIVE_M5), reason="archive 5-minute gold candles not on this machine")
def test_calendar_matches_the_candles_2022_to_2026():
    """Every weekday trading date from 3 Jan 2022 to 8 Sep 2026: gold has candles iff is_trading_day says so.
    A trading date D runs 6:00 PM New York on D-1 to 5:00 PM on D (New York time + 7 hours)."""
    have = set()
    with open(ARCHIVE_M5, newline="") as fh:
        for row in csv.DictReader(fh):
            t = datetime.fromisoformat(row["time_utc"])
            if t.year >= 2022:
                have.add((t.astimezone(NY) + timedelta(hours=7)).date())
    d, wrong = date(2022, 1, 3), []
    while d <= date(2026, 9, 8):
        if d.weekday() < 5 and (d in have) != MB.is_trading_day(d):
            wrong.append(d)
        d += timedelta(days=1)
    assert wrong == []


# ── 2.1 the hours ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("when,open_", [
    (ny(2026, 12, 13, 17, 30), False),   # Sunday, before gold's 6 PM open (FX is open)
    (ny(2026, 12, 13, 18, 0), True),     # Sunday 6 PM New York
    (ny(2026, 7, 12, 17, 59), False),    # summer Sunday, one minute before
    (ny(2026, 7, 12, 18, 0), True),
    (ny(2026, 12, 15, 17, 0), False),    # the daily break
    (ny(2026, 12, 15, 17, 59), False),
    (ny(2026, 12, 15, 18, 0), True),
    (ny(2026, 12, 18, 16, 59), True),    # Friday before the close
    (ny(2026, 12, 18, 17, 0), False),
    (ny(2027, 3, 26, 10, 0), False),     # Good Friday
    (ny(2027, 3, 25, 18, 30), False),    # Thursday evening before Good Friday: no reopen
    (ny(2027, 12, 24, 10, 0), False),    # Christmas on a Saturday: Friday closed
    (ny(2027, 12, 31, 10, 0), True),     # New Year's on a Saturday: Friday open
    (ny(2033, 12, 26, 10, 0), False),    # Christmas on a Sunday: Monday closed
    (ny(2033, 12, 26, 18, 0), True),     # ... reopening that evening
])
def test_gold_open(when, open_):
    assert MB.gold_open(when) is open_


def test_market_status_agrees_with_gold_open_every_hour_of_2026_and_2027():
    t = datetime(2026, 1, 1, tzinfo=UTC)
    while t < datetime(2028, 1, 1, tzinfo=UTC):
        assert MB._market_status(_now=t)["open"] is MB.gold_open(t), t
        t += timedelta(minutes=30)


@pytest.mark.parametrize("now,next_open", [
    (datetime(2026, 9, 12, 23, 0, tzinfo=UTC), "2026-09-13T22:00:00Z"),   # summer Saturday -> Sun 6 PM EDT
    (datetime(2026, 11, 14, 23, 0, tzinfo=UTC), "2026-11-15T23:00:00Z"),  # winter Saturday -> Sun 6 PM EST
    (ny(2026, 12, 15, 17, 20), "2026-12-15T23:00:00Z"),                    # in the daily break -> 6 PM that day
    (ny(2027, 3, 26, 10, 0), "2027-03-28T22:00:00Z"),                      # Good Friday -> Sunday 6 PM
])
def test_market_status_names_golds_next_open(now, next_open):
    st = MB._market_status(_now=now)
    assert st["open"] is False and st["next_open_utc"] == next_open


def test_briefing_and_desks_use_the_one_answer():
    import gold_briefing as B
    from desks import runner
    from desks import report as R
    t = datetime(2026, 1, 1, tzinfo=UTC)
    while t < datetime(2027, 1, 1, tzinfo=UTC):
        assert B.market_open(t) is MB.gold_open(t), t
        assert runner.open_for_the_desks(t) == (MB.gold_open(t) and MB.is_trading_day(R.pt_date(t))), t
        t += timedelta(minutes=30)


def test_week_ahead_opens_with_gold():
    import importlib.util, pathlib
    p = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "week_ahead.py"
    spec = importlib.util.spec_from_file_location("week_ahead_af1", p)
    W = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(W)
    o = W.week_open(date(2026, 12, 21))
    assert o == ny(2026, 12, 20, MB.GOLD_REOPEN_NY_HOUR) and MB.gold_open(o) and not MB.gold_open(o - timedelta(minutes=1))


# ── the trend record keeps its days ──────────────────────────────────────────

def _old_gold_trades(day):
    """trend_record.gold_trades before AF-1, on the calendar before AF-1 (copied, for the comparison)."""
    import trend_record as T
    if (day.month, day.day, day.weekday()) == (1, 2, 0):
        return False
    old_trading = day.weekday() < 5 and (day.month, day.day) not in ((12, 25), (1, 1))
    return old_trading and day != T._easter(day.year) - timedelta(days=2)


def test_trend_record_first_and_last_days_unchanged_2000_to_2060():
    import trend_record as T
    for y in range(2000, 2061):
        for m in range(1, 13):
            days = [date(y, m, 1) + timedelta(days=k) for k in range(31)]
            days = [d for d in days if d.month == m]
            new = [d for d in days if T.gold_trades(d)]
            old = [d for d in days if _old_gold_trades(d)]
            assert (new[0], new[-1]) == (old[0], old[-1]), (y, m)


def test_trend_record_uses_the_shared_calendar():
    import trend_record as T
    d = date(2000, 1, 1)
    while d < date(2061, 1, 1):
        assert T.gold_trades(d) is MB.is_trading_day(d), d
        d += timedelta(days=1)


# ── 2.4 one true range, one simple ATR ───────────────────────────────────────

def _bars(n=400, seed=3):
    import random
    rnd = random.Random(seed)
    H, L, C, c = [], [], [], 1800.0
    for _ in range(n):
        o = c
        c = o * (1 + rnd.gauss(0, 0.009))
        H.append(max(o, c) * (1 + abs(rnd.gauss(0, 0.004))))
        L.append(min(o, c) * (1 - abs(rnd.gauss(0, 0.004))))
        C.append(c)
    return H, L, C


def test_true_ranges_and_simple_atr():
    H, L, C = [10, 12, 11, 15], [8, 9, 7, 11], [9, 11, 8, 14]
    trs = MB.true_ranges(H, L, C)
    assert trs == [None, 3, 4, 7]                          # 12-9, 11-7 vs |7-11|, |15-8|
    assert MB.simple_atr(trs, 4, period=3) == statistics.fmean([3, 4, 7])
    # gaps: up (the high's leg wins) and down (the low's leg wins)
    assert MB.true_ranges([10, 15, 12], [8, 13, 10], [9, 14, 11]) == [None, 6, 4]   # 15-9; |10-14|
    assert MB.true_ranges([30, 12], [28, 10], [29, 11]) == [None, 19]               # |10-29|
    H, L, C = _bars()
    trs = MB.true_ranges(H, L, C)
    old = [None] + [max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1])) for i in range(1, len(C))]
    assert trs == old
    for end in (15, 100, 400):
        assert MB.simple_atr(trs, end) == statistics.fmean(old[end - 14:end])


def test_wilder_keeps_its_old_name_for_the_studies():
    H, L, C = _bars()
    assert MB.wilder_atr_series(H, L, C) == MB.compute_atr_series(H, L, C)
    assert MB.compute_atr_series is MB.wilder_atr_series


def test_live_modules_compute_no_true_range_of_their_own():
    """The copies the audit found (D2) now call market_basics."""
    import pathlib, re
    root = pathlib.Path(__file__).resolve().parent.parent
    for f in ("gold_levels.py", "gold_briefing.py", "desks/evidence.py"):
        src = (root / f).read_text()
        assert not re.search(r"max\([^)]*-\s*\w+\.?\w*\[i\s*-\s*1\]", src), f
        assert "abs(bar.high - prev.close)" not in src, f
