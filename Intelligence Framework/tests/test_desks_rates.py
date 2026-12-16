"""
test_desks_rates.py — the rates desk and its frozen rule RATES_v1
(docs/specs/information_desks_design.md §5): the 10-year real rate against
its value five published days earlier, threshold 0.05 points.
"""
from datetime import date, datetime, timedelta, timezone
import os

import pytest

from _paths import FIXTURES
from _plain_english import BANNED, BANNED_RAW
import desks.report as R
import desks.sources as S
from desks import rates

NOW = datetime(2026, 12, 14, 11, 36, tzinfo=timezone.utc)


def _fx(name):
    with open(os.path.join(FIXTURES, "desks", name), encoding="utf-8") as f:
        return f.read()


def _data(values, start=date(2026, 12, 11), two_year=4.74):
    """values newest first, one per day going back (weekends ignored: only order matters)."""
    days = [start - timedelta(days=i) for i in range(len(values))]
    return {"real": list(zip(days, values)), "two_year": [(start, two_year)] if two_year else []}


@pytest.mark.parametrize("newest,sixth,lean", [
    (2.80, 2.85, R.UP),        # exactly 0.05 lower
    (2.81, 2.85, R.NO_VIEW),   # 0.04 lower
    (2.85, 2.80, R.DOWN),      # exactly 0.05 higher
    (2.84, 2.80, R.NO_VIEW),
    (2.80, 2.80, R.NO_VIEW),
])
def test_the_rule_and_its_boundary(newest, sixth, lean):
    rep = rates.report(_data([newest, 9, 9, 9, 9, sixth]), NOW)
    assert (rep.status, rep.lean, rep.rule_id) == (R.OK, lean, "RATES_v1")
    assert rep.desk == "rates" and rep.source == rates.SOURCE


def test_the_frozen_numbers():
    assert (rates.THRESHOLD, rates.LOOK_BACK, rates.STALE_DAYS) == (0.05, 5, 4)


def test_the_real_saved_reply():
    rows = S.parse_treasury(_fx("treasury_real_2026.csv"), "10 YR")
    rep = rates.report({"real": rows, "two_year": S.parse_treasury(_fx("treasury_nominal_2026.csv"), "2 Yr")}, NOW)
    assert rep.lean == R.UP and rep.data_as_of == "2026-12-11"
    assert "2.79" in rep.facts and "2.90" in rep.facts and "0.11" in rep.facts and "4.74" in rep.facts


def test_missing_values_are_skipped_at_both_ends():
    rows = S.parse_treasury(_fx("treasury_real_with_gaps.csv"), "10 YR")
    rep = rates.report({"real": rows, "two_year": []}, NOW)
    # valued rows: 12/10 2.80, 12/09, 12/08, 12/07, 12/03 2.95, 12/02 2.91 -> 2.80 vs 2.91
    assert rep.data_as_of == "2026-12-10" and "2.91" in rep.facts and rep.lean == R.UP


def test_rows_in_any_order_are_read_newest_first():
    data = _data([2.80, 9, 9, 9, 9, 2.90])
    data["real"].reverse()
    rep = rates.report(data, NOW)
    assert rep.lean == R.UP and rep.data_as_of == "2026-12-11"


def test_short_history_is_no_data_not_no_view():
    rep = rates.report(_data([2.8, 2.8, 2.8, 2.8, 2.8]), NOW)
    assert (rep.status, rep.lean) == (R.NO_DATA, "") and "six" in rep.note


def test_old_figures_are_stale_with_no_lean():
    rep = rates.report(_data([2.0, 9, 9, 9, 9, 2.9], start=date(2026, 12, 9)), NOW)   # 5 days old
    assert (rep.status, rep.lean) == (R.STALE, "") and rep.data_as_of == "2026-12-09"
    assert rates.report(_data([2.0, 9, 9, 9, 9, 2.9], start=date(2026, 12, 10)), NOW).status == R.OK


def test_a_missing_two_year_rate_does_not_cost_the_lean():
    rep = rates.report(_data([2.80, 9, 9, 9, 9, 2.90], two_year=None), NOW)
    assert rep.lean == R.UP and "not available" in rep.facts


def test_a_two_year_row_with_no_figure_is_passed_over():
    data = _data([2.80, 9, 9, 9, 9, 2.90])
    data["two_year"] = [(date(2026, 12, 11), None), (date(2026, 12, 10), 4.78)]
    assert "4.78" in rates.report(data, NOW).facts


def test_fetch_adds_last_years_table_when_this_year_is_short(monkeypatch):
    asked = []
    def fake(kind, column, year):
        asked.append((kind, year))
        return [(date(year, 1, 5), 1.9)] if kind == S.TREASURY_REAL else []
    monkeypatch.setattr(S, "treasury_rates", fake)
    data = rates.fetch(datetime(2027, 1, 6, 12, tzinfo=timezone.utc))
    assert (S.TREASURY_REAL, 2027) in asked and (S.TREASURY_REAL, 2026) in asked
    assert len(data["real"]) == 2


def test_fetch_asks_only_for_this_year_when_it_has_enough(monkeypatch):
    asked = []
    def fake(kind, column, year):
        asked.append((kind, column, year))
        return [(date(year, 12, 11) - timedelta(days=i), 2.8) for i in range(6)]
    monkeypatch.setattr(S, "treasury_rates", fake)
    rates.fetch(NOW)
    assert asked == [(S.TREASURY_REAL, "10 YR", 2026), (S.TREASURY_NOMINAL, "2 Yr", 2026)]


def test_fetch_survives_a_failed_two_year_table(monkeypatch):
    def fake(kind, column, year):
        if kind == S.TREASURY_NOMINAL:
            raise S.SourceError("the US Treasury did not answer")
        return [(date(year, 12, 11) - timedelta(days=i), 2.8) for i in range(6)]
    monkeypatch.setattr(S, "treasury_rates", fake)
    data = rates.fetch(NOW)
    assert data["two_year"] == [] and len(data["real"]) == 6


def test_fetch_lets_a_failed_real_rate_table_raise(monkeypatch):
    def fake(kind, column, year): raise S.SourceError("the US Treasury did not answer")
    monkeypatch.setattr(S, "treasury_rates", fake)
    with pytest.raises(S.SourceError):
        rates.fetch(NOW)


def test_the_words_are_plain():
    for data in (_data([2.80, 9, 9, 9, 9, 2.90]), _data([2.90, 9, 9, 9, 9, 2.80]), _data([2.8] * 6)):
        rep = rates.report(data, NOW)
        for text in (rep.facts, rep.reason):
            assert text and not BANNED.search(text) and not BANNED_RAW.search(text) and "RATES" not in text


def test_in_early_january_an_unreadable_new_year_table_falls_back_to_last_year(monkeypatch):
    """On the first trading morning of a year the new year's table has no
    rows yet; if that reply cannot be read, last year's table still holds the
    newest published figures."""
    def fake(kind, column, year):
        if year == 2027:
            raise S.SourceError("the Treasury reply could not be read: no '10 YR' column in it")
        return [(date(2026, 12, 31) - timedelta(days=i), 2.8) for i in range(6)]
    monkeypatch.setattr(S, "treasury_rates", fake)
    data = rates.fetch(datetime(2027, 1, 4, 12, tzinfo=timezone.utc))
    assert len(data["real"]) == 6 and data["real"][0][0] == date(2026, 12, 31)


def test_later_in_the_year_an_unreadable_table_is_a_failure_not_last_years_figures(monkeypatch):
    def fake(kind, column, year):
        if year == 2027:
            raise S.SourceError("the Treasury reply could not be read")
        return [(date(2026, 12, 31) - timedelta(days=i), 2.8) for i in range(6)]
    monkeypatch.setattr(S, "treasury_rates", fake)
    with pytest.raises(S.SourceError):
        rates.fetch(datetime(2027, 1, 20, 12, tzinfo=timezone.utc))
