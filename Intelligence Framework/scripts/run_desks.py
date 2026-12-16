"""
run_desks.py — runs the six information desks once and writes the day's reports.

The logic is in desks/runner.py; this is its command line
(docs/specs/information_desks_design.md §6).

Usage:
  python3 scripts/run_desks.py due    # exit 0 due now, 10 not due (prints why)
  python3 scripts/run_desks.py run    # exit 0 ran, 3 gold closed, 4 already ran today

`run` prints the page. The rows go to desk_reports.csv and the page to
logs/desks/latest.txt, both in the working folder. Any other exit from `due`
is a broken check, and the wrapper runs the desks anyway. INTEL_NOW (ISO 8601
with an offset) exists for the behavioural tests only; production sets nothing.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))      # desks, market_basics, oanda_feed

from desks import runner                       # noqa: E402

NOT_DUE = 10


def _now() -> datetime:
    s = os.environ.get("INTEL_NOW")
    return datetime.fromisoformat(s) if s else datetime.now(timezone.utc)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run the six information desks.")
    parser.add_argument("command", choices=["due", "run"])
    args = parser.parse_args(argv)
    now = _now()
    if args.command == "due":
        due, why = runner.is_due(now)
        print(why)
        return 0 if due else NOT_DUE
    return runner.run_once(now)


if __name__ == "__main__":
    sys.exit(main())
