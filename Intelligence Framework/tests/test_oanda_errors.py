"""
test_oanda_errors.py — an OANDA failure says what happened, and transient
failures retry (docs/specs/visible_failures_spec.md D7).

Before: a revoked key (401), an OANDA outage (503) and a timeout all
returned None after ONE attempt, and the trader read the same "not enough
data" message for all three.
"""
import pytest
import requests

import oanda_feed


class _Resp:
    def __init__(self, code, payload=None):
        self.status_code = code
        self._payload = payload or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            e = requests.HTTPError(f"{self.status_code} error")
            e.response = self
            raise e

    def json(self):
        return self._payload


_CANDLE = {"candles": [{"complete": True, "time": "2026-09-28T21:00:00Z",
                        "volume": 1,
                        "mid": {"o": "1.9", "h": "1.91", "l": "1.89", "c": "1.9"}}]}


@pytest.fixture
def feed(monkeypatch):
    """Scripted responses; counts attempts; no real sleeping."""
    monkeypatch.setattr(oanda_feed, "_breaker_open_until", 0.0)
    monkeypatch.setenv("OANDA_API_KEY", "k")
    monkeypatch.setenv("OANDA_ACCOUNT_ID", "a")
    monkeypatch.setattr(oanda_feed.time, "sleep", lambda s: None)
    state = {"script": [], "attempts": 0}

    def fake_get(*a, **k):
        state["attempts"] += 1
        step = state["script"].pop(0) if state["script"] else state["last"]
        state["last"] = step
        if isinstance(step, Exception):
            raise step
        return step

    monkeypatch.setattr(oanda_feed.requests, "get", fake_get)
    return state


@pytest.mark.parametrize("code", [401, 403])
def test_rejected_credentials_are_named_and_never_retried(feed, code):
    feed["script"] = [_Resp(code)]
    assert oanda_feed.get_daily_bars("XAUUSD", count=5) is None
    assert feed["attempts"] == 1
    assert f"credentials rejected (HTTP {code})" in oanda_feed.last_error()


@pytest.mark.parametrize("failure,words", [
    (_Resp(503), "OANDA server error (HTTP 503)"),
    (_Resp(429), "rate limited (HTTP 429)"),
    (requests.Timeout("t"), "request timed out"),
    (requests.ConnectionError("c"), "connection failed"),
])
def test_transient_failures_retry_twice_then_say_why(feed, failure, words):
    feed["script"] = [failure]
    assert oanda_feed.get_daily_bars("XAUUSD", count=5) is None
    assert feed["attempts"] == 3
    assert words in oanda_feed.last_error()
    assert "3 attempts" in oanda_feed.last_error()


def test_a_transient_failure_then_success_returns_data_and_clears_the_error(feed):
    feed["script"] = [_Resp(503), _Resp(200, _CANDLE)]
    df = oanda_feed.get_daily_bars("XAUUSD", count=5)
    assert df is not None and len(df) == 1
    assert feed["attempts"] == 2
    assert oanda_feed.last_error() is None


def test_missing_credentials_are_named(monkeypatch):
    monkeypatch.delenv("OANDA_API_KEY", raising=False)
    assert oanda_feed.get_daily_bars("XAUUSD", count=5) is None
    assert oanda_feed.last_error().startswith("credentials missing")


# ── code-review findings (visible_failures_spec addendum) ─────────────────────

def test_f2_an_empty_response_records_its_own_cause(feed):
    """An older failure on another fetch must never be reported as the cause."""
    feed["script"] = [requests.Timeout("t")] * 3 + [_Resp(200, {"candles": []})]
    oanda_feed.get_h4_bars("XAUUSD", count=5)
    assert "H4 XAU_USD" in oanda_feed.last_error()
    assert oanda_feed.get_daily_bars("XAUUSD", count=5) is None
    assert oanda_feed.last_error() == "no candles returned (D XAU_USD)"


def test_f2_only_incomplete_candles_records_its_own_cause(feed):
    feed["script"] = [_Resp(200, {"candles": [{"complete": False}]})]
    oanda_feed.get_daily_bars("XAUUSD", count=5)
    assert oanda_feed.last_error() == "no complete candles returned (D XAU_USD)"


def test_f4_after_one_exhausted_outage_later_fetches_try_once(feed):
    feed["script"] = [requests.Timeout("t")]         # every call times out
    oanda_feed.get_daily_bars("XAUUSD", count=5)
    assert feed["attempts"] == 3                     # first fetch: full retries
    for _ in range(14):
        oanda_feed.get_h4_bars("XAUUSD", count=5)
    assert feed["attempts"] == 3 + 14                # the rest: one attempt each


def test_f4_the_breaker_closes_after_its_window(feed, monkeypatch):
    feed["script"] = [requests.Timeout("t")]
    oanda_feed.get_daily_bars("XAUUSD", count=5)
    monkeypatch.setattr(oanda_feed, "_breaker_open_until", 0.0)   # window over
    oanda_feed.get_daily_bars("XAUUSD", count=5)
    assert feed["attempts"] == 6                     # full retries again


def test_f4_credentials_errors_never_open_the_breaker(feed):
    feed["script"] = [_Resp(401), _Resp(503)]
    oanda_feed.get_daily_bars("XAUUSD", count=5)
    oanda_feed.get_daily_bars("XAUUSD", count=5)
    assert feed["attempts"] == 1 + 3                 # 503 still gets its retries


def test_the_default_instrument_is_gold(monkeypatch):
    """Owner ruling 2026-12-10, gold only: every fetch defaults to XAU_USD
    (old default: a currency pair)."""
    monkeypatch.setattr(oanda_feed, "_breaker_open_until", 0.0)
    monkeypatch.setenv("OANDA_API_KEY", "k")
    monkeypatch.setenv("OANDA_ACCOUNT_ID", "a")
    seen = []

    def fake_get(url, *a, **k):
        seen.append((url, (k.get("params") or {}).get("instruments")))
        return _Resp(200, _CANDLE)

    monkeypatch.setattr(oanda_feed.requests, "get", fake_get)
    for fetch in (oanda_feed.get_daily_bars, oanda_feed.get_h4_bars,
                  oanda_feed.get_hourly_bars, oanda_feed.get_m15_bars):
        fetch()
    oanda_feed.get_live_price()
    assert [u.split("/instruments/")[1].split("/")[0] for u, _ in seen[:4]] == ["XAU_USD"] * 4
    assert seen[4][1] == "XAU_USD"
    assert oanda_feed._pair("XAUUSD") == "XAU_USD"
