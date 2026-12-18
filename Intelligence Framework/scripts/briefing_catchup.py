"""
briefing_catchup.py — is the gold BRIEFING due now, and how did the week go
(docs/specs/configuration_detector_spec.md §14.3, owner rulings 2026-11-30).

From 25 to 27 Nov 2026, three of five trading-day BRIEFINGs failed. The Mac
was asleep on battery, launchd started the job in a maintenance wake a few
seconds long, the fetch failed, and nothing tried again. The Sunday
heartbeat read "healthy", because it never watched the BRIEFING.

The wrapper now runs every 5 minutes and on login, and asks this module
first. All times are PT, whatever the Mac's own zone (it changed to New York
on 25 Nov):

  - due window: 3:45 AM to 2:00 PM PT (ruling 1: late until gold's session
    closes);
  - done: a block in the day logs (logs/briefing_*.log) whose header time
    is in today's window and whose exit is 0 (sent) or 3 (market closed);
  - late: sent at or after 4:00 AM PT, when gold's 4-8 AM window opens;
  - missed: a gold trading day (market_basics.is_trading_day) in the last
    7 days with no done block, counted only
    from the first BRIEFING record.

The day logs are the only record: no state file. The header line is written
after the run, so its time is when the BRIEFING was sent.

Usage:
  python3 scripts/briefing_catchup.py decide     # exit 0 RUN, 10 SKIP
  python3 scripts/briefing_catchup.py wait-net [--seconds 120]
  python3 scripts/briefing_catchup.py report     # heartbeat lines
  python3 scripts/briefing_catchup.py stamp      # the run block's header time, PT

`decide` prints four lines for the wrapper: RUN or SKIP, the late flag
(1/0), whether a failure may notify (1/0), and a note for the notification.
Any other exit is a broken check, and the wrapper runs the BRIEFING anyway
(fail open: a broken check must never silence it). INTEL_NOW (ISO 8601 with
an offset) exists for the behavioural tests only; production sets nothing.
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import socket
import sys
import time
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))      # display_time, oanda_feed
import run_count                               # noqa: E402  (zone offsets, launchd lookups)
from market_basics import is_trading_day       # noqa: E402  (gold's one calendar, AF-1)

PT = ZoneInfo("America/Los_Angeles")
DUE = (3, 45)                 # the BRIEFING's time (§14)
ON_TIME_BY = (4, 0)           # gold's 4-8 AM PT window opens
CUTOFF = (14, 0)              # gold's session closes (ruling 1)
SETTLE = timedelta(minutes=15)  # a run started before the cutoff may log just after it
LOOKBACK_DAYS = 7
LABEL = "com.quis.intelligence.briefing"
HDR = re.compile(r"^===== briefing (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) ([A-Z]{3,4}) =====$")
EXIT = re.compile(r"^exit (\d+)$")
DONE_EXITS = {0, 3}


def _at(d: date, hm) -> datetime:
    return datetime(d.year, d.month, d.day, hm[0], hm[1], tzinfo=PT)


def _day(d: date) -> str:
    return f"{d:%a} {d.day} {d:%b}"


def blocks(logs: str) -> list[tuple[datetime, int | None]]:
    """(header time, exit code) of every run block in the day logs, oldest
    first. The exit is None if the block never got its exit line."""
    out = []
    for p in sorted(glob.glob(os.path.join(logs, "briefing_*.log"))):
        cur = None
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.rstrip("\n")
                m = HDR.match(line)
                if m:
                    if m[2] not in run_count.TZ_OFFSETS:
                        raise ValueError(f"{os.path.basename(p)}: unknown zone {m[2]!r}")
                    local = datetime.strptime(m[1], "%Y-%m-%d %H:%M:%S")
                    cur = [(local - timedelta(hours=run_count.TZ_OFFSETS[m[2]]))
                           .replace(tzinfo=timezone.utc), None]
                    out.append(cur)
                    continue
                e = EXIT.match(line)
                if e and cur is not None and cur[1] is None:
                    cur[1] = int(e[1])
    return sorted((t, rc) for t, rc in out)


def day_blocks(bl, d: date):
    lo, hi = _at(d, DUE), _at(d, CUTOFF) + SETTLE
    return [(t, rc) for t, rc in bl if lo <= t < hi]


def done(bl, d: date) -> bool:
    return any(rc in DONE_EXITS for _, rc in day_blocks(bl, d))


def missed(bl, today: date) -> list[date]:
    """Gold trading days (market_basics.is_trading_day, AF-1) in the previous
    LOOKBACK_DAYS with no done block, from the first BRIEFING record on."""
    if not bl:
        return []
    first = min(t for t, _ in bl).astimezone(PT).date()
    days = (today - timedelta(days=k) for k in range(LOOKBACK_DAYS, 0, -1))
    return [d for d in days if is_trading_day(d) and d >= first and not done(bl, d)]


def decide(now: datetime, logs: str) -> dict:
    loc = now.astimezone(PT)
    today = loc.date()
    if not (_at(today, DUE) <= loc < _at(today, CUTOFF)):
        return {"run": False, "why": "outside 3:45 AM - 2:00 PM PT"}
    bl = blocks(logs)
    if done(bl, today):
        return {"run": False, "why": "already done today"}
    failed = [t for t, rc in day_blocks(bl, today) if rc not in DONE_EXITS]
    notes = []
    gone = missed(bl, today)
    if gone:
        notes.append("missed: " + ", ".join(_day(d) for d in gone))
    if failed:
        from display_time import to_display
        notes.append(f"an earlier try failed at {to_display(failed[0], 'time')}")
    return {"run": True, "late": loc >= _at(today, ON_TIME_BY),
            "fail_ok": not failed, "note": " · ".join(notes)}


def oanda_host() -> str:
    from urllib.parse import urlparse
    import oanda_feed
    return urlparse(oanda_feed._base_url()).hostname


def wait_net(seconds: float, host: str, connect=socket.create_connection,
             sleep=time.sleep, clock=time.monotonic) -> bool:
    """True once a TCP connection to host:443 opens; False after `seconds`."""
    end = clock() + seconds
    while True:
        try:
            connect((host, 443), timeout=5).close()
            return True
        except OSError:
            if clock() >= end:
                return False
            sleep(5)


def report(now: datetime | None = None, project: str = ".",
           directory: str | None = None, disabled=None) -> list[str]:
    """Heartbeat lines for the last LOOKBACK_DAYS. Never raises."""
    try:
        now = now or datetime.now(timezone.utc)
        head = f"briefing (last {LOOKBACK_DAYS}d)"
        if not os.path.exists(os.path.join(directory or run_count.agents_dir(),
                                           f"{LABEL}.plist")):
            return [f"{head}: not installed; no runs expected"]
        if disabled is None:
            disabled = run_count.disabled_labels() if directory is None else set()
        if LABEL in disabled:
            return [f"{head}: stopped (launchd job disabled: {LABEL}); no runs expected"]
        bl = blocks(os.path.join(project, "logs"))
        loc = now.astimezone(PT)
        last = loc.date() if loc >= _at(loc.date(), CUTOFF) + SETTLE else loc.date() - timedelta(days=1)
        days = [last - timedelta(days=k) for k in range(LOOKBACK_DAYS - 1, -1, -1)]
        days = [d for d in days if is_trading_day(d)]
        if not bl:
            return [f"{head}: no BRIEFING record at all",
                    f"briefing: SHORTFALL — {len(days)} of {len(days)} trading days missed (no record)"]
        first = min(t for t, _ in bl).astimezone(PT).date()
        parts, gone = [], []
        for d in days:
            if d < first:
                continue
            got = day_blocks(bl, d)
            sent = [t for t, rc in got if rc == 0]
            fails = sum(1 for _, rc in got if rc not in DONE_EXITS)
            if sent:
                state = "on time" if sent[0] < _at(d, ON_TIME_BY) else "late"
            elif any(rc == 3 for _, rc in got):
                state = "market closed"
            else:
                state = "MISSED" + (f" ({fails} failed {'try' if fails == 1 else 'tries'})" if fails else "")
                gone.append(d)
            parts.append(f"{_day(d)} {state}")
        lines = [f"{head}: " + ("; ".join(parts) if parts else "no trading day since the first record")]
        if gone:
            judged = len(parts)
            lines.append(f"briefing: SHORTFALL — {len(gone)} of {judged} trading days missed "
                         f"({', '.join(_day(d) for d in gone)})")
        return lines
    except Exception as e:                  # loud, never a silent pass
        return [f"briefing: BRIEFING CHECK UNAVAILABLE ({e})"]


def _now() -> datetime:
    s = os.environ.get("INTEL_NOW")
    return datetime.fromisoformat(s) if s else datetime.now(timezone.utc)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("decide", "wait-net", "report", "stamp"))
    ap.add_argument("--seconds", type=float, default=120)
    a = ap.parse_args()
    if a.command == "decide":
        d = decide(_now(), "logs")
        if not d["run"]:
            print(f"SKIP\n0\n0\n{d['why']}")
            sys.exit(10)
        print(f"RUN\n{int(d['late'])}\n{int(d['fail_ok'])}\n{d['note']}")
    elif a.command == "wait-net":
        host = oanda_host()
        t0 = time.monotonic()
        ok = wait_net(a.seconds, host)
        print(f"network: {host} {'reachable' if ok else 'NOT reachable'} "
              f"after {time.monotonic() - t0:.0f}s")
        sys.exit(0 if ok else 1)
    elif a.command == "stamp":
        print(_now().astimezone(PT).strftime("%Y-%m-%d %H:%M:%S %Z"))
    else:
        print("\n".join(report(_now())))
