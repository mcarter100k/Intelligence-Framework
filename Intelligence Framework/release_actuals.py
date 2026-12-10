"""
release_actuals.py
──────────────────
The actual figures of covered US releases, fetched from the official source
right after release and retried until they arrive (RAF-1,
docs/specs/release_actuals_spec.md; owner rulings D1-D4 "yes to all four,
build it", Thu 10 Dec 2026). PROTECTED (D4).

Run every minute by scripts/scheduled_release_actuals.sh:
    python3 release_actuals.py due     exit 10 when nothing is due, else 0
    python3 release_actuals.py run --notify-out <file>
        one attempt per due release; log lines on stdout; one line per
        notification to send in <file>. Exit 10 when nothing was due.

Covered (D1): CPI and the jobs report from the BLS public API, the FOMC
rate decision from the Federal Reserve's monetary press feed. Every other
calendar row is recorded NOT COVERED, never left blank (rule 9).

The one correctness rule: a figure is accepted only for the NEW period
(the month before the release month; for the Fed, a statement published at
the release time). Last month's numbers still sitting at the source are
"not out yet" (WAITING), never the actual.

Ledger: release_actuals_log.csv, append-only through ledger_io. One row per
attempt that found nothing (WAITING / SOURCE ERROR), then one row per figure
when it ends (GOT IT / SOURCE GAP / NOT FOUND). calendar.csv is read only;
calendar_fetch.py stays its sole writer.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import Dict, List, Optional, Tuple

from ledger_io import append_row, locked

_HERE = os.path.dirname(os.path.abspath(__file__))
_CALENDAR_FILE = os.path.join(_HERE, "calendar.csv")
LEDGER = "release_actuals_log.csv"          # relative: lands in the cwd
FIELDS = ["fetched_at_utc", "release_time_utc", "release", "event", "period",
          "status", "actual", "forecast", "previous", "surprise", "source",
          "raw_values", "attempt", "latency_s", "note"]

# Attempts after the release time T, in seconds (spec §5): 14 at most.
ATTEMPTS_S = [30, 60, 120, 180, 300, 600, 900, 1800, 3600,
              7200, 10800, 14400, 18000, 21600]
GIVE_UP_S = 21600            # T + 6 h: NOT FOUND
LOOKBACK_S = 86400           # a release older than this is never touched
LATE_S = 3600                # first attempt after T + 1 h: the Mac slept
TIMEOUT_S = 20

BLS_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
FED_FEED = "https://www.federalreserve.gov/feeds/press_monetary.xml"

# Calendar event name -> (release, figure). A name outside this table is
# NOT COVERED (spec §4).
EVENTS = {
    "CPI m/m": ("CPI", "cpi_mm"),
    "CPI y/y": ("CPI", "cpi_yy"),
    "Core CPI m/m": ("CPI", "core_mm"),
    "Core CPI y/y": ("CPI", "core_yy"),
    "Non-Farm Employment Change": ("NFP", "payrolls"),
    "Unemployment Rate": ("NFP", "unemployment"),
    "Average Hourly Earnings m/m": ("NFP", "ahe_mm"),
    "Federal Funds Rate": ("FOMC", "rate"),
}
# figure -> (series, kind). kind: mm = month-on-month %, yy = year-on-year %,
# diff = change in the level (thousands), level = the level in percent.
SERIES = {
    "cpi_mm": ("CUSR0000SA0", "mm"), "cpi_yy": ("CUUR0000SA0", "yy"),
    "core_mm": ("CUSR0000SA0L1E", "mm"), "core_yy": ("CUUR0000SA0L1E", "yy"),
    "payrolls": ("CES0000000001", "diff"),
    "unemployment": ("LNS14000000", "level"),
    "ahe_mm": ("CES0500000003", "mm"),
}
WORDS = {   # plain English for the notification (rule 4)
    "core_mm": "core prices {v} in the month", "core_yy": "core {v} over the year",
    "cpi_mm": "all prices {v} in the month", "cpi_yy": "all {v} over the year",
    "payrolls": "jobs added {v}", "unemployment": "unemployment {v}",
    "ahe_mm": "pay {v} in the month", "rate": "Fed rate {v}",
}
GAP = {"core_mm": "core prices in the month", "core_yy": "core prices over the year",
       "cpi_mm": "all prices in the month", "cpi_yy": "all prices over the year",
       "payrolls": "jobs added", "unemployment": "unemployment",
       "ahe_mm": "pay in the month", "rate": "Fed rate"}
NAMES = {"CPI": "US CPI", "NFP": "US jobs report", "FOMC": "Fed rate decision"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


# ── inputs ───────────────────────────────────────────────────────────────────

def _utc(s: str) -> datetime:
    return datetime.strptime(s.strip(), "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)


def read_calendar(path: Optional[str] = None) -> List[Dict]:
    with open(path or _CALENDAR_FILE, newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f)]


def releases(calendar: List[Dict], now: datetime) -> List[Dict]:
    """Calendar rows whose time has passed within LOOKBACK_S, grouped: one
    entry per covered (release, time), one per uncovered row."""
    out: Dict[Tuple[str, str], Dict] = {}
    for r in calendar:
        try:
            t = _utc(r["time"])
        except (KeyError, ValueError):
            continue
        age = (now - t).total_seconds()
        if age < 0 or age > LOOKBACK_S:
            continue
        name = (r.get("event") or "").strip()
        if name in EVENTS:
            rel, fig = EVENTS[name]
            key = (rel, r["time"].strip())
        else:
            rel, fig = "", ""
            key = ("NOT COVERED:" + name, r["time"].strip())
        e = out.setdefault(key, {"release": rel, "time": r["time"].strip(),
                                 "t": t, "rows": []})
        e["rows"].append({"event": name, "figure": fig,
                          "forecast": (r.get("forecast") or "").strip(),
                          "previous": (r.get("previous") or "").strip(),
                          "currency": (r.get("currency") or "").strip()})
    return sorted(out.values(), key=lambda e: (e["t"], e["release"]))


def read_ledger(path: str = LEDGER) -> List[Dict]:
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _mine(entry: Dict, ledger: List[Dict]) -> List[Dict]:
    return [r for r in ledger if r.get("release_time_utc") == entry["time"]
            and r.get("release") == (entry["release"] or "NOT COVERED")
            and (entry["release"] or r.get("event") == entry["rows"][0]["event"])]


def _state(entry: Dict, ledger: List[Dict]) -> Tuple[bool, int]:
    """(finished, attempts made) for a release, from the ledger alone."""
    mine = _mine(entry, ledger)
    done = any(r.get("status") in ("GOT IT", "NOT FOUND", "SOURCE GAP", "NOT COVERED")
               for r in mine)
    tries = sum(1 for r in mine if r.get("status") in ("WAITING", "SOURCE ERROR"))
    return done, tries


def is_due(entry: Dict, ledger: List[Dict], now: datetime) -> bool:
    done, tries = _state(entry, ledger)
    if done:
        return False
    if not entry["release"]:
        return True                         # record NOT COVERED once
    elapsed = (now - entry["t"]).total_seconds()
    if elapsed >= GIVE_UP_S:
        return True                         # one last try, then NOT FOUND
    slots = [s for s in ATTEMPTS_S if s <= elapsed]
    if not slots:
        return False
    # At most one attempt per slot: due when no attempt was made since the
    # latest slot began (a Mac that slept through five slots tries once).
    since = entry["t"] + timedelta(seconds=slots[-1])
    tried = [_utc(r["fetched_at_utc"][:16]) for r in _mine(entry, ledger)
             if r.get("status") in ("WAITING", "SOURCE ERROR")]
    return not any(x >= since.replace(second=0) for x in tried)


# ── sources (isolated for tests) ─────────────────────────────────────────────

def _post_json(url: str, payload: Dict) -> Dict:
    import requests
    r = requests.post(url, json=payload, timeout=TIMEOUT_S,
                      headers={"User-Agent": "research-client"})
    r.raise_for_status()
    return r.json()


def _get_text(url: str) -> str:
    import requests
    r = requests.get(url, timeout=TIMEOUT_S, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return r.text


class SourceError(Exception):
    pass


def bls_series(series: List[str], year: int) -> Dict[str, Dict[str, str]]:
    """{series: {"YYYY-MM": value}} for year-1 and year. Raises SourceError
    on any failure, including an HTTP 200 whose body says it failed."""
    payload = {"seriesid": series, "startyear": str(year - 2), "endyear": str(year)}
    key = os.environ.get("BLS_API_KEY", "").strip()
    if key:
        payload["registrationkey"] = key
    try:
        d = _post_json(BLS_URL, payload)
    except Exception as e:                       # network, HTTP, JSON
        raise SourceError(f"BLS request failed: {type(e).__name__}: {e}"[:300])
    if not isinstance(d, dict) or d.get("status") != "REQUEST_SUCCEEDED":
        msg = d.get("message") if isinstance(d, dict) else d
        raise SourceError(f"BLS did not succeed: {d.get('status') if isinstance(d, dict) else '?'} {msg}"[:300])
    out: Dict[str, Dict[str, str]] = {}
    for s in (d.get("Results") or {}).get("series") or []:
        vals = {}
        for row in s.get("data") or []:
            p = str(row.get("period", ""))
            if re.fullmatch(r"M(0[1-9]|1[0-2])", p):
                vals[f"{row.get('year')}-{p[1:]}"] = str(row.get("value", "")).strip()
        out[str(s.get("seriesID"))] = vals
    missing = [s for s in series if s not in out]
    if missing:
        raise SourceError(f"BLS answer lacks series {missing}")
    return out


def fed_statement(t: datetime) -> Optional[Tuple[str, str]]:
    """(url, statement text) for an FOMC statement published within 2 h of
    t, or None when the feed has no such item yet. SourceError on failure."""
    try:
        feed = _get_text(FED_FEED)
    except Exception as e:
        raise SourceError(f"Fed feed failed: {type(e).__name__}: {e}"[:300])
    items = re.findall(r"<item>(.*?)</item>", feed, re.S)
    if not items:
        raise SourceError("Fed feed has no items")
    for it in items:
        title = re.search(r"<title>(.*?)</title>", it, re.S)
        link = re.search(r"<link>(?:<!\[CDATA\[)?\s*(.*?)\s*(?:\]\]>)?</link>", it, re.S)
        pub = re.search(r"<pubDate>(?:<!\[CDATA\[)?\s*(.*?)\s*(?:\]\]>)?</pubDate>", it, re.S)
        if not (title and link and pub) or "FOMC statement" not in title.group(1):
            continue
        try:
            when = datetime.strptime(pub.group(1).strip(), "%a, %d %b %Y %H:%M:%S %Z")
        except ValueError:
            continue
        if abs((when.replace(tzinfo=timezone.utc) - t).total_seconds()) > 7200:
            continue
        try:
            page = _get_text(link.group(1).strip())
        except Exception as e:
            raise SourceError(f"Fed statement page failed: {type(e).__name__}: {e}"[:300])
        text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))
        return link.group(1).strip(), text
    return None


# ── figures ──────────────────────────────────────────────────────────────────

def _d(s: str) -> Optional[Decimal]:
    try:
        return Decimal(s)
    except (InvalidOperation, TypeError):
        return None


def _pct(a: Decimal, b: Decimal) -> Decimal:
    return ((a / b - 1) * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def _shift(period: str, months: int) -> str:
    y, m = (int(x) for x in period.split("-"))
    k = y * 12 + (m - 1) + months
    return f"{k // 12:04d}-{k % 12 + 1:02d}"


def expected_period(t: datetime) -> str:
    """The month before the release month: November's CPI comes out in
    December."""
    return _shift(f"{t.year:04d}-{t.month:02d}", -1)


def bls_figure(fig: str, vals: Dict[str, str], period: str) -> Tuple[str, str, str]:
    """(status, actual, raw) for one figure. status GOT IT or SOURCE GAP."""
    _, kind = SERIES[fig]
    cur = _d(vals.get(period, ""))
    if cur is None:
        return "SOURCE GAP", "", f"{period}={vals.get(period, 'missing')}"
    if kind == "level":
        return "GOT IT", f"{cur.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}%", f"{period}={cur}"
    base_p = _shift(period, -12 if kind == "yy" else -1)
    base = _d(vals.get(base_p, ""))
    raw = f"{period}={cur}; {base_p}={vals.get(base_p, 'missing')}"
    if base is None or base == 0:
        return "SOURCE GAP", "", raw
    if kind == "diff":
        return "GOT IT", f"{int((cur - base).to_integral_value(rounding=ROUND_HALF_UP))}K", raw
    return "GOT IT", f"{_pct(cur, base)}%", raw


def _frac(s: str) -> Decimal:
    """'4-1/4' -> 4.25, '4' -> 4."""
    m = re.fullmatch(r"(\d+)(?:-(\d)/(\d))?", s)
    whole = Decimal(m.group(1))
    if m.group(2):
        whole += Decimal(m.group(2)) / Decimal(m.group(3))
    return whole


def fed_figure(text: str) -> Optional[Tuple[str, str]]:
    """(actual upper bound like '4.25%', a plain description) from the
    statement, or None when the sentence is not found."""
    m = re.search(r"(raise|lower|maintain)\w* the target range for the federal "
                  r"funds rate (?:by [^.]*? )?(?:at|to) (\d+(?:-\d/\d)?) to "
                  r"(\d+(?:-\d/\d)?) percent", text)
    if not m:
        return None
    verb = {"raise": "raised", "lower": "cut", "maintain": "held"}[m.group(1)]
    lo, hi = _frac(m.group(2)), _frac(m.group(3))
    vote = re.search(r"by a (\d+)-(\d+) vote", text)
    desc = f"{verb} to {lo:.2f}-{hi:.2f}%" + (f", vote {vote.group(1)}-{vote.group(2)}" if vote else "")
    return f"{hi:.2f}%", desc


def surprise(actual: str, forecast: str) -> str:
    a, f = _d(actual.rstrip("%K")), _d(forecast.rstrip("%K"))
    if a is None or f is None or actual[-1:] != forecast[-1:]:
        return ""
    return str(a - f)


# ── one attempt ──────────────────────────────────────────────────────────────

def _row(entry, now, status, attempt, **kw) -> Dict:
    r = {k: "" for k in FIELDS}
    r.update({"fetched_at_utc": now.strftime("%Y-%m-%d %H:%M:%S"),
              "release_time_utc": entry["time"],
              "release": entry["release"] or "NOT COVERED", "status": status,
              "attempt": str(attempt),
              "latency_s": str(int((now - entry["t"]).total_seconds()))})
    r.update({k: v for k, v in kw.items() if k in r})
    return r


def fetch(entry: Dict) -> Tuple[str, Dict[str, Tuple[str, str, str]], str, str]:
    """('GOT IT'|'WAITING', {figure: (status, actual, raw)}, source, note).
    Raises SourceError."""
    figs = [r["figure"] for r in entry["rows"]]
    if entry["release"] == "FOMC":
        got = fed_statement(entry["t"])
        if got is None:
            return "WAITING", {}, FED_FEED, "no FOMC statement in the feed within 2 h of the release time"
        url, text = got
        fig = fed_figure(text)
        if fig is None:
            raise SourceError(f"statement found ({url}) but the target-range sentence was not")
        return "GOT IT", {"rate": ("GOT IT", fig[0], fig[1])}, url, ""
    period = expected_period(entry["t"])
    series = sorted({SERIES[f][0] for f in figs})
    vals = bls_series(series, entry["t"].year)
    if any(period not in vals[s] for s in series):
        latest = max((p for s in series for p in vals[s]), default="none")
        return "WAITING", {}, "BLS API", f"waiting for {period}; latest at source {latest}"
    return "GOT IT", {f: bls_figure(f, vals[SERIES[f][0]], period) for f in figs}, "BLS API", ""


def _signed(v: str) -> str:
    return v if v.startswith("-") or not v or v[0] not in "0123456789" else "+" + v


def message(entry: Dict, results: Dict[str, Tuple[str, str, str]], late: bool) -> str:
    """The one plain-English notification for a finished release."""
    import display_time
    when = display_time.to_display(entry["t"], style="time")
    if not results:
        return (f"{NAMES[entry['release']]} numbers NOT FOUND 6 hours after the {when} "
                f"release: the official source never showed the new figures. See the log.")
    title = NAMES[entry["release"]]
    if entry["release"] != "FOMC":
        y, m = (int(x) for x in expected_period(entry["t"]).split("-"))
        title += f" ({MONTHS[m - 1]})"
    parts, verdicts = [], []
    for r in entry["rows"]:
        st, actual, raw = results.get(r["figure"], ("SOURCE GAP", "", ""))
        if st != "GOT IT":
            parts.append(f"{GAP[r['figure']]}: not published at the source")
            continue
        shown = actual if r["figure"] in ("unemployment", "rate") else _signed(actual)
        s = surprise(actual, r["forecast"])
        if s == "":
            fc = "no forecast"
        else:
            word = "as expected" if Decimal(s) == 0 else ("above forecast" if Decimal(s) > 0 else "below forecast")
            verdicts.append(word)
            fc = ("as forecast" if Decimal(s) == 0
                  else f"forecast {r['forecast']}, {'higher' if Decimal(s) > 0 else 'lower'}")
        text = WORDS[r["figure"]].format(v=shown)
        if r["figure"] == "rate":
            text = f"Fed {raw}"
        parts.append(f"{text} ({fc})")
    head = ("as expected" if verdicts and all(v == "as expected" for v in verdicts)
            else "not as expected" if verdicts else "no forecast to compare")
    body = "; ".join(parts)
    msg = f"{title}: {head}. " + body[:1].upper() + body[1:] + "."
    return ("LATE · " + msg) if late else msg


def attempt(entry: Dict, ledger: List[Dict], now: datetime,
            path: str = LEDGER) -> Tuple[List[str], List[str]]:
    """One attempt for one due release: append its rows, return (log lines,
    notifications)."""
    _, tries = _state(entry, ledger)
    n = tries + 1
    logs: List[str] = []
    stamp = f"{entry['release'] or 'NOT COVERED'} {entry['time']} UTC"
    if not entry["release"]:
        for r in entry["rows"]:
            append_row(path, FIELDS, _row(entry, now, "NOT COVERED", n, event=r["event"],
                                          actual="not covered", forecast=r["forecast"],
                                          previous=r["previous"],
                                          note=f"{r['currency']} event outside RAF-1 v1"))
        return [f"NOT COVERED {entry['rows'][0]['event']} ({stamp})"], []
    elapsed = (now - entry["t"]).total_seconds()
    late = tries == 0 and elapsed > LATE_S
    try:
        status, results, source, note = fetch(entry)
    except SourceError as e:
        status, results, source, note = "SOURCE ERROR", {}, "", str(e)
    if status == "GOT IT":
        for r in entry["rows"]:
            st, actual, raw = results.get(r["figure"], ("SOURCE GAP", "", "figure not returned"))
            append_row(path, FIELDS, _row(
                entry, now, st, n, event=r["event"],
                period=("" if entry["release"] == "FOMC" else expected_period(entry["t"])),
                actual=actual, forecast=r["forecast"], previous=r["previous"],
                surprise=surprise(actual, r["forecast"]) if st == "GOT IT" else "",
                source=source, raw_values=raw))
        logs.append(f"GOT IT {stamp} on attempt {n}, {int(elapsed)} s after release")
        return logs, [message(entry, results, late)]
    if elapsed >= GIVE_UP_S:
        for r in entry["rows"]:
            append_row(path, FIELDS, _row(entry, now, "NOT FOUND", n, event=r["event"],
                                          forecast=r["forecast"], previous=r["previous"],
                                          source=source, note=note))
        logs.append(f"NOT FOUND {stamp} after attempt {n}: {note}")
        return logs, [message(entry, {}, late)]
    append_row(path, FIELDS, _row(entry, now, status, n, source=source, note=note))
    logs.append(f"{status} {stamp} attempt {n}: {note}")
    return logs, []


def run(now: Optional[datetime] = None, calendar_path: Optional[str] = None,
        path: str = LEDGER, dry: bool = False) -> Tuple[List[str], List[str], bool]:
    """(log lines, notifications, anything due). dry: only decide."""
    now = now or datetime.now(timezone.utc)
    with locked(path):
        ledger = read_ledger(path)
        due = [e for e in releases(read_calendar(calendar_path), now)
               if is_due(e, ledger, now)]
        if dry or not due:
            return [], [], bool(due)
        logs, notes = [], []
        for e in due:
            try:
                lg, nt = attempt(e, ledger, now, path)
            except Exception as ex:          # one bad release never stops the rest
                lg, nt = [f"ERROR {e['release']} {e['time']}: {type(ex).__name__}: {ex}"], []
            logs += lg
            notes += nt
        return logs, notes, True


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Fetch actual figures of covered US releases")
    p.add_argument("cmd", choices=["due", "run"])
    p.add_argument("--notify-out", default="")
    p.add_argument("--calendar", default="")
    a = p.parse_args(argv)
    try:
        logs, notes, due = run(calendar_path=a.calendar or None, dry=(a.cmd == "due"))
    except OSError as e:
        print(f"RELEASE ACTUALS FAILED: calendar not readable ({e})")
        return 2
    if not due:
        return 10
    for line in logs:
        print(line)
    if a.cmd == "run" and a.notify_out:
        with open(a.notify_out, "w", encoding="utf-8") as f:
            for n in notes:
                f.write(n.replace("\n", " ") + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
