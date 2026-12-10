#!/bin/bash
# scheduled_release_actuals.sh
# ────────────────────────────
# RAF-1 (docs/specs/release_actuals_spec.md): fetch the actual figures of
# covered US releases right after release, retrying until they arrive.
# launchd starts this every 60 seconds. release_actuals.py decides whether
# anything is due; when nothing is, this exits with nothing written or sent.
# Each finished release sends ONE "NUMBERS" notification (ruling D3, exempt
# from ALERTS_MUTED in scripts/notify.sh). A failed run is logged every time
# and notified at most once a day, so a broken job is never silent and never
# a once-a-minute alarm. Always exits 0 so launchd never enters an error state.

# INTEL_PROJ exists for the behavioral tests only; launchd sets nothing,
# so production always uses the path below.
PROJ="${INTEL_PROJ:-/Users/quis/Intelligence Framework}"
cd "$PROJ" || exit 0
[ -f "venv/bin/activate" ] && source "venv/bin/activate"
mkdir -p logs

# BLS_API_KEY (ruling D2) comes from .env when present.
if [ -z "${INTEL_NO_ENV_FILE:-}" ] && [ -f "$PROJ/.env" ]; then
    set -a; . "$PROJ/.env"; set +a
fi

. "$PROJ/scripts/notify.sh"
LOG="logs/release_actuals_$(date +%F).log"

DUE="$(python3 release_actuals.py due 2>&1)"
DRC=$?
[ "$DRC" -eq 10 ] && exit 0          # nothing due: the usual minute

. "$PROJ/scripts/live_guard.sh"
live_guard "$LOG"

NOTES="logs/.release_actuals_notes"
rm -f "$NOTES"
if [ "$DRC" -eq 0 ]; then
    OUT="$(python3 release_actuals.py run --notify-out "$NOTES" 2>&1)"
    RC=$?
else
    OUT="$DUE"; RC=$DRC
fi
{
    echo "===== release actuals $(date '+%Y-%m-%d %H:%M:%S %Z') ====="
    printf '%s\n' "$OUT"
    echo "exit $RC"
    echo
} >> "$LOG"

if [ "$RC" -eq 0 ] || [ "$RC" -eq 10 ]; then
    if [ -s "$NOTES" ]; then
        while IFS= read -r MSG || [ -n "$MSG" ]; do
            [ -n "$MSG" ] && notify NUMBERS "$MSG" "$LOG" "XAU_USD"
        done < "$NOTES"
    fi
elif ! grep -q '^RELEASE ACTUALS FAILURE SENT' "$LOG" 2>/dev/null; then
    echo "RELEASE ACTUALS FAILURE SENT" >> "$LOG"
    WHY="$(printf '%s\n' "$OUT" | grep -v '^[[:space:]]*$' | tail -n 1 | cut -c1-160)"
    notify NUMBERS "RELEASE NUMBERS JOB FAILED (exit $RC): $WHY" "$LOG" "XAU_USD"
fi
rm -f "$NOTES"
exit 0
