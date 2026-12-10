"""
artifact_freshness.py — evidence-artifact staleness check for the weekly
heartbeat (regime_log_restore spec item 4a). Silence must never again mean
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
    "DUE: <name> — ..." for a HUMAN-written file past its cadence: a
    reminder only, never a failure (visible_failures_spec D5).
Exit 0 always (exit-0 discipline: the watcher never breaks the runs).

Cadence basis (informed priors, revisit with operating data):
  calendar.csv    192h  — weekly fetch + midweek retry (scheduled_calendar.sh)
  storylines.md   216h  — weekly Sunday session (written by the owner)

2026-12-10: the GBP/AUD and GBP/JPY ledgers (regime, session context,
shadow and trade-signal logs) and their writers were removed with the GBP
framework (owner ruling, validation_log 2026-12-10), and with them the
launchd "stopped" handling and the regime/trade-signal agreement check.

READ-SIDE INVENTORY (added 2026-09-16, level_source_repair_spec guard A).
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
    ("storylines.md", 216),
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


# Written by a HUMAN, not by a live job (docs/specs/visible_failures_spec.md
# D5). Rule 8: a cadence requires a live writer. Past-due renders as a DUE:
# reminder, never a STALE: failure.
HUMAN_WRITTEN = {"storylines.md"}


def check(now: float | None = None, proj: str | None = None) -> list[str]:
    """Return the per-artifact report lines."""
    now = time.time() if now is None else now
    proj = PROJ if proj is None else proj
    lines = []
    for rel, cadence_h in CADENCES:
        path = os.path.join(proj, rel)
        human = rel in HUMAN_WRITTEN
        try:
            age_h = (now - os.path.getmtime(path)) / 3600.0
        except OSError:
            lines.append(f"DUE: {rel} — MISSING (written by you; a reminder, "
                         f"never a run failure)" if human
                         else f"STALE: {rel} — MISSING")
            continue
        if age_h > cadence_h and human:
            lines.append(f"DUE: {rel} — last written {age_h:.0f}h ago, your "
                         f"cadence is {cadence_h}h (a reminder, never a run "
                         f"failure)")
        elif age_h > cadence_h:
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
