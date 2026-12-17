"""
test_desks_sources.py — the information desks' three sources
(docs/specs/information_desks_design.md §4, §6).

The parsers are pinned on real saved replies: the two Treasury tables as
fetched 2026-12-12 and the CFTC reply as fetched 2026-12-14. One fixture,
treasury_real_with_gaps.csv, is a copy edited by hand to hold an "N/A" and an
empty cell. Unit tests reach no network; the three real-network tests are
marked integration.
"""
from datetime import date, datetime, timezone
import json
import os

import pandas as pd
import pytest
import requests

from _paths import FIXTURES
import oanda_feed
import desks.sources as S


def _fx(name):
    with open(os.path.join(FIXTURES, "desks", name), encoding="utf-8") as f:
        return f.read()


def test_treasury_real_reply_is_parsed_newest_first():
    rows = S.parse_treasury(_fx("treasury_real_2026.csv"), "10 YR")
    assert rows[0] == (date(2026, 12, 11), 2.79) and rows[5] == (date(2026, 12, 4), 2.90)
    assert rows[-1] == (date(2026, 1, 2), 1.94) and len(rows) == 237


def test_treasury_two_year_is_read_from_the_nominal_table():
    assert S.parse_treasury(_fx("treasury_nominal_2026.csv"), "2 Yr")[0] == (date(2026, 12, 11), 4.74)


def test_a_table_given_oldest_first_still_comes_back_newest_first():
    text = 'Date,"10 YR"\n12/10/2026,2.80\n12/11/2026,2.79\n'
    assert [d for d, _ in S.parse_treasury(text, "10 YR")] == [date(2026, 12, 11), date(2026, 12, 10)]


def test_missing_values_parse_to_none():
    rows = dict(S.parse_treasury(_fx("treasury_real_with_gaps.csv"), "10 YR"))
    assert rows[date(2026, 12, 11)] is None and rows[date(2026, 12, 4)] is None
    assert rows[date(2026, 12, 10)] == 2.80


@pytest.mark.parametrize("text", ["", "<html><body>Access denied</body></html>",
                                  "Date,\"5 YR\"\n12/11/2026,2.64\n",
                                  "Date,\"10 YR\"\nnot a date,2.64\n",
                                  "Date,\"10 YR\"\n12/11/2026,two\n"])
def test_a_reply_that_is_not_the_table_is_refused(text):            # Review Focus 1
    with pytest.raises(S.SourceError, match="could not be read"):
        S.parse_treasury(text, "10 YR")


def test_the_treasury_address_names_the_table_and_the_year():
    url = S.treasury_url(S.TREASURY_REAL, 2026)
    assert url == ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
                   "daily-treasury-rates.csv/2026/all?type=daily_treasury_real_yield_curve"
                   "&field_tdr_date_value=2026&page&_format=csv")


def test_cftc_reply_is_parsed_newest_first():
    w = S.parse_cftc(_fx("cftc_gold.json"))
    assert w[0] == S.Week(date(2026, 12, 8), 124338, 25487, 352525)
    assert w[1] == S.Week(date(2026, 12, 1), 120824, 28530, 349733)


def test_cftc_reply_missing_a_field_names_it():
    bad = json.dumps([{"report_date_as_yyyy_mm_dd": "2026-12-08T00:00:00.000", "futonly_or_combined": "FutOnly"}])
    with pytest.raises(S.SourceError, match="m_money_positions_long_all"):
        S.parse_cftc(bad)


def test_cftc_combined_report_is_refused():
    rows = json.loads(_fx("cftc_gold.json"))
    rows[0]["futonly_or_combined"] = "Combined"
    with pytest.raises(S.SourceError):
        S.parse_cftc(json.dumps(rows))


@pytest.mark.parametrize("text", ["", "[]", "<html>", '{"error": true}', '["a"]'])
def test_a_cftc_reply_that_is_not_the_list_is_refused(text):        # Review Focus 1
    with pytest.raises(S.SourceError, match="could not be read"):
        S.parse_cftc(text)


def test_a_cftc_figure_that_is_not_a_number_is_refused():
    rows = json.loads(_fx("cftc_gold.json"))
    rows[0]["open_interest_all"] = "n/a"
    with pytest.raises(S.SourceError, match="could not be read"):
        S.parse_cftc(json.dumps(rows))


def _frame(stamps, close=2.0):
    n = len(stamps)
    return pd.DataFrame({"Open": [1.0] * n, "High": [3.0] * n, "Low": [0.5] * n,
                         "Close": [close] * n, "Volume": [1] * n},
                        index=pd.DatetimeIndex([pd.Timestamp(s) for s in stamps], name="Datetime"))


def test_a_daily_bar_is_dated_by_its_pt_close(monkeypatch):
    # opens Thu 10 Dec 22:00 UTC (5 PM New York), closes Fri 11 Dec 2 PM PT
    df = _frame(["2026-12-10T22:00:00Z"])
    monkeypatch.setattr(oanda_feed, "get_daily_bars", lambda pair, count: df)
    assert S.daily_bars("XAU_USD", 70) == [S.Bar(date(2026, 12, 11), 3.0, 0.5, 2.0)]


def test_daily_bars_come_back_oldest_first_and_pass_the_count_on(monkeypatch):
    asked = []
    def fake(pair, count):
        asked.append((pair, count))
        return _frame(["2026-12-09T22:00:00Z", "2026-12-10T22:00:00Z"])
    monkeypatch.setattr(oanda_feed, "get_daily_bars", fake)
    bars = S.daily_bars("EUR_USD", 10)
    assert [b.closed for b in bars] == [date(2026, 12, 10), date(2026, 12, 11)]
    assert asked == [("EUR_USD", 10)]


def test_a_failed_candle_read_carries_the_feeds_reason(monkeypatch):
    monkeypatch.setattr(oanda_feed, "get_daily_bars", lambda pair, count: None)
    monkeypatch.setattr(oanda_feed, "last_error", lambda: "request timed out (D XAU_USD, 3 attempts)")
    with pytest.raises(S.SourceError, match="request timed out"):
        S.daily_bars("XAU_USD", 70)


def test_a_failed_candle_read_with_no_reason_still_says_something(monkeypatch):
    monkeypatch.setattr(oanda_feed, "get_daily_bars", lambda pair, count: None)
    monkeypatch.setattr(oanda_feed, "last_error", lambda: None)
    with pytest.raises(S.SourceError, match="no reason given"):
        S.daily_bars("XAU_USD", 70)


def test_no_request_can_reach_far_back():
    with pytest.raises(ValueError):
        S.daily_bars("XAU_USD", 81)
    assert S.CFTC_PARAMS["$limit"] == "6"      # enough to find a report a week back (design §5)


def test_golds_price_is_the_last_completed_quarter_hour_close(monkeypatch):
    df = _frame(["2026-12-14T11:00:00Z", "2026-12-14T11:15:00Z"])
    df.iloc[-1, df.columns.get_loc("Close")] = 3726.25
    monkeypatch.setattr(oanda_feed, "get_m15_bars", lambda pair, count: df)
    assert S.gold_price_now() == 3726.25


def test_a_price_that_cannot_be_read_is_none_not_an_error(monkeypatch):
    monkeypatch.setattr(oanda_feed, "get_m15_bars", lambda pair, count: None)
    assert S.gold_price_now() is None
    def boom(pair, count): raise RuntimeError("feed broke")
    monkeypatch.setattr(oanda_feed, "get_m15_bars", boom)
    assert S.gold_price_now() is None


def test_fetch_errors_become_source_errors(monkeypatch):
    def boom(*a, **k): raise requests.ConnectionError("down")
    monkeypatch.setattr(requests, "get", boom)
    with pytest.raises(S.SourceError):
        S.cftc_gold()
    with pytest.raises(S.SourceError):
        S.treasury_rates(S.TREASURY_REAL, "10 YR", 2026)


def test_a_reply_that_is_not_http_200_is_a_source_error(monkeypatch):
    class Reply:
        status_code = 503
        text = _fx("cftc_gold.json")
    monkeypatch.setattr(requests, "get", lambda url, **k: Reply())
    with pytest.raises(S.SourceError, match="503"):
        S.cftc_gold()


def test_requests_carry_a_generic_client_name_and_a_20_second_limit(monkeypatch):
    seen = {}
    class Reply:
        status_code = 200
        text = _fx("cftc_gold.json")
        def raise_for_status(self): pass
    def fake(url, **k):
        seen.update(k, url=url)
        return Reply()
    monkeypatch.setattr(requests, "get", fake)
    S.cftc_gold()
    assert seen["timeout"] == 20 and seen["headers"] == {"User-Agent": "Mozilla/5.0"}
    assert seen["params"] == S.CFTC_PARAMS and seen["url"] == S.CFTC_URL


def test_the_treasury_fetch_asks_for_the_year_and_parses_the_reply(monkeypatch):
    seen = {}
    class Reply:
        status_code = 200
        text = _fx("treasury_real_2026.csv")
    def fake(url, **k):
        seen.update(k, url=url)
        return Reply()
    monkeypatch.setattr(requests, "get", fake)
    rows = S.treasury_rates(S.TREASURY_REAL, "10 YR", 2026)
    assert rows[0] == (date(2026, 12, 11), 2.79)
    assert seen["url"] == S.treasury_url(S.TREASURY_REAL, 2026) and seen["timeout"] == 20
    assert seen["headers"] == {"User-Agent": "Mozilla/5.0"}


@pytest.mark.integration
def test_live_treasury_answers():
    year = datetime.now(timezone.utc).year
    rows = S.treasury_rates(S.TREASURY_REAL, "10 YR", year) or S.treasury_rates(S.TREASURY_REAL, "10 YR", year - 1)
    assert any(v is not None for _, v in rows)


@pytest.mark.integration
def test_live_cftc_answers():
    weeks = S.cftc_gold()
    assert len(weeks) == 6 and weeks[0].report_date > weeks[1].report_date > weeks[5].report_date
    assert weeks[0].open_interest > 0


@pytest.mark.integration
def test_live_oanda_daily_bars_answer():
    assert len(S.daily_bars("XAU_USD", 70)) >= 66
