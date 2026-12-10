# Spec: heartbeat — the system must be unable to die silently (Spec A, Branch 3)

**Status:** team-directed 2026-09-09 (post-audit directive), ranked above the
wealth specs. Root cause being closed: 39 days of failing runs that fired no
notification and exited 0, indistinguishable from a healthy quiet market
(validation_log 2026-09-09, outage post-mortem).
**Branch:** `feat/heartbeat`.
Merge held for team review.

## Item 0 — credential delivery to launchd context (prerequisite, added at build)

**Added by the builder, flagged for review:** the directive's Gate 2 demands a
real healthy run staying silent — impossible while launchd starts wrappers in
a bare env and the credentials live only in the interactive shell (the outage
root cause, still live at build time: the 2026-09-08 18:15 scheduled run
failed). Fix, smallest possible: the wrappers source the project's existing
gitignored secrets file before running Python —

    set -a; . "$PROJ/.env"; set +a     # skipped when INTEL_NO_ENV_FILE=1

and `OANDA_API_KEY` / `OANDA_ACCOUNT_ID` are added to `.env` (values taken
from the working shell environment; file is gitignored, already the
designated secrets location, holding ALPHA_VANTAGE_API_KEY since May).
`oanda_feed` is untouched — it keeps reading `os.environ` only.
`INTEL_NO_ENV_FILE=1` is the documented test/ops knob that skips sourcing so
a failure can be forced deliberately (Gate 2) without touching `.env`.

## Items 1 and 2 — removed 2026-12-10

Item 1 (error-state alerting for the old brief and grader wrappers, through
`scripts/health_state.py`) and Item 2 (the grader's loud early exit) covered
the retired currency-pair framework's brief and grader. Both were removed
with it (owner ruling 2026-12-10: the repo is gold only); the original text
is in git history at 9e97244.

## Item 3 — weekly proof-of-life (positive confirmation; silence becomes signal)

`scripts/weekly_heartbeat.sh` + `scripts/launchd/
com.quis.intelligence.heartbeat.plist` (Sunday 12:30 local, after the 12:00
calendar fetch; logs to `logs/heartbeat_<date>.log`, launchd stdio to
`logs/launchd_heartbeat.*`). Every Sunday it ALWAYS notifies, healthy or
not. What the report checks today is listed in `scripts/weekly_heartbeat.sh`
(the checks of the retired framework's brief, grader and shadow ledger were
removed with it on 2026-12-10). A missing Sunday notification is
itself the alarm — that is the point.

## Gates

- **Gate 2 (REALITY):** a real weekly_heartbeat.sh run producing the
  actual notification and log, and `launchctl list` showing the heartbeat
  job loaded. (The forced-failure and recovery runs of the old wrappers went
  with Item 1.)
- **Gate 3 (PENDING LIVE CONFIRMATION):** first Sunday heartbeat
  notification fired by launchd.
