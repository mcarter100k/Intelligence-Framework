# Notification ledger (2026-10-18) — team review given 2026-10-19; merged 42e15b8

> **2026-12-10:** the parts about the retired currency-pair framework's
> brief were removed (owner ruling: the repo is gold only); the original is
> in git history at 9e97244.

**Why.** The owner's weekly review counted MATERIAL vs TOTAL notifications. Nothing records what was sent. The
week-of-10/11 recap was rebuilt from day logs, and delivery was INFERRED
from the wrapper code. A standing review with no record is a review of a
guess.

**What.** `notification_log.csv` at the project root. It is an
append-only evidence ledger: gitignored, and added to
`scripts/backup_ledgers.py` EVIDENCE.

| column | content |
|---|---|
| `timestamp_utc` | when the send command returned success, `YYYY-MM-DDTHH:MM:SSZ` |
| `category` | the notification's category, e.g. ALERT / LIVE BRANCH / BRIEFING / NUMBERS / HEARTBEAT |
| `pairs` | the instruments the notification is about, space-separated (`XAU_USD` for the BRIEFING and NUMBERS notifications); empty for system notifications (ALERT, LIVE BRANCH, HEARTBEAT) |
| `decision_state` | per instrument, `INSTRUMENT=STATE/market`; written only by the retired brief wrapper, so empty for every current caller |
| `summary` | the text sent (message plus the `→ <log>` pointer, at most 400 characters) |

**Writer.** `scripts/notification_ledger.py`, called by `notify()` in
`scripts/notify.sh`, through `ledger_io.append_row` (the locked, fsynced
append).

- **One row per notification actually sent.** A row is written only when
  the send command exited 0: terminal-notifier, or the osascript fallback.
  A failed send writes no row.
- **Rule 8 is satisfied by construction.** The live writer is the
  notification path itself.
- **A write failure is never silent.** The writer's error is appended to
  the day log the notification points to, as
  `NOTIFICATION LEDGER WRITE FAILED: …`, and the notification still goes
  out.

**Callers.**
- `scheduled_briefing.sh` and `scheduled_release_actuals.sh` pass `XAU_USD`
  as the instrument and no decision state.
- `live_guard.sh` and `weekly_heartbeat.sh` pass none.

**Not in scope.** This is a record of what was sent, not an analytics
system: no materiality column, no read-side consumer and no freshness
cadence. Notifications are event-driven, so a cadence would alarm on a
quiet week (rule 8). The MATERIAL judgement is the owner's, made at review
time.

**Tests.**
- `test_ledger_headers.py` (M30): the on-disk header equals
  `notification_ledger.FIELDS`.
- `tests/test_notify_helper.py`: a sent notification writes the ledger; a
  muted one, which is not sent, writes no row.
- `tests/test_wrapper_behavior.py::test_d3_the_heartbeat_row_carries_no_pairs`:
  the heartbeat's row has empty `pairs` and `decision_state`.
