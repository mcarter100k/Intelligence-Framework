"""
test_desks_dollar.py — the dollar desk and its frozen rule DOLLAR_v1
(docs/specs/information_desks_design.md §5): the equal-weight change of the
dollar against three currencies over five daily closes, threshold 0.5%.
The three pairs are a measure of the dollar, never something to trade.
"""
from datetime import date, datetime, timedelta, timezone

import pytest

from _plain_english import BANNED, BANNED_RAW
import desks.report as R
import desks.sources as S
from desks import dollar

NOW = datetime(2026, 12, 14, 11, 36, tzinfo=timezone.utc)


def _bars(first, last, n=6, end=date(2026, 12, 11)):
    closes = [first] * (n - 1) + [last]
    return [S.Bar(end - timedelta(days=n - 1 - i), c, c, c) for i, c in enumerate(closes)]


def _data(jpy=0.0, eur=0.0, aud=0.0):
    """Each argument is that pair's own % change over the 5 closes."""
    return {"USD_JPY": _bars(100, 100 * (1 + jpy / 100)),
            "EUR_USD": _bars(1.0, 1.0 * (1 + eur / 100)),
            "AUD_USD": _bars(1.0, 1.0 * (1 + aud / 100))}


@pytest.mark.parametrize("jpy,eur,aud,lean", [
    (1.5, 0.0, 0.0, R.DOWN),      # basket +0.50: dollar stronger
    (1.47, 0.0, 0.0, R.NO_VIEW),  # +0.49
    (-1.5, 0.0, 0.0, R.UP),       # -0.50
    (-1.47, 0.0, 0.0, R.NO_VIEW),
    (0.0, 1.5, 0.0, R.UP),        # the euro up 1.5% is the dollar down 0.5
    (0.0, 0.0, -1.5, R.DOWN),     # the Australian dollar down is the dollar up
    (0.6, 0.6, 0.6, R.NO_VIEW),   # +0.6 - 0.6 - 0.6 = -0.2
])
def test_the_rule_its_signs_and_its_boundary(jpy, eur, aud, lean):
    rep = dollar.report(_data(jpy, eur, aud), NOW)
    assert (rep.status, rep.lean, rep.rule_id) == (R.OK, lean, "DOLLAR_v1")
    assert rep.desk == "dollar" and rep.data_as_of == "2026-12-11"


def test_the_basket_is_compared_after_rounding_to_two_places():
    """Plan detail 1, approved by the owner: the rule compares the figure as
    it is read. A basket of +0.4967% reads 0.50% and leans down; +0.4933%
    reads 0.49% and is no view. (Review finding 3: pinned, and written into
    the design, before the first row exists.)"""
    assert dollar.report(_data(1.49, 0.0, 0.0), NOW).lean == R.DOWN        # 0.4967 -> 0.50
    assert dollar.report(_data(1.48, 0.0, 0.0), NOW).lean == R.NO_VIEW     # 0.4933 -> 0.49
    assert "0.50%" in dollar.report(_data(1.49, 0.0, 0.0), NOW).facts


def test_the_frozen_numbers():
    assert (dollar.THRESHOLD, dollar.LOOK_BACK, dollar.STALE_DAYS) == (0.5, 5, 4)
    assert dollar.PAIRS == (("USD_JPY", +1, "the yen"), ("EUR_USD", -1, "the euro"),
                            ("AUD_USD", -1, "the Australian dollar"))


def test_the_facts_show_the_basket_and_each_currency():
    f = dollar.report(_data(1.5, 0.3, -0.3), NOW).facts
    assert "0.50%" in f and "1.50%" in f and "0.30%" in f
    assert "the yen" in f and "the euro" in f and "the Australian dollar" in f


def test_too_few_bars_is_no_data():                                 # Review Focus 2
    d = _data()
    d["EUR_USD"] = d["EUR_USD"][-5:]
    rep = dollar.report(d, NOW)
    assert (rep.status, rep.lean) == (R.NO_DATA, "") and "history" in rep.note


def test_a_missing_pair_is_no_data():
    d = _data()
    del d["AUD_USD"]
    assert dollar.report(d, NOW).status == R.NO_DATA


def test_the_look_back_is_five_closes_not_the_first_bar_given():
    d = {p: _bars(1.0, 1.0, n=10) for p in ("USD_JPY", "EUR_USD", "AUD_USD")}
    d["USD_JPY"][0] = S.Bar(d["USD_JPY"][0].closed, 50, 50, 50)     # far older bar must not matter
    assert dollar.report(d, NOW).lean == R.NO_VIEW
    d["USD_JPY"][-6] = S.Bar(d["USD_JPY"][-6].closed, 0.5, 0.5, 0.5)  # the sixth from the end does
    assert dollar.report(d, NOW).lean == R.DOWN


def test_stale_uses_the_oldest_of_the_three_dates():
    d = _data(1.5)
    d["AUD_USD"] = _bars(1.0, 1.0, end=date(2026, 12, 9))
    rep = dollar.report(d, NOW)
    assert (rep.status, rep.lean, rep.data_as_of) == (R.STALE, "", "2026-12-09")
    d["AUD_USD"] = _bars(1.0, 1.0, end=date(2026, 12, 10))
    assert dollar.report(d, NOW).status == R.OK


def test_the_words_are_plain_and_name_no_instrument():
    for data in (_data(1.5), _data(-1.5), _data()):
        rep = dollar.report(data, NOW)
        for text in (rep.facts, rep.reason):
            assert text and not BANNED.search(text) and not BANNED_RAW.search(text)
            assert "USD" not in text and "DOLLAR" not in text
        assert "the yen" in rep.facts


def test_fetch_asks_for_ten_bars_of_each_pair(monkeypatch):
    asked = []
    def fake(pair, count):
        asked.append((pair, count))
        return _bars(1.0, 1.0)
    monkeypatch.setattr(S, "daily_bars", fake)
    data = dollar.fetch(NOW)
    assert asked == [("USD_JPY", 10), ("EUR_USD", 10), ("AUD_USD", 10)]
    assert set(data) == {"USD_JPY", "EUR_USD", "AUD_USD"}
