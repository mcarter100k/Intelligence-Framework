"""
evidence.py — the evidence desk: which tested facts apply right now.

Facts only (rule id EVIDENCE_FACTS_v1): it never gives a lean. It reports
what was measured, none of which is a direction
(docs/specs/information_desks_design.md §4.1):

  - a high-impact US release due in the next 24 hours, with the stand-aside
    window R57 measured around it;
  - which volatility third gold is in, by R50's cut points;
  - four standing reminders (R49, R58, R53–R55, R56).

Every figure here is copied from the record, and
tests/test_desks_evidence.py pins each one to it. The reminders and the
release windows come from their findings' rows in
foundation/research_findings.md. The volatility cut points are R50's (the
GLS-1 study), recorded in docs/specs/gold_ltf_structure_spec.md §1.4, not in
its row; gold_briefing.py uses the same two numbers. Change a figure only
when the record changes.

"None due" is said only from a calendar that can show it. A calendar that is
missing, empty or more than a week out of date says "unknown", as the news
desk does with the same file (AGENTS.md rule 9).
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

import display_time
from desks import news, sources
from desks.report import NO_DATA, OK, STALE, DeskReport, is_stale, pt_date, say_day

DESK = "evidence"
RULE_ID = "EVIDENCE_FACTS_v1"
SOURCE = "foundation/research_findings.md, calendar.csv and OANDA daily gold candles"
THIRD_CUTS = (1.206, 1.480)         # R50's cut points, percent of price; equal to gold_briefing's
WINDOW_HOURS = 24
STALE_DAYS = 4                      # daily candles, as the chart desk
RANGE_DAYS = 14
BARS = 20

# Calendar names R57's measurement covers (the jobs report and CPI at 8:30 AM
# New York time; the Fed's decision). The same eight names release_actuals covers.
MEASURED = {
    "CPI m/m": "data", "CPI y/y": "data", "Core CPI m/m": "data", "Core CPI y/y": "data",
    "Non-Farm Employment Change": "data", "Unemployment Rate": "data",
    "Average Hourly Earnings m/m": "data",
    "Federal Funds Rate": "fed",
}
WINDOWS = {
    "data": "Measured stand-aside window: from the release to about 35 minutes after (R57).",
    "fed": "Measured stand-aside window: from 5 minutes before to at least 175 minutes after (R57).",
    None: "No stand-aside window was measured for this release.",
}

# (finding, the sentence shown, phrases copied from that finding's row)
REMINDERS = (
    ("R49",
     "A trade on gold's busy morning move (4–7 AM PT, held to 1 PM PT) was tested and "
     "REFUTED: the move neither carries on nor reverses by enough to pay the spread (R49).",
     ("REFUTED", "4–7 AM PT", "neither carries on nor reverses to 1 PM by enough to pay a spread")),
    ("R58",
     "On gold, Fibonacci levels do not hold more often than the prices next to them (R58).",
     ("Fibonacci levels do not hold more often than the prices next to them",)),
    ("R53",
     "On the pullback-into-the-Fibonacci setup, no entry signal on a 5-minute to 1-hour chart "
     "beat simply resting an order at the level (R53–R55).",
     ("changed nothing measurable against simply resting an order at 38.2%",)),
    ("R56",
     "Round-number prices showed no barrier that the data can see (R56).",
     ("no round-number barrier that this data can see",)),
)
# The other two findings the R53 sentence names, pinned the same way.
ALSO_CITED = (
    ("R54", "No timeframe's signal beat the resting order"),
    ("R55", "the structure entry did not beat resting the order"),
)


def fetch(now: datetime) -> Dict:
    calendar, problem = news.read_calendar()
    try:
        bars, bars_problem = sources.daily_bars("XAU_USD", BARS), ""
    except sources.SourceError as e:
        bars, bars_problem = None, str(e)
    return {"calendar": calendar, "calendar_problem": problem,
            "bars": bars, "bars_problem": bars_problem}


def volatility_third(bars: List[sources.Bar]) -> Tuple[str, float]:
    """(low / middle / high, the figure). The figure is the mean true range
    of the last 14 days as a percent of the last close, to 3 decimal places,
    the measure R50's cut points were taken on."""
    if len(bars) < RANGE_DAYS + 1:
        raise ValueError(f"not enough history: {RANGE_DAYS + 1} daily bars are needed")
    ranges = []
    for prev, bar in zip(bars[-RANGE_DAYS - 1:-1], bars[-RANGE_DAYS:]):
        ranges.append(max(bar.high - bar.low, abs(bar.high - prev.close), abs(bar.low - prev.close)))
    pct = round(sum(ranges) / RANGE_DAYS / bars[-1].close * 100, 3)
    if pct < THIRD_CUTS[0]:
        return "low", pct
    return ("middle" if pct <= THIRD_CUTS[1] else "high"), pct


def _names(names: List[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _releases(calendar: Optional[List[Dict[str, str]]], now: datetime) -> str:
    if calendar is None:
        return "The calendar could not be read, so releases due are unknown."
    timed = news.events(calendar)
    if not timed or is_stale(pt_date(timed[-1][0]), pt_date(now), news.STALE_DAYS):
        return "The calendar is empty or out of date, so releases due are unknown."
    until = now + timedelta(hours=WINDOW_HOURS)
    slots: Dict[datetime, List[str]] = {}
    for t, row in timed:
        if now <= t <= until:
            slots.setdefault(t, []).append((row.get("event") or "").strip())
    if not slots:
        return f"No high-impact US release is due in the next {WINDOW_HOURS} hours."
    parts = []
    for t in sorted(slots):
        names = slots[t]
        kinds = {MEASURED.get(n) for n in names}
        kind = "fed" if "fed" in kinds else ("data" if "data" in kinds else None)
        verb = "is" if len(names) == 1 else "are"
        parts.append(f"{_names(names)} {verb} due at {display_time.to_display(t, 'day_time')}. "
                     f"{WINDOWS[kind]}")
    return " ".join(parts)


def report(data: Dict, now: datetime) -> DeskReport:
    releases = _releases(data.get("calendar"), now)
    reminders = " ".join(sentence for _, sentence, _ in REMINDERS)
    bars = data.get("bars")
    problem = ""
    if bars is None:
        problem = data.get("bars_problem") or "gold's daily candles could not be read"
    elif len(bars) < RANGE_DAYS + 1:
        problem = (f"not enough history: {RANGE_DAYS + 1} daily candles are needed "
                   f"and {len(bars)} were read")
    if problem:
        facts = (f"{releases} Gold's volatility third is unknown today: its daily candles "
                 f"could not be used. {reminders}")
        return DeskReport(DESK, RULE_ID, NO_DATA, "", facts, "", "", SOURCE, problem)
    last = bars[-1].closed
    if is_stale(last, pt_date(now), STALE_DAYS):
        facts = (f"{releases} Gold's volatility third is unknown today: its newest daily "
                 f"candle is from {say_day(last)}. {reminders}")
        return DeskReport(DESK, RULE_ID, STALE, "", facts, "", last.isoformat(), SOURCE)
    third, pct = volatility_third(bars)
    facts = (f"{releases} Gold's {RANGE_DAYS}-day average daily range is {pct:.2f}% of price: "
             f"the {third} third by the measured cut points (R50). {reminders}")
    return DeskReport(DESK, RULE_ID, OK, "", facts, "", bars[-1].closed.isoformat(), SOURCE)
