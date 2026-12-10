# Alert mute switch (owner request, 2026-11-16)

**Owner, 2026-11-16:** asked to cut all alerts off and "only focus on gold
for right now". (The parts of this spec about the retired currency-pair
framework were removed on 2026-12-10, owner ruling: the repo is gold only;
the original, with the full quote, is in git history at 9e97244.)

**Zone:** free zone (`scripts/notify.sh`, its test, docs). No protected
module is touched, and no ledger is written by hand.

## What it does

- **The switch is one file: `ALERTS_MUTED` in the project folder.** While it
  exists, `notify()` sends nothing: no terminal-notifier and no osascript.
  - Mute: `touch ALERTS_MUTED`. Unmute: `rm ALERTS_MUTED`.
  - The file is gitignored. It is local state, like the ledgers, so muting
    or unmuting never needs a commit or a branch.
- **Every alert that would have been sent is written to its log instead,**
  as `MUTED (not sent; ALERTS_MUTED present) <CATEGORY>: <text>`, in the
  same file a failed ledger write would go to (the day log). Nothing is
  hidden, only not pushed to the screen.
- **A muted alert gets no `notification_log.csv` row.** That ledger records
  notifications actually sent.
- **The scheduled jobs keep running** and write their ledgers. Forward data
  missed while a job is off can never be recovered; a muted alert can be
  read in the log at any time.

## Scope: all categories

ALERT, DECISION, DIGEST, REVIEW, HEARTBEAT and the live-checkout guard are
all muted. The owner asked for all alerts off.

**Cost, stated plainly:** while muted, a broken job or a live checkout left
off `main` reaches nobody. The evidence is still in the day logs
(`UNHEALTHY`, `ALERT`, `MUTED` lines), but no one is told. Unmute, or read
the Sunday heartbeat log, to check health.

## Tests (AGENTS.md rule 12: whether it should reach the owner)

In `tests/test_notify_helper.py`:
1. Muted, terminal-notifier present: neither notifier runs, the log gets
   the MUTED line, and no `notification_log.csv` row is written.
2. Muted, terminal-notifier missing: osascript does not run either.
3. Unmuted: the existing tests still pass (alerts are still sent).
4. Single path: no script under `scripts/` other than `notify.sh` calls
   osascript or terminal-notifier, so nothing can go around the switch.

## Amendment 2026-11-30: the heartbeat is exempt (owner ruling V1)

**Owner ruling V1:** "Exempt the heartbeat from ALERTS_MUTED entirely. Not
just NEEDS ATTENTION - every heartbeat, including the clean ones."

- **Why:** it runs once a week, so one message a week is not fatigue.
  Delivering it only on failure would make silence read as "fine" again.
  With every heartbeat delivered, a missing Sunday message means delivery
  itself is broken, which is information. This is the principle behind
  `scripts/artifact_freshness.py`.
- **Change:** `notify()` treats the subtitle's first word `HEARTBEAT` like the
  gold categories: sent while muted, noted in the log as `SENT WHILE MUTED
  (exempt category) HEARTBEAT`, and recorded in `notification_log.csv` as
  usual.
- **Old → new:** six exempt first words instead of five. The pinned list in
  `tests/test_gold_briefing.py::test_mute_exemption_exactly_six` (formerly
  `exactly_five`) moves HEARTBEAT from not sent to sent, and adds
  `XHEARTBEAT` as not sent.
- **Supersedes** "Cost, stated plainly" above for the heartbeat. While
  muted, a broken job, a live checkout off `main`, or a drifted skill now
  reaches the owner on Sunday through the heartbeat. Every other category
  stays muted.
- **Test (AGENTS rule 12):** the real heartbeat wrapper in a muted project
  delivers its notification, both healthy and NEEDS ATTENTION
  (`tests/test_wrapper_behavior.py`).
