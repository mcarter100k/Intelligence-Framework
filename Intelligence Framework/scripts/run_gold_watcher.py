"""
run_gold_watcher.py — the command line of the gold watcher (gold_watcher.py, docs/specs/gold_watcher_spec.md).

Usage:
  python3 scripts/run_gold_watcher.py due        # exit 0 due now, 10 not due (prints why)
  python3 scripts/run_gold_watcher.py run        # one run: exit 0 ran with gold open, 3 ran with gold closed,
                                                 #   4 did not complete, 5 stopped on an unexpected error
  python3 scripts/run_gold_watcher.py sent "<key>" SENT|"FELL BACK"
                                                 # the wrapper's report on one queued message: exit 0 recorded,
                                                 #   6 refused (prints why)
  python3 scripts/run_gold_watcher.py report     # prints the page
  python3 scripts/run_gold_watcher.py heartbeat  # the lines for the Sunday heartbeat

`run` writes the ledgers, the message log, logs/watcher/outbox.txt and the page logs/watcher/latest.txt, all
relative to the working folder (the project folder under launchd; a temp folder under scripts/reality_run.py), and
prints a few lines for the day log. Python never sends a message: scripts/scheduled_gold_watcher.sh sends the
outbox and reports each one back with `sent`. Any other exit from `due` is a broken check, and the wrapper runs
anyway. INTEL_NOW (ISO 8601 with an offset) exists for the tests only; production sets nothing.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))      # gold_watcher and what it uses

import run_count                               # noqa: E402  (launchd lookups)

NOT_DUE = 10
REFUSED = 6
LABEL = "com.quis.intelligence.gold-watcher"


def _now() -> datetime:
    s = os.environ.get("INTEL_NOW")
    return datetime.fromisoformat(s) if s else datetime.now(timezone.utc)


def heartbeat(now=None) -> list:
    """Never raises: a check that cannot run says so, and the heartbeat treats that as NEEDS ATTENTION."""
    try:
        import gold_watcher
        installed = os.path.exists(os.path.join(run_count.agents_dir(), f"{LABEL}.plist"))
        stopped = installed and LABEL in run_count.disabled_labels()
        return gold_watcher.heartbeat_lines(now or _now(), installed=installed, stopped=stopped)
    except Exception as e:                  # loud, never a silent pass
        return [f"gold watcher: WATCHER CHECK UNAVAILABLE ({e})"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="The gold watcher.")
    parser.add_argument("command", choices=["due", "run", "sent", "report", "heartbeat"])
    parser.add_argument("rest", nargs="*", help='for sent: the message key, then SENT or FELL BACK')
    args = parser.parse_args(argv)
    if args.command == "heartbeat":
        print("\n".join(heartbeat()))
        return 0
    import gold_watcher as W
    if args.command == "report":
        if not os.path.exists(W.PAGE):
            print("The gold watcher has not written its page here yet.")
            return 0
        with open(W.PAGE, encoding="utf-8") as f:
            print(f.read(), end="")
        return 0
    if args.command == "sent":
        if len(args.rest) < 2:
            print('usage: run_gold_watcher.py sent "<key>" SENT|"FELL BACK"')
            return REFUSED
        key, status = args.rest[0], " ".join(args.rest[1:])
        try:
            W.mark_sent(key, status, W.MESSAGES_FILE, _now())
        except ValueError as e:
            print(f"not recorded: {e}")
            return REFUSED
        print(f"recorded: {status}")
        return 0
    if args.command == "due":
        due, why = W.is_due(_now())
        print(why)
        return 0 if due else NOT_DUE
    return W.run_once(_now())


if __name__ == "__main__":
    sys.exit(main())
