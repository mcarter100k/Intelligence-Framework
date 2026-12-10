"""
run_count.py — launchd helpers shared by the gold BRIEFING checks.

Until 2026-12-10 this module also counted EXPECTED vs ACTUAL runs of the
GBP brief and grader jobs for the weekly heartbeat. Those jobs and their
wrappers were removed with the GBP framework (owner ruling, validation_log
2026-12-10); the gold BRIEFING is judged by its own day logs in
briefing_catchup.py, which uses the helpers kept here:

  TZ_OFFSETS        day-log header zone abbreviation -> UTC offset (hours)
  agents_dir()      ~/Library/LaunchAgents
  disabled_labels() launchd's disabled set for this user. INTEL_LAUNCHD_DISABLED
                    (comma-separated labels), when set, replaces the lookup so
                    tests never read this machine's real launchd state. A
                    failed lookup raises: loud, never an empty set.
"""
from __future__ import annotations

import os
import re
import subprocess

TZ_OFFSETS = {"UTC": 0, "PDT": -7, "PST": -8, "MDT": -6, "MST": -7,
              "CDT": -5, "CST": -6, "EDT": -4, "EST": -5}


def agents_dir() -> str:
    return os.path.join(os.path.expanduser("~"), "Library", "LaunchAgents")


def parse_disabled(text: str) -> set:
    """Labels marked disabled in `launchctl print-disabled` output."""
    return set(re.findall(r'"([^"]+)" => (?:disabled|true)\b', text))


def disabled_labels() -> set:
    """Labels launchd marks disabled for this user. Raises on a failed lookup."""
    env = os.environ.get("INTEL_LAUNCHD_DISABLED")
    if env is not None:
        return {x.strip() for x in env.split(",") if x.strip()}
    r = subprocess.run(["launchctl", "print-disabled", f"gui/{os.getuid()}"],
                       capture_output=True, text=True, timeout=10)
    if r.returncode != 0:
        raise RuntimeError(f"launchctl print-disabled exited {r.returncode}")
    return parse_disabled(r.stdout)
