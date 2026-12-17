"""
sources.py — where the desks get their figures from.

Three sources (docs/specs/information_desks_design.md §4):
  - the US Treasury's daily rate tables (public CSV, no key);
  - the CFTC's Disaggregated report (twice a week from 2026-12-16), futures only, COMEX gold
    (public dataset 72hh-3qpy, contract code 088691, no key);
  - OANDA candles, through oanda_feed unchanged.

Every failure becomes a SourceError carrying a sentence a person can read;
the runner turns it into that desk's NO DATA row. A reply that arrives but is
not the table is refused the same way, so a desk never gives a lean from
something it could not read.

Only recent data is ever asked for: one year's Treasury table, the CFTC's
last two reports, at most 80 daily candles. No request can reach gold's
sealed 2014–2021 span. Requests carry a generic client name and nothing else.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo
import csv
import io
import json

import requests

import oanda_feed


class SourceError(Exception):
    """A source failed, or its reply could not be read."""


TIMEOUT_S = 20
HEADERS = {"User-Agent": "Mozilla/5.0"}
MAX_DAILY_BARS = 80
PT = ZoneInfo("America/Los_Angeles")

TREASURY_REAL = "daily_treasury_real_yield_curve"
TREASURY_NOMINAL = "daily_treasury_yield_curve"
CFTC_URL = "https://publicreporting.cftc.gov/resource/72hh-3qpy.json"
CFTC_PARAMS = {"cftc_contract_market_code": "088691",
               "$order": "report_date_as_yyyy_mm_dd DESC", "$limit": "6"}
CFTC_FIELDS = ("report_date_as_yyyy_mm_dd", "m_money_positions_long_all",
               "m_money_positions_short_all", "open_interest_all")


def _get(url: str, what: str, params: Optional[dict] = None) -> str:
    """One attempt, 20 seconds. Any failure is a SourceError."""
    try:
        reply = requests.get(url, params=params, timeout=TIMEOUT_S, headers=HEADERS)
    except requests.RequestException as e:
        raise SourceError(f"{what} did not answer: {type(e).__name__}: {e}") from e
    if reply.status_code != 200:
        raise SourceError(f"{what} answered with HTTP {reply.status_code}")
    return reply.text


# ── US Treasury ──────────────────────────────────────────────────────────────

def treasury_url(kind: str, year: int) -> str:
    return ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
            f"daily-treasury-rates.csv/{year}/all?type={kind}"
            f"&field_tdr_date_value={year}&page&_format=csv")


def parse_treasury(text: str, column: str) -> List[Tuple[date, Optional[float]]]:
    """(date, rate) for one column of a Treasury table, newest first. A cell
    that is empty or "N/A" is None: published, but with no figure."""
    problem = "the Treasury reply could not be read"
    reader = csv.DictReader(io.StringIO(text))
    names = reader.fieldnames or []
    if "Date" not in names or column not in names:
        raise SourceError(f"{problem}: no {column!r} column in it")
    rows = []
    for line in reader:
        cell = (line.get(column) or "").strip()
        try:
            day = datetime.strptime((line.get("Date") or "").strip(), "%m/%d/%Y").date()
            value = None if cell in ("", "N/A") else float(cell)
        except ValueError as e:
            raise SourceError(f"{problem}: {e}") from e
        rows.append((day, value))
    rows.sort(key=lambda r: r[0], reverse=True)
    return rows


def treasury_rates(kind: str, column: str, year: int) -> List[Tuple[date, Optional[float]]]:
    return parse_treasury(_get(treasury_url(kind, year), "the US Treasury"), column)


# ── CFTC ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Week:
    report_date: date
    long: int               # managed-money long positions
    short: int              # managed-money short positions
    open_interest: int


def parse_cftc(text: str) -> List[Week]:
    """The reports in a CFTC reply, newest first."""
    problem = "the CFTC reply could not be read"
    try:
        rows = json.loads(text)
    except ValueError as e:
        raise SourceError(f"{problem}: not the expected list") from e
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SourceError(f"{problem}: not the expected list of reports")
    weeks = []
    for row in rows:
        for name in CFTC_FIELDS:
            if name not in row:
                raise SourceError(f"{problem}: a report has no {name}")
        if row.get("futonly_or_combined") != "FutOnly":
            raise SourceError(f"{problem}: a report is not the futures-only version")
        try:
            weeks.append(Week(
                datetime.strptime(str(row["report_date_as_yyyy_mm_dd"])[:10], "%Y-%m-%d").date(),
                int(row["m_money_positions_long_all"]),
                int(row["m_money_positions_short_all"]),
                int(row["open_interest_all"])))
        except ValueError as e:
            raise SourceError(f"{problem}: {e}") from e
    weeks.sort(key=lambda w: w.report_date, reverse=True)
    return weeks


def cftc_gold() -> List[Week]:
    return parse_cftc(_get(CFTC_URL, "the CFTC", params=CFTC_PARAMS))


# ── OANDA, through oanda_feed ────────────────────────────────────────────────

@dataclass(frozen=True)
class Bar:
    closed: date            # the PT date the bar closed: (open time + 24 h) in PT
    high: float
    low: float
    close: float


def daily_bars(pair: str, count: int) -> List[Bar]:
    """Completed daily candles, oldest first. oanda_feed never raises and
    returns nothing on failure; that becomes a SourceError with its reason."""
    if count > MAX_DAILY_BARS:
        raise ValueError(f"at most {MAX_DAILY_BARS} daily bars may be asked for, not {count}")
    df = oanda_feed.get_daily_bars(pair, count=count)
    if df is None:
        raise SourceError(oanda_feed.last_error() or "no reason given")
    bars = []
    for opened, row in df.iterrows():
        closed = (opened.to_pydatetime() + timedelta(hours=24)).astimezone(PT).date()
        bars.append(Bar(closed, float(row["High"]), float(row["Low"]), float(row["Close"])))
    bars.sort(key=lambda b: b.closed)
    return bars


def gold_price_now() -> Optional[float]:
    """Gold's last completed 15-minute close, or None when it cannot be read."""
    try:
        df = oanda_feed.get_m15_bars("XAU_USD", count=2)
        if df is None or len(df) == 0:
            return None
        return float(df["Close"].iloc[-1])
    except Exception:
        return None
