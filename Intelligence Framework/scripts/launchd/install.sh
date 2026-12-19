#!/bin/bash
# install.sh — copy the launchd plists to ~/Library/LaunchAgents and load them.
# Idempotent: unloads any existing copy first. Run once to enable scheduling.
set -e

PROJ="/Users/quis/Intelligence Framework"
SRC="$PROJ/scripts/launchd"
DEST="$HOME/Library/LaunchAgents"
mkdir -p "$DEST"

# The plists run each wrapper as "/bin/bash <script>", so no execute bit is needed.
mkdir -p "$PROJ/logs"

for p in "$SRC"/com.quis.intelligence.*.plist; do
    name="$(basename "$p")"
    cp "$p" "$DEST/$name"
    launchctl unload "$DEST/$name" 2>/dev/null || true
    launchctl load -w "$DEST/$name"
    echo "loaded  $name"
done

echo
echo "Installed. Verify with:  launchctl list | grep com.quis.intelligence"
echo "Schedule (local time): briefing checks every 5 minutes and sends once a day (scripts/briefing_catchup.py),"
echo "desks check every 5 minutes and run once a day from 3:35 AM PT (scripts/run_desks.py),"
echo "the trend record checks every 5 minutes and writes one line a month from 4:00 AM PT (scripts/run_trend_record.py),"
echo "the gold watcher checks every 15 minutes and runs while gold is open, once after each close (scripts/run_gold_watcher.py),"
echo "release actuals every minute, calendar Sunday 12:00 PM, heartbeat Sunday 12:30 PM."
