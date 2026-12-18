#!/bin/bash
# weekly_heartbeat.sh — Sunday proof-of-life (docs/specs/heartbeat_spec.md
# item 3). ALWAYS notifies, healthy or not — positive confirmation, so a
# MISSING Sunday notification is itself the alarm. Appends the full report to
# logs/heartbeat_<date>.log. Always exits 0.

# INTEL_PROJ exists for the behavioral tests only; launchd sets nothing,
# so production always uses the path below.
PROJ="${INTEL_PROJ:-/Users/quis/Intelligence Framework}"
cd "$PROJ" || exit 0
[ -f "venv/bin/activate" ] && source "venv/bin/activate"
mkdir -p logs

if [ -z "${INTEL_NO_ENV_FILE:-}" ] && [ -f "$PROJ/.env" ]; then
    set -a; . "$PROJ/.env"; set +a
fi

# Shared notification helper (docs/specs/notify_click_through_spec.md).
. "$PROJ/scripts/notify.sh"

DATE="$(date +%F)"
LOG="logs/heartbeat_${DATE}.log"
# The live checkout must be on main (scripts/live_guard.sh).
. "$PROJ/scripts/live_guard.sh"
live_guard "$LOG"
YDAY="$(date -v-1d +%F 2>/dev/null || date -d yesterday +%F)"

REPORT="$(python3 - "$YDAY" <<'PY'
import os, sys, csv, subprocess
from datetime import datetime, timezone

yday = sys.argv[1]
lines = []

# 1. the gold BRIEFING, per trading day: on time, late, market closed or
# missed (spec §14.3). The BRIEFING catches up from 5-minute slots, so it is
# judged by its own day logs. Before this, a week with 3 of 5 BRIEFINGs
# failed read "healthy" (29 Nov 2026).
sys.path.insert(0, "scripts")
try:
    import briefing_catchup
    lines.extend(briefing_catchup.report())
except Exception as e:
    lines.append(f"briefing: BRIEFING CHECK UNAVAILABLE ({e})")

# 2. calendar.csv age + newest event
try:
    age_h = (datetime.now(timezone.utc).timestamp()
             - os.path.getmtime("calendar.csv")) / 3600
    rows = list(csv.DictReader(open("calendar.csv")))
    newest = max((r["time"] for r in rows), default="none")
    try:                                      # stored naive UTC; shown 12-hour PT
        from display_time import to_display
        shown = to_display(newest) or newest
    except Exception:
        shown = newest
    lines.append(f"calendar: {age_h:.0f}h old, {len(rows)} event(s), "
                 f"newest {shown}")
except Exception:
    lines.append("calendar: MISSING or unreadable")

# 3. evidence-artifact freshness (scripts/artifact_freshness.py)
try:
    import artifact_freshness
    lines.extend(artifact_freshness.check())
except Exception as e:
    lines.append(f"freshness: check unavailable ({e})")

# 3b. the information desks, per trading day: all six OK, or which desks
# were NO DATA or STALE, or no run (docs/specs/information_desks_design.md
# §6). A fresh ledger full of NO DATA rows would pass the check above.
try:
    import run_desks
    lines.extend(run_desks.heartbeat())
except Exception as e:
    lines.append(f"desks: DESK CHECK UNAVAILABLE ({e})")

# 3c. the monthly trend record: is the line for this month written and OK, and
# is any result overdue (docs/specs/trend_record_spec.md). No apostrophes in
# this block: bash 3.2 cannot parse one here.
try:
    import run_trend_record
    lines.extend(run_trend_record.heartbeat())
except Exception as e:
    lines.append(f"trend record: TREND CHECK UNAVAILABLE ({e})")

# 3d. the gold watcher: installed and running, the last run, the last candle
# checked, this week in the record, disagreements, the messages (FELL BACK and
# never reported sent) and the frozen rule fingerprint (gold_watcher_spec.md,
# pullback_record_spec.md 2.6). No apostrophes in this block: bash 3.2 cannot
# parse one here.
try:
    import run_gold_watcher
    lines.extend(run_gold_watcher.heartbeat())
except Exception as e:
    lines.append(f"gold watcher: WATCHER CHECK UNAVAILABLE ({e})")

# 4. installed skills vs a fresh build of their source (owner ruling U1,
# docs/specs/skill_freshness_spec.md). Reported, never repaired.
try:
    import skill_freshness
    lines.extend(skill_freshness.report())
except Exception as e:
    lines.append(f"skills: SKILL CHECK UNAVAILABLE ({e})")

# 5. the live checkout itself (docs/specs/live_guard_tiers_spec.md, ruling
# Y2): git unavailable on the live path is GUARD BLIND; elsewhere a test copy.
try:
    def _git(*a):
        return subprocess.run(["git", "-C", os.getcwd(), *a], capture_output=True, text=True)
    live = os.environ.get("INTEL_LIVE_PROJ_PATH") or "/Users/quis/Intelligence Framework"
    r = _git("rev-parse", "--is-inside-work-tree")
    if r.returncode != 0:
        if os.path.realpath(os.getcwd()) == os.path.realpath(live):
            why = (r.stderr.strip().splitlines() or ["no reason given"])[0][:100]
            lines.append(f"live checkout: GUARD BLIND (git unavailable: {why})")
        else:
            lines.append("live checkout: not a git checkout (a test copy)")
    else:
        br = _git("symbolic-ref", "--short", "-q", "HEAD").stdout.strip()
        sha = _git("log", "-1", "--format=%h").stdout.strip()
        if br == "main":
            lines.append(f"live checkout: on main at {sha}")
        else:
            where = f"on branch {br}" if br else f"detached at {sha}"
            lines.append(f"live checkout: LIVE BRANCH, {where}")
except Exception as e:
    lines.append(f"live checkout: GUARD BLIND (check failed: {e})")

print("\n".join(lines))
PY
)"

# The heartbeat is read by the owner: its stamp goes through display_time
# (12-hour, PT). The shell form is only the fallback if Python fails.
HB_STAMP="$(python3 -c 'from datetime import datetime, timezone; from display_time import to_display; print(to_display(datetime.now(timezone.utc)))' 2>/dev/null)"
[ -n "$HB_STAMP" ] || HB_STAMP="$(TZ="${DISPLAY_TZ:-America/Los_Angeles}" date '+%Y-%m-%d %H:%M:%S %Z')"
{ echo "===== heartbeat $HB_STAMP ====="
  echo "$REPORT"; echo; } >> "$LOG"

# One-line summary for the notification: worst signal first.
ATTN='MISSING|STALE|SHORTFALL|BRIEFING CHECK UNAVAILABLE|DESK CHECK UNAVAILABLE|TREND CHECK UNAVAILABLE|WATCHER CHECK UNAVAILABLE|SKILL DRIFT|SKILL CHECK UNAVAILABLE|LIVE BRANCH|GUARD BLIND'
if printf '%s\n' "$REPORT" | grep -qE "$ATTN"; then
    SUMMARY="NEEDS ATTENTION | $(printf '%s\n' "$REPORT" \
        | grep -E "$ATTN" | head -1)"
else
    SUMMARY="healthy | $(printf '%s\n' "$REPORT" | grep '^briefing' | head -1)"
fi
notify "HEARTBEAT" "$(printf '%s' "$SUMMARY" | cut -c1-200)" "$LOG"

exit 0
