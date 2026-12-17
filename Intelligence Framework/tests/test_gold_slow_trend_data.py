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


def test_a_price_over_3_percent_outside_londons_last_two_days_is_an_error():
    fixes = {date(1986, 4, 28): (300.0, 300.0), date(1986, 4, 29): (342.0, 340.0), date(1986, 4, 30): (344.75, 346.0)}
    day = date(1986, 4, 30)
    assert D.far_from_london(day, 358.5, fixes) and D.far_from_london(day, 346 * 1.0301, fixes) and D.far_from_london(day, 340 / 1.0301, fixes)
    assert not D.far_from_london(day, 346 * 1.0299, fixes) and not D.far_from_london(day, 340 / 1.0299, fixes)     # the 28th is too old to count
    assert D.far_from_london(date(1986, 5, 1), 358.5, {day: (344.75, None)})                  # a London holiday, and one fix only
    assert not D.far_from_london(date(1986, 5, 8), 500.0, {day: (344.75, 345.75)})            # nothing from the last week to compare with


def test_londons_page_is_read_and_a_wrong_year_refused():
    page = ("<table><tr><td>June 1, 1980</td><td>$9</td></tr></table><table><tr><th>Date</th></tr><tr><td>January 2, 1980</td><td>$1,559.50</td><td>$ 560</td></tr>"
            "<tr><td>January 3, 1980</td><td>$625.00</td><td></td></tr><tr><td>January 4, 1980</td><td></td></tr></table>")
    assert D.london_fixes(page, 1980) == {date(1980, 1, 2): (1559.5, 560.0), date(1980, 1, 3): (625.0, None)}
    with pytest.raises(SystemExit, match="refusing"):
        D.london_fixes(page, 1981)


def test_build_drops_the_bad_price(tmp_path):
    src = tmp_path / "source"
    src.mkdir()
    (src / "perth_mint_gold_daily_to_2005.csv").write_text(row("29/04/86", aud=400) + row("30/04/86", aud=450) + row("1/05/86", aud=401))
    (src / "fed_aud_1971_2005.csv").write_text("date,usd_per_aud\n1986-04-28,0.75\n1986-04-29,0.75\n1986-04-30,0.75\n")
    (src / "london_fixes_1975_2005.csv").write_text("date,morning,afternoon\n1986-04-29,300,301\n1986-04-30,300,\n")
    D.build(str(tmp_path))
    assert (tmp_path / "gold_usd_1975_2005.csv").read_text() == "date,price,from\n1986-04-29,300.0000,AUD\n1986-05-01,300.7500,AUD\n"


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
