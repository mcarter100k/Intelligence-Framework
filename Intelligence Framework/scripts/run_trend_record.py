"""
run_trend_record.py — the command line of the monthly trend record (trend_record.py,
docs/specs/trend_record_spec.md).

Usage:
  python3 scripts/run_trend_record.py due     # exit 0 something is owed, 10 nothing is (prints why)
  python3 scripts/run_trend_record.py run     # exit 0 wrote it, 3 not started, 4 nothing owed, 5 still waiting
  python3 scripts/run_trend_record.py report  # the lines for the Sunday heartbeat

`run` prints the page. The lines go to trend_record.csv and trend_results.csv and the page to
logs/trend/latest.txt, all in the working folder. Any other exit from `due` is a broken check, and the
wrapper runs it anyway: a run writes only what is owed. INTEL_NOW (ISO 8601 with an offset) exists for
the tests only; production sets nothing.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))      # trend_record and what it uses

import run_count                               # noqa: E402  (launchd lookups)

NOT_DUE = 10
LABEL = "com.quis.intelligence.trend-record"


def _now() -> datetime:
    s = os.environ.get("INTEL_NOW")
    return datetime.fromisoformat(s) if s else datetime.now(timezone.utc)


def heartbeat(now=None) -> list:
    """Never raises: a check that cannot run says so, and the heartbeat treats that as NEEDS ATTENTION."""
    try:
        import trend_record
        installed = os.path.exists(os.path.join(run_count.agents_dir(), f"{LABEL}.plist"))
        stopped = installed and LABEL in run_count.disabled_labels()
        return trend_record.heartbeat_lines(now or _now(), installed=installed, stopped=stopped)
    except Exception as e:                  # loud, never a silent pass
        return [f"trend record: TREND CHECK UNAVAILABLE ({e})"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Gold's monthly trend record.")
    parser.add_argument("command", choices=["due", "run", "report"])
    command = parser.parse_args(argv).command
    if command == "report":
        print("\n".join(heartbeat()))
        return 0
    import trend_record
    if command == "due":
        due, why = trend_record.is_due(_now())
        print(why)
        return 0 if due else NOT_DUE
    return trend_record.run_once(_now)


if __name__ == "__main__":
    sys.exit(main())
