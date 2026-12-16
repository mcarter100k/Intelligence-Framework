"""
test_desks_positioning.py — the positioning desk and its frozen rule
POSITIONING_v1 (docs/specs/information_desks_design.md §5): managed-money net
long as a share of open interest, week over week, threshold 1.0 point.
"""
from datetime import date, datetime, timedelta, timezone
import os

import pytest

from _paths import FIXTURES
from _plain_english import BANNED, BANNED_RAW
import desks.report as R
import desks.sources as S
from desks import positioning

NOW = datetime(2026, 12, 14, 11, 36, tzinfo=timezone.utc)


def _fx(name):
    with open(os.path.join(FIXTURES, "desks", name), encoding="utf-8") as f:
        return f.read()


def _weeks(new_share, old_share, newest=date(2026, 12, 8)):
    w = lambda d, s: S.Week(d, round(1000 * s) + 20000, 20000, 100000)   # share == s exactly
    return [w(newest, new_share), w(newest - timedelta(days=7), old_share)]


@pytest.mark.parametrize("new,old,lean", [
    (28.0, 27.0, R.UP), (27.99, 27.0, R.NO_VIEW),
    (27.0, 28.0, R.DOWN), (27.01, 28.0, R.NO_VIEW), (27.0, 27.0, R.NO_VIEW)])
def test_the_rule_and_its_boundary(new, old, lean):
    rep = positioning.report(_weeks(new, old), NOW)
    assert (rep.status, rep.lean, rep.rule_id) == (R.OK, lean, "POSITIONING_v1")
    assert rep.desk == "positioning" and rep.data_as_of == "2026-12-08"


def test_the_change_is_compared_after_rounding_to_two_places():
    """Plan detail 1: a change of 0.996 points reads 1.00 and leans up; 0.994
    reads 0.99 and is no view. (Review finding 3.)"""
    w = lambda d, net: S.Week(d, net + 20000, 20000, 100000)
    old = w(date(2026, 12, 1), 27000)
    assert positioning.report([w(date(2026, 12, 8), 27996), old], NOW).lean == R.UP
    assert positioning.report([w(date(2026, 12, 8), 27994), old], NOW).lean == R.NO_VIEW


def test_the_frozen_numbers():
    assert (positioning.THRESHOLD, positioning.STALE_DAYS) == (1.0, 10)


def test_the_real_saved_reply():
    rep = positioning.report(S.parse_cftc(_fx("cftc_gold.json")), NOW)
    # 8 Dec: (124338 - 25487) / 352525 = 28.04%; 1 Dec: (120824 - 28530) / 349733 = 26.39%
    assert rep.lean == R.UP and rep.data_as_of == "2026-12-08"
    assert "28.04" in rep.facts and "26.39" in rep.facts and "1.65" in rep.facts


def test_the_newest_two_reports_are_used_whatever_order_they_come_in():
    weeks = S.parse_cftc(_fx("cftc_gold.json"))          # three reports
    assert positioning.report(list(reversed(weeks)), NOW).facts == positioning.report(weeks, NOW).facts


def test_a_net_short_position_counts_as_negative():
    weeks = [S.Week(date(2026, 12, 8), 10000, 20000, 100000),     # -10.00
             S.Week(date(2026, 12, 1), 10000, 18000, 100000)]     # -8.00
    rep = positioning.report(weeks, NOW)
    assert rep.lean == R.DOWN and "2.00" in rep.facts


def test_one_report_is_no_data():
    rep = positioning.report(_weeks(28, 27)[:1], NOW)
    assert (rep.status, rep.lean) == (R.NO_DATA, "") and rep.note


def test_zero_open_interest_is_no_data():
    w = [S.Week(date(2026, 12, 8), 1, 1, 0), S.Week(date(2026, 12, 1), 1, 1, 100)]
    assert positioning.report(w, NOW).status == R.NO_DATA
    assert positioning.report(list(reversed([S.Week(date(2026, 12, 8), 1, 1, 100),
                                             S.Week(date(2026, 12, 1), 1, 1, 0)])), NOW).status == R.NO_DATA


def test_ten_days_old_is_ok_and_eleven_is_stale():
    assert positioning.report(_weeks(28, 27, newest=date(2026, 12, 4)), NOW).status == R.OK
    rep = positioning.report(_weeks(28, 27, newest=date(2026, 12, 3)), NOW)
    assert (rep.status, rep.lean, rep.data_as_of) == (R.STALE, "", "2026-12-03")


def test_fetch_reads_the_cftc(monkeypatch):
    monkeypatch.setattr(S, "cftc_gold", lambda: _weeks(28, 27))
    assert positioning.fetch(NOW) == _weeks(28, 27)


def test_the_words_are_plain():
    for weeks in (_weeks(28, 27), _weeks(27, 28), _weeks(27, 27)):
        rep = positioning.report(weeks, NOW)
        for text in (rep.facts, rep.reason):
            assert text and not BANNED.search(text) and not BANNED_RAW.search(text)
            assert "POSITIONING" not in text
