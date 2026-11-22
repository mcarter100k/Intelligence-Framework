"""
week_ahead.py — the Sunday week-ahead data file for the gold page.

Every Sunday the owner plans the coming gold week. The calendar job runs at
Sunday 12:00 PM PT and gold opens at 3:00 PM PT (OANDA's first Sunday bar,
6:00 PM New York); this runs between them and
writes ONE JSON file that a web page renders. It recommends nothing. Every
figure carries its source (the US market holiday table cites the NYSE and
SIFMA calendars per row; gold's own holiday hours are said as not verified), and anything unknown is said as unknown, never a
zero (AGENTS.md rule 9).

    python3 scripts/week_ahead.py --out PATH [--now ISO8601] [--calendar PATH]

Read-only: it fetches OANDA bars (through oanda_feed), reads calendar.csv
and two report files, and writes only PATH, atomically (a temp file in the
same folder, then a rename), so a failure never leaves a half file. It
imports the protected gold_levels, gold_briefing, news_gate, regime_detection
and display_time modules read-only and changes none of them.

Exit codes:
    0  written to PATH
    2  an input failed (bars, calendar, reaction table, --now): the plain
       reason is on stdout and PATH is untouched
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import statistics
import sys
import tempfile
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import gold_briefing as B          # noqa: E402  (read-only reuse: label, cut points, stale limit)
import gold_levels as G            # noqa: E402
from display_time import to_display  # noqa: E402
from news_gate import covered_through  # noqa: E402

PT = ZoneInfo("America/Los_Angeles")
NY = ZoneInfo("America/New_York")
UTC = timezone.utc
INSTRUMENT = "XAU_USD"
CALENDAR = "calendar.csv"                  # relative, as gold_briefing reads it
MAX_PER_SIDE = 6
TREND_SESSIONS = 65                        # first_pullback_study_spec.md §4.3
REACTIONS_FILE = os.path.join("docs", "reports", "gold_spec_remediation_2026-11-16.md")
REACTIONS_SOURCE = (f"{REACTIONS_FILE} Appendix B (verbatim output of "
                    f"studies/gold_2026_release_reactions.py)")
LEARNING = "2026 learning data, not evidence"

# Calendar titles (ForexFactory, as calendar_fetch stores them) that are the
# releases measured in 2026. A title not listed is "other": not measured.
REACTION_KINDS = {
    "FOMC": ("Federal Funds Rate", "FOMC Statement", "FOMC Press Conference",
             "FOMC Economic Projections"),
    "CPI": ("CPI m/m", "CPI y/y", "Core CPI m/m", "Core CPI y/y"),
    "NFP": ("Non-Farm Employment Change", "Unemployment Rate", "Average Hourly Earnings m/m"),
}
RELEASE_NAMES = {"FOMC": "a Fed rate decision", "CPI": "a CPI report", "NFP": "a jobs report"}

# The clock: (UTC start hour, UTC end hour or None, text, source). Hours are
# the gold session study's fixed UTC hours, rendered in PT for the coming week
# (the study's table is on the winter clock).
SESSION_REPORT = "studies/gold_session_report.md"
CLOCK_UTC = (
    (12, 16, "carries a median 67% of the day's range (2021–2026, descriptive)", SESSION_REPORT),
    (13, 14, "the single busiest hour, moving about 2.8 times the quietest hour "
             "(2021–2026, descriptive)", SESSION_REPORT),
    (1, 2, "a clear second bump in movement as Asia opens (2021–2026, descriptive)", SESSION_REPORT),
    (21, 22, "one of the two quietest hours (2021–2026, descriptive)", SESSION_REPORT),
    (4, 5, "one of the two quietest hours (2021–2026, descriptive)", SESSION_REPORT),
)
BREAK_TEXT = ("gold's daily break: no prices. The spread on the last bar before it "
              "is wider than mid-session (median $0.66 against $0.46; 1 bar in 10 "
              "above $1.54; Sep 14 – Nov 13 2026)")
BREAK_SOURCE = ("validation_log.md 2026-11-16 GOLD SPEC REMEDIATION "
                "(studies/gold_spread_windows.py)")

# US market holidays and early closes. Every row is from a cited calendar,
# read on Sat 21 Nov 2026, never from memory. Columns: date, name, NYSE stocks,
# SIFMA bonds, sources. A market value is "closed", a New York close time
# (early close), None (normal hours) or "unpublished" (the calendar has no
# entry yet: said as not verified, never as open). Gold's own holiday hours
# are not verified: no 2026 OANDA notice was found, and CME's site refused
# automated reading (21 Nov 2026), so every row says so.
NYSE_URL = "https://www.nyse.com/markets/hours-calendars"
SIFMA_URL = "https://www.sifma.org/resources/guides-playbooks/holiday-schedule"
SIFMA_TG_URL = ("https://www.sifma.org/news/press-releases/sifma-fixed-income-market-close-"
                "recommendations-in-the-u-s-the-u-k-and-japan-for-thanksgiving-day-2026")
HOLIDAYS = (
    (date(2026, 11, 26), "Thanksgiving (US)", "closed", "closed", (NYSE_URL, SIFMA_URL, SIFMA_TG_URL)),
    (date(2026, 11, 27), "Day after Thanksgiving (US early close)", time(13), time(14),
     (NYSE_URL, SIFMA_URL, SIFMA_TG_URL)),
    (date(2026, 12, 24), "Christmas Eve (US early close)", time(13), time(14), (NYSE_URL, SIFMA_URL)),
    (date(2026, 12, 25), "Christmas Day (US)", "closed", "closed", (NYSE_URL, SIFMA_URL)),
    (date(2026, 12, 31), "New Year's Eve (US bond market early close)", None, time(14),
     (NYSE_URL, SIFMA_URL)),
    (date(2027, 1, 1), "New Year's Day (US)", "closed", "closed", (NYSE_URL, SIFMA_URL)),
    (date(2027, 1, 18), "Martin Luther King Jr. Day (US)", "closed", "unpublished",
     (NYSE_URL, SIFMA_URL)),
)
HOLIDAYS_COVER = (date(2026, 11, 16), date(2027, 1, 29))   # Mon to Fri the table answers for
SIFMA_THROUGH = date(2027, 1, 1)    # SIFMA's last published US entry (its 2027 list is partial)
GOLD_HOURS_UNVERIFIED = "not verified for OANDA gold — check before trading"

EVIDENCE = (
    ("Gold's 4–8 AM PT hours carry a median 67% of the day's whole range, far "
     "beyond what chance gives (2021–2026). Movement is likely then; which way "
     "is not known.", "TESTED descriptive",
     "studies/gold_session_report.md; docs/reports/timing_claims_sweep.md"),
    ("Trading the 4–7 AM PT move's direction, or against it, to 1:00 PM PT lost "
     "after costs in both versions (1,718 days each, 2006–2013).", "REFUTED",
     "foundation/research_findings.md R49"),
    ("\"By 7 AM PT the day's high is already in\" (67% of days) is what chance "
     "alone produces. The low by 7 AM PT (73%) is above chance, but a rising "
     "market may explain it.", "UNINFORMATIVE",
     "docs/reports/timing_claims_sweep.md (owner rulings R2, A3)"),
    ("A wick through a gold daily swing is usually not a break: about 2 in 3 "
     "came back inside in 2021–2026. A daily close beyond still came back "
     "inside about 4 times in 10.", "TESTED descriptive",
     "foundation/research_findings.md R45"),
    ("Gold moves about 1.4–1.6% of its price on a typical day, and 2026 is the "
     "wildest year in either era studied. Size distances in average daily "
     "ranges, not fixed dollars.", "TESTED descriptive",
     "foundation/research_findings.md R47"),
    ("Most first pullbacks reach 38.2%; 61.8% is a coin flip; about 1 move in 5 "
     "is wholly given back within 10 sessions. Reaching a level is not holding "
     "it.", "TESTED descriptive", "foundation/research_findings.md R48"),
    ("Fading a level as price touches it showed no edge (win 50%, median loss "
     "of the full stop, GBP pairs). Most big turns still happened at a level "
     "already on the chart, so levels serve stops, targets and context.",
     "REFUTED", "foundation/research_findings.md R14, R15"),
    ("Waiting for a 30-, 15- or 5-minute break did not beat entering on the "
     "4-hour chart in any cell (2021–2026), and most 5-minute stops sat under "
     "the minimum stop.", "TESTED descriptive",
     "foundation/research_findings.md R50"),
    ("Candlestick and chart patterns (pin bars, engulfing, double tops and "
     "bottoms, head and shoulders, trendlines) have never been tested on gold, "
     "and gold's 2006–2013 history is too short to see an edge of plausible "
     "size in any of them: on the screen's reading, nothing survives.",
     "UNTESTED", "docs/reports/gold_program_screen.md §3"),
)


class InputError(Exception):
    """An input failed; the message is the plain reason."""


# ── small helpers ────────────────────────────────────────────────────────────

def r2(x):
    return None if x is None else round(float(x), 2)


def session_close(t):
    """When the daily bar opened at t closed: 5:00 PM New York the next day."""
    d = t.astimezone(NY).date() + timedelta(days=1)
    return datetime.combine(d, time(17), NY)


def hour_label(dt):
    """'4 AM' from display_time's '4:00 AM PT' (minutes kept if not :00)."""
    m = re.match(r"(\d+):(\d\d) (AM|PM) (\S+)$", to_display(dt, "time"))
    if not m:
        return None, None, None
    h, mm, ap, zone = m.groups()
    return (h if mm == "00" else f"{h}:{mm}"), ap, zone


def window_label(start, end=None):
    a, ap1, zone = hour_label(start)
    if end is None:
        return f"{a} {ap1} {zone}"
    b, ap2, _ = hour_label(end)
    return f"{a}–{b} {ap1} {zone}" if ap1 == ap2 else f"{a} {ap1}–{b} {ap2} {zone}"


def coming_monday(now):
    """The first Monday after today's Pacific date."""
    d = now.astimezone(PT).date()
    return d + timedelta(days=(7 - d.weekday()) % 7 or 7)


def week_open(monday):
    """Gold reopens 6:00 PM New York (3:00 PM PT) on the Sunday before `monday`:
    OANDA's first Sunday hourly bar starts then (Sun 15 Nov 2026: 3:00 PM PT),
    an hour after FX's 5:00 PM New York open."""
    return datetime.combine(monday - timedelta(days=1), time(18), NY).astimezone(UTC)


def levels_moment(now, monday):
    """The hour the levels are read for. Inside the weekend close (Friday 5 PM
    to Sunday 6 PM New York) no bar can form before the open, so the levels in
    force at the coming week's open are read: at a Sunday hour,
    gold_levels.trading_week still names the week just ended, which would
    make "the prior week" the one before it. Otherwise: now."""
    opens = week_open(monday)
    closed = datetime.combine(monday - timedelta(days=3), time(17), NY).astimezone(UTC)
    return (opens, True) if closed <= now < opens else (now, False)


# ── inputs ───────────────────────────────────────────────────────────────────

def _series(df):
    s = G.series(df)
    s["O"] = [float(v) for v in df["Open"]]
    return s


def fetch_bars():
    """Real OANDA bars, as gold_briefing fetches them (read-only)."""
    import oanda_feed as F
    got = {}
    for key, fn, count in (("D", F.get_daily_bars, 520), ("H4", F.get_h4_bars, 500),
                           ("H1", F.get_hourly_bars, 1000), ("M15", F.get_m15_bars, 4)):
        df = fn(INSTRUMENT, count=count)
        if df is None or len(df) == 0:
            raise InputError(f"no {key} bars for gold ({F.last_error() or 'no reason given'})")
        got[key] = _series(df)
    return got


def read_calendar(path):
    try:
        with open(path, newline="") as f:
            rows = []
            for r in csv.DictReader(f):
                rows.append({"t": datetime.strptime(r["time"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC),
                             "currency": r["currency"], "event": r["event"], "impact": r["impact"],
                             "forecast": r.get("forecast") or "", "previous": r.get("previous") or ""})
    except (OSError, KeyError, ValueError, TypeError) as exc:
        raise InputError(f"the news calendar {path} could not be read ({type(exc).__name__})")
    if not rows:
        raise InputError(f"the news calendar {path} is empty")
    return rows


_ROW = re.compile(r"^\| (\d{4}-\d\d-\d\d) (FOMC|CPI|NFP) \| ([\d.]+) \| ([+-][\d.]+) \| "
                  r"[+-][\d.]+ \| (kept|reversed) \|", re.M)
_SUM = re.compile(r"^- (FOMC|CPI|NFP): N (\d+); 30-min direction kept to the next close (\d+)$", re.M)


def read_reactions(path=None):
    """{kind: {"n", "kept", "median_move", "median_pct", "smallest", "largest"}}
    from the verbatim table, cross-checked against its own summary lines."""
    path = path or os.path.join(ROOT, REACTIONS_FILE)
    try:
        with open(path) as f:
            text = f.read()
    except OSError as exc:
        raise InputError(f"the 2026 release reaction table could not be read ({type(exc).__name__})")
    part = text.split("## Appendix B", 1)
    if len(part) < 2:
        raise InputError("the 2026 release reaction table (Appendix B) is missing")
    body = part[1].split("\n## ", 1)[0]
    out = {}
    for kind in REACTION_KINDS:
        rows = [(float(p0), float(c30), kept == "kept")
                for _, k, p0, c30, kept in _ROW.findall(body) if k == kind]
        moves = [abs(c) for _, c, _ in rows]
        out[kind] = {"n": len(rows), "kept": sum(k for *_, k in rows),
                     "median_move": statistics.median(moves) if rows else None,
                     "median_pct": statistics.median(abs(c) / p * 100 for p, c, _ in rows) if rows else None,
                     "smallest": min(moves) if rows else None, "largest": max(moves) if rows else None}
    summary = {k: (int(n), int(kept)) for k, n, kept in _SUM.findall(body)}
    for kind, v in out.items():
        if v["n"] == 0 or summary.get(kind) != (v["n"], v["kept"]):
            raise InputError(f"the 2026 {kind} reaction rows do not match their own summary line")
    return out


# ── sections ─────────────────────────────────────────────────────────────────

def price_section(m15, now):
    price, end = m15["C"][-1], m15["t"][-1] + timedelta(minutes=15)
    age = int((now - end).total_seconds() // 60)
    stale = age > B.STALE_MIN
    out = {"value": r2(price), "as_of_pt": to_display(end),
           "source": "OANDA XAU_USD latest complete 15-minute bar close",
           "stale": stale, "age_minutes": age, "note": ""}
    if stale:
        d, rem = divmod(age, 1440)
        old = (f"{d}d {rem // 60}h" if d else f"{rem // 60}h {rem % 60:02d}m")
        out["note"] = (f"This price is {old} old: gold is not trading now or the feed is "
                       f"behind. Every distance here is measured from it.")
    return price, out


def volatility_section(d1, atr, kd):
    pct = atr / d1["C"][kd - 1] * 100
    lo, hi = B.TERCILE_CUTS
    third = "low" if pct < lo else ("middle" if pct <= hi else "high")
    return {"atr_daily": r2(atr), "atr_pct_of_price": round(pct, 3), "tercile": third,
            "cuts_pct": [lo, hi],
            "source": "gold_levels simple 14-session ATR; R50 cut points"}


def trend_section(d1, kd):
    last, base = kd - 1, kd - 1 - TREND_SESSIONS
    out = {"definition": "first_pullback_study_spec.md §4.3", "status": "untested on gold"}
    if base < 0:
        out.update(direction="unknown", change=None, last_close=None, last_session_pt=None,
                   base_close=None, base_session_pt=None,
                   note=f"Not enough daily history: the 13-week direction needs {TREND_SESSIONS + 1} "
                        f"completed sessions.")
        return out
    ch = d1["C"][last] - d1["C"][base]
    out.update(direction="up" if ch > 0 else ("down" if ch < 0 else "flat"), change=r2(ch),
               last_close=r2(d1["C"][last]), last_session_pt=to_display(session_close(d1["t"][last]), "day_date"),
               base_close=r2(d1["C"][base]), base_session_pt=to_display(session_close(d1["t"][base]), "day_date"),
               note=("The close of the last completed session minus the close 65 sessions before "
                     "it. Session times are when each session closed."))
    return out


def last_week_section(bars, monday, now, atr):
    d1, h1 = bars["D"], bars["H1"]
    mon = monday - timedelta(days=7)
    key = mon.isocalendar()[:2]
    idx = [i for i, t in enumerate(d1["t"]) if G.trading_week(t) == key]
    complete = now >= datetime.combine(mon + timedelta(days=4), time(17), NY)
    out = {"week_of": f"Mon {mon:%d %b %Y}", "complete": complete, "sessions": len(idx)}
    if not idx:
        out.update(open=None, high=None, high_at_pt=None, low=None, low_at_pt=None, close=None,
                   range=None, range_atr=None,
                   note="No completed daily bar from that week is in the feed, so it is unknown.")
        return out
    hi = max(d1["H"][i] for i in idx)
    lo = min(d1["L"][i] for i in idx)
    done = session_close(d1["t"][idx[-1]])     # hours of completed sessions only, as the daily bars
    hours = [j for j, t in enumerate(h1["t"]) if G.trading_week(t) == key and t < done]

    def at(values, pick, target):
        if not hours:
            return None
        j = pick(hours, key=lambda k: values[k])
        return to_display(h1["t"][j], "day_date") if abs(values[j] - target) < 0.01 else None
    out.update(open=r2(d1["O"][idx[0]]) if "O" in d1 else None,
               high=r2(hi), high_at_pt=at(h1["H"], max, hi),
               low=r2(lo), low_at_pt=at(h1["L"], min, lo),
               close=r2(d1["C"][idx[-1]]), range=r2(hi - lo), range_atr=r2((hi - lo) / atr))
    notes = []
    if not complete:
        notes.append(f"That week is not over: {len(idx)} completed session"
                     f"{'s' if len(idx) != 1 else ''} so far; the close is the latest completed session's.")
    if out["high_at_pt"] is None or out["low_at_pt"] is None:
        notes.append("The hour of a high or low the hourly bars do not show is unknown.")
    notes.append("Times are the start of the hour that made the high or low; the range is "
                 "also given in today's average daily ranges.")
    out["note"] = " ".join(notes)
    return out


def joined(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def levels_section(bars, levels, price, atr):
    merged = {}
    for kind, lid, p in levels:                 # one row per price; its kinds joined
        v = merged.setdefault(round(p, 2), {"price": p, "kinds": [], "origins": []})
        v["kinds"].append(B.label(kind, lid))
        v["origins"].append(B.origin(kind, lid, bars))
    out = []
    for side, keep in (("above", lambda p: p > price), ("below", lambda p: p < price)):
        rows = sorted((v for v in merged.values() if keep(v["price"])),
                      key=lambda v: abs(v["price"] - price))[:MAX_PER_SIDE]
        for v in rows:
            dist = abs(v["price"] - price)
            out.append({"price": r2(v["price"]), "kind_plain": joined(v["kinds"]),
                        "origin": "; ".join(v["origins"]), "side": side,
                        "distance": r2(dist), "distance_atr": r2(dist / atr),
                        "visits": None, "held": None})
    return out


def reaction_for(kind, reactions):
    if kind == "other":
        return {"kind": "other", "text": "Not measured for gold.", "n": None,
                "source": "none: no gold measurement exists for this release"}
    v = reactions[kind]
    return {"kind": kind, "n": v["n"], "source": REACTIONS_SOURCE,
            "text": (f"In 2026 the first 30 minutes after {RELEASE_NAMES[kind]} moved gold a median "
                     f"${v['median_move']:.2f} ({v['median_pct']:.2f}% of price; smallest "
                     f"${v['smallest']:.2f}, largest ${v['largest']:.2f}), and that 30-minute "
                     f"direction matched the next session's close in {v['kept']} of {v['n']} "
                     f"releases. {LEARNING}; which way it goes is not known in advance.")}


def kind_of(title):
    for kind, titles in REACTION_KINDS.items():
        if title.strip() in titles:
            return kind
    return "other"


def calendar_section(rows, monday, reactions):
    times = [r["t"] for r in rows]
    oldest_et = min(times).astimezone(NY).date()
    sunday = oldest_et - timedelta(days=(oldest_et.weekday() + 1) % 7)
    start = datetime.combine(sunday, time(0), NY)
    end = covered_through(max(times).replace(tzinfo=None)).replace(tzinfo=UTC)
    w_start = datetime.combine(monday, time(0), PT)
    w_end = datetime.combine(monday + timedelta(days=5), time(0), PT)
    covers = start <= w_start and end >= w_end - timedelta(seconds=1)
    out = {"covers_from_pt": to_display(start, "day_date"), "covers_to_pt": to_display(end, "day_date"),
           "covers_week": covers, "events": []}
    if not covers:
        out["note"] = (f"The stored calendar covers {out['covers_from_pt']} to {out['covers_to_pt']}, "
                       f"not the week of Mon {monday:%d %b}: its releases are not known yet. Next "
                       f"week's calendar is fetched Sunday 12:00 PM PT.")
        return out
    usd = sorted((r for r in rows if r["currency"] == "USD" and r["impact"] == "High"
                  and w_start <= r["t"] < w_end), key=lambda r: r["t"])
    for r in usd:
        out["events"].append({"time_pt": to_display(r["t"], "day_date"),
                              "day": f"{r['t'].astimezone(PT):%a}", "currency": "USD",
                              "event": r["event"], "impact": "High", "forecast": r["forecast"],
                              "previous": r["previous"], "gold_reaction": reaction_for(kind_of(r["event"]), reactions)})
    shown = ("High-impact US releases only, Monday to Friday; GBP, AUD and JPY releases in "
             "the stored calendar are left out.")
    out["note"] = shown if usd else (shown + " The stored calendar has none for this week.")
    return out


def clock_section(monday):
    base = datetime.combine(monday, time(0), UTC)
    out = []
    for h0, h1, text, src in CLOCK_UTC:
        out.append({"window_pt": window_label(base + timedelta(hours=h0), base + timedelta(hours=h1)),
                    "text": text, "source": src})
    b0 = datetime.combine(monday, time(17), NY)
    out.append({"window_pt": window_label(b0, b0 + timedelta(hours=1)), "text": BREAK_TEXT,
                "source": BREAK_SOURCE})
    return out


def _market_sentence(who, status, day):
    if status == "closed":
        return f"{who} closed all day."
    if status is None:
        return f"{who} open at normal hours."
    if status == "unpublished":
        return f"{who} not verified (no recommendation for this day is published yet)."
    return f"{who} closing early at {to_display(datetime.combine(day, status, NY), 'time')}."


def holidays_section(monday):
    """(rows, note) for the Mon–Fri week starting `monday`. A week the table
    does not answer for is said as unknown, never as a week with no holiday."""
    friday = monday + timedelta(days=4)
    rows = []
    for day, name, stocks, bonds, sources in HOLIDAYS:
        if not monday <= day <= friday:
            continue
        markets = " ".join((_market_sentence("US stock markets (NYSE):", stocks, day),
                            _market_sentence("US bond market (SIFMA recommendation):", bonds, day)))
        moved = ("US releases normally due on a closed day are moved, often earlier in the week"
                 if "closed" in (stocks, bonds) else "US releases can still come out on an early-close day")
        rows.append({"date": day.isoformat(), "day": f"{day:%a}", "name": name, "markets": markets,
                     "gold_hours": GOLD_HOURS_UNVERIFIED,
                     "releases_note": f"{moved}; the live calendar shows the actual times.",
                     "source": "; ".join(sources) + " (read 21 Nov 2026)"})
    lo, hi = HOLIDAYS_COVER
    if monday < lo or friday > hi:
        note = (f"The holiday table covers Mon {lo:%d %b %Y} to Fri {hi:%d %b %Y}, not this whole "
                f"week: this week's US market holidays are not known. Check the NYSE and SIFMA "
                f"calendars.")
    elif rows:
        note = ("US stock and bond market holidays and early closes this week, from the NYSE and "
                "SIFMA calendars. Gold's own holiday hours are not verified.")
    elif friday > SIFMA_THROUGH:
        note = "No US stock market holidays this week (NYSE)."
    else:
        note = "No US market holidays this week."
    if friday > SIFMA_THROUGH and not (monday < lo or friday > hi):
        note += (f" The US bond market's recommendations after {SIFMA_THROUGH:%a %d %b %Y} are not "
                 f"published yet, so the bond market is not verified for this week.")
    return rows, note


def evidence_section(reactions):
    out = [{"claim": c, "status": s, "source": src} for c, s, src in EVIDENCE]
    n = sum(v["n"] for v in reactions.values())
    kept = sum(v["kept"] for v in reactions.values())
    out.append({"claim": (f"In 2026 the first 30-minute move after a Fed decision, CPI or jobs report "
                          f"matched the next session's close {kept} of {n} times. That is learning "
                          f"data; following the move after a release has not been tested on gold "
                          f"(the continuation spec was shelved)."),
                "status": "UNTESTED",
                "source": f"{REACTIONS_SOURCE}; validation_log.md 2026-11-17 round-4 ruling C1"})
    return out


# ── build ────────────────────────────────────────────────────────────────────

def build(now, bars, cal_rows, reactions):
    monday = coming_monday(now)
    asof, weekend = levels_moment(now, monday)
    row = G.levels_now(bars, asof)
    if row is None:
        raise InputError("not enough daily history for the levels (needs 15 completed sessions)")
    atr, lv = row
    kd = G.session_index(bars["D"]["t"], asof.replace(minute=0, second=0, microsecond=0))
    price, price_out = price_section(bars["M15"], now)
    data = {
        "schema": 1,
        "generated_at_pt": to_display(now),
        "week": {"label": f"Week of Mon {monday:%d %b %Y}", "start_date": monday.isoformat(),
                 "end_date": (monday + timedelta(days=4)).isoformat()},
        "price": price_out,
        "volatility": volatility_section(bars["D"], atr, kd),
        "trend_13w": trend_section(bars["D"], kd),
        "last_week": last_week_section(bars, monday, now, atr),
        "levels_meta": {
            "as_of_pt": to_display(asof.replace(minute=0, second=0, microsecond=0)),
            "note": ("Read for the coming week's open: no bar forms before then, so these are the "
                     "levels in force when gold reopens." if weekend else
                     "Read for the hour in progress. The levels in force when the coming week opens "
                     "can change before then; the prior week's high and low roll over at the open."),
            "history": ("Visits and holds are not counted yet: those counts arrive with the ARRIVAL "
                        "alert (the configuration detector spec, §14.2). Unknown, not zero."),
            "source": "gold_levels.levels_now (§13.1 qualifying levels); up to 6 each side, nearest first",
        },
        "levels": (levels := levels_section(bars, lv, price, atr)),
        "calendar": calendar_section(cal_rows, monday, reactions),
        "holidays": (hol := holidays_section(monday))[0],
        "holidays_note": hol[1],
        "clock": clock_section(monday),
        "evidence": evidence_section(reactions),
    }
    meta = data["levels_meta"]
    meta["count_above"] = sum(x["side"] == "above" for x in levels)
    meta["count_below"] = sum(x["side"] == "below" for x in levels)
    empty = [s for s in ("above", "below") if not meta[f"count_{s}"]]
    meta["sides_note"] = " ".join(f"No qualifying level {s} the price." for s in empty)
    return data


def write_atomic(path, data):
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".week_ahead.", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def main(argv=None, fetch=None, reactions_path=None):
    ap = argparse.ArgumentParser(description="Write the gold week-ahead JSON file.")
    ap.add_argument("--out", required=True)
    ap.add_argument("--now", help="ISO 8601 moment to build for (tests and replays)")
    ap.add_argument("--calendar", default=CALENDAR)
    args = ap.parse_args(argv)
    try:
        if args.now:
            try:
                now = datetime.fromisoformat(args.now.replace("Z", "+00:00"))
            except ValueError:
                raise InputError(f"--now is not an ISO 8601 time: {args.now!r}")
            if now.tzinfo is None:
                raise InputError("--now needs a UTC offset, e.g. 2026-11-22T12:30:00-08:00")
            now = now.astimezone(UTC)
        else:
            now = datetime.now(UTC)
        cal_rows = read_calendar(args.calendar)
        reactions = read_reactions(reactions_path)
        bars = (fetch or fetch_bars)()
        data = build(now, bars, cal_rows, reactions)
        write_atomic(args.out, data)
    except InputError as exc:
        print(f"WEEK AHEAD FAILED: {exc}. Nothing was written.")
        return 2
    except Exception as exc:                       # a crash is a failure, never a quiet file
        print(f"WEEK AHEAD FAILED: {type(exc).__name__}: {exc}. Nothing was written.")
        return 2
    print(f"week ahead written: {args.out} ({data['week']['label']}, calendar covers the week: "
          f"{'yes' if data['calendar']['covers_week'] else 'no'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
