#!/bin/bash
# scheduled_trend_record.sh
# ─────────────────────────
# The monthly trend record (docs/specs/trend_record_spec.md): one line on the
# first day of each month that gold trades, due from 4:00 AM PT, and the
# finished month's result after that day's 2:00 PM PT close. launchd starts
# this every 5 minutes; scripts/run_trend_record.py decides whether anything
# is owed, and when nothing is, this exits with nothing written.
#
# It sends NOTHING to the phone, on success or on failure (owner, 17 Dec
# 2026: "no phone message"). A failure shows in the day's log, in Sunday's
# heartbeat and, once a run gets as far as the sources, on the page
# (logs/trend/latest.txt). With no network, or off main, the page is not
# touched and still names the month it was written for. For the
# same reason it checks the branch itself and does not call the live guard,
# like scheduled_desks.sh: the briefing's own guard reports a checkout that is
# off main, and code on another branch never writes this record.
# Always exits 0 so launchd never enters an error state.

# INTEL_PROJ exists for the behavioral tests only; launchd sets nothing,
# so production always uses the path below.
PROJ="${INTEL_PROJ:-/Users/quis/Intelligence Framework}"
cd "$PROJ" || exit 0
[ -f "venv/bin/activate" ] && source "venv/bin/activate"
mkdir -p logs

# OANDA credentials come from .env when present.
if [ -z "${INTEL_NO_ENV_FILE:-}" ] && [ -f "$PROJ/.env" ]; then
    set -a; . "$PROJ/.env"; set +a
fi

LOG="logs/trend_$(date +%F).log"

python3 scripts/run_trend_record.py due >/dev/null 2>&1
DRC=$?
[ "$DRC" -eq 10 ] && exit 0          # nothing owed: the usual slot
if [ "$DRC" -ne 0 ]; then
    # Fail open: a broken check must never silence the record.
    echo "due check failed (exit $DRC); running anyway" >> "$LOG"
fi

# The record is written from main only. Not a git checkout at all is a test copy.
if git -C "$PROJ" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    BRANCH="$(git -C "$PROJ" symbolic-ref --short -q HEAD 2>/dev/null)"
    if [ "$BRANCH" != "main" ]; then
        MSG="trend record not run: the live checkout is not on main"
        grep -qF "$MSG" "$LOG" 2>/dev/null || echo "$MSG" >> "$LOG"
        exit 0
    fi
fi

# A wake from sleep can start this seconds before the network is back. After
# the 2:00 PM PT close one failed run would end the month as NO DATA, so wait,
# and if the network does not come, leave it for the next slot.
[ -x /usr/bin/caffeinate ] && /usr/bin/caffeinate -i -w $$ >/dev/null 2>&1 &
if [ "${INTEL_NET_WAIT:-120}" != "0" ]; then
    NET="$(python3 scripts/briefing_catchup.py wait-net --seconds "${INTEL_NET_WAIT:-120}" 2>&1)"
    if [ $? -ne 0 ]; then
        {
            printf '%s\n' "$NET"
            echo "trend record not run: will try again at the next slot ($(date '+%Y-%m-%d %H:%M:%S %Z'))"
        } >> "$LOG"
        exit 0
    fi
fi

OUT="$(python3 scripts/run_trend_record.py run 2>&1)"
RC=$?
{
    echo "===== trend record $(date '+%Y-%m-%d %H:%M:%S %Z') ====="
    printf '%s\n' "$OUT"
    echo "exit $RC"
    echo
} >> "$LOG"
exit 0
