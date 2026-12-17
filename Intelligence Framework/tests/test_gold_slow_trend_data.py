"""
test_gold_slow_trend_data.py — the 1975-2005 gold prices for the slow-trend test (GST-1,
docs/specs/gold_slow_trend_spec.md §4): nothing after 2005 is kept, and the
exchange-rate faults are handled by rule.
"""
import os
import sys
from datetime import date

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies", "shared_tools"))
import study_paths  # noqa: E402,F401
import gold_slow_trend_data as D  # noqa: E402


def row(day, usd="", aud=""):
    """A Perth Mint row: the date, then 18 columns; the average bid and ask are 13-14 (USD) and 15-16 (AUD)."""
    c = [""] * 19
    c[0] = day
    if usd:
        c[13], c[14] = str(usd - 1), str(usd + 1)
    if aud:
        c[15], c[16] = str(aud - 1), str(aud + 1)
    return ",".join(c) + "\n"


def test_rows_after_2005_and_headings_are_dropped():
    lines = ["Summary,High,High\n", row("30/12/05", 500), row("31/12/05", 501), row("1/01/06", 502), row("5/06/15", 503)]
    assert list(D.cut(lines)) == lines[1:3]


def test_two_digit_years_before_1931_are_not_read_as_the_future():
    assert D.perth_day("2/01/75") == date(1975, 1, 2) and D.perth_day("1/01/68") == date(1968, 1, 1)
    assert D.perth_day("Summary") is None


def test_an_uncut_source_is_refused():
    with pytest.raises(SystemExit, match="refusing"):
        D.prices([row("2/01/06", 500)], {})


def test_dollar_prices_are_used_when_there_and_converted_before_that():
    fx = {date(1990, 1, 2): 0.80, date(1990, 1, 3): 0.79}
    got = D.prices([row("3/01/90", aud=500), row("4/01/90", usd=410, aud=500), row("6/01/90", aud=500)], fx)
    assert got == [(date(1990, 1, 3), pytest.approx(400.0), "AUD"),          # the rate of the day before
                   (date(1990, 1, 4), pytest.approx(410.0), "USD")]          # Saturday 6 Jan is left out


def test_a_day_with_no_rate_in_the_last_five_is_left_out():
    fx = {date(1990, 1, 2): 0.80}
    assert D.rate_for(fx, date(1990, 1, 7)) == 0.80 and D.rate_for(fx, date(1990, 1, 8)) is None
    assert D.prices([row("8/01/90", aud=500)], fx) == []


def test_a_revaluation_uses_the_same_days_rate():
    fx = {date(1976, 11, 26): 1.2304, date(1976, 11, 29): 1.015, date(1976, 11, 30): 1.0099}
    assert D.rate_for(fx, date(1976, 11, 29)) == 1.015
    assert D.rate_for(fx, date(1976, 11, 30)) == 1.015                       # an ordinary day: the day before's


def test_a_one_day_rate_error_is_dropped_and_a_lasting_move_is_not():
    d = [date(1988, 12, k) for k in (6, 7, 8, 9, 12)]
    fx, bad = D.clean_rates(dict(zip(d, (0.8660, 0.8640, 0.8275, 0.8677, 0.8573))))
    assert bad == [date(1988, 12, 8)] and d[2] not in fx and len(fx) == 4
    for trio in ((0.80, 0.83, 0.824), (0.80, 0.75, 0.82), (0.800, 0.8242, 0.8005)):  # neighbours apart, or not far from both
        assert D.clean_rates(dict(zip(d, trio)))[1] == []
    moved = dict(zip(d, (1.23, 1.23, 1.015, 1.01, 1.01)))
    assert D.clean_rates(moved) == (moved, [])


def test_the_federal_reserve_page_is_read_in_both_layouts():
    old = '<th id="r2">&nbsp;5-<ABBR title="January">Jan-</ABBR>71&nbsp;</th><td headers="h">&nbsp;&nbsp;1.1132&nbsp;</td>'
    new = '<th id="r2">3-JAN-00 </th>\n <td headers="h"> 0.6591</td><th>2-JAN-14</th><td>0.8900</td><th>4-JAN-00</th><td>ND</td>'
    assert D.fed_rates(old) == {date(1971, 1, 5): 1.1132} and D.fed_rates(new) == {date(2000, 1, 3): 0.6591}


def test_only_the_bill_months_the_test_uses_are_kept():
    text = ",Mkt-RF,SMB,HML,RF\n197412, 1, 2, 3, 0.70\n197501, 1, 2, 3, 0.58\n201312, 1, 2, 3, 0.00\n201401, 1, 2, 3, 0.00\n202104, 1, 2, 3, 0.01\n 1975, 1, 2, 3, 5.8\n"
    assert D.bills(text) == [("197501", "0.58"), ("201312", "0.00"), ("202104", "0.01")]


def test_a_saved_file_is_never_overwritten(tmp_path):
    D.save(str(tmp_path / "a"), "x")
    with pytest.raises(FileExistsError):
        D.save(str(tmp_path / "a"), "y")
