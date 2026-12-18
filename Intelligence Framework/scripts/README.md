# scripts/

Paths here are fixed: the launchd plists in `launchd/` name the wrappers by
path, and the installed copies in `~/Library/LaunchAgents` must match. If a
wrapper is ever renamed, update the plists and `launchd/install.sh`, re-run
it, and add a Gate 3 PENDING entry until the next scheduled run fires.

## Scheduled jobs (run by launchd, Pacific time)

| Wrapper | When | What it does |
|---|---|---|
| `scheduled_briefing.sh` | every 5 minutes; sends once a day | The gold BRIEFING (`gold_briefing.py`), with catch-up if a run was missed (`briefing_catchup.py`) |
| `scheduled_desks.sh` | every 5 minutes; runs once a day from 3:35 AM PT | The six information desks (`run_desks.py` → `desks/`): six rows in `desk_reports.csv` and the page `logs/desks/latest.txt`. Sends no notification; off `main` it does not run |
| `scheduled_trend_record.sh` | every 5 minutes; writes once a month, from 4:00 AM PT on the first day gold trades | The monthly trend record (`run_trend_record.py` → `trend_record.py`): one line in `trend_record.csv`, last month's result in `trend_results.csv` after 2:00 PM PT, and the page `logs/trend/latest.txt`. Sends no notification; off `main` it does not run |
| `scheduled_gold_watcher.sh` | every 15 minutes (at :01, :16, :31, :46); runs while gold is open and once after each close | The gold watcher (`run_gold_watcher.py` → `gold_watcher.py` → `gold_pullback_rule.py`): the forward record of the owner's with-trend pullback rule in the `pullback_*` files (`practice_*` before 4 Jan 2027), the page `logs/watcher/latest.txt`, and each new stage sent once by iMessage (`imessage.sh`), or as a WATCHER banner if the iMessage fails. Places no trades; off `main` it does not run |
| `scheduled_release_actuals.sh` | every minute | Fetches the actual figures after each covered US release and sends NUMBERS (`release_actuals.py`) |
| `scheduled_calendar.sh` | Sunday 12:00 PM | Refreshes the news calendar (high-impact US events) |
| `weekly_heartbeat.sh` | Sunday 12:30 PM | Weekly health report; always notifies |

## Sourced by the wrappers

- `notify.sh`: sends a notification (terminal-notifier, with an osascript fallback). Sends nothing while `ALERTS_MUTED` exists in the project folder (`touch ALERTS_MUTED` to mute, `rm ALERTS_MUTED` to unmute), except the exempt categories; each muted alert is written to its log instead (docs/specs/alert_mute_spec.md).
- `live_guard.sh`: alerts if the live checkout is not on `main`, or if any tracked code file (`*.py`, `*.sh`) in it differs from `main` (naming the files and marking Python that does not parse; incident I31).

## Called by the wrappers

- `briefing_catchup.py`: is the BRIEFING due now, and how the week went, for the heartbeat.
- `briefing_view.py`: `logs/latest_briefing.log`, the latest BRIEFING with when it last ran shown first.
- `notification_ledger.py`: one row in `notification_log.csv` per notification sent.
- `run_desks.py`: the information desks' command line: `due` (is today's run still owed), `run` (run the six desks once and print the page) and `report` (the desks' lines for the heartbeat). Protected, like `desks/`.
- `run_trend_record.py`: the monthly trend record's command line: `due`, `run` and `report` (its lines for the heartbeat).
- `run_gold_watcher.py`: the gold watcher's command line: `due`, `run` (one run: the record, the messages' outbox, the page), `sent "<key>" SENT|"FELL BACK"` (the wrapper's report on each message), `report` (prints the page) and `heartbeat` (its lines for the heartbeat). Protected, like `gold_watcher.py`.
- `imessage.sh`: sends one iMessage to `IMESSAGE_TO` (from `.env`, never printed) through Messages, cut off after 20 seconds; `--test` sends a test text (the one-time setup). Only `scheduled_gold_watcher.sh` may call it.
- `artifact_freshness.py`: flags an artifact that has stopped being written (the calendar, the desk reports), and lists the event-driven files it does not time (the trend record, the gold watcher's files: their own heartbeat lines watch them).
- `run_count.py`: launchd helpers for the BRIEFING checks.
- `skill_freshness.py`: hashes each installed skill (`~/.claude/skills`) against a fresh build of its source in `foundation/`, for the heartbeat; reports SKILL DRIFT, never repairs it (docs/specs/skill_freshness_spec.md). Runnable by hand: `python3 scripts/skill_freshness.py`.

## Manual tools

- `reality_run.py`: runs real code on real data with every side effect neutralized (the Gate 2 tool); fails if the project changed.
- `week_ahead.py`: the Sunday gold week-ahead data file (`--out PATH`, `--now` for replays): price, volatility, the 13-week direction, last week, the qualifying levels, the coming week's high-impact US releases with their 2026 gold reactions, the clock and the evidence to keep in mind, each with its source. Read-only; writes only PATH, atomically. Not scheduled.
- `backup_ledgers.py`: hash-checked copies of the gold ledgers (`notification_log.csv`, `release_actuals_log.csv`, `desk_reports.csv`, `trend_record.csv`, `trend_results.csv`, and the gold watcher's eight files) into `backups/<UTC stamp>/`. Not scheduled.
- `launchd/install.sh`, `launchd/uninstall.sh`: install or remove the scheduled jobs.
