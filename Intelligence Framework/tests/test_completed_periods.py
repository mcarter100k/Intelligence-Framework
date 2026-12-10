"""
test_completed_periods.py — the standing check for fields derived from a
"completed" period (owner ruling P3, 2026-11-17).

The live OANDA feed leaves out the period in progress (the forming candle is
dropped); historical archives carry every period in full. A field computed
from "the last completed day / week / session / bar" must therefore give the
same answer whichever shape the data arrives in. Twice this boundary has
bitten the project: incident I8 (a forming D1 bar in the indicators, then a
24h-stale price) and the 2026-11-17 prior-session low that was a day stale in
every live hour (foundation/incident_catalogue.md I33).

The rule (foundation/methodology.md M42): every such field is listed in
REGISTRY with the test that proves its in-progress period is handled, and
test_every_completed_period_field_is_registered fails when a new field of
that kind appears in the scanned code without an entry. Nothing here touches
the network.
"""
from _paths import ROOT as _ROOT
import math
import os
import re
import sys
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest
import requests

sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "studies"))

import oanda_feed
import ccd1_arrival_calibration as A


# ── the registry ──────────────────────────────────────────────────────────────
# (field, where, how the in-progress period is handled, test proving it)
REGISTRY = [
    ("every bar series", "oanda_feed._get_bars",
     "the forming candle (complete=False) is dropped", "test_feed_drops_the_forming_candle"),
    ("prior session, prior week, simple 14-day ATR, daily swings, 4-hour swings, range edges",
     "studies/ccd1_arrival_calibration.level_sets (the gold alert path)",
     "session_index places an hour past the last daily bar in a session not yet listed; "
     "4-hour bars count only once closed",
     "test_gold_levels_are_the_same_from_live_and_archive_shaped_data"),
    ("prior_sh / prior_sl (and latest_sh / latest_sl)", "market_basics._detect_structure",
     "swings confirmed by closes of the feed's closed bars only", "test_feed_drops_the_forming_candle"),
    ("prior session index", "studies/ccd1_arrival_calibration.session_index",
     "an hour past the last bar's 24-hour span is the session in progress",
     "tests/test_ccd1_arrival.py::test_session_index_treats_an_hour_past_the_last_daily_bar_as_a_new_session"),
]

# Field names in the scanned code that mark a value taken from a completed
# period. A new key matching these, in a scanned file, needs a REGISTRY entry.
MARKERS = re.compile(r'["\'](prev_\w+|prior_\w+|previous_\w+|yesterday_\w+|last_(?:closed|completed)_\w+|'
                     r'current_(?:week|month|day|session)_\w+|(?:asian|session)_(?:high|low)|PDAY|PWEEK)["\']')
SCANNED = ["market_basics.py", "studies/ccd1_arrival_calibration.py", "studies/ccd1_prototype.py"]
# (2026-12-10: the GBP files this scan covered — levels_context, intraday_context,
# regime_detection, decision_brief, entry_confirmation, session_memory,
# setup_check — were removed with the GBP framework, and their entries with them.)
COVERED_NAMES = {"prior_sh", "prior_sl", "PDAY", "PWEEK"}
# Names the scanner matches that are not market periods (name: reason).
NOT_A_PERIOD = {}


def test_every_completed_period_field_is_registered():
    found = {}
    for rel in SCANNED:
        path = os.path.join(_ROOT, rel)
        if os.path.exists(path):
            for m in MARKERS.finditer(open(path, encoding="utf-8").read()):
                found.setdefault(m.group(1), rel)
    unregistered = {k: v for k, v in found.items() if k not in COVERED_NAMES and k not in NOT_A_PERIOD}
    assert not unregistered, (f"completed-period fields with no REGISTRY entry and test: {unregistered} "
                              f"(foundation/methodology.md M42)")
    assert found, "the scan found nothing: the scanner itself is broken"


def test_every_registered_test_exists():
    here = sys.modules[__name__]
    for _, _, _, test in REGISTRY:
        if "::" in test:
            rel, *names = test.split("::")
            src = open(os.path.join(_ROOT, rel), encoding="utf-8").read()
            assert f"def {names[-1]}(" in src, test
        else:
            assert callable(getattr(here, test, None)), test


# ── the feed ──────────────────────────────────────────────────────────────────
class _Resp:
    status_code = 200

    def __init__(self, payload):
        self._p = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._p


def test_feed_drops_the_forming_candle(monkeypatch):
    monkeypatch.setenv("OANDA_API_KEY", "k")
    monkeypatch.setenv("OANDA_ACCOUNT_ID", "a")
    monkeypatch.setattr(oanda_feed, "_breaker_open_until", 0.0)
    c = lambda t, done, px: {"complete": done, "time": t, "volume": 1,
                             "mid": {"o": px, "h": px, "l": px, "c": px}}
    payload = {"candles": [c("2026-11-16T22:00:00.000000000Z", True, "3849.21"),
                           c("2026-11-17T22:00:00.000000000Z", False, "3793.07")]}
    monkeypatch.setattr(oanda_feed.requests, "get", lambda *a, **k: _Resp(payload))
    df = oanda_feed.get_daily_bars("XAU_USD", count=2)
    assert list(df["Close"]) == [3849.21]


# ── the gold alert path: live-shaped and archive-shaped data must agree ───────
def _gold_like(days=45):
    """Continuous synthetic gold: hourly bars, and 4-hour and daily bars built
    from them on OANDA's 22:00 UTC alignment."""
    t0 = datetime(2026, 9, 27, 22, 0, tzinfo=timezone.utc)
    px = lambda h: 3800 + 60 * math.sin(2 * math.pi * h / 90) + 25 * math.sin(2 * math.pi * h / 23) + 0.05 * h
    h1 = {"t": [], "H": [], "L": [], "C": []}
    for h in range(days * 24):
        o, c = px(h), px(h + 1)
        h1["t"].append(t0 + timedelta(hours=h)); h1["H"].append(max(o, c) + 0.3)
        h1["L"].append(min(o, c) - 0.3); h1["C"].append(c)

    def agg(span):
        out = {"t": [], "H": [], "L": [], "C": []}
        for i in range(0, len(h1["t"]), span):
            out["t"].append(h1["t"][i]); out["H"].append(max(h1["H"][i:i + span]))
            out["L"].append(min(h1["L"][i:i + span])); out["C"].append(h1["C"][i + span - 1] if i + span <= len(h1["C"]) else h1["C"][-1])
        return out
    return h1, agg(4), agg(24)


def _cut(series, n):
    return {k: v[:n] for k, v in series.items()}


def test_gold_levels_are_the_same_from_live_and_archive_shaped_data():
    h1, h4, d1 = _gold_like()
    last = len(h1["t"]) - 1 - 12              # 11 hours into the final session, 3 hours into its 4-hour bar
    tt = h1["t"][last]
    hs = _cut(h1, last + 1)
    # archive shape: the session and 4-hour bar holding `tt` are present (complete, with later data in them)
    kd = max(i for i, t in enumerate(d1["t"]) if t <= tt)
    k4 = max(i for i, t in enumerate(h4["t"]) if t <= tt)
    archive = {"H1": hs, "H4": _cut(h4, k4 + 1), "D": _cut(d1, kd + 1)}
    # live shape: OANDA leaves both forming bars out
    live = {"H1": hs, "H4": _cut(h4, k4), "D": _cut(d1, kd)}
    a, l = A.level_sets("XAU_USD", archive), A.level_sets("XAU_USD", live)
    first_live_hour = max(i for i, t in enumerate(hs["t"]) if t <= d1["t"][kd])
    checked = 0
    for t in range(first_live_hour, last + 1):
        assert a[t] == l[t], (hs["t"][t], a[t], l[t])
        checked += 1
    assert checked >= 10
    kinds = {k for k, _, _ in l[last][1]}
    assert {"PDAY", "PWEEK", "D1", "H4"} <= kinds, kinds    # the comparison covers every level type that exists here
