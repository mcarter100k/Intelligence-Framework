"""
report.py — the desk report row, its ledger, the once-a-day check and the page.

Every desk returns one DeskReport per run. The six of a run are written to
desk_reports.csv, append-only, through ledger_io
(docs/specs/information_desks_design.md §6).

A lean is given only when the status is OK. So "no view" always means the
rule looked and found nothing, never that the desk could not look
(AGENTS.md rule 9).
"""
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo
import csv
import os

import display_time
import ledger_io

FIELDS = ["run_time_utc", "desk", "rule_id", "status", "lean", "facts",
          "reason", "data_as_of", "source", "gold_price", "note"]
LEDGER = "desk_reports.csv"                      # relative: lands in the cwd
PAGE = os.path.join("logs", "desks", "latest.txt")
OK, STALE, NO_DATA = "OK", "STALE", "NO DATA"
UP, DOWN, NO_VIEW = "up", "down", "no view"
DESKS = ("rates", "dollar", "positioning", "chart", "news", "evidence")
LEAN_DESKS = ("rates", "dollar", "positioning", "chart")
PT = ZoneInfo("America/Los_Angeles")


@dataclass(frozen=True)
class DeskReport:
    desk: str
    rule_id: str
    status: str
    lean: str
    facts: str
    reason: str
    data_as_of: str
    source: str
    note: str = ""

    def __post_init__(self):
        if self.desk not in DESKS:
            raise ValueError(f"unknown desk: {self.desk!r}")
        if self.status not in (OK, STALE, NO_DATA):
            raise ValueError(f"unknown status: {self.status!r}")
        if self.lean not in ("", UP, DOWN, NO_VIEW):
            raise ValueError(f"unknown lean: {self.lean!r}")
        if self.lean and self.status != OK:
            raise ValueError("a lean is given only when the status is OK")
        if self.lean and self.desk not in LEAN_DESKS:
            raise ValueError(f"the {self.desk} desk gives facts only, never a lean")
        if self.desk in LEAN_DESKS and self.status == OK and not self.lean:
            raise ValueError(f"the {self.desk} desk must say up, down or no view when OK")


def no_data(desk: str, rule_id: str, source: str, note: str) -> DeskReport:
    """The row for a desk that could not look."""
    return DeskReport(desk, rule_id, NO_DATA, "", "", "", "", source, note)


def is_stale(data_as_of: date, today: date, limit_days: int) -> bool:
    """Strictly more than the limit old, in calendar days."""
    return (today - data_as_of).days > limit_days


def pt_date(now: datetime) -> date:
    return now.astimezone(PT).date()


def say_day(day: date) -> str:
    """A date as the owner reads it: Fri 11 Dec."""
    return f"{day:%a} {day.day} {day:%b}"


def to_row(report: DeskReport, run_time: datetime,
           gold_price: Optional[float]) -> Dict[str, str]:
    return {
        "run_time_utc": run_time.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "desk": report.desk,
        "rule_id": report.rule_id,
        "status": report.status,
        "lean": report.lean,
        "facts": report.facts,
        "reason": report.reason,
        "data_as_of": report.data_as_of,
        "source": report.source,
        "gold_price": "" if gold_price is None else f"{gold_price:.2f}",
        "note": report.note,
    }


def read_ledger(path: str = LEDGER) -> List[Dict[str, str]]:
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def row_time(row: Dict[str, str]) -> Optional[datetime]:
    try:
        return datetime.strptime(row.get("run_time_utc") or "",
                                 "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def rows_for(rows: List[Dict[str, str]], day: date) -> List[Dict[str, str]]:
    """The rows written on that PT date. A row whose time cannot be read
    belongs to no day."""
    out = []
    for row in rows:
        when = row_time(row)
        if when is not None and pt_date(when) == day:
            out.append(row)
    return out


def write_reports(reports: List[DeskReport], run_time: datetime,
                  gold_price: Optional[float], path: str = LEDGER) -> bool:
    """Append one row per report, once per PT day. Returns False, writing
    nothing, when that day already has rows. The lock is held from the read
    to the last append, so two runs at once cannot both write."""
    with ledger_io.locked(path):
        if rows_for(read_ledger(path), pt_date(run_time)):
            return False
        for report in reports:
            ledger_io.append_row(path, FIELDS, to_row(report, run_time, gold_price))
    return True


# ── the page ─────────────────────────────────────────────────────────────────

NAMES = {"rates": "RATES", "dollar": "DOLLAR", "positioning": "POSITIONING",
         "chart": "CHART", "news": "NEWS", "evidence": "EVIDENCE"}
CLOSING = ("Use the facts, not the leans. Tested on gold's history, the leans did not predict "
           "gold's next move. They are kept as a record and are not a recommendation.")
NOTE_LIMIT = 300
# Instrument codes that can appear in a source's error text, in plain words.
CODES = (("XAU_USD", "gold"), ("USD_JPY", "dollar-yen"), ("EUR_USD", "euro-dollar"),
         ("AUD_USD", "Australian dollar"))


def plain_note(note: str) -> str:
    """An error note as the page shows it: no instrument code, no raw
    underscore name, not longer than a few lines. The ledger keeps the note
    as it was."""
    for code, words in CODES:
        note = note.replace(code, words)
    note = note.replace("_", " ").strip()
    return note if len(note) <= NOTE_LIMIT else note[:NOTE_LIMIT].rstrip() + "…"


def _block(desk: str, row: Optional[Dict[str, str]]) -> List[str]:
    name = NAMES[desk]
    if row is None:
        return [f"{name} — no report today."]
    status, facts = row.get("status", ""), (row.get("facts") or "").strip()
    if status == NO_DATA:
        lines = [f"{name} — NO DATA: this desk could not read its source today."]
        note = plain_note(row.get("note") or "")
        if note:
            lines.append(f"  {note}")
        if facts:
            lines.append(f"  {facts}")
        return lines
    if status == STALE:
        lines = [f"{name} — STALE: the newest figure is too old to use."]
        if facts:
            lines.append(f"  {facts}")
        return lines
    if desk in LEAN_DESKS:
        lines = [f"{name} — lean: {row.get('lean', '')}", f"  {facts}"]
        reason = (row.get("reason") or "").strip()
        if reason:
            lines.append(f"  Why: {reason}")
        return lines
    return [f"{name} — facts only", f"  {facts}"]


def render_page(rows: List[Dict[str, str]]) -> str:
    """The day's reports as the owner reads them. rows: one day's ledger rows."""
    by_desk = {row.get("desk"): row for row in rows}
    first = rows[0] if rows else {}
    when = display_time.to_display(first.get("run_time_utc", ""))
    price = (first.get("gold_price") or "").strip()
    lines = [f"GOLD INFORMATION DESKS — {when}" if when else "GOLD INFORMATION DESKS — no report today"]
    try:
        lines.append(f"Gold when this was written: ${float(price):,.2f}")
    except ValueError:
        lines.append("Gold's price could not be read when this was written.")
    for desk in DESKS:
        lines.append("")
        lines.extend(_block(desk, by_desk.get(desk)))
    lines += ["", CLOSING]
    return "\n".join(lines) + "\n"


def write_page(text: str, path: str = PAGE) -> None:
    """The page is a convenience copy, not a ledger: it is replaced each run."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
