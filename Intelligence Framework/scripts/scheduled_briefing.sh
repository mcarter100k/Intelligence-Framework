#!/bin/bash
# scheduled_briefing.sh
# ─────────────────────
# The gold BRIEFING, 3:45 AM PT (docs/specs/configuration_detector_spec.md
# §14, §14.2). Runs gold_briefing.py, appends its full text to the day log,
# and sends one BRIEFING notification whose click opens that log. BRIEFING
# is exempt from ALERTS_MUTED (scripts/notify.sh). A closed market is
# silent; a failed input is sent as a failed BRIEFING, never as a quiet
# morning. Always exits 0 so launchd never enters an error state.
#
# Catch-up (§14.3, owner rulings 2026-11-30). launchd starts this every 5
# minutes and at login. scripts/briefing_catchup.py decides, in PT, whether
# today's BRIEFING is still due (3:45 AM to 2:00 PM PT, until one is sent or
# the market is closed). Not due: exit with nothing written or sent. A
# broken check runs the BRIEFING anyway and says so in the day log.

# INTEL_PROJ exists for the behavioral tests only; launchd sets nothing,
# so production always uses the path below.
PROJ="${INTEL_PROJ:-/Users/quis/Intelligence Framework}"
cd "$PROJ" || exit 0
[ -f "venv/bin/activate" ] && source "venv/bin/activate"
mkdir -p logs

if [ -z "${INTEL_NO_ENV_FILE:-}" ] && [ -f "$PROJ/.env" ]; then
    set -a; . "$PROJ/.env"; set +a
fi

. "$PROJ/scripts/notify.sh"

LOG="logs/briefing_$(date +%F).log"

DEC="$(python3 scripts/briefing_catchup.py decide 2>&1)"
DRC=$?
LATE=0; FAILOK=1; NOTE=""
if [ "$DRC" -eq 10 ]; then
    exit 0                       # not due, or already done today
elif [ "$DRC" -eq 0 ]; then
    LATE="$(printf '%s\n' "$DEC" | sed -n 2p)"
    FAILOK="$(printf '%s\n' "$DEC" | sed -n 3p)"
    NOTE="$(printf '%s\n' "$DEC" | sed -n 4p)"
else
    printf '##ALERT## catch-up check failed (exit %s); running the BRIEFING anyway:\n%s\n' \
        "$DRC" "$DEC" >> "$LOG"
fi

. "$PROJ/scripts/live_guard.sh"
live_guard "$LOG"

# Give the network up to 2 minutes of awake time (time.monotonic does not
# count sleep): the 25-27 Nov runs failed seconds into a maintenance wake.
# The BRIEFING runs either way. caffeinate only stops idle sleep while the
# Mac is fully awake; it does NOT hold a dark wake open on battery (spec
# §14.3a: 683 of 1,273 such sleeps happened under the same assertion). The
# retries are the fix. INTEL_NET_WAIT=0 is for the behavioural tests only.
[ -x /usr/bin/caffeinate ] && /usr/bin/caffeinate -i -w $$ >/dev/null 2>&1 &
NET=""
if [ "${INTEL_NET_WAIT:-120}" != "0" ]; then
    NET="$(python3 scripts/briefing_catchup.py wait-net --seconds "${INTEL_NET_WAIT:-120}" 2>&1)"
fi

SUM="logs/.briefing_summary"
rm -f "$SUM"
OUT="$(python3 gold_briefing.py --summary-out "$SUM" 2>&1)"
RC=$?
# The header is the send time, in PT: the catch-up check reads it back.
STAMP="$(python3 scripts/briefing_catchup.py stamp 2>/dev/null)"
[ -n "$STAMP" ] || STAMP="$(date '+%Y-%m-%d %H:%M:%S %Z')"
{
    echo "===== briefing $STAMP ====="
    [ -n "$NET" ] && printf '%s\n' "$NET"
    printf '%s\n' "$OUT"
    [ -n "$NOTE" ] && printf 'catch-up: %s\n' "$NOTE"
    if [ "$RC" -ne 0 ] && [ "$RC" -ne 3 ] && [ "$FAILOK" != "1" ]; then
        echo "not sent: today's first failure was already sent"
    fi
    echo "exit $RC"
    echo
} >> "$LOG"

# The latest BRIEFING on demand (spec §14.4, ruling W2): regenerated after
# every due run, so its first line's date is the "it didn't run" signal.
# A failure here is logged and never breaks the run.
python3 scripts/briefing_view.py write logs/latest_briefing.log --logs logs >/dev/null 2>&1 \
    || echo "latest view not written (scripts/briefing_view.py failed)" >> "$LOG"

if [ "$RC" -eq 0 ] && [ -s "$SUM" ]; then
    MSG="$(head -n 1 "$SUM")"
    [ "$LATE" = "1" ] && MSG="LATE (due 3:45 AM PT) · $MSG"
    [ -n "$NOTE" ] && MSG="$MSG · $NOTE"
    notify BRIEFING "$MSG" "$LOG" "XAU_USD"
elif [ "$RC" -eq 3 ]; then
    :    # gold's market is closed: the BRIEFING stays silent (§14)
elif [ "$FAILOK" = "1" ]; then
    WHY="$(printf '%s\n' "$OUT" | grep -m1 '^BRIEFING FAILED' | sed 's/^BRIEFING FAILED: //')"
    [ -n "$WHY" ] || WHY="exit $RC: $(printf '%s\n' "$OUT" | tail -n 1)"
    notify BRIEFING "BRIEFING FAILED: $(printf '%s' "$WHY" | cut -c1-200)" "$LOG" "XAU_USD"
fi
rm -f "$SUM"
exit 0
