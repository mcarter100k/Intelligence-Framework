# notify.sh — shared notification helper (docs/specs/notify_click_through_spec.md)
# Sourced by the scheduled wrappers. Requires $PROJ to be set by the caller.
#
#   notify <SUBTITLE> <MESSAGE> <LOG-RELPATH> [PAIRS] [DECISION-STATE] [RECORD-LOG]
#
# SUBTITLE is the category (BRIEFING / NUMBERS / HEARTBEAT / LIVE BRANCH /
# ALERT, and the gold ARRIVAL / RELEASE / BREAK / LEVEL BREAK alerts; WATCHER is
# the gold watcher's banner when its iMessage fails, scripts/scheduled_gold_watcher.sh).
# PAIRS is the instrument (XAU_USD) or empty.
# Every notification actually sent (the send command exited 0) is recorded
# in notification_log.csv with PAIRS and DECISION-STATE
# (docs/specs/notification_ledger_spec.md). A failed ledger write is
# appended to RECORD-LOG (default: LOG-RELPATH), never dropped. A caller whose
# click target is a regenerated view passes the day log here, so
# the failure never lands in a file the next run overwrites (team review
# 2026-11-05, defect 4).
# The message ALWAYS gets a "→ <log>" pointer appended, so the osascript
# fallback (which cannot open anything on click) still says where to look.
#
# Uses terminal-notifier (click opens the day's log) when the binary exists,
# under a bounded watchdog: macOS 13 blocks the FIRST post until the user
# authorizes notifications for terminal-notifier — a scheduled run must never
# hang on that dialog. A hung or failing post falls back to osascript, so a
# notification is never silently lost. Always returns 0 (exit-0 discipline).
# Muted while $PROJ/ALERTS_MUTED exists (docs/specs/alert_mute_spec.md),
# except the five gold alert categories, HEARTBEAT, LIVE BRANCH and NUMBERS below.
# A notification sent from anywhere but the live checkout is marked TEST COPY
# (docs/specs/live_guard_tiers_spec.md, ruling Y3; incident I35).

TN_BIN="$HOME/Applications/terminal-notifier.app/Contents/MacOS/terminal-notifier"
NOTIFY_WATCHDOG_SECS="${NOTIFY_WATCHDOG_SECS:-15}"
# The live checkout's path (the wrappers' default PROJ). The environment
# variable exists for the behavioural tests only; launchd sets nothing.
INTEL_LIVE_PROJ_PATH="${INTEL_LIVE_PROJ_PATH:-/Users/quis/Intelligence Framework}"

# 0 when $PROJ is the live checkout; anything else is a test copy.
_nt_is_live() { [ "$PROJ" = "$INTEL_LIVE_PROJ_PATH" ]; }

_nt_record() {
    _nt_err="$(python3 "$PROJ/scripts/notification_ledger.py" "$PROJ" "$_nt_sub" \
               "$_nt_pairs" "$_nt_state" "$_nt_text" 2>&1 >/dev/null)" \
        || printf 'NOTIFICATION LEDGER WRITE FAILED: %s\n' "$_nt_err" >> "$PROJ/$_nt_rec"
    return 0
}

notify() {
    _nt_sub="$1"; _nt_msg="$2"; _nt_log="$3"; _nt_pairs="${4:-}"; _nt_state="${5:-}"
    _nt_rec="${6:-$3}"
    _nt_title="Intelligence Framework"
    if ! _nt_is_live; then
        _nt_title="Intelligence Framework · TEST COPY"
        _nt_msg="TEST COPY, not the live system · $_nt_msg"
    fi
    # Trims count characters, not bytes: launchd sets no locale, and a byte
    # cut split the "→" of a 2026-11-30 LATE BRIEFING into invalid text.
    _nt_text="$(printf '%s → %s' "$_nt_msg" "$_nt_log" | LC_ALL=en_US.UTF-8 cut -c1-400)"

    # Mute switch (docs/specs/alert_mute_spec.md): while $PROJ/ALERTS_MUTED
    # exists nothing is sent and no ledger row is written; the alert goes to
    # the log instead, so it is never lost.
    # Exempt (configuration_detector_spec.md §10, §14.2, §17; rulings M4,
    # L2): the gold BRIEFING, ARRIVAL, RELEASE, BREAK and LEVEL BREAK alerts,
    # the weekly HEARTBEAT (ruling V1, alert_mute_spec.md amendment
    # 2026-11-30) and the live guard's LIVE BRANCH (ruling Y1,
    # live_guard_tiers_spec.md), and the release NUMBERS (ruling D3,
    # release_actuals_spec.md), matched on the subtitle's first word. They are sent while muted, and
    # each such send is noted in the log and recorded in the ledger as usual.
    if [ -e "$PROJ/ALERTS_MUTED" ]; then
        case "${_nt_sub%% *}" in
            BRIEFING|ARRIVAL|RELEASE|BREAK|LEVEL|HEARTBEAT|LIVE|NUMBERS)
                printf 'SENT WHILE MUTED (exempt category) %s\n' "$_nt_sub" >> "$PROJ/$_nt_rec" ;;
            *)
                printf 'MUTED (not sent; ALERTS_MUTED present) %s: %s\n' "$_nt_sub" "$_nt_text" \
                    >> "$PROJ/$_nt_rec"
                return 0 ;;
        esac
    fi

    if [ -x "$TN_BIN" ]; then
        _nt_url="file://$(printf '%s/%s' "$PROJ" "$_nt_log" | sed 's/ /%20/g')"
        "$TN_BIN" -title "$_nt_title" -subtitle "$_nt_sub" \
                  -message "$_nt_text" -open "$_nt_url" >/dev/null 2>&1 &
        _nt_pid=$!
        _nt_i=0
        while kill -0 "$_nt_pid" 2>/dev/null && [ "$_nt_i" -lt "$NOTIFY_WATCHDOG_SECS" ]; do
            sleep 1; _nt_i=$((_nt_i + 1))
        done
        if kill -0 "$_nt_pid" 2>/dev/null; then
            kill "$_nt_pid" 2>/dev/null       # hung (unauthorized) — fall back
            _nt_ok=1
        else
            wait "$_nt_pid"; _nt_ok=$?        # finished — fall back on nonzero
        fi
        [ "$_nt_ok" -eq 0 ] && { _nt_record; return 0; }
    fi

    _nt_safe="$(printf '%s' "$_nt_text" | sed 's/"/\\"/g' | LC_ALL=en_US.UTF-8 cut -c1-220)"
    _nt_subsafe="$(printf '%s' "$_nt_sub" | sed 's/"/\\"/g')"
    osascript -e "display notification \"$_nt_safe\" with title \"$_nt_title\" subtitle \"$_nt_subsafe\"" >/dev/null 2>&1 \
        && _nt_record
    return 0
}
