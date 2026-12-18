"""
artifact_freshness.py — evidence-artifact staleness check for the weekly
heartbeat. Silence must never again mean
"fine": a six-week ledger outage in 2026 was invisible because nothing
watched last-write ages.

Each artifact with a live writer has an EXPECTED CADENCE (hours). The check
reports every artifact's age; anything past its cadence is a STALE line,
which the Sunday heartbeat treats as NEEDS ATTENTION.

Usage:
    python3 scripts/artifact_freshness.py check
Stdout: one line per artifact —
    "fresh: <name> — <age>h old (file time; cadence <N>h)"  or
    "STALE: <name> — last write <age>h ago (file time), expected within <N>h"
    ("STALE: <name> — MISSING" when the file does not exist)
Exit 0 always (exit-0 discipline: the watcher never breaks the runs).

Cadence basis (informed priors, revisit with operating data):
  calendar.csv    192h  — weekly fetch + midweek retry (scheduled_calendar.sh)
  desk_reports.csv 120h — one set of rows each weekday gold is open
                          (scheduled_desks.sh); Thursday 3:35 AM to Monday
                          2:00 PM PT across a Friday closure is 106h. Whether
                          the rows are any good is the desks' own heartbeat
                          lines (desks/health.py), not this file-age check.

READ-SIDE INVENTORY (added 2026-09-16).
Every artifact the live path READS is accounted for here, either by
carrying a cadence above or by appearing in READ_SIDE_NO_CADENCE with a
stated reason. A cadence is only meaningful where one is genuinely
expected (AGENTS rule 8); event-driven files are listed and excused
instead, so a new live-path read cannot be introduced silently (pinned by
test_live_path_connections.py).
"""
from __future__ import annotations

import os
import sys
import time

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (relative path, expected cadence in hours)
CADENCES = [
    ("calendar.csv",  192),
    ("desk_reports.csv", 120),
]


# Read-side artifacts with NO expected cadence. (relative path, reason)
# These are reported for visibility and can never render a STALE line —
# a cadence here would alarm on normal operation.
READ_SIDE_NO_CADENCE = [
    (".env",       "credentials, not an evidence artifact — its failure mode "
                   "is a failed BRIEFING, which the briefing check reports"),
    ("notification_log.csv",
                   "event-driven — one row per notification actually sent, "
                   "written by notify() (scripts/notification_ledger.py), and "
                   "none while ALERTS_MUTED holds back a category, so quiet "
                   "days are normal. gold_briefing.py reads it for ARRIVAL and "
                   "LEVEL BREAK rows; with none it says those alerts are not "
                   "live yet, never that none were sent "
                   "(configuration_detector_spec.md §14.1, §14.2)."),
    ("release_actuals_log.csv",
                   "event-driven — rows only after a calendar release (a "
                   "handful a week, none in a quiet week). release_actuals.py "
                   "reads its own rows to decide what is still due. A dead "
                   "job shows as a release with no row; the job's own failure "
                   "notification and the day log are the control "
                   "(release_actuals_spec.md D4)."),
    ("trend_record.csv",
                   "monthly, and absent until its first line on 4 Jan 2027 — "
                   "a file-age cadence would alarm on a healthy month. "
                   "Whether the month's line exists and is OK is the trend "
                   "record's own heartbeat line (trend_record.heartbeat_lines, "
                   "trend_record_spec.md)."),
    ("trend_results.csv",
                   "monthly, one row after each counted month ends; a result "
                   "more than a day overdue is the same heartbeat line's "
                   "SHORTFALL (trend_record_spec.md)."),
    # The gold watcher (gold_watcher.py, run every 15 minutes by
    # scripts/scheduled_gold_watcher.sh; docs/specs/gold_watcher_spec.md).
    # It reads back every file below to append only what is new. Its live
    # check is its own heartbeat lines (gold_watcher.heartbeat_lines): the
    # last run, and SHORTFALL when the candles up to gold's last close were
    # not checked. A file-age cadence cannot do that job: the graded files
    # are absent until the record starts (4 Jan 2027) and the practice files
    # stop then, and orders come at no fixed pace.
    ("pullback_orders.csv",
                   "event-driven: one row per order of the rule, at no fixed "
                   "pace (about two fills a month on past prices); written by "
                   "gold_watcher.run_record, absent until 4 Jan 2027."),
    ("pullback_trades.csv",
                   "event-driven: one row per order's end, its random-entry "
                   "row, and any MISSED stretch; written by "
                   "gold_watcher.run_record, absent until 4 Jan 2027."),
    ("pullback_checks.csv",
                   "one row per new 4-hour candle the record checked, so a "
                   "quiet market is not a false MISSED; whether it is "
                   "current is the watcher's heartbeat line, which knows "
                   "when gold was closed."),
    ("practice_orders.csv",
                   "the practice run before the graded record (GW-1 spec "
                   "2.5), never graded; written only until 4 Jan 2027."),
    ("practice_trades.csv",
                   "the practice run before the graded record, never graded; "
                   "written only until 4 Jan 2027."),
    ("practice_checks.csv",
                   "the practice run before the graded record, never graded; "
                   "written only until 4 Jan 2027."),
    ("watcher_messages.csv",
                   "event-driven: one row per message queued, held, muted, "
                   "and each wrapper report (SENT or FELL BACK); none in a "
                   "week with no stage change. The FELL BACK and never-"
                   "reported counts are in the watcher's heartbeat lines."),
    ("watcher_disagreements.csv",
                   "event-driven: one row per revised candle that contradicts "
                   "a written row, logged once; normally empty. Counted in "
                   "the watcher's heartbeat lines."),
]


def read_side_lines(proj: str | None = None) -> list[str]:
    """Visibility lines for read-side artifacts that carry no cadence.
    Never STALE by construction — prefix is 'watched:' so the wrapper's
    '^STALE:' grep cannot turn these into a health failure."""
    proj = PROJ if proj is None else proj
    lines = []
    for rel, reason in READ_SIDE_NO_CADENCE:
        present = os.path.exists(os.path.join(proj, rel))
        lines.append(f"watched: {rel} — no cadence "
                     f"({'present' if present else 'absent'}; {reason})")
    return lines


def check(now: float | None = None, proj: str | None = None) -> list[str]:
    """Return the per-artifact report lines."""
    now = time.time() if now is None else now
    proj = PROJ if proj is None else proj
    lines = []
    for rel, cadence_h in CADENCES:
        path = os.path.join(proj, rel)
        try:
            age_h = (now - os.path.getmtime(path)) / 3600.0
        except OSError:
            lines.append(f"STALE: {rel} — MISSING")
            continue
        if age_h > cadence_h:
            lines.append(f"STALE: {rel} — last write {age_h:.0f}h ago "
                         f"(file time), expected within {cadence_h}h")
        else:
            lines.append(f"fresh: {rel} — {age_h:.0f}h old (file time; "
                         f"cadence {cadence_h}h)")
    return lines


def main(argv) -> int:
    try:
        if len(argv) > 1 and argv[1] == "check":
            for line in check() + read_side_lines():
                print(line)
    except Exception as e:
        # A crashing check used to print nothing, which read as healthy: a
        # broken health check looked like good health (alert_importance_spec N7).
        print(f"STALE: artifact_freshness — the check itself failed "
              f"({type(e).__name__}: {e})")
    return 0                            # always


if __name__ == "__main__":
    sys.exit(main(sys.argv))
