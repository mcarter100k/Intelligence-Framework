"""briefing_view.py — the latest gold BRIEFING, readable on demand, with when
it last ran shown first (docs/specs/configuration_detector_spec.md §14.4;
owner ruling W2, 2026-11-30).

A machine cannot report its own absence. So instead of another push, the
latest BRIEFING is always readable, and its date is the "it didn't run"
signal: a stale date on the first line means today's has not been sent.

Reads only the day logs (logs/briefing_*.log), which stay the one record.

  python3 scripts/briefing_view.py                 print the view, with "ago"
  python3 scripts/briefing_view.py write <file>    regenerate the file view
                                                   (absolute times only)
Options: --logs <dir> (default: logs). Times are made human-readable by
display_time.py (AGENTS.md: the single point for that).
"""
from __future__ import annotations

import argparse
import glob
import os
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import briefing_catchup as bc  # noqa: E402  (HDR, EXIT and the zone table)
import run_count  # noqa: E402
from display_time import to_display  # noqa: E402

RULE = "-" * 60
NOT_TODAY = ("If the date of the last BRIEFING sent is not today, today's BRIEFING has\n"
             "not been sent. Weekends and market holidays send none.")


def runs(logs: str) -> list[dict]:
    """Every run block in the day logs, oldest first: {time (UTC), exit, lines}.
    `lines` is the block's body: from the line after its header to its exit line."""
    out = []
    for p in sorted(glob.glob(os.path.join(logs, "briefing_*.log"))):
        cur = None
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.rstrip("\n")
                m = bc.HDR.match(line)
                if m:
                    if m[2] not in run_count.TZ_OFFSETS:
                        raise ValueError(f"{os.path.basename(p)}: unknown zone {m[2]!r}")
                    local = datetime.strptime(m[1], "%Y-%m-%d %H:%M:%S")
                    t = (local - timedelta(hours=run_count.TZ_OFFSETS[m[2]])).replace(tzinfo=timezone.utc)
                    cur = {"time": t, "exit": None, "lines": []}
                    out.append(cur)
                    continue
                if cur is None or cur["exit"] is not None:
                    continue
                e = bc.EXIT.match(line)
                if e:
                    cur["exit"] = int(e[1])
                else:
                    cur["lines"].append(line)
    return sorted(out, key=lambda r: r["time"])


def _ago(t: datetime, now: datetime) -> str:
    mins = max(0, int((now - t).total_seconds() // 60))
    days, rem = divmod(mins, 1440)
    hours, m = divmod(rem, 60)
    parts = ([f"{days} day{'s' if days != 1 else ''}"] if days else []) + \
            ([f"{hours} h"] if hours else []) + ([f"{m} min"] if not days else [])
    return " ".join(parts) + " ago" if parts else "just now"


def _outcome(r: dict) -> str:
    if r["exit"] == 0:
        return "sent"
    if r["exit"] == 3:
        return "market closed, no BRIEFING due"
    first = next((ln for ln in r["lines"] if ln.strip()), "")
    code = "no exit recorded" if r["exit"] is None else f"exit {r['exit']}"
    return f"FAILED ({code}): {first}" if first else f"FAILED ({code})"


def render(logs: str, now: datetime | None = None) -> str:
    """The view. With `now`, each time also says how long ago it was."""
    rs = runs(logs)
    sent = [r for r in rs if r["exit"] == 0]
    when = lambda t: to_display(t) + (f" ({_ago(t, now)})" if now else "")
    out = [f"LAST BRIEFING SENT: {when(sent[-1]['time'])}" if sent
           else "LAST BRIEFING SENT: none recorded"]
    out.append(f"LAST TRY: {when(rs[-1]['time'])}, {_outcome(rs[-1])}" if rs
               else "LAST TRY: none recorded")
    out += [NOT_TODAY, RULE]
    if sent:
        body = list(sent[-1]["lines"])
        while body and not body[-1].strip():
            body.pop()
        out += body
    return "\n".join(out) + "\n"


def write(logs: str, path: str) -> None:
    text = render(logs)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", nargs="?", choices=["show", "write"], default="show")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--logs", default="logs")
    a = ap.parse_args(argv)
    if a.cmd == "write":
        if not a.file:
            ap.error("write needs a file")
        write(a.logs, a.file)
        return 0
    sys.stdout.write(render(a.logs, now=datetime.now(timezone.utc)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
