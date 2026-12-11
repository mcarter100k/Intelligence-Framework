"""gold_fetch_guard.py — the embargo-guarded OANDA fetches the gold data sets
are pulled through (dollar_and_real_yield_data.py, gold_15_minute_study_data.py and the
gold_subhourly_* fetchers).

  STUDY fetch   fetch(cl, instrument, gran): mid candles 2005 -> 2013-12-30 in
                31-day windows; guard() refuses any window touching the
                embargo + SEALED EXAM block before it is sent, and a returned
                candle inside the block aborts the run.
  modern fetch  fetch_modern(cl, instrument, gran, now): from the first USED
                candle onward; a request starting earlier is refused, and any
                returned candle opening before it aborts before anything is
                written.

The STUDY guard is moved verbatim from the data-map conversion gate
(data_map_spec §3, §11.4) and the modern fetch from the research archive
builder (data_map_spec §11.6), both on 2026-12-10; only module references
changed (P.iso and P.parse, the client now in gold_oanda_client).
Research only; never imported by the live path.
"""
import csv
import hashlib
import os
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import study_paths  # noqa: E402  the project root
import gold_oanda_client as P  # noqa: E402  (client, iso, parse)

NY = ZoneInfo("America/New_York")
UTC = timezone.utc
STUDY_FROM = datetime(2005, 1, 1, tzinfo=UTC)
STUDY_TO = datetime(2013, 12, 30, 21, 30, tzinfo=UTC)      # last STUDY session ends 22:00Z
# Embargo (§11.2) + SEALED EXAM as one blocked interval of candle opens.
BLOCK_START = datetime(2013, 12, 30, 22, 0, tzinfo=UTC)
BLOCK_END = datetime(2021, 4, 26, 21, 0, tzinfo=UTC)


class Blocked(RuntimeError):
    pass


def guard(frm, to):
    # OANDA returns the candle containing `from`: keep a one-day margin.
    if frm < BLOCK_END + timedelta(days=1) and to > BLOCK_START:
        raise Blocked(f"refused: {frm}..{to} touches embargo/sealed block")


def tday(t):
    return (t.astimezone(NY) + timedelta(hours=7)).date()


def fetch(cl, pair, gran):
    rows = {}
    lo = STUDY_FROM
    while lo < STUDY_TO:
        hi = min(lo + timedelta(days=31), STUDY_TO)
        guard(lo, hi)
        st, p = cl.candles(pair, {"granularity": gran, "price": "M",
                                  "from": P.iso(lo), "to": P.iso(hi)})
        if st != 200:
            raise RuntimeError(f"{pair} {gran}: HTTP {st} {p}")
        for c in p.get("candles", []):
            t = P.parse(c["time"])
            if BLOCK_START <= t < BLOCK_END:
                raise Blocked(f"API returned blocked candle {t}; aborting")
            if not c.get("complete", True) or tday(t) < date(2005, 1, 1):
                continue
            m = c["mid"]
            rows[t] = tuple(float(m[k]) for k in "ohlc")
        lo = hi
    return rows


def save(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time_utc", "o", "h", "l", "c"])
        for t in sorted(rows):
            w.writerow([t.isoformat(), *rows[t]])


SEALED_START, SEALED_END = BLOCK_START, BLOCK_END   # embargo + exam, candle opens
# A request starting one minute inside the first USED candle: OANDA returns the
# candle containing `from`, which for D, H4 and H1 opens at 2021-04-26 21:00Z.
MODERN_FROM = SEALED_END + timedelta(minutes=1)


class Refused(RuntimeError):
    pass


def in_sealed_block(t):
    return SEALED_START <= t < SEALED_END


def guard_modern_request(frm):
    if frm < MODERN_FROM:
        raise Refused(f"refused: request from {frm.isoformat()} starts before the first USED candle")


def check_modern_received(times):
    early = [t for t in times if t < SEALED_END]
    if early:
        raise Refused(f"aborting: received {len(early)} candle(s) opening before the first USED "
                      f"candle, earliest {min(early).isoformat()}; nothing written")


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _outside_repo(path):
    repo = study_paths.PROJECT_ROOT
    if os.path.abspath(path).startswith(repo + os.sep):
        raise Refused("refused: archive and data directories must be outside the repo")


def fetch_modern(cl, pair, gran, now):
    rows, lo = {}, MODERN_FROM
    while lo < now:
        hi = min(lo + timedelta(days=31), now)
        guard_modern_request(lo)
        st, p = cl.candles(pair, {"granularity": gran, "price": "M",
                                  "from": P.iso(lo), "to": P.iso(hi)})
        if st != 200:
            raise RuntimeError(f"{pair} {gran}: HTTP {st} {p}")
        got = [(P.parse(c["time"]), c) for c in p.get("candles", [])]
        check_modern_received([t for t, _ in got])
        for t, c in got:
            if c.get("complete", True):
                m = c["mid"]
                rows[t] = tuple(float(m[k]) for k in "ohlc")
        lo = hi
    return rows
