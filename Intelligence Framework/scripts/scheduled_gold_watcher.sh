#!/bin/bash
# scheduled_gold_watcher.sh
# ─────────────────────────
# The gold watcher (docs/specs/gold_watcher_spec.md, GW-1): the owner's frozen
# with-trend pullback rule on live gold candles. launchd starts this every 15
# minutes; scripts/run_gold_watcher.py decides whether a run is due (gold
# open; once after each close; held messages due), and when it is not, this
# exits with nothing written or sent.
#
# A run writes the record, the page (logs/watcher/latest.txt) and an outbox
# (logs/watcher/outbox.txt): one block per new message, headed "=== <key>".
# Python never sends. This wrapper sends each block by iMessage
# (scripts/imessage.sh, the only caller allowed: tests/test_notify_helper.py)
# and, when that fails for any reason, the same text as a Mac banner through
# notify.sh (subtitle WATCHER). Either way it reports back with
#   run_gold_watcher.py sent "<key>" SENT|"FELL BACK"
# so watcher_messages.csv holds what happened; a FELL BACK is in Sunday's
# heartbeat. Mute is decided when a message is queued (§2.9 item 5): a muted
# message never reaches the outbox.
#
# The outbox is deleted BEFORE each run, so a message is only ever sent by
# the run that queued it: a stale outbox (a crash, a run that did not finish)
# is never sent again. A queued message that was never reported sent is shown
# on the page and in the heartbeat, never retried (it can never go twice).
#
# The recipient (IMESSAGE_TO, from .env) is never printed or logged here.
#
# The record is written from main only, like the trend record: code on another
# branch never writes evidence. Off main this logs it once a day and stops; the
# briefing's own guard reports the branch each morning. On main the live
# guard still checks for unreviewed code edits.
# Always exits 0 so launchd never enters an error state.

# INTEL_PROJ exists for the behavioral tests only; launchd sets nothing,
# so production always uses the path below.
PROJ="${INTEL_PROJ:-/Users/quis/Intelligence Framework}"
cd "$PROJ" || exit 0
[ -f "venv/bin/activate" ] && source "venv/bin/activate"
mkdir -p logs/watcher

# OANDA credentials and IMESSAGE_TO come from .env when present.
if [ -z "${INTEL_NO_ENV_FILE:-}" ] && [ -f "$PROJ/.env" ]; then
    set -a; . "$PROJ/.env"; set +a
fi

. "$PROJ/scripts/notify.sh"
LOG="logs/watcher_$(date +%F).log"
OUTBOX="logs/watcher/outbox.txt"

python3 scripts/run_gold_watcher.py due >/dev/null 2>&1
DRC=$?
[ "$DRC" -eq 10 ] && exit 0          # not due: the usual slot while gold is closed
if [ "$DRC" -ne 0 ]; then
    # Fail open: a broken check must never silence the watcher.
    echo "due check failed (exit $DRC); running anyway" >> "$LOG"
fi

# The record is written from main only. Not a git checkout at all is a test copy.
if git -C "$PROJ" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    BRANCH="$(git -C "$PROJ" symbolic-ref --short -q HEAD 2>/dev/null)"
    if [ "$BRANCH" != "main" ]; then
        MSG="gold watcher not run: the live checkout is not on main"
        grep -qF "$MSG" "$LOG" 2>/dev/null || echo "$MSG" >> "$LOG"
        exit 0
    fi
fi
. "$PROJ/scripts/live_guard.sh"
live_guard "$LOG"

# A wake from sleep can start this seconds before the network is back: wait,
# and if the network does not come, leave the run for the next slot.
[ -x /usr/bin/caffeinate ] && /usr/bin/caffeinate -i -w $$ >/dev/null 2>&1 &
if [ "${INTEL_NET_WAIT:-120}" != "0" ]; then
    NET="$(python3 scripts/briefing_catchup.py wait-net --seconds "${INTEL_NET_WAIT:-120}" 2>&1)"
    if [ $? -ne 0 ]; then
        {
            printf '%s\n' "$NET"
            echo "gold watcher not run: will try again at the next slot ($(date '+%Y-%m-%d %H:%M:%S %Z'))"
        } >> "$LOG"
        exit 0
    fi
fi

rm -f "$OUTBOX"
OUT="$(python3 scripts/run_gold_watcher.py run 2>&1)"
RC=$?
{
    echo "===== gold watcher $(date '+%Y-%m-%d %H:%M:%S %Z') ====="
    printf '%s\n' "$OUT"
    echo "exit $RC"
} >> "$LOG"

# send_one KEY TEXT: iMessage, else a Mac banner; then report which.
send_one() {
    _so_key="$1"; _so_text="$2"
    _so_err="$(PROJ="$PROJ" /bin/bash "$PROJ/scripts/imessage.sh" "$_so_text" 2>&1 >/dev/null)"
    _so_rc=$?
    # imessage.sh never names the recipient; this keeps it so if that changes.
    if [ -n "${IMESSAGE_TO:-}" ]; then
        case "$_so_err" in
            *"$IMESSAGE_TO"*) _so_err="(its reason was withheld: it named the recipient)" ;;
        esac
    fi
    if [ "$_so_rc" -eq 0 ]; then
        _so_status="SENT"
        echo "SENT by iMessage: $_so_key" >> "$LOG"
    else
        notify "WATCHER" "$_so_text" "$LOG"
        _so_status="FELL BACK"
        {
            echo "FELL BACK: $_so_key: the iMessage failed (imessage exit $_so_rc: ${_so_err:-no reason given}); sent as a Mac banner instead. The message:"
            printf '%s\n' "$_so_text"
        } >> "$LOG"
    fi
    _so_rep="$(python3 scripts/run_gold_watcher.py sent "$_so_key" "$_so_status" 2>&1)" \
        || printf 'REPORT FAILED for %s (%s): %s\n' "$_so_key" "$_so_status" "$_so_rep" >> "$LOG"
    return 0
}

# Whatever the run's exit, its outbox holds only what it queued this run.
if [ -s "$OUTBOX" ]; then
    KEY=""; TEXT=""; HAVE=0; FIRST=0
    while IFS= read -r LINE || [ -n "$LINE" ]; do
        case "$LINE" in
            "=== "*)
                [ "$HAVE" -eq 1 ] && send_one "$KEY" "$TEXT" </dev/null
                KEY="${LINE#=== }"; TEXT=""; HAVE=1; FIRST=1
                ;;
            *)
                if [ "$HAVE" -eq 1 ]; then
                    if [ "$FIRST" -eq 1 ]; then
                        TEXT="$LINE"; FIRST=0
                    else
                        TEXT="$TEXT
$LINE"
                    fi
                fi
                ;;
        esac
    done < "$OUTBOX"
    [ "$HAVE" -eq 1 ] && send_one "$KEY" "$TEXT" </dev/null
fi
rm -f "$OUTBOX"
echo >> "$LOG"
exit 0
