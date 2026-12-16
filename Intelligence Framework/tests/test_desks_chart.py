"""
test_desks_chart.py — the chart desk and its frozen rule CHART_v1
(docs/specs/information_desks_design.md §5): gold's last completed daily
close against its close 65 daily bars (13 weeks) earlier.
"""
from datetime import date, datetime, timedelta, timezone

import pytest

from _plain_english import BANNED, BANNED_RAW
import desks.report as R
import desks.sources as S
from desks import chart

NOW = datetime(2026, 12, 14, 11, 36, tzinfo=timezone.utc)


def _bars(n, last, back, end=date(2026, 12, 11)):
    closes = [1.0] * n
    closes[-1] = last
    if n >= 66:
        closes[-66] = back
    return [S.Bar(end - timedelta(days=n - 1 - i), c, c, c) for i, c in enumerate(closes)]


@pytest.mark.parametrize("last,back,lean", [
    (3726.25, 3500.0, R.UP), (3500.0, 3726.25, R.DOWN), (3600.0, 3600.0, R.NO_VIEW),
    (3600.01, 3600.0, R.UP), (3599.99, 3600.0, R.DOWN)])
def test_the_rule(last, back, lean):
    rep = chart.report(_bars(70, last, back), NOW)
    assert (rep.status, rep.lean, rep.rule_id) == (R.OK, lean, "CHART_v1")
    assert rep.desk == "chart" and rep.data_as_of == "2026-12-11"


def test_the_frozen_numbers():
    assert (chart.LOOK_BACK, chart.STALE_DAYS) == (65, 4)


def test_it_reads_the_bar_65_back_and_no_other():
    bars = _bars(70, 3600.0, 3600.0)
    bars[-65] = S.Bar(bars[-65].closed, 1, 1, 1)
    bars[-67] = S.Bar(bars[-67].closed, 9999, 9999, 9999)
    assert chart.report(bars, NOW).lean == R.NO_VIEW


@pytest.mark.parametrize("n", [0, 40, 65])
def test_too_few_bars_is_no_data(n):                                # Review Focus 2
    rep = chart.report(_bars(n, 1, 1) if n else [], NOW)
    assert (rep.status, rep.lean) == (R.NO_DATA, "") and "history" in rep.note


def test_sixty_six_bars_is_enough():
    assert chart.report(_bars(66, 2.0, 1.0), NOW).lean == R.UP


def test_a_monday_after_a_friday_closure_is_ok_and_one_day_more_is_stale():
    assert chart.report(_bars(70, 2, 1, end=date(2026, 12, 10)), NOW).status == R.OK
    rep = chart.report(_bars(70, 2, 1, end=date(2026, 12, 9)), NOW)
    assert (rep.status, rep.lean, rep.data_as_of) == (R.STALE, "", "2026-12-09")


def test_fetch_asks_for_seventy_daily_gold_bars(monkeypatch):
    asked = []
    def fake(pair, count):
        asked.append((pair, count))
        return _bars(70, 2, 1)
    monkeypatch.setattr(S, "daily_bars", fake)
    assert len(chart.fetch(NOW)) == 70 and asked == [("XAU_USD", 70)]


def test_the_words_are_plain_and_show_dollars():
    rep = chart.report(_bars(70, 3726.25, 3500.0), NOW)
    assert "$3,726.25" in rep.facts and "$3,500.00" in rep.facts and "XAU" not in rep.facts
    for bars in (_bars(70, 3726.25, 3500.0), _bars(70, 3500.0, 3726.25), _bars(70, 3600.0, 3600.0)):
        rep = chart.report(bars, NOW)
        for text in (rep.facts, rep.reason):
            assert text and not BANNED.search(text) and not BANNED_RAW.search(text) and "CHART" not in text
