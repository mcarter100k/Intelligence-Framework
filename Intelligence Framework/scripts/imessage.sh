#!/bin/bash
# imessage.sh — send one iMessage to the owner's phone through the Mac's
# Messages app (docs/specs/gold_watcher_spec.md §2.9 item 1; owner, 17 Dec
# 2026: "imessage to my phone").
#
#   imessage.sh "<text>"     send <text>
#   imessage.sh --test       send a fixed test text (the one-time setup)
#
# The recipient is $IMESSAGE_TO, from the environment (the wrappers source
# .env). It is NEVER printed, logged or put in a message: osascript's own
# output can name it ("Can't get participant ..."), so that output is
# swallowed and only its error number is reported.
#
# The text and the recipient reach the AppleScript as `on run argv`
# arguments, never spliced into its source, so quotes and new lines are safe.
#
# Time limit: the send is killed after IMESSAGE_TIMEOUT_SECS (default 20)
# seconds. macOS asks once whether a program may control Messages, and a
# scheduled run must never hang on that dialog (the reason notify.sh has the
# same guard). bash 3.2 has no `timeout`, so a watchdog polls a background
# osascript.
#
# A send from anywhere but the live checkout is marked TEST COPY, as
# notify.sh does (docs/specs/live_guard_tiers_spec.md, ruling Y3). The mute
# switch is not this script's job: the caller decides whether to send.
#
# Exit codes: 0 sent; 1 usage; 2 no recipient (osascript not called);
#             3 osascript failed; 4 timed out.
# This script does NOT fall back to a banner; the caller does (notify.sh).

TEST_TEXT="Gold watcher test message. If you can read this on your phone, iMessage works."
# The live checkout's path (the wrappers' default PROJ). The environment
# variable exists for the behavioural tests only; launchd sets nothing.
INTEL_LIVE_PROJ_PATH="${INTEL_LIVE_PROJ_PATH:-/Users/quis/Intelligence Framework}"

_im_cap="${IMESSAGE_TIMEOUT_SECS:-20}"
case "$_im_cap" in
    ''|*[!0-9]*) _im_cap=20 ;;           # not a whole number: never "no cap"
esac
[ "$_im_cap" -gt 0 ] 2>/dev/null || _im_cap=20

if [ "$#" -ne 1 ] || [ -z "$1" ]; then
    echo 'usage: imessage.sh "<text>" | imessage.sh --test' >&2
    exit 1
fi
if [ "$1" = "--test" ]; then
    _im_text="$TEST_TEXT"
else
    _im_text="$1"
fi

if [ -z "${IMESSAGE_TO:-}" ]; then
    echo "iMessage not sent: no recipient (IMESSAGE_TO is not set in .env)." >&2
    exit 2
fi

if [ -n "${PROJ:-}" ] && [ "$PROJ" != "$INTEL_LIVE_PROJ_PATH" ]; then
    _im_text="TEST COPY, not the live system · $_im_text"
fi

_im_err="$(mktemp "${TMPDIR:-/tmp}/imessage.XXXXXX")" || {
    echo "iMessage not sent: could not make a temporary file." >&2
    exit 3
}
trap 'rm -f "$_im_err"' EXIT

osascript \
    -e 'on run argv' \
    -e '    set theText to item 1 of argv' \
    -e '    set theRecipient to item 2 of argv' \
    -e '    tell application "Messages"' \
    -e '        set theService to 1st account whose service type = iMessage' \
    -e '        set theBuddy to participant theRecipient of theService' \
    -e '        send theText to theBuddy' \
    -e '    end tell' \
    -e 'end run' \
    "$_im_text" "$IMESSAGE_TO" </dev/null >"$_im_err" 2>&1 &
_im_pid=$!

# Poll in fifths of a second, so a quick send returns quickly.
_im_ticks=$((_im_cap * 5))
_im_i=0
while kill -0 "$_im_pid" 2>/dev/null && [ "$_im_i" -lt "$_im_ticks" ]; do
    sleep 0.2; _im_i=$((_im_i + 1))
done

if kill -0 "$_im_pid" 2>/dev/null; then
    kill "$_im_pid" 2>/dev/null
    _im_j=0
    while kill -0 "$_im_pid" 2>/dev/null && [ "$_im_j" -lt 10 ]; do
        sleep 0.2; _im_j=$((_im_j + 1))
    done
    kill -9 "$_im_pid" 2>/dev/null
    wait "$_im_pid" 2>/dev/null
    echo "iMessage not sent: Messages did not answer within ${_im_cap} seconds (a permission dialog may be waiting)." >&2
    exit 4
fi

wait "$_im_pid"
_im_rc=$?
if [ "$_im_rc" -ne 0 ]; then
    # Only the AppleScript error number, e.g. (-1743) "not allowed to
    # control Messages". The rest of the output may name the recipient.
    _im_code="$(grep -o '(-[0-9][0-9]*)' "$_im_err" 2>/dev/null | tail -1)"
    echo "iMessage not sent: osascript failed (exit ${_im_rc}${_im_code:+, error $_im_code})." >&2
    exit 3
fi
echo "iMessage sent."
exit 0
