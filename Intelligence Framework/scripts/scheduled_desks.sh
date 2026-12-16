#!/bin/bash
# scheduled_desks.sh
# ──────────────────
# The information desks (docs/specs/information_desks_design.md §6): six
# desk reports once every weekday morning gold is open, due from 3:35 AM PT,
# ten minutes before the briefing. launchd starts this every 5 minutes;
# scripts/run_desks.py decides whether today's run is still owed, and when
# it is not, this exits with nothing written.
#
# The desks send NOTHING to the phone, on success or on failure. A failed
# desk shows on the page and in Sunday's heartbeat. For the same reason this
# wrapper checks the branch itself and does not call the live guard: on a
# morning the live checkout is off main, the briefing's own guard says so
# ten minutes later (3:45 AM PT), and the desks simply do not run (code on
# another branch never writes evidence). Known cost: an unreviewed edit made
# on main itself is not checked here; the briefing's guard reports it after
# the desks have run.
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

LOG="logs/desks_$(date +%F).log"

python3 scripts/run_desks.py due >/dev/null 2>&1
DRC=$?
[ "$DRC" -eq 10 ] && exit 0          # not due: the usual slot
if [ "$DRC" -ne 0 ]; then
    # Fail open: a broken check must never silence the desks.
    echo "due check failed (exit $DRC); running anyway" >> "$LOG"
fi

# The desks run from main only. Not a git checkout at all is a test copy.
if git -C "$PROJ" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    BRANCH="$(git -C "$PROJ" symbolic-ref --short -q HEAD 2>/dev/null)"
    if [ "$BRANCH" != "main" ]; then
        MSG="desks not run: the live checkout is not on main"
        grep -qF "$MSG" "$LOG" 2>/dev/null || echo "$MSG" >> "$LOG"
        exit 0
    fi
fi

# A wake from sleep can start this seconds before the network is back. A run
# then would spend the day's one run on six NO DATA rows, so wait, and if the
# network does not come, leave the run for the next slot.
[ -x /usr/bin/caffeinate ] && /usr/bin/caffeinate -i -w $$ >/dev/null 2>&1 &
if [ "${INTEL_NET_WAIT:-120}" != "0" ]; then
    NET="$(python3 scripts/briefing_catchup.py wait-net --seconds "${INTEL_NET_WAIT:-120}" 2>&1)"
    if [ $? -ne 0 ]; then
        {
            printf '%s\n' "$NET"
            echo "desks not run: will try again at the next slot ($(date '+%Y-%m-%d %H:%M:%S %Z'))"
        } >> "$LOG"
        exit 0
    fi
fi

OUT="$(python3 scripts/run_desks.py run 2>&1)"
RC=$?
{
    echo "===== desks $(date '+%Y-%m-%d %H:%M:%S %Z') ====="
    printf '%s\n' "$OUT"
    echo "exit $RC"
    echo
} >> "$LOG"
exit 0
