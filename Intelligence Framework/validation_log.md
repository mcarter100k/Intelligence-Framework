# Validation Log
## Intelligence Framework — Parameter Validation History

---

> **REWRITTEN ONCE, 2026-12-10, BY OWNER RULING.** The owner ruled the
> framework gold only and directed that everything about the earlier FX
> pairs be removed. This file was therefore rewritten once, on 2026-12-10:
> entries about that work were deleted whole, and gold and
> shared-infrastructure entries were kept with the non-gold passages
> removed. No gold number, verdict or finding id was changed. The complete
> original log is in git history at commit `9e97244`
> (`git show 9e97244:"Intelligence Framework/validation_log.md"`).
> From here on the append-only rule applies again: corrections are new
> dated entries, never rewrites of old ones.

---

## 2026-07-31 — Calendar auto-fetch built (per repo spec)

Built to `docs/specs/calendar_autofetch_spec.md`. Source selected + live-probed:
ForexFactory weekly JSON (`nfs.faireconomy.media/ff_calendar_thisweek.json`);
format assumptions documented in `calendar_fetch.py`'s docstring. Filters to
HIGH-impact events, writes the exact news_gate schema, validates before
commit-to-disk (>=1 event, all inside now-24h..now+8d, currencies sane), keeps
the existing file untouched on ANY failure (atomic replace; loud log). Weekly launchd job
`com.quis.intelligence.calendar` Sun 12:00 LA via `scheduled_calendar.sh`. +5 pinned tests
(happy path/schema, malformed preserved, bad shape preserved, empty rejected,
network fail exit-0). Suite 1029 → 1034 green. Live fetch replaced the
118-day-stale manual file. Known boundary: a
week with zero high-impact events fails validation by design and
keeps the old file (conservative).

---

## PENDING LIVE CONFIRMATION (Gate 3 — cleared only by reality, with date + evidence)

Seeded 2026-07-31 per the Two-Gate Verification Standard (AGENTS.md rule 7).
An entry leaves this list only when the real event has occurred and its
evidence (log line / ledger row / notification) is cited here.

- [x] **First Sunday calendar auto-fetch** — com.quis.intelligence.calendar
      fires on schedule and calendar.csv updates (logs/calendar_*.log).
      **CLEARED 2026-12-18** (found open in the 18 Dec clean-up) —
      `logs/calendar_2026-12-13.log`: "===== calendar fetch 2026-12-13
      12:00:05 PST =====" (the header `scripts/scheduled_calendar.sh`
      writes), "calendar.csv updated: 4 high-impact US events"; calendar.csv
      file time Sun 13 Dec 12:00, the plist's slot (Sunday, 12:00).
- [x] **First Sunday heartbeat via launchd** (added 2026-09-09) —
      com.quis.intelligence.heartbeat fires Sunday 12:30 local, notification
      received, logs/heartbeat_<date>.log written. First eligible Sunday:
      2026-09-13.
      **CLEARED 2026-12-18** (found open in the 18 Dec clean-up) —
      `logs/heartbeat_2026-12-13.log` "===== heartbeat Sun 13 Dec 2026
      12:30 PM PT =====", and `notification_log.csv` row
      2026-12-13T20:30:05Z HEARTBEAT, the notification sent. That the owner
      saw it is not recorded.
- [x] **Click-through notification confirmed by a human** (added 2026-09-09)
      — user enables Allow for terminal-notifier (System Settings →
      Notifications), then clicks a real notification and the day's log
      opens. Until enabled, all notifications arrive via the osascript
      fallback (pointer text included) — nothing is lost meanwhile.
      **CLEARED 2026-09-09** — user enabled Allow (posts flipped from
      exit 3 to exit 0), was sent a TEST notification targeting
      the day's log, and returned that file's full content in
      chat. Recorded on that basis: the click opened the exact click
      target. (If it was opened another way, this clearance should be
      corrected by a new dated entry — the Honesty Correction format.)
- [ ] **Scheduled heartbeat reports expected vs on-time runs** (added
      2026-10-18) — the Sunday 12:30 PM launchd heartbeat writes the
      `runs (last 7d, launchd schedule): …` line, and a real gap raises
      `runs: SHORTFALL`. Proven on real logs replayed at past dates and on
      a scratch copy, not yet on a scheduled run.
      **PARTLY CLEARED 2026-10-18 (reporting half).** The 12:30:05 PDT
      launchd heartbeat wrote its `runs (last 7d, launchd schedule)` line
      (logs/heartbeat_2026-10-18.log). **Still open:** a live
      `runs: SHORTFALL`; this week had no gap.
- [x] **First row in notification_log.csv from a scheduled run** (added
      2026-10-18) — blocked on team review of
      docs/specs/notification_ledger_spec.md (branch
      feat/notification-review, unmerged).
      **UNBLOCKED 2026-10-19:** team review given; merged 42e15b8. Cleared
      by the first row a real scheduled notification writes.
      **CLEARED 2026-12-18** (found open in the 18 Dec clean-up) —
      `notification_log.csv` holds 23 rows, the oldest
      2026-11-23T11:52:20Z BRIEFING; e.g. 2026-12-18T11:45:08Z BRIEFING,
      matching `logs/briefing_2026-12-18.log` "===== briefing 2026-12-18
      03:45:06 PST =====", the header `scripts/scheduled_briefing.sh`
      writes.
- [ ] **AF-1: gold's new holidays stay silent** (added 2026-12-17,
      docs/specs/one_source_fixes_spec.md) — on Good Friday, Fri 26 Mar
      2027, the BRIEFING exits 3 with no notification, the desks write no
      rows, and Sunday's heartbeat counts no missed morning. Again on
      Fri 24 Dec 2027 (Christmas on a Saturday). Days the old calendar
      already closed (25 Dec, 1 Jan) prove nothing here.
- [ ] **GW-1: the iMessage reaches the owner's phone** (added 2026-12-18,
      docs/specs/gold_watcher_spec.md §2.9) — the owner adds IMESSAGE_TO to
      .env, runs `scripts/imessage.sh --test`, allows Messages control, and
      confirms the TEST COPY arrived. Then the first message from a
      scheduled run arrives too: launchd's permission can differ from
      Terminal's, so the test alone does not prove it.
- [x] **GW-1: the first scheduled watcher run** (added 2026-12-18) — after
      install, `logs/watcher/last_run.txt` and the page are stamped by
      launchd, at :01/:16/:31/:46 while gold is open, and not again over a
      weekend once the close is checked; the page then names the next run.
      **CLEARED 2026-12-20** — the weekend: at 12:17 PM PT Sun 20 Dec,
      `last_run.txt` still read "2026-12-19T10:50:43.917172Z complete" (the
      install run, Sat 19 Dec 2:50 AM PT, "gold is closed", exit 3), and the
      page named the next run: "runs again when gold opens, Sun 20 Dec 2026
      3:00 PM PT"; meanwhile `launchctl print` showed the job had fired 142
      times by 3:19 PM PT, so launchd kept firing without re-stamping.
      The open: `logs/watcher_2026-12-20.log` has "===== gold watcher
      2026-12-20 15:01:08 PST =====" and "15:16:07 PST" (the header
      `scripts/scheduled_gold_watcher.sh` writes), each "complete; gold is
      open", 0 rows written, 0 messages, exit 0; `last_run.txt` read
      "2026-12-20T23:16:01.909712Z complete" (3:16 PM PT); the page read "Run:
      Sun 20 Dec 2026 3:16 PM PT ... Gold is open now", last price $3,669.16
      at the 3:15 PM PT 15-minute close; launchd last exit code 0.
- [ ] **GW-1: the first graded record rows** (added 2026-12-18) — on or after
      Mon 4 Jan 2027 2:00 PM PT (the trend record's first line), new rows go
      to pullback_*.csv, not practice_*.csv, under RULE_SHA dc73fedfca98.
- [ ] **GW-1: the slot carried across the window's edge on live candles**
      (added 2026-12-18, final review C1) — the first time a written order
      that still held the slot leaves the 4,999-candle window (about 52 days
      after it began), no order is written with an order time before that
      order's end. Proven on made-up and archive candles, not yet live.

---

## 2026-09-09 — Heartbeat built (Spec A, per docs/specs/heartbeat_spec.md): the outage class is closed

Built on `feat/heartbeat`:

- **Item 0 (builder addition, flagged in the spec):** wrappers source the
  gitignored `.env` (`set -a`) before Python; OANDA credentials added to
  `.env` from the working shell env. This closes the 39-day root cause —
  launchd's bare env — without touching `oanda_feed`. `INTEL_NO_ENV_FILE=1`
  is the documented knob to force a failure deliberately.
- **Item 3:** `scripts/weekly_heartbeat.sh` +
  `com.quis.intelligence.heartbeat` (Sun 12:30 local, installed and loaded)
  — ALWAYS notifies: health state, yesterday's run/error status, calendar
  age/newest event. Silence on a Sunday is itself the alarm.

Gate 1: suite 1088 → 1098 green. Gate 2 (REALITY): a real heartbeat run
produced the report + notification (and honestly flagged yesterday's
ERRORS PRESENT). Gate 3 pending: first Sunday heartbeat (2026-09-13).

---

## 2026-09-09 — Notification click-through built (per docs/specs/notify_click_through_spec.md)

Built on `feat/notify-click-through`: terminal-notifier **3.1.0** installed
from the official prebuilt release (repo julienXX/terminal-notifier,
verified via the GitHub API; URL + SHA-256 recorded in the spec; no brew,
no Xcode) to ~/Applications/terminal-notifier.app. One shared
`scripts/notify.sh` `notify <CATEGORY> <msg> <log>` now serves the
wrappers, with click
opening the day's log via a %20-encoded file URL and every message ending
in a "→ logs/…" pointer so the fallback still says where to look. A
bounded watchdog (15s) guarantees a hung or failing post falls back to
osascript — a notification is never lost and a scheduled run can never
hang on a permission dialog. Wrapper firing conditions and texts unchanged.

Gate 1: 7 helper pins (invocation args + URL encoding, pointer, missing/
hung/nonzero-exit fallbacks, no double-notify) + wrapper routing pin;
suite 1150 → 1157 green. Gate 2 (REALITY): real posts through the
installed binary; the exact -open URL opened the log via the system
handler (`open` exit 0); fallback exercised with the binary renamed and
restored. **One-time approval flagged, per the spec's instruction:** the
first real post surfaced macOS 13's authorization dialog, which was
answered Don't Allow — posts now exit 3, the helper's fallback carried
every message (observed live), and tccutil cannot reset this service class
(exit 70). Click-through stays dormant until System Settings →
Notifications → terminal-notifier is set to Allow.

---

## 2026-09-10 — Display timezone (freeze exception, per docs/specs/display_timezone_spec.md)

User-requested display-layer exception during the freeze: every time a
human reads now renders in ONE configurable zone (`display_time.py`,
DEFAULT America/Los_Angeles, `DISPLAY_TZ` env override; PROTECTED list
18 → 19). Abbreviations come from zoneinfo by date — PST/PDT switch
automatically, nothing hardcoded. Converted: wrapper ===== headers
(sanctioned shell form: TZ-env date), heartbeat's last-success line.
Verified untouched: all ledger/bar/dedup timestamps, market-hours logic,
calendar window math; calendar_fetch confirmed to store naive-UTC
(astimezone(utc) before write).

Gate 1: 12 pins (PST and PDT dates, styles, env override, no bare "UTC"
in prose, among others); suite 1220 → 1232 green. Freeze resumes on
merge — this exception adds no queue items.

---

## 2026-09-10 — launchd fleet re-based explicitly to America/Los_Angeles (freeze-adjacent correction)

Done, no restart: all six plists now carry
`EnvironmentVariables TZ=America/Los_Angeles` (matching DISPLAY_TZ), the
user-session env is pinned (`launchctl setenv TZ America/Los_Angeles`),
and all six were reinstalled. Verification dump: calendar Sun 12:00 /
heartbeat Sun 12:30 — every plist TZ=America/Los_Angeles; observed firing
basis is already Pacific.

**Honest limit, recorded so nobody trusts the wrong key:** launchd
computes StartCalendarInterval in the SESSION's zone, not from the
plist's EnvironmentVariables (those pin the job's process env — display
and any date math inside the wrappers). Today the session computes in
Pacific (observed). After any reboot/login the session zone follows the
system setting (currently America/New_York) unless the pinned session
env carries over — SO: after any reboot or timezone change, the first
scheduled fire time must be checked (the Sunday
heartbeat and the dated log headers make this a one-glance check). If it
ever shifts, the machine's system zone must be set to
America/Los_Angeles — that, not the plist key, governs the schedule.

---

## 2026-09-16 — STANDING RULE: A ZERO FROM AN UNVERIFIED PATH IS NOT DATA

**Every ledger-derived display must distinguish "no observations" from
"path not proven live."**

A zero that has never been shown capable of being non-zero is not evidence
of absence; it is absence of evidence. Any report, display, or DATA BASIS
line covering such a span must say which one it is.


---

## 2026-09-29 — Full audit + owner-approved removals (branch `chore/audit-cleanup`)

Six review passes, recorded in full in `docs/audit_2026-09-29.md` (verdict,
scorecard, ranked defects, removal manifest, roadmap). The owner approved
the removals in session. Nothing in this entry changes a ledger.

**Fixed:** `scripts/weekly_heartbeat.sh` never ran under launchd, because
`/bin/bash` 3.2 could not parse an apostrophe inside the heredoc at line 35.
Three Sunday heartbeats were lost (09-13, 09-20, 09-27). The 2026-09-09
Gate 2 had run under Homebrew bash 5. New guard: `test_shell_syntax.py`.
`uninstall.sh` now covers the heartbeat plist.

### Gate 3 — PENDING LIVE CONFIRMATION

- First Sunday heartbeat actually delivered under launchd (after merge).

---

## 2026-09-29 — Phase 1: the test suite cannot touch evidence or the network

**Measured before changing anything.** A probe plugin recorded every network lookup and every write outside a temp directory, per test.

**Default suite:**
- 0 real writes.
- 2 live authenticated OANDA calls, from a fixture that mocked only part of what it fetched.

**`-m integration` (run in a worktree):**
- An integration test wrote synthetic rows to three ledgers.

**Built:**
- **`conftest.py`: every test runs in its own tmp_path**, so relative ledger paths land there. The absolute-path writers are redirected too.
- **A session-wide network block.** Only `integration` tests lift it. The first version blocked per test, which missed module-scoped fixtures, the exact case above. It was caught in testing.
- **A session guard.** It hashes every real evidence file and FAILS the run on any change. It is proven in a throwaway project: it fails a contaminating run and passes a clean one.
- **Weak tests fixed:**
  - The header "would have caught it" test now calls the real check, and fails when that check is broken.
- **`scripts/reality_run.py`: the Gate-2 tool that rule 10 had referred to.** It runs from a temp cwd with ledger copies and `.env`, hashes the project before and after, and fails with exit 2 on any escape.

**Caught during its own Gate 2:**
- The first version of `reality_run.py` certified an ERROR PAGE as a successful run. Trailing `--project/--code` options were swallowed as script arguments, so it ran the wrong project with no credentials.
- **Fixed:**
  - Options are now parsed intermixed.
  - A missing `.env` is flagged.
  - A failure marker in the output (error page, traceback, grader early exit) returns exit 3: "NOT a valid REALITY GATE".

### Gate 1
585 passed in the worktree; the 6 ledger-header cases skip there because the ledgers are absent.

### Gate 2 (REALITY)
**`-m integration`:** runs against live OANDA; 2 passed. No ledger files were created in the project (before: 3 synthetic ledgers).

---

## 2026-09-29 — CORRECTION: Phase 1 was reported finished before it was fully validated. Validation completed.

**What was overclaimed.** The Phase 1 entry above and the merge report
presented Phase 1 as done. The owner asked whether every claim was
validated. Six were not:
1. "The default suite makes no network calls." The block itself was tested, but the whole suite was never re-measured after the change.
2. The new `brief.error is None` assertions were never shown to fail on a crash.
3. The no-op-migration assertion was never shown to be able to fail.
4. The integration run was checked only with `ls *.csv`. That would miss writes to `logs/`, subfolders, and absolute paths.
5. The session guard watched only root `.csv`/`.json` and `logs/health_state.json`.
6. The audit's orphaned-process finding (T7) was never checked.

**How each was validated.** All evidence was observed in session.

**1. The default suite makes no network calls.**
- **Instrument:** an interpreter-level probe (`sys.addaudithook`), which no test can monkeypatch.
- **Positive control:** a planted test that writes to its project and resolves `api-fxtrade.oanda.com` was caught: 1 lookup, 1 write.
- **On the live checkout:** 591 passed, **0 non-local lookups, 0 writes** other than `/dev/null`.

**2 and 3. Mutation tests** (in a disposable worktree).
- **Mutant A:** the brief raises right after fetching the regime.
  - The 3 new "logs nothing" tests: **3 failed**.
  - The same 3 tests from before Phase 1: **3 passed**. They could never detect a crash.
- **Mutant B:** the no-op migration creates the missing file.
  - The new test: **1 failed**. The old test: **1 passed**.

**4. `-m integration` against live OANDA**, in a copy of main seeded with copies of the real ledgers and `health_state.json`.
- The probe saw 13 lookups (allowed for these tests) and **0 writes**.
- A before/after hash of every file: **153 non-cache files identical**. Only Python bytecode caches differed.

**5. The session guard.**
- **Weakness shown first:** a planted test appending to `logs/` and another creating a root file both passed under the old guard.
- **Fix:** the guard now hashes every project file, excluding caches, `venv/` and `.git`.
- **After:** the same run exits 1 and names both files.
- **Permanent tests** now cover both cases.
- **Regression check:** the full suite under the stricter guard has no alert, so no existing test writes anywhere in the project.

**6. Orphaned processes: confirmed, and fixed.**
- `test_hung_binary_watchdog_fires_fallback`'s stub ran `sleep 300` as a child. The watchdog killed the stub and left the sleep orphaned.
- **Controlled PID-set diff:** the old test gives exactly **1 new orphan per run** (PID 10019). The fixed stub (`exec sleep 300`) gives **0**.
- The fixed test also now asserts that the hung process is dead.
- The orphans leaked by this session's earlier runs (8775, 9675, 10019) were killed.

**Every Phase 1 safeguard was shown to fail when removed (mutants C–G).** Each mutation was confirmed to have changed the file, and each broke its test:
- C: remove the H4 mock
- D: remove the network block
- E: remove the tmp_path chdir
- F: remove the absolute-writer redirects
- G: disable the session guard's failure

**Standing rule adopted (owner-directed):** no claim without observed evidence. See AGENTS.md rule 11 and the `evidence-validation` skill.

---

## 2026-09-30 — Phase 3: safe ledger writes (per docs/specs/safe_ledger_writes_spec.md)

**Method (AGENTS.md rule 11).** Every defect was reproduced on main (67a8aef) with real processes and the real logger functions, on copies of the live ledgers. The instrument controls were:
- every second-process appender first shown to append on its own;
- every run recorded that the second process ran and exited 0;
- the trigger placed at the end of the grader's READ.

The same script was re-run on the branch.

| # | Defect | BEFORE (main) | AFTER (branch) |
|---|---|---|---|
| B1a–c | A grader's read-modify-write destroys a concurrently appended row | row lost in all three ledgers | row kept in all three |
| B2 | SIGKILL mid-rewrite of a real ledger copy | 114 rows → **0** | 114 → 114 |
| B4 | No backups | none | hash-verified folder per nightly run |
| B5 | 40 concurrent health updates | 16, 32, 33, 34, 37 of 40 counted | 40 of 40 |

### Gate 1
- **Full suite:** 666 passed (worktree, clean cache, `PYTHONDONTWRITEBYTECODE=1`), with 0 network lookups (audit-hook probe).
- **Controlled comparison:** the 12 new-behavior tests fail on main's code. The three race tests fail on the "the other process's row survived" assertion.
- **Mutation tests:** 25 mutants, each applied, each failing its test, each reverted with caches cleared and the test re-run to PASS:
  - MA–MK: the build;
  - MR1–MR10: the review fixes;
  - the restructured health lock, caught 3 of 3.

### Correction during Gate 1
Mutants MD, ME and MF survived the first race tests, because the trigger sat inside the write's own lock. The trigger was moved, the tests and the B1 measurement were re-run before and after, and all three mutants now fail. The spec addendum lists every instrument correction.

### Gate 3 — PENDING LIVE CONFIRMATION
- **Off-machine backup:** backups on the same disk do not survive disk loss. This is the owner's decision.

---

## 2026-09-30 — Phase 3 follow-ups (owner-directed): skill auto-loading

### 2. Why `evidence-validation` was "Unknown skill" here, and proof it loads on its own
**Cause (process tree plus timestamps):**
- This session runs in PID 64042 (the Cursor extension, Claude Code **v2.1.284**), started **2026-09-29 21:00:47**.
- `~/.claude/skills` itself was created **21:00:48**, one second later, by the claude.ai skill sync.
- Per the Claude Code docs (skills.md, "Edit a skill during a session"), a top-level skills directory that did not exist at session start is not watched until `/reload-skills`.
- The skills themselves were never the problem.

**Evidence the skills are correct:**
- `claude plugin validate ~/.claude/skills` reports "✔ Validation passed".
- Names match their directories; the descriptions are 732 and 869 chars (the listing cap is 1,536).
- A fresh headless session (v2.1.285) lists both skills among 36 at startup.

**Auto-trigger eval:** `foundation/tools/skill_trigger_eval.py` runs fresh headless sessions from a scratch directory with every modifying tool disallowed.
- 6 should-trigger prompts: correct skill invoked **18/18**.
- 3 near-miss prompts: no skill invoked **9/9**.
- **27/27 total.**

**Fix going forward:** any NEW session loads both skills. In a session that predates the skills directory, run `/reload-skills`.

### Gate 3 — PENDING
- `/reload-skills` in the pre-existing session makes the Skill tool resolve `evidence-validation` there. It needs the owner to type the command; the result is to be recorded.

---

## 2026-10-15 — Foundation skill repair: the honest-number instruments were themselves unverified (foundation/ free zone)

**Defect class.** The instruments that produce the framework's honest numbers (`foundation/tools/power_check.py`, `episodes.py`) had no tests, and both failed silently rather than loudly. That is I5 ("return an error, never default silently") and M19 (a check that cannot fail proves nothing), turned on the instruments themselves.

**BEFORE (main 7d46138, each reproduced on unmodified code before any fix):**
- `power_check --rs`, "avg R without best episode":
  - six −1R gave **+0.000** (every episode equal to the max was removed, then 0.0 was substituted);
  - N=1 gave **+0.000**;
  - `[-1,-1,-1,2.5,2.5]` gave **−1.000**, against a true **−0.125**.
- The percentile-bootstrap lower bound printed from N=5.
- `episodes.to_bar_index`:
  - `…09:00:00Z` mapped to bar 2, but `…09:00:00+00:00` (the same instant) mapped to bar 1;
  - fires in 2020 and 2030 were clamped onto bars 0 and 5 with no error;
  - fires that existed nowhere on the bar index still produced a clean episode count.
- `--graded-col` counted three "pending" rows as three episodes.

**AFTER:**
- Exactly one episode is removed (`sorted(rs)[:-1]`), and the line is omitted below N=2.
- The bootstrap is kept as a percentile bootstrap (the honest minimum), gated at N≥20 (M3) and labelled as under-covering on skewed R.
- Timestamps are parsed to UTC instants. A fire outside the bar index, or an unparseable or timezone-less stamp, raises an error naming the value.
- Ungraded sentinels are dropped, and the drop count is printed.
- New `--cells K`: a Sidak correction. Six cells at 0.05 each give a **26%** family-wise false-pass rate. A 0.15R edge at SD 1.2R needs **667** episodes, not 396.

**Skill system:**
- `test_skill_build.py` runs the real `build_skill.sh` and asserts that what ships equals what SKILL.md documents, in both directions.
- It was red on main: `skill_trigger_eval.py` shipped undocumented. Owner decision: stop shipping it.
- No evidence count, N, R value or status was changed.

### Gate 1
- **New tests:** `test_foundation_tools.py` (25) and `test_skill_build.py` (3).
- **Shown able to fail:**
  - 15/20 of the Phase 1 tests fail on the main tools;
  - 4/5 of the Phase 3 tests fail on the Phase 1 tool;
  - the build test is red on the main tree, and red on a planted `zz_unlisted.md`, a renamed reference and a planted tool.
- **Mutants:** 17/17 killed (`PYTHONDONTWRITEBYTECODE=1`; caches cleared and hashes checked after each revert). These cover the tests that pin already-correct arithmetic.
- **Controlled comparison:** the 2-decimal anchors alone let an `n−1` drift in `power_at_n` and `false_pass_rate` survive (both still round to 0.25 and 0.17). The added 4-decimal pins kill it.
- **Full suite (worktree):** 809 passed, 6 skipped (the ledger-header tests skip because the worktree has no ledgers). The live project hash was unchanged across the run.

### Gate 2
- `build_skill.sh` was run into `~/.claude/skills`. In the installed tree, exactly 4 files changed by sha256: `trading-foundation/SKILL.md`, `references/candidates.md`, `scripts/power_check.py` and `scripts/episodes.py`.
- evidence-validation is byte-identical, and `skill_trigger_eval.py` is absent.
- The installed tools, run on the original reproductions, give −1.000, an omitted line, −0.125, and exit 2 naming the 2020 stamp.

## 2026-10-18 — The notification channel was never tested for whether it should reach the owner; week-of-10/17 fix set

**Defect class.** The suite had 820 tests, and every one asked whether a DECISION was correct. None asked whether a notification should reach the owner's phone: market status, an unchanged state, actionability. That was true for the framework's entire life. It is why 6 closed-market DECISION notifications went out in the week of 10/11 and no test caught it. The owner found it by reading his own week's notifications on a Saturday. Proposed rule 12 (AGENTS.md, team review) makes this a merge condition.

### Merged to main (free zone; suite green on a Saturday clock at each merge)
- **C1 `3415303`: the heartbeat reports EXPECTED vs ON-TIME runs** (`scripts/run_count.py`). Expected slots come from the installed launchd plists, in the system zone.
  - **The first version (a plain run count) failed on real data.** launchd's three catch-up runs at wake (09-14 09:16) repaid the slots slept through, so the 09-12 → 09-14 gap read 21/21 at the 09-20 heartbeat. Slots are now met only by a run within 60 min after them, one run per slot. The 60 min is an operational threshold taken from the measured lateness of 246 runs: 223 within 15 min, 16 at 60+ min.
  - Scratch copy with 2 days of logs removed: NEEDS ATTENTION | SHORTFALL. Mutants: 8/8 killed.
- **C2 `1e399d2`: reality_run detects a failure, not a mention of one.** Failures are now anchored line shapes: the brief's error REASON line, `GRADER EARLY EXIT — ` at line start, and a column-0 Traceback on stderr. The bare "not configured" marker was dropped.
  - Before: a report quoting the outage text exited 3.
  - After, on real runs: the inventory study (4 quoted error lines) exits 0; a real brief with `--no-env` (genuine error page) exits 3.
  - Mutants: 6/6 killed.

### Findings recorded, not fixed
- **The conftest evidence guard worked as a positive control.** When the notification ledger was wired, `test_notify_helper.py` (which pointed PROJ at the repo root) wrote rows into the worktree's project root. The session failed with "TEST RUN CHANGED REAL EVIDENCE FILES". The live project was untouched, and the test now runs in a temp project.

### Held for team review (branch `feat/notification-review`, not merged)
- **D3:** `docs/specs/notification_ledger_spec.md` plus the build. Mutants: 8/8 killed.
- **D1:** AGENTS.md rule 12. The task called it "rule 11", but rule 11 already exists, so it is numbered 12.

## 2026-10-18 — CORRECTION: the heartbeat run-count test (C1, merged 3415303) failed for 30 minutes after every scheduled slot

- **The claim, and why it was wrong.** It was reported VERIFIED on 2026-10-18. It hardcoded "21 expected", but `run_count` correctly leaves a slot out of the count for its first 30 minutes, since that run may still be going. So the suite went red from :00-:30 after every brief slot, and from :15-:45 after the grader's.
- **Observed.** The heartbeat test failed at 18:06 PDT on main: 2 failed, the output showing "brief 20 expected". The code was right; the test was wrong.
- **Fix.** The test now requires on-time = expected, with expected 21 (or 20 while a slot is in its grace window), and a SHORTFALL of exactly 6 missing.
  - Fixed test at 18:06, inside the window: 3 passed. Main's old version at the same time: 2 failed.
  - Still caught: a run count that never raises a shortfall, and one that is short by one.
- **How it was missed.** Every earlier suite run happened to land outside a grace window. The original test was not exercised at the time-of-day boundary its own code defines.

## 2026-10-22 — OWNER RULING on the history-depth report: OANDA adopted for the STUDY span; seal embargo; census corrected (INFERRED); weekend-candle rule PROPOSED, not built; §3 items 3–4 declared before running

**Decisions (owner, 2026-10-22):**
1. **OANDA is the STUDY data source.** Dukascopy attempt 2 of 2 is **not spent** and stays the fallback under the 2026-10-20 conditions.
2. **Weekend candles:** report the live path's handling first, and the study applies the identical treatment. With no explicit live rule, propose folding into the following Monday as a spec change for review. **No implementation until approved.**
3. **Seal embargo:** the 2021-04-25 Sunday candle and anything within one trading day of the seal belong to neither side.
4. **Census correction:** appended, dated, marked INFERRED; no in-place rewrites.
5. **Run §3 items 3 and 4 on OANDA STUDY data. No study builds on this data until they pass.**

**What was done before any price was fetched:**
- **Live weekend handling: no explicit rule.**
  - `oanda_feed.py:249-251` drops only incomplete candles, so a weekend candle would enter the indicators as an ordinary bar.
  - The live feed serves none: 0 weekend-session candles in 30,810 cached bars for 2022–2026.
  - **Proposal written:** docs/specs/study_weekend_candle_spec.md (PROPOSED).
    - Sunday-session candles fold into Monday per the ruling.
    - **Open question raised:** Saturday-session candles are Friday after-close quotes (Fri 17:00 NY), not a Sunday open. The literal rule would make Monday's open a Friday-evening price. The spec recommends dropping them and asks for a ruling.
- **Embargo recorded** in data_map_spec §11.2.
  - It covers one trading day on each side of each seal edge: [2013-12-30T22:00Z, 2014-01-01T22:00Z) and [2021-04-22T21:00Z, 2021-04-26T21:00Z).
  - Effective spans: STUDY → 2013-12-30; SEALED 2014-01-02 → 2021-04-22; USED from 2021-04-27.
  - Applying the margin to both sides of both edges is the reading recorded; narrowing it is a fresh ruling.
- **Census correction appended** to data_map_spec §11.3 and foundation/market_data_facts.md (Corrections). The original text stands.

---

## 2026-10-22 — OWNER RULINGS on weekend candles: Saturday sessions DROP; Sunday sessions FOLD into Monday, approved after verifying the live Monday candle; embargo two-sided reading confirmed

**Rulings (owner, 2026-10-22):**
1. Saturday-session candles (open Fri 17:00 New York): **drop** in the study.
2. Sunday-session candles: **fold into the following Monday**, provided current OANDA data first shows a recent Monday daily candle opening at Sunday 17:00 New York and containing the Sunday open. Read-only; three recent Mondays.
3. **Embargo:** the two-sided reading in data_map_spec §11.2 is confirmed as written.
4. After the fold is built, re-run check 3 on every Monday in the study span and report counts per year before and after the rule. **No study starts until the Monday re-check passes.**

**Step-2 verification (read-only, 2026-10-22 01:25 PDT):** CONFIRMED on the Mondays of 2026-10-19, 10-12 and 10-05.
- The Monday D1 opens Sunday 14:00 PDT (17:00 New York).
- There are 0 M1 candles from Friday 17:00 to Sunday 17:00 New York.
- The first quote of the week is Sunday 14:04 PDT.
- D1 open = the week's first M1 open, 0.0 pips; D1 high, low and close = the session's M1 max, min and last close, 0.0 pips.
- **Control:** the D1 open against the M1 open one hour later differs by 2.1–30.3 pips.
- The project hash was identical before and after.

**study_weekend_candle_spec.md is now APPROVED.** The status line was updated as directed, the rule is appended as §6, and the original proposal text stands. The Monday re-check's pass criterion is declared in §6 before the conversion is built or run.

---

## 2026-10-22 — Weekend-candle rule built

**Built:**
- `studies/history_study_convert.py`, the rule exactly as approved in study_weekend_candle_spec.md §6: Saturday sessions dropped; Sunday sessions folded into the next weekday session with Sunday open, combined high/low, target close and target timestamp; an error if there is no target. It is a pure function and is never imported by the live path.
- **Gate 1:** 12 tests in `tests/test_history_study_convert.py`. They cover Sunday-only, Saturday-only, both, 2011-style continuous weekends, a holiday Monday, a missing first Monday slot, no target, folded-Monday consistency, inputs unmodified, and DST labelling.
- **Six mutants each killed:**

  | Mutant | Tests failing |
  |---|---|
  | Saturday folded like Sunday | 2 |
  | target keeps its own open | 6 |
  | Sunday close kept | 6 |
  | fold backwards | 7 |
  | H4 folded into the last slot | 5 |
  | Sunday dropped instead of folded | 6 |

  Each mutant was confirmed applied and confirmed reverted byte-identical, and the clean tests passed 12/12 with no bytecode.
- **Mutation-run correction:** the first mutation pass used `git checkout` to revert an untracked file. The revert failed and the mutants stacked, so only M1 of that pass was valid. It was discarded and redone with copy-based reverts, verified per mutant.

---

## 2026-11-01 — Live guard: alert when live code differs from main (incident I31 control)

**Change** (`scripts/live_guard.sh`, free zone; branch `feat/live-code-guard`). On every scheduled run, after the branch check, the guard lists tracked `*.py` / `*.sh` files under the project folder that differ from HEAD (staged or not). If there are any, it writes `##ALERT## LIVE CODE MODIFIED: …` to the day log and sends an ALERT naming each file, marked `(does not parse)` or `(deleted)` where true. Docs, ledgers, untracked files and files elsewhere under `$HOME` never alert. The branch check no longer returns early, so both alerts can fire on one run.

**Gate 1 — tests** (`tests/test_live_guard.py`, 8 new, in repos whose git root sits above a project folder with a space in its name, as in production):
- Before the change: 5 of the new alert tests failed against the old guard.
- After: `tests/test_live_guard.py` + `tests/test_shell_syntax.py` 24 passed.
- Rule 12 (should it reach the owner): alerts on unparseable, parseable, staged, shell and deleted edits; silent on a clean checkout, a change outside the project, and an untracked `.py`; repeats every run while the condition persists (deliberate, as the branch alert does); fires next to the branch alert when both hold.

**Mutation tests** (each applied, confirmed by `cmp`, reverted, confirmed identical, suite re-passed 13/13):

| Mutant | Caught by |
|---|---|
| M1 drop `--relative` | unparseable test (paths break) |
| M2 drop the `*.py`/`*.sh` filter | doc test |
| M3 drop the parse check | unparseable test |
| M4 diff unstaged only (no `HEAD`) | staged test |
| M5 code guard disabled | 5 alert tests |
| M6 include untracked files | untracked test |
| M7 drop the `(deleted)` mark | deleted test |
| M8 restore the old early return on main | 5 alert tests |
| M9 root-relative pathspec, `--relative` kept | **survived: equivalent mutant**, `--relative` alone keeps out-of-project files out |
| M10 root-relative pathspec and no `--relative` | outside-project test (+1) |

**Gate 2 — reality** (real git, real files, `/bin/bash` 3.2, notify stubbed so nothing was posted):
- Real live checkout (clean): no output, no log written, project hash identical before and after.
- Throwaway worktree of `main` with the actual broken file from 00:03 replayed: the guard wrote its `##ALERT## LIVE CODE MODIFIED` line, naming the file `(does not parse)`.
  (A `LIVE BRANCH` alert fired alongside it only because the probe worktree's branch could not be named `main`.)

**Full suite on the branch (2026-11-01):** 890 passed, 7 skipped (the gitignored ledgers are absent in a worktree), 2 deselected.

**Gate 3 — PENDING LIVE CONFIRMATION:** the first scheduled run after merge executes the new guard on the clean live checkout and stays silent (no `LIVE CODE MODIFIED` line in that day's log). A real alert from launchd on a real edit has not happened and should not be manufactured.

## 2026-11-05 — STUDY PHASE 1 DONE (gold data): gold's first OANDA session fails the weekend-fold check on one bar (free zone; branch `feat/leg-decomposition`)

**What:** fetch and validate XAU_USD over the archive's spans.
- Report: `studies/leg_data_report.md`.
- No study statistic has been computed. No spec is committed. The SEALED EXAM was not fetched (0 candles in the block).

**Premise checks:**
- **Gold:**
   - The account's instruments endpoint lists 68 instruments, all CURRENCY. Gold is not tradeable here.
   - **But the candles endpoint serves XAU_USD and XAG_USD** (HTTP 200, a candle dated 2026-11-05).

**Validation (all through `reality_run.py`, project UNCHANGED by hash, stderr empty):**
- **Gold: FAIL on one bar.**
  - 12,110 of 12,111 STUDY buckets match. The failure is the bucket opening 2006-03-19 14:00 PST, gold's first session in OANDA's history.
  - **Cause:** raw gold is consistent (12,873 / 12,873). The first hours served (2006-03-19 18:00 UTC) form an hourly bucket with no 4-hour bar. The approved weekend rule folds that Sunday-session hourly bar into Monday's first hourly bar, changing its open by $0.05. There is no Sunday 4-hour bar to fold alongside it.
  - **Not trimmed.** Starting gold at 2006-03-21 or excluding it is for the team.
  - Gold's history covers 2,025 of 2,343 STUDY sessions (it starts 2006-03-19).
- **The check can fail on real data:** it caught gold's real defect.
- **Limit, carried:** consistency between timeframes, not correctness of values. No second source exists.


## 2026-11-10 — STUDY RUN (descriptive, free zone): gold (XAU/USD) session movement, 2021-04-27 → 2026-09-09 (branch `feat/gold-session-study`)

**What:** when gold moves during the day, for a practice markup chart (owner request).
- Gold is **not tradeable** on the OANDA account (probe 2026-11-10: tradeable false; candles served).
- No 2014–2021 gold bar has ever been fetched. Gold is outside the data map; USED-span data, learning only.
- Spec: `docs/specs/gold_session_study_spec.md`. Report: `studies/gold_session_report.md`.

**Ordering:**
- Spec 1409a75: 23:37:17 PST, with the wrapper absent.
- Wrapper c313a6f: 23:37:53.
- First computation: 23:37:54 PST.
- One run through `reality_run.py --no-env`: exit 0, stderr 0 bytes, project UNCHANGED. Embedded output byte-identical.

**Method:**
- The unmodified session-movement runner, behind fixed code pins.
- Rebound: the instrument, the unit ($1.0, so "pips" means dollars), the hashes, the window, and the complete-day hours minus gold's 17:00 New York break.
- The break was checked first: 0 gold H1 bars open at 17:00 NY.
- Tests: 3, with 3 mutants killed (wrong break hour in two forms, wrong unit).

**Results** (1,325 complete days of 1,391):
- **Busiest hour:** 13:00 UTC (5 AM PST), $14.4. **Quietest:** 21:00 UTC (1 PM PST), $5.1. **Ratio 2.84**.
- **London/New York overlap block:** median share of the day's range 0.669. It holds the daily high on 32.0% of days and the low on 30.3%.
- **By 15:00 UTC (7 AM PST):** high set on 67.0% of days, low on 73.1%.
- **A second bump at 01:00 UTC (5 PM PST), $10.9.** The London open is modest ($8.3).
- **Mean ATR:** H1 $8.6, H4 $17.4, D1 $45.4. These mix price levels from about $1,800 to over $4,000.
- **DST rule:** no sharp boundary step. The 12:00 UTC step is 1.48, just under 1.5.

**Hypotheses, not computed:**
- the 5 PM PST bump as the Shanghai open;
- a sharper New York-open rise on a daylight-saving-aware clock.

**Limit:** hourly values are consistent with 4-hour bars, not verified against a second source.

## 2026-11-14 — GOLD PHASE A (A1, A2) BUILT: the swing tool and the idea log work in dollars (free zone; branch `feat/gold-tools`)

**What:** `docs/gold_plan.md` Phase A, steps A1 and A2. Owner request: "lets start with A … it MUST be thoroughly tested and the output must have supporting evidence".
- **A1** `studies/markup_swings.py`: a unit table (`XAU_USD` = US dollars, 3 decimals); FX keeps pips. A metal with no entry (XAG_USD, XPT_USD) is refused (SystemExit), never printed in pips.
- **A2** `scripts/trader_review.py`: `XAU_USD` as a PRACTICE instrument.
  - Never asked "are you taking it": taken = NO, pass reason "practice: not tradeable on the account".
  - Reward-to-risk and paper R pay a **$0.47** spread (OANDA's quoted spread: median ask − bid at the hourly close, 720 candles 2026-10-01 → 11-13 PT; p25 0.39, p75 0.54, widest hour 1 PM PT at 0.66). Not a venue's spread (plan Phase E).
  - Framework read: "not covered (the framework does not read this instrument)", never "not recorded" and never a disagreement.
  - The weekly review leaves practice ideas out of ideas / taken / passed / read-not-recorded and shows them on their own line, "3b PRACTICE". Waiting lists name them "practice", never "passed".
  - `trader_review_log.csv` gains `practice_ideas`, `practice_scored`, `practice_avg_r`; an older log migrates via `ledger_io.migrate_header` (neither real ledger exists yet).
- **A3** (the playbook's gold section) is **deferred** to the W47 Friday review (owner decision O3; the playbook changes one rule at a time).

**Before (same instrument as after):** the unchanged tool on live XAU_USD through `reality_run.py script` printed `ATR14 4367130.7 pips` (monthly), `2222435.1 pips` (weekly); exit 0, project UNCHANGED.

**Tests:** full suite on the branch after rebasing onto `a8bb66d`: **1141 passed, 10 skipped, 3 deselected, 16 xfailed**. New: `tests/test_markup_swings.py` (10, the tool's first tests) and 7 in `tests/test_trader_review.py`; the 23 existing idea-log tests pass unchanged.

**Mutation run** (scratch script; each substitution must match exactly once; `PYTHONDONTWRITEBYTECODE=1`; each file restored byte-identical; `__pycache__` cleared, then a clean run): **14 of 14 killed.**
- A1: gold falls back to the pip rule; unknown metal not refused; swing prices at 5 decimals; ATR divided by 0.0001; swing reported before k right-hand candles close; a forming candle counts toward confirmation; ATR as a plain mean; a lower high labelled higher high.
- A2: gold spread priced by the pip rule; gold asked "are you taking it"; practice counted as passes; old review log not migrated; gold read through the framework lookup; waiting list says "passed".
- Clean re-run: 10 passed, 30 passed. Source md5 identical before and after the run.

**REALITY GATE** (live OANDA, branch code, `scripts/reality_run.py`, every run "project files: UNCHANGED (verified by hash)", stderr 0 bytes):
- XAU_USD, branch: `XAU_USD live mid 3884.685 at 2026-11-13 13:59 PST (tradeable: False)`; `M ATR14 436.7 dollars`, `W 222.2`, `D 89.6`, `H4 33.6`, `H1 15.4`. The owner's notes said ≈ $90 / $34 / $15, and the 3884.685 close matches their TradingView check.
- Before vs after on XAU_USD: 64 of 64 swing lines identical (time, kind, price, label); ATR after = before ÷ 10,000 on all five frames; the whole output identical once units and number formatting are normalised.
- Idea log, branch, via a driver calling `trader_review.main` (`idea`, `score`, `review --no-write`) in the temp copy: module path = the worktree; idea `XAU_USD_SHORT` 4145 / stop 4175 / target 4085 recorded with reward-to-risk 1.95 after the $0.47 spread; the waiting list reads `practice`; scored −1.016R (−1.02R on screen); review `1 IDEAS 0 logged: 0 taken, 0 passed` and `3b PRACTICE 1 on practice charts (not tradeable here), 1 scored on paper, average -1.02R. (1 scored: far too few to conclude.)`; exit codes [0, 0, 0]. No `idea_journal.csv` or `trader_review_log.csv` in the project before or after.

**Two false passes caught during verification and not counted:**
1. `reality_run.py --code <worktree> script studies/markup_swings.py` run from the live folder verified **`main`'s** script, not the branch's. `script` paths resolve against the current directory (line 189), not `--code`. It printed pips with exit 0 and "UNCHANGED". All branch runs above pass the worktree's absolute script path, and the idea-log driver prints its module path.
2. A main-vs-branch comparison with an unquoted `--code` path (the folder name has a space) never started the branch run. Both "outputs" were `main`'s, giving 0 differences. Redone with quoting and one confirmed run per side.

**For the team (not changed here):**
- **The `reality_run.py --code` / `script` trap above.** Any past branch verification that passed a relative script path may have exercised `main`. A fix (resolve a relative script path against `--code`, or refuse when `--code` is given and the path lies outside it) is a `scripts/` change for its own task.
- **The markup tool's 150 monthly candles reach back to mid-2014**, inside the 2014–2021 span: the proposed exam for gold (ruling T1). The 2026-11-14 before-run printed a gold 2015 monthly low. The data map does not say whether a monthly chart read counts; a ruling, or a fetch that starts at 2021-04-26, is for the team.

## 2026-11-14 — GOLD BREAKOUT STUDY (C2) RESULT (descriptive, free zone; branch `feat/gold-breakout-study`): a wick through a gold swing mostly fails recently; a daily close beyond is about even (R45)

**What:** `docs/gold_plan.md` Phase C, study C2, at the owner's request ("start your breakout study now"). When gold trades past the latest confirmed daily swing (markup rule, k = 3), how often is it back inside within a few days? Definition W = a wick beyond, definition C = a close beyond (the markup's "last break"). **Descriptive: no entries, no R, no costs.**

**Ordering:**
- Spec `docs/specs/gold_breakout_study_spec.md`: commit c523494 at **23:17:42 PST**, the runner absent (`ls`: No such file).
- Runner `studies/gold_breakout_study.py` + `tests/test_gold_breakout_study.py`: commit 1be3e23 at **23:22:54 PST**.
- **First computation: 23:23:02 PST.** One run: `reality_run.py --no-env --code <worktree> script <worktree absolute path>/studies/gold_breakout_study.py ~/intel_study_archives`. Exit 0, stderr 0 bytes, project UNCHANGED (verified by hash).
- Rebased onto 3915ca9 after the run: spec = 12be852, runner = 7c3e5e4. Content unchanged: spec sha256 `a74e931d93e1295f1afd253fdc2f36953aa4d489d6956b8492b846f1dd7bc5e4`; runner sha256 `5e7f401901471d54cf185afde096c4eb83f85f09f52a56ccee5e53f919aaf916`, equal to the run's committed bytes at 1be3e23.

**Data:**
- `research_archive_legs/XAU_USD_D.csv` (sha256 6202a13d…e3ca), equal to the archive manifest.
- Spans STUDY and USED; FORWARD not used.
- Gold from the 2006-03-21 session: the leg study's start, listed in the gold plan as team ruling T2 and noted here for the team.
- 0 rows dated 2014-01-01 → 2021-04-25 in the file (checked before the spec). The runner refuses any such row (mutant B6 shows the refusal is tested).

**Tests:**
- 18 tests in `tests/test_gold_breakout_study.py`:
  - planted held, wick-failed and close-failed breaks, up and mirrored down;
  - both failure windows at their edges; one event per level; the latest swing is the level;
  - ungraded and warm-up kept apart; era split, FORWARD and pre-start dropped;
  - exam row and wrong hash refused; spec hashes = runner hashes;
  - Wilson (81/263 → 0.2553–0.3662; 0/10 → 0–0.2775) and Newcombe (56/70 vs 48/80 → 0.2000 [0.0524, 0.3339]) against published values;
  - ATR series ends at `markup_swings.atr`.
- Full suite before the runner commit: **1159 passed**, 10 skipped, 3 deselected, 16 xfailed.
- Mutation run, 12 mutants: **11 killed**:
  - wick window shifted; close window cut; level a day late; a level reused; ATR of day d;
  - exam refusal removed; first swing kept; hash check removed; Newcombe wrong side; gold start ignored; overshoot window cut.
- **1 survived: B3a** (a level used on its own confirmation day). It is an equivalent mutant (INFERRED, by argument):
  - the confirmation day is one of the swing's own 3 right-hand candles, so its high or low cannot pass the swing;
  - and an older level replaced that day cannot be broken that day either (a higher new swing high already broke it; a lower one caps the day below it).
  - It was named in the spec's mutation list before this was seen. B3b (a level active a day late) is the catchable form, and was killed.
- Clean re-run 18 passed; source md5 identical before and after.

**Output (verbatim, except that the benchmark-instrument lines were removed in the gold-only rewrite):**

```
# Gold breakout study (C2): output

## Data
- XAU_USD STUDY: 2024 daily bars, 2006-03-20 -> 2013-12-29
- XAU_USD USED: 1388 daily bars, 2021-04-26 -> 2026-09-08

## Definition W (a wick beyond; failed = a close back inside on days d..d+2)
### XAU_USD STUDY
- up: N 98: failed 44, held 54 -> failed 44.9% [35.4, 54.8]  about even  (ungraded 0, warm-up 0)
- down: N 77: failed 46, held 31 -> failed 59.7% [48.6, 70.0]  about even  (ungraded 0, warm-up 0)
- both: N 175: failed 90, held 85 -> failed 51.4% [44.1, 58.7]  about even  (ungraded 0, warm-up 0)
- overshoot (ATR), failed: N 90, p50 0.70 / p75 1.10 / p90 1.73
- overshoot (ATR), held: N 85, p50 1.78 / p75 2.28 / p90 3.26
### XAU_USD USED
- up: N 68: failed 40, held 28 -> failed 58.8% [47.0, 69.7]  about even  (ungraded 0, warm-up 1)
- down: N 48: failed 37, held 11 -> failed 77.1% [63.5, 86.7]  most breaks fail  (ungraded 0, warm-up 0)
- both: N 116: failed 77, held 39 -> failed 66.4% [57.4, 74.3]  most breaks fail  (ungraded 0, warm-up 1)
- overshoot (ATR), failed: N 77, p50 0.78 / p75 1.12 / p90 2.07
- overshoot (ATR), held: N 39, p50 2.26 / p75 3.16 / p90 3.81

## Comparisons, definition W (failed share; 95% Newcombe interval)
- STUDY gold up minus gold down: -14.8 points [-28.8, +0.0]  no clear difference
- USED gold up minus gold down: -18.3 points [-33.5, -0.8]  differs
- XAU_USD era readings (both sides): about even / most breaks fail -> not stable across eras

## Definition C (a close beyond; failed = a close back inside on days d+1..d+3)
### XAU_USD STUDY
- up: N 82: failed 26, held 56 -> failed 31.7% [22.6, 42.4]  most breaks hold  (ungraded 0, warm-up 0)
- down: N 69: failed 39, held 30 -> failed 56.5% [44.8, 67.6]  about even  (ungraded 0, warm-up 0)
- both: N 151: failed 65, held 86 -> failed 43.0% [35.4, 51.0]  about even  (ungraded 0, warm-up 0)
- close < 0.25 ATR beyond: N 51, held 18 (35.3%)
- close 0.25-0.5 ATR beyond: N 37, held 23 (62.2%)
- close 0.5-1.0 ATR beyond: N 49, held 32 (65.3%)
- close >= 1.0 ATR beyond: N 14, held 13 (92.9%)  INSUFFICIENT
### XAU_USD USED
- up: N 59: failed 25, held 34 -> failed 42.4% [30.6, 55.1]  about even  (ungraded 0, warm-up 1)
- down: N 37: failed 18, held 19 -> failed 48.6% [33.4, 64.1]  about even  (ungraded 0, warm-up 0)
- both: N 96: failed 43, held 53 -> failed 44.8% [35.2, 54.7]  about even  (ungraded 0, warm-up 1)
- close < 0.25 ATR beyond: N 31, held 16 (51.6%)
- close 0.25-0.5 ATR beyond: N 32, held 14 (43.8%)
- close 0.5-1.0 ATR beyond: N 23, held 14 (60.9%)
- close >= 1.0 ATR beyond: N 10, held 9 (90.0%)  INSUFFICIENT

## Comparisons, definition C (failed share; 95% Newcombe interval)
- STUDY gold up minus gold down: -24.8 points [-39.1, -8.9]  differs
- USED gold up minus gold down: -6.3 points [-25.7, +13.5]  no clear difference
- XAU_USD era readings (both sides): about even / about even -> stable across eras

## Failed share by calendar year (both sides)
- XAU_USD STUDY W: 2006 50% (N 10, INSUFFICIENT); 2007 48% (N 23); 2008 44% (N 25); 2009 62% (N 24); 2010 42% (N 24); 2011 50% (N 24); 2012 55% (N 22); 2013 61% (N 23)
- XAU_USD STUDY C: 2006 44% (N 9, INSUFFICIENT); 2007 43% (N 21); 2008 38% (N 21); 2009 52% (N 21); 2010 48% (N 23); 2011 38% (N 21); 2012 53% (N 19, INSUFFICIENT); 2013 25% (N 16, INSUFFICIENT)
- XAU_USD USED W: 2021 81% (N 16, INSUFFICIENT); 2022 68% (N 22); 2023 59% (N 22); 2024 71% (N 21); 2025 62% (N 21); 2026 57% (N 14, INSUFFICIENT)
- XAU_USD USED C: 2021 58% (N 12, INSUFFICIENT); 2022 38% (N 16, INSUFFICIENT); 2023 45% (N 22); 2024 53% (N 17, INSUFFICIENT); 2025 45% (N 20); 2026 22% (N 9, INSUFFICIENT)

Intervals assume independent events; breaks a few days apart are not fully
independent, so the intervals are approximate and somewhat too narrow (spec §5.5).
Descriptive only: no entries, no R, no costs. Not evidence of an edge (spec §5.6).
```

**Readings (frozen rules, spec §5):**
- **Wick breaks:** gold "about even" in 2006–2013 (51.4% [44.1, 58.7], N 175) and "most breaks fail" in 2021–2026 (66.4% [57.4, 74.3], N 116): **not stable across eras**.
  - Gold downside 2021–2026: 77.1% failed, most fail.
  - Gold up minus down 2021–2026: −18.3 (differs).
- **Close breaks:** gold "about even" in both eras (43.0%, 44.8%; **stable**). Gold upside 2006–2013 "most breaks hold" (31.7% [22.6, 42.4]).
  - Gold up minus down 2006–2013: −24.8 (differs). Every 2021–2026 comparison: no clear difference.
- **Distance buckets:** shown, no rule reads them. The ≥ 1.0 ATR bucket is INSUFFICIENT in both eras (14, 10).
- **Intervals assume independent events and are somewhat too narrow** (§5.5). **Not an entry rule or an edge** (§5.6).

**Recorded:**
- R45 in `foundation/research_findings.md` (README and skill counts 44 → 45).
- A gold line in `foundation/chart_reading_method.md` §2.
- Inventory row "Breakouts holding" → TESTED, descriptive.
- Plain-words report: `studies/gold_breakout_report.md`.

**Hypothesis recorded, not tested:** in each era, breaks against that era's big trend failed more often (2006–2013 upside held more; 2021–2026 downside wicks failed most). Whether breaks with the higher-timeframe trend hold more often needs its own pre-registered run.

## 2026-11-16 — GOLD C1/C3 RESULTS (descriptive, free zone; branch `feat/gold-c1-c3`): gold moves about 1.4–1.6% of its price a day (R47); most first pullbacks reach 38.2%, 50% and 61.8% are about even (R48)

**What:** `docs/gold_plan.md` Phase C, studies C1 (how far gold moves, in percent of price) and C3 (how deep gold's first pullback goes), at the owner's request ("go on C1 and C3"). **Descriptive: no entries, no R, no costs.**

**Ordering:**
- Specs `docs/specs/gold_move_size_study_spec.md` + `docs/specs/gold_pullback_depth_study_spec.md`: commit 4e0957f at **19:29:18 PST**, before either runner existed. sha256 `b0a688c5…5f8b4a` / `f474601f…5ba1e`.
- Runners `studies/gold_move_size_study.py` + `studies/gold_pullback_depth_study.py` and their tests: commit d0151a1 at **19:35:35 PST**. sha256 `ce8465ec…e7e02` / `91a261e5…85473`.
- **First computation: 19:35:42 PST (C1), 19:35:43 PST (C3).** One run each: `reality_run.py --no-env script <worktree absolute path> ~/intel_study_archives/research_archive_legs`. Exit 0, stderr 0 bytes, project UNCHANGED (verified by hash).

**Data:**
- `research_archive_legs/XAU_USD_D.csv` (6202a13d…e3ca), `XAU_USD_H4.csv` (e101117d…011c), `XAU_USD_H1.csv` (eabec665…8e02a4be, C1 only): equal to the archive manifest's `files` entries.
- Spans STUDY and USED; FORWARD not used. Gold from the 2006-03-21 session (T2).
- No row dated 2014-01-01 → 2021-04-25 exists in the files; both runners refuse any such row (mutant M4 shows the refusal is tested in both test files).
- C3 reuses the first-pullback detector unchanged (`first_pullback_study.find_entries`, `bar_context`, `session_table`, `mirrored`), with `use_trend=False`.

**Tests:**
- `tests/test_gold_move_size_study.py`, 12 tests: TR% by hand including gaps both ways; last-bar ATR % = `markup_swings.atr` ÷ close; warm-up excluded; eras share no close; percentiles; H4/D and H1/D ratios; year grouping and small years; era split, FORWARD and pre-start skipped; exam row and wrong hash refused; spec hashes = runner hashes.
- `tests/test_gold_pullback_depth_study.py`, 10 tests: the owner-leg replica reaches 23.6% and 38.2%, expires at 50% and deeper; the reflected leg counts the same as a fall; a window past the end is cut off, not expired; qualified-leg years; each era builds its own context from warm-up; the monotonic check and its loud failure (planted); Wilson and Newcombe against published values; reading rules; loader refusals; spec hashes.
- Mutation run, **9 mutants, 9 caught** (each source change confirmed applied; sources restored and checked by sha256; `__pycache__` cleared; clean re-run 22 passed): TR% over the bar's own close; a true range across eras; ATR warm-up kept; exam refusal removed (caught by both files); hash refusal removed (both); cut-off counted as expired; falls not mirrored; context carried across eras; monotonic check disabled.
- Full suite before the runner commit: **1239 passed**, 10 skipped, 3 deselected, 16 xfailed.

**Spot checks against the raw data (independent of the runners):**
- C1: the STUDY daily median TR% recomputed from the CSV by a separate script: N 2,023, **1.614** (runner: 1.614). The USED last daily bar's `markup_swings.atr` = 103.45 on a close of 4,402.115 = **2.350%** (runner: 2.350).
- C3: the last USED fall leg at 38.2% traced bar by bar from the raw H4 prices: anchor 2026-08-24 21:00Z high 4,697.105 (a strict 120-bar high), qualified at the 2026-08-28 13:00Z bar, extreme 4,282.625 (drop 414.48 = 3.8 daily ATR of 108.934), level 4,440.956, touched by the 2026-09-03 05:00Z bar (high 4,443.715). No earlier qualified bar reached its level. A first version of this hand check printed a false "False" because of a bug in the check itself; the bar-by-bar trace replaced it.

**Output C1 (verbatim):**

```
# Gold move-size study (C1): output

## D
### STUDY: 2024 bars, 2006-03-20T22:00 -> 2013-12-29T22:00; true range on 2023 (first bar excluded), ATR % on 2010 (warm-up excluded)
- true range % of price: p10 0.844 / p25 1.127 / p50 1.614 / p75 2.320 / p90 3.233; mean 1.893
- ATR(14) % of price: p25 1.384 / p50 1.688 / p75 2.211; last bar 1.728
- dollars: median true range $17.83; median close $1123.05
### USED: 1388 bars, 2021-04-26T21:00 -> 2026-09-08T21:00; true range on 1387 (first bar excluded), ATR % on 1374 (warm-up excluded)
- true range % of price: p10 0.765 / p25 0.982 / p50 1.353 / p75 1.880 / p90 2.582; mean 1.585
- ATR(14) % of price: p25 1.214 / p50 1.381 / p75 1.652; last bar 2.350
- dollars: median true range $29.81; median close $2029.01

## H4
### STUDY: 12105 bars, 2006-03-20T22:00 -> 2013-12-30T18:00; true range on 12104 (first bar excluded), ATR % on 12091 (warm-up excluded)
- true range % of price: p10 0.239 / p25 0.344 / p50 0.549 / p75 0.882 / p90 1.347; mean 0.709
- ATR(14) % of price: p25 0.495 / p50 0.626 / p75 0.815; last bar 0.504
- dollars: median true range $6.03; median close $1124.38
### USED: 8321 bars, 2021-04-26T21:00 -> 2026-09-09T17:00; true range on 8320 (first bar excluded), ATR % on 8307 (warm-up excluded)
- true range % of price: p10 0.210 / p25 0.310 / p50 0.482 / p75 0.732 / p90 1.093; mean 0.598
- ATR(14) % of price: p25 0.435 / p50 0.513 / p75 0.658; last bar 0.827
- dollars: median true range $10.90; median close $2029.56

## H1
### STUDY: 47967 bars, 2006-03-20T22:00 -> 2013-12-30T21:00; true range on 47966 (first bar excluded), ATR % on 47953 (warm-up excluded)
- true range % of price: p10 0.099 / p25 0.154 / p50 0.252 / p75 0.422 / p90 0.667; mean 0.338
- ATR(14) % of price: p25 0.230 / p50 0.299 / p75 0.395; last bar 0.251
- dollars: median true range $2.79; median close $1125.12
### USED: 31816 bars, 2021-04-26T22:00 -> 2026-09-09T20:00; true range on 31815 (first bar excluded), ATR % on 31802 (warm-up excluded)
- true range % of price: p10 0.102 / p25 0.147 / p50 0.225 / p75 0.355 / p90 0.547; mean 0.294
- ATR(14) % of price: p25 0.207 / p50 0.252 / p75 0.331; last bar 0.415
- dollars: median true range $5.13; median close $2029.40

## A 4-hour bar and an hour compared with a day (median true range % / daily median)
- STUDY: H4 / D 0.340; H1 / D 0.156
- USED: H4 / D 0.356; H1 / D 0.166

## USED compared with STUDY (median true range %)
- D: USED / STUDY 0.838; p25-p75 STUDY [1.127, 2.320] USED [0.982, 1.880] -> overlapping
- H4: USED / STUDY 0.878; p25-p75 STUDY [0.344, 0.882] USED [0.310, 0.732] -> overlapping
- H1: USED / STUDY 0.891; p25-p75 STUDY [0.154, 0.422] USED [0.147, 0.355] -> overlapping

## By calendar year, daily bars
- STUDY 2006: N 203; median true range 1.972%; median ATR 2.235%; median close $622.70
- STUDY 2007: N 261; median true range 1.414%; median ATR 1.427%; median close $671.35
- STUDY 2008: N 261; median true range 2.512%; median ATR 2.470%; median close $882.65
- STUDY 2009: N 261; median true range 1.726%; median ATR 1.735%; median close $948.46
- STUDY 2010: N 260; median true range 1.447%; median ATR 1.598%; median close $1214.25
- STUDY 2011: N 260; median true range 1.535%; median ATR 1.412%; median close $1544.45
- STUDY 2012: N 259; median true range 1.218%; median ATR 1.408%; median close $1664.03
- STUDY 2013: N 258; median true range 1.570%; median ATR 1.889%; median close $1370.74
- USED 2021: N 177; median true range 1.098%; median ATR 1.243%; median close $1794.42
- USED 2022: N 258; median true range 1.282%; median ATR 1.401%; median close $1804.60
- USED 2023: N 257; median true range 1.079%; median ATR 1.234%; median close $1943.60
- USED 2024: N 259; median true range 1.239%; median ATR 1.345%; median close $2382.91
- USED 2025: N 258; median true range 1.487%; median ATR 1.464%; median close $3345.74
- USED 2026: N 178; median true range 2.262%; median ATR 2.606%; median close $4542.03

Bars are not independent (volatility clusters), so no interval is given (spec §5.1).
Descriptive only: no entries, no R, no costs. Not evidence of an edge (spec §5.4).
```

**Output C3 (verbatim):**

```
# Gold pullback-depth study (C3): output

## STUDY: 12105 H4 bars, 2006-03-20T22:00 -> 2013-12-30T18:00
### rallies (pullbacks in a rally)
- legs: anchors 299, warm-up 18, replaced 252, expired before qualifying 1
- 23.6%: qualified 45; reached 42, expired 3, cut off 0 -> reached 93.3% [82.1, 97.7] most reach it
- 38.2%: qualified 45; reached 32, expired 13, cut off 0 -> reached 71.1% [56.6, 82.3] most reach it
- 50.0%: qualified 45; reached 28, expired 17, cut off 0 -> reached 62.2% [47.6, 74.9] about even
- 61.8%: qualified 45; reached 25, expired 20, cut off 0 -> reached 55.6% [41.2, 69.1] about even
- 78.6%: qualified 45; reached 13, expired 32, cut off 0 -> reached 28.9% [17.7, 43.4] most don't  (secondary)
- 100.0%: qualified 45; reached 9, expired 36, cut off 0 -> reached 20.0% [10.9, 33.8] most don't  (secondary)
- qualified legs by anchor year: {2006: 3, 2007: 5, 2008: 6, 2009: 6, 2010: 4, 2011: 6, 2012: 6, 2013: 9}
### falls (bounces in a fall)
- legs: anchors 693, warm-up 35, replaced 635, expired before qualifying 1
- 23.6%: qualified 57; reached 57, expired 0, cut off 0 -> reached 100.0% [93.7, 100.0] most reach it
- 38.2%: qualified 57; reached 51, expired 6, cut off 0 -> reached 89.5% [78.9, 95.1] most reach it
- 50.0%: qualified 57; reached 43, expired 14, cut off 0 -> reached 75.4% [62.9, 84.8] most reach it
- 61.8%: qualified 57; reached 34, expired 23, cut off 0 -> reached 59.6% [46.7, 71.4] about even
- 78.6%: qualified 57; reached 24, expired 33, cut off 0 -> reached 42.1% [30.2, 55.0] about even  (secondary)
- 100.0%: qualified 57; reached 14, expired 43, cut off 0 -> reached 24.6% [15.2, 37.1] most don't  (secondary)
- qualified legs by anchor year: {2006: 2, 2007: 6, 2008: 11, 2009: 8, 2010: 11, 2011: 9, 2012: 7, 2013: 3}
### both
- 23.6%: qualified 102; reached 99, expired 3, cut off 0 -> reached 97.1% [91.7, 99.0] most reach it
- 38.2%: qualified 102; reached 83, expired 19, cut off 0 -> reached 81.4% [72.7, 87.7] most reach it
- 50.0%: qualified 102; reached 71, expired 31, cut off 0 -> reached 69.6% [60.1, 77.7] most reach it
- 61.8%: qualified 102; reached 59, expired 43, cut off 0 -> reached 57.8% [48.1, 67.0] about even
- 78.6%: qualified 102; reached 37, expired 65, cut off 0 -> reached 36.3% [27.6, 45.9] most don't
- 100.0%: qualified 102; reached 23, expired 79, cut off 0 -> reached 22.5% [15.5, 31.6] most don't

## USED: 8321 H4 bars, 2021-04-26T21:00 -> 2026-09-09T17:00
### rallies (pullbacks in a rally)
- legs: anchors 221, warm-up 6, replaced 189, expired before qualifying 0
- 23.6%: qualified 32; reached 32, expired 0, cut off 0 -> reached 100.0% [89.3, 100.0] most reach it
- 38.2%: qualified 32; reached 25, expired 7, cut off 0 -> reached 78.1% [61.2, 89.0] most reach it
- 50.0%: qualified 32; reached 19, expired 13, cut off 0 -> reached 59.4% [42.3, 74.5] about even
- 61.8%: qualified 32; reached 14, expired 18, cut off 0 -> reached 43.8% [28.2, 60.7] about even
- 78.6%: qualified 32; reached 9, expired 23, cut off 0 -> reached 28.1% [15.6, 45.4] most don't  (secondary)
- 100.0%: qualified 32; reached 6, expired 26, cut off 0 -> reached 18.8% [8.9, 35.3] most don't  (secondary)
- qualified legs by anchor year: {2021: 4, 2022: 9, 2023: 5, 2024: 6, 2025: 3, 2026: 5}
### falls (bounces in a fall)
- legs: anchors 523, warm-up 8, replaced 478, expired before qualifying 1
- 23.6%: qualified 44; reached 44, expired 0, cut off 0 -> reached 100.0% [92.0, 100.0] most reach it
- 38.2%: qualified 44; reached 36, expired 8, cut off 0 -> reached 81.8% [68.0, 90.5] most reach it
- 50.0%: qualified 44; reached 30, expired 14, cut off 0 -> reached 68.2% [53.4, 80.0] most reach it
- 61.8%: qualified 44; reached 22, expired 22, cut off 0 -> reached 50.0% [35.8, 64.2] about even
- 78.6%: qualified 44; reached 15, expired 29, cut off 0 -> reached 34.1% [21.9, 48.9] most don't  (secondary)
- 100.0%: qualified 44; reached 11, expired 33, cut off 0 -> reached 25.0% [14.6, 39.4] most don't  (secondary)
- qualified legs by anchor year: {2021: 3, 2022: 10, 2023: 9, 2024: 9, 2025: 9, 2026: 4}
### both
- 23.6%: qualified 76; reached 76, expired 0, cut off 0 -> reached 100.0% [95.2, 100.0] most reach it
- 38.2%: qualified 76; reached 61, expired 15, cut off 0 -> reached 80.3% [70.0, 87.7] most reach it
- 50.0%: qualified 76; reached 49, expired 27, cut off 0 -> reached 64.5% [53.3, 74.3] most reach it
- 61.8%: qualified 76; reached 36, expired 40, cut off 0 -> reached 47.4% [36.5, 58.4] about even
- 78.6%: qualified 76; reached 24, expired 52, cut off 0 -> reached 31.6% [22.2, 42.7] most don't
- 100.0%: qualified 76; reached 17, expired 59, cut off 0 -> reached 22.4% [14.5, 32.9] most don't

## Rallies minus falls (reached share; 95% Newcombe interval)
- STUDY 23.6%: -6.7 points [-17.9, +1.0]  no clear difference
- STUDY 38.2%: -18.4 points [-33.9, -3.0]  differ
- STUDY 50.0%: -13.2 points [-30.5, +4.6]  no clear difference
- STUDY 61.8%: -4.1 points [-22.7, +14.6]  no clear difference
- STUDY 78.6%: -13.2 points [-30.3, +5.5]  no clear difference
- STUDY 100.0%: -4.6 points [-20.1, +12.1]  no clear difference
- USED 23.6%: +0.0 points [-10.7, +8.0]  no clear difference
- USED 38.2%: -3.7 points [-22.7, +13.8]  no clear difference
- USED 50.0%: -8.8 points [-29.6, +12.3]  no clear difference
- USED 61.8%: -6.2 points [-27.3, +15.8]  no clear difference
- USED 78.6%: -6.0 points [-25.4, +15.2]  no clear difference
- USED 100.0%: -6.2 points [-23.7, +13.3]  no clear difference

## Stable across eras (rule-2 readings, STUDY / USED)
- rallies 23.6%: most reach it / most reach it -> stable across eras
- rallies 38.2%: most reach it / most reach it -> stable across eras
- rallies 50.0%: about even / about even -> stable across eras
- rallies 61.8%: about even / about even -> stable across eras
- falls 23.6%: most reach it / most reach it -> stable across eras
- falls 38.2%: most reach it / most reach it -> stable across eras
- falls 50.0%: most reach it / most reach it -> stable across eras
- falls 61.8%: about even / about even -> stable across eras
- both 23.6%: most reach it / most reach it -> stable across eras
- both 38.2%: most reach it / most reach it -> stable across eras
- both 50.0%: most reach it / most reach it -> stable across eras
- both 61.8%: about even / about even -> stable across eras

## Check: shares never rise with depth
- STUDY rallies: ok
- STUDY falls: ok
- USED rallies: ok
- USED falls: ok
- overall: ok

Legs overlap (a rally leg and a fall leg can run at once), so the intervals are
approximate and somewhat too narrow (spec §5.5). Shares are lower bounds for
'eventually' (spec §5.6). Descriptive only: no entries, no R, no costs (spec §5.7).
```

**Reading (spec rules):**
- **C1 (R47):** typical gold day 1.61% (2006–13) / 1.35% (2021–26) of price; ATR 1.69% / 1.38%; a 4-hour bar ≈ a third of a day and an hour ≈ a sixth, in both eras. Eras "overlapping" on every timeframe (rule 2). 2026 to 09-08 is the busiest year in either era (median ATR 2.61%). Live context (markup tool, 2026-11-16 16:06 PST): daily ATR $87.05 at $3,859.58 = 2.26% of price.
- **C3 (R48):** 23.6% and 38.2% "most reach it" in every cell; 50% "about even" in rallies, "most reach it" in falls; 61.8% "about even" everywhere; all readings stable across eras. Rallies vs falls: 1 of 12 comparisons clear (STUDY 38.2%), uncorrected: a hint, not a finding. Monotonic check ok; cut-off 0 in every cell.

**Not claimed:** no entry rule or edge (touching is not holding); no interval for C1 (bars cluster); C3 intervals approximate (legs overlap). The installed `trading-foundation` skill is not rebuilt on the branch (`foundation/build_skill.sh` after merge).

---

## 2026-11-16 — ALERTS MUTED: a one-file switch silences every notification; the scheduled jobs keep running (free zone, owner request; branch `feat/mute-alerts`)

**Owner, 2026-11-16:** "cut all alerts off", focus on gold. Spec first: `docs/specs/alert_mute_spec.md` (586cd80); build 00bde88.

**What changed:** `scripts/notify.sh` sends nothing while `ALERTS_MUTED` exists in the project folder (gitignored local state). Each muted alert is appended to its record log as `MUTED (not sent; ALERTS_MUTED present) <CATEGORY>: <text>` and gets no `notification_log.csv` row. Every category is muted, the live-checkout guard and the heartbeat included. The scheduled jobs are untouched and keep writing the ledgers. **Cost:** while muted, a broken job reaches nobody; the evidence stays in the day logs.

**Gate 1 (controlled input):**
- `tests/test_notify_helper.py`: 11 passed (5 new: muted sends nothing and logs the alert; muted without terminal-notifier skips osascript; the muted line goes to the record log; unmuted still sends and records; `notify.sh` is the only sender under `scripts/`).
- Mutants, each confirmed applied (`git diff --numstat` 1 line), each reverted (`grep -c MUTANT` 0), with bytecode off:
  - M1, mute check disabled: 3 failed;
  - M2, muted line written to the click target instead of the record log: 1 failed;
  - M3, a direct `osascript` call planted in `scripts/crash.sh`: 1 failed.
  - Clean after clearing `__pycache__`: 11 passed.
- Full suite on the branch: **1244 passed, 10 skipped, 3 deselected, 16 xfailed**.

**Gate 2 (reality):** the real `scripts/notify.sh` under `/bin/bash` 3.2.57 with the real terminal-notifier (`~/Applications/terminal-notifier.app`, executable), against a throwaway project folder:
- muted: exit 0; the log got `MUTED (not sent; ALERTS_MUTED present) ALERT: TEST muted: you should NOT see this → logs/check.log`; no `notification_log.csv` was created;
- control, unmuted: exit 0; `notification_log.csv` got `2026-11-17T05:44:46Z,ALERT,,,"TEST unmuted: mute-switch check, safe to dismiss → logs/check.log"`. That row is written only when the send exits 0, so the real notifier did send, and the muted run did not.

### Gate 3 — PENDING LIVE CONFIRMATION
- With `ALERTS_MUTED` present in the live project, the next scheduled run that would have notified writes a `MUTED` line in its day log and adds no `notification_log.csv` row. The Sunday 12:30 heartbeat always notifies.


## 2026-11-16 — GOLD SPEC REMEDIATION (free zone; branch `feat/gold-rule-specs`; specs not run)

**What:** the owner's pre-run remediation brief for gold specs A (GTP-1), B (GMW-1) and C (GNC-1), plus a new spec PRC-1. Full report: `docs/reports/gold_spec_remediation_2026-11-16.md`. No spec was run. No sealed-exam data was fetched, loaded or read.

**Changes:**
- `studies/gold_rule_costs.held_nights`: financing that does not charge an exit at the 17:00 New York roll. Tue 10:00 → Wed 14:00 PT 1 night (shared helper: 4); Wed 10:00 → Thu 14:00 PT 3 (shared: 4); one session 0. `tests/test_gold_rule_costs.py`, 6 tests; 3 mutants caught.
- GTP-1 SHELVED (expected 12–20 long episodes, INSUFFICIENT by its own rule), with a correction: the 78.6% share among legs that reached 38.2% is 40.6% (rallies) and 47.1% (falls), not "about a third".
- GMW-1 and GNC-1 amended: exits at 1:00 PM PT (not the 17:00 New York roll); gap fills at the bar's open; Šidák α 0.0073 over a family of seven; one +0.05R line for pass and fail; GMW-1 takes the exam if several pass; equal stop distance in B1 and B2; capped and uncapped results; 0.15 and 0.30 ATR floors with 0.30 binding; B's news-day side check removed; implementation decisions and named mutants written in.
- New: `docs/specs/post_release_continuation_spec.md` (PRC-1), `studies/fomc_statement_times_2006_2013.csv` (69 meetings; 44 scheduled without a sourced time), `studies/us_events_2026.csv`, `studies/gold_2026_release_reactions.py`, `studies/gold_spread_windows.py`, `studies/timing_claims_sweep.py`, `docs/reports/timing_claims_sweep.md`.

**Measured (all through `scripts/reality_run.py`, project unchanged by hash each time):**
- Spread, OANDA bid/ask M5, Sep 14 – Nov 13 2026: candle closing 1:00 PM PT median $0.48 (p90 $0.62); closing 2:00 PM PT median $0.66 (p90 $1.54); mid-session median $0.46 (p90 $0.60); 14:00–15:00 PT has no candles.
- 2026 release reactions reproduced by a committed script: FOMC 6/7, CPI 6/11, NFP 8/10, 20/28. The owner's PRC-1 origin figures reproduce for weekend holds (−$1.60 vs −$1.59) but not for same-week exits (+$14.38, t 0.76, vs +$34.74, t 1.71).
- 2026: −10.2% from the first open to the 2026-11-12 close; −30.7% from the high; median daily range 2.21%.
- Timing sweep: gold's "high set by 7 AM PST, 67%" equals chance (vol-shaped 66.2%, arcsine 65.87%, +0.6 SE); its "low by 7 AM, 73%" is +6.0 SE above chance. Busy-hour and block-share claims are beyond chance.

**For the owner:** the REFUTED label for the 67% statistic (it has no research_findings row); the family size (7 as instructed; 6 runnable; 8 counting A's two cells); the PRC-1 origin computation; the +0.05R line extended to GNC-1 and PRC-1.

**Suite (2026-11-16, branch):** 1245 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-16 — GOLD SPEC REMEDIATION: OWNER RULINGS APPLIED (free zone; branch `feat/gold-rule-specs`; no spec run)

**R2:** label UNINFORMATIVE added (correctly measured, but within 2 SE of what chance alone produces, so it supports no inference). Applied with baselines to gold's high-by-7 AM PST (67.0% vs 66.2%) (`foundation/research_findings.md` §1b and beside each claim in its report).

**R3:** the owner's PRC-1 origin figures are withdrawn by the owner. Cause confirmed on the 2026 candles: Fed entries priced at the 30-minute price give +$34.73 (t 1.71) same-week and +$20.46 (t 1.37) pooled, Fed 58.9% of the same-week total.

**R4–R7:** PRC-1 Fed trades enter at 1:00 PM PT on decision day and exit 1:00 PM PT next session; 2026 figures measured (−10.2% YTD, −30.7% from the high, 2.21% median range; the rise into late January measured +25.2% to the highest close, not about 23%); the family is six named tests, α 0.0085; the +0.05R line is GMW-1's only; GNC-1 and PRC-1 return REFUTED, INCONCLUSIVE or INSUFFICIENT, never SUPPORTED.

**R10:** candidate question recorded, not specced: gold's low by 7 AM PST 73.1% (+6.0 SE) vs its high at chance, 2021–2026 (a mostly rising span).

**Conflicts reported to the owner:** R7's two-outcome sentence omits INCONCLUSIVE; R6 and R7 together imply a two-test family; R10's "falling year" framing does not match the 2021–2026 sample; R4's single roll is charged 3 nights on Wednesdays.

**Suite (2026-11-16, branch):** 1245 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-16 — GOLD SPEC REMEDIATION: ROUND-2 RULINGS APPLIED (free zone; branch `feat/gold-rule-specs`; no spec run)

- **A1:** INCONCLUSIVE is a named verdict in GNC-1 and PRC-1.
- **A2:** the multiple-testing family is GMW-1's two cells, α 0.0253; GNC-1 and PRC-1 (no SUPPORTED verdict) are outside it; REFUTED is deliberately uncorrected, because a false refute shelves a recoverable idea rather than trading one. GMW-1 at N 1,900, SD 1.2R: SUPPORTED above +0.104R, REFUTED below +0.015R.
- **A3:** the 73% / 67% gold asymmetry (2021–2026, a mostly rising span) may be upward drift; downgraded to low priority until tested against a drift-matched baseline.
- **A4:** Wednesday triple financing confirmed; PRC-1 reports Fed financing separately.
- **A7:** GNC-1's Fed cell is INSUFFICIENT by declaration (19 meetings with a time, 44 without); the run covers NFP and CPI. Running still waits for sign-off, the M15 data and P2.
- **A8:** in PRC-1's own R unit (0.5 × the 14-session ATR, median $50.29), the candle-measured 2026 effect is +0.044R per same-week trade (+0.024R after $1; SD 1.384R; 0.032 SD). PRC-1 at N ≈ 87 and α 0.0170 confirms only about 0.32 SD (about +0.44R). Reported; family unchanged pending the owner.
- **A9:** PRC-1 states that the rule as specified (1:00 PM PT Fed entry) has never been measured.

**Suite (2026-11-16, branch):** 1245 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-16 — GOLD RULE SPECS MERGED (squash, owner ruling A6)

The `feat/gold-rule-specs` branch was squash-merged to `main` as a5ae1ca (tree identical to the branch tip; the branch had first taken `main`'s alert-mute change, resolving `validation_log.md` by keeping both appended blocks in time order). Specs-index citations moved from 2a07814 to a5ae1ca: GMW-1, GNC-1, GTP-1; PRC-1's row now cites a5ae1ca. The branch commits 2a07814, 5b76c96, 76a11c8, c87b678, b1867c5 and 6b4e861 are not on `main`. No spec has been run.


## 2026-11-16 — GOLD SPECS, ROUND-3 RULINGS (free zone; branch `feat/gold-specs-round3`; no spec run)

- **B1:** PRC-1 can return SUPPORTED only for an effect near +0.44 HRU, roughly ten times anything measured; in practice REFUTED, INCONCLUSIVE or INSUFFICIENT. Family stays at GMW-1's two cells, α 0.0253.
- **B2:** PRC-1's unit renamed HRU (half-range unit: P&L ÷ 0.5 × the 14-session ATR), not comparable to R in any spec with a stop. Its REFUTED bar (+0.15) is a convention carried from stop-based R; owner to confirm.
- **B3 (reported, owner decides):** 90% upper bound of the 2026 same-week effect in HRU, Fed at the 2:00 PM PT close: +0.468 gross, +0.449 after a $1 spread (N 17, below the 20-trade minimum for bootstrap bounds), against the +0.44 floor; all 28 trades +0.334.
- **B4 (proposed, not applied):** futility condition 2: futile if the minimum detectable effect exceeds the 90% upper bound of the best available estimate (factor 1.0; advisory under 20 observations). Applied now it would shelve nothing outright; PRC-1 would be an advisory case.
- **B5:** GMW-1 needs neither the policy-rate table nor the 15-minute data; its data files match their pins.
- **B6:** GMW-1 prepared for signature; two gaps closed by marked proposals (verdict under floor B only; exam rule for a two-cell family) and a stale power figure corrected.

**Suite (2026-11-16, branch):** 1250 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-17 — GOLD SPECS, ROUND-4 RULINGS (free zone; branch `feat/gold-specs-round4`; no spec run)

- **C1:** PRC-1 SHELVED (post-hoc same-week subset of 17 below the bootstrap's N minimum; the 28-trade group's upper bound +0.334 HRU against the +0.44 floor; a bound that barely moves while the mean crosses zero; and, C3, no HRU threshold has economic meaning without a stop).
- **C2:** futility condition 2 (reach) adopted as methodology M41: futile if the minimum detectable effect exceeds the 90% upper bound of the best available estimate from a pre-registered group; under 20 observations a spec may not cite its bound against futility.
- **C4–C6:** GMW-1's floor-B verdict and two-cell exam rule accepted.
- **C7:** GMW-1 release-day condition: SUPPORTED must also hold on the 1,838 non-release days (release day = NFP or CPI session, 186 days); otherwise INCONCLUSIVE pending GNC-1. PPI, retail sales, GDP, jobless claims uncontrolled.
- **C10:** GMW-1 verdict computed with and without the 69 FOMC statement days; INCONCLUSIVE if it changes. Not all 69 are at 2:15 PM ET; all are excluded by date.
- **C8:** 2021–2026, 1,158 days: 07:00–13:00 PT range a median 0.93 of the stop distance; stop reached on 15.0% (B1) and 14.5% (B2) of days; unstopped move SD 0.78 d. The SD of R is likely near 0.8R; smallest detectable edge at N 1,900 about +0.051R.
- The methodology principle count in `foundation/README.md` and the skill source was stale at 39; corrected to 41 by counting the rows.

**Suite (2026-11-17, branch):** 1250 passed, 10 skipped, 3 deselected, 16 xfailed.

## 2026-11-17 — GMW-1 FINAL WORDING FOR SIGNATURE (owner rulings D1–D4; free zone; no spec run)

§6: the 2–3R rows relabelled as what floor A (no longer owning a verdict) would have produced; §4.2: SD 0.8R rows added (N 1,500: SUPPORTED above +0.090R, REFUTED below +0.024R; N 1,900: +0.086R / +0.026R); §7 renumbered 1–12 in order (no side result is cited by number elsewhere); §6 notes that the 0.8R SD comes from 2021–2026 and that a materially higher STUDY-era SD would make INCONCLUSIVE the likely outcome.

**Suite (2026-11-17, branch):** 1250 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-17 — GMW-1 SIGNED AND FROZEN (owner sign-off; free zone)

The owner signed `docs/specs/gold_morning_window_spec.md` at commit ac66324b00f2944875ee918c365d3baa4bbbb748, sha256 27d6738ccf8dbdda18417aebc8fc89373f5a8926bbdf1cca69f4ecc24d357326, verified independently against the pushed commit. **This entry is the freeze.** The spec file itself is not edited (its status line still says DRAFT), because any edit would change the signed bytes; the runner refuses to run unless the spec's sha256 equals the signed value.

Authorised, in order (§10): this freeze; the runner and tests with all 12 named mutants caught; the counts stage logged before any R; one full run through `scripts/reality_run.py --no-env`, its output verbatim here and in `studies/gold_morning_window_result.md` with a finding number, whatever it says. No second look, no re-run, no amendment after this freeze. Sealed-exam access is not authorised (team ruling T1 and real venue costs still required).

At this commit the runner does not exist: `studies/gold_morning_window_study.py` is absent.

## 2026-11-17 — GMW-1 RUNNER AND TESTS (§10 step 2; written after the freeze commit 840864b; not yet run on gold data)

- `studies/gold_morning_window_study.py` sha256 cce624e4b1c4403161a0817882596c17a6a26718b399cdae943676c5883c7a2e; `tests/test_gold_morning_window.py` sha256 41296b9df10943a9e7336f86d45f4b1e0cdbe7cc6ae3763ede873a2928c0ccc1. The runner refuses unless the spec's sha256 is the signed 27d6738ccf8dbdda18417aebc8fc89373f5a8926bbdf1cca69f4ecc24d357326, the data files match their pins, and the event files match 0f898806a110f5a4c1c063bd772e93102085eb743b47069d95f788103fed8aa2 (us_events_2005_2013.csv) and f5601b60c93a1e789c7bd3c41818178ddf50462ae22e054e60b325220ef94981 (fomc_statement_times_2006_2013.csv). `full` refuses if the result file exists.
- 18 tests on synthetic bars: window in Pacific time in standard and daylight time with UTC decoys; the 1:00 PM exit; B1 and B2 on the same days with the same d; stop on the entry hour; gap fill at the open; missing window and exit bars; financing 0; ATR excluding the day's own session; floor B, floor A and the cap; α and the bound passed to the bootstrap; the one-line verdict; the release-day and FOMC conditions on planted data; the exam rule; the best-1% rounding; FORWARD skipped and sealed rows refused; the spec and event pins; event sessions from the real files (69 FOMC sessions; a Sunday-evening statement maps to Monday).
- **Named mutants (spec §8): all 12 caught**, plus a FORWARD-rows variant: 1 window in UTC; 2 exit at the 13:00 PT bar; 3 B2 stop distance differs; 4 ATR includes the own session; 5 gap filled at the stop; 6 verdict under floor A; 7 bound 0.975; 8 two thresholds; 9a sealed rows read; 9b FORWARD rows read; 10 missing exit bar exited earlier; 11 release-day condition skipped; 12 FOMC condition skipped. Each source change confirmed applied; source restored and checked by sha256; `__pycache__` cleared; clean re-run 18 passed.
- Full suite: 1268 passed, 10 skipped, 3 deselected, 16 xfailed.
- Implementation choices within the spec, recorded in the runner's docstring: a trade day is a Pacific date with 04:00–06:00 bars; the day's session is session_day of its 04:00 PT bar; FOMC sessions use session_day of the statement time (2:15 PM ET where blank); §4.2 order is FOMC condition first, then the release-day condition on a remaining SUPPORTED; side result 7 trails from the next bar and checks the stop first within a bar.


## 2026-11-17 — GMW-1 COUNTS STAGE (§10 step 3; no R, no outcome; logged before the full run)

One run: `reality_run.py --no-env script <worktree>/studies/gold_morning_window_study.py counts ~/intel_study_archives/research_archive_legs`, runner at bc4c289 (sha256 cce624e4b1c4403161a0817882596c17a6a26718b399cdae943676c5883c7a2e). Exit 0, stderr 0 bytes, project UNCHANGED (verified by hash). The counts cannot trigger an edit to the spec (§8).

```
# GMW-1 counts stage (no R, no outcome)

## STUDY
- days with a complete window and ATR: 1990; skipped {'ATR warm-up': 15, 'missing window bar': 5, 'zero move': 4}
- floor-B skips 116; cap skips 151; verdict population 1723; missing exit bar 5; trades per cell 1718
- floor-A population 1829; uncapped population 1874
- in the verdict population: release days 141, FOMC days 58, non-release 1582
- verdict population by year: {2006: 168, 2007: 216, 2008: 227, 2009: 238, 2010: 226, 2011: 217, 2012: 220, 2013: 211}

## USED
- days with a complete window and ATR: 1372; skipped {'ATR warm-up': 15, 'zero move': 1}
- floor-B skips 96; cap skips 105; verdict population 1171; missing exit bar 13; trades per cell 1158
- floor-A population 1266; uncapped population 1276
- verdict population by year: {2021: 139, 2022: 225, 2023: 219, 2024: 225, 2025: 226, 2026: 137}
```

Consistency check: the USED verdict population with an exit bar (1,158) equals the 1,158 days of the C8 measurement on the same span and filters.


## 2026-11-17 — GMW-1 RESULT (§10 step 4; the one pre-registered run): both cells REFUTED (R49)

**Run:** once, `reality_run.py --no-env script <worktree>/studies/gold_morning_window_study.py full ~/intel_study_archives/research_archive_legs <worktree>/studies/gold_morning_window_result.md`, runner at bc4c289 (sha256 cce624e4b1c4403161a0817882596c17a6a26718b399cdae943676c5883c7a2e), spec sha256 27d6738ccf8dbdda18417aebc8fc89373f5a8926bbdf1cca69f4ecc24d357326 (checked by the runner). Exit 0, stderr 0 bytes, project UNCHANGED (verified by hash). The result file is byte-identical to stdout. Ordering: freeze 840864b → runner bc4c289 → counts 9e69fe3 → this run.

**Verdicts (spec §4):**
- **B1 (continuation): REFUTED.** N 1,718; mean −0.0287R after the $0.50 spread; 90% upper bound −0.0032R, below m = +0.05R. Same verdict without the FOMC days (no FOMC effect on the verdict); the release-day condition does not apply (not SUPPORTED).
- **B2 (fade): REFUTED.** N 1,718; mean −0.0685R; 90% upper bound −0.0454R. Same without the FOMC days.
- **Exam rule:** no cell SUPPORTED; nothing goes to the sealed exam.
- USED learning check (2021–2026, no event conditions): both REFUTED too (B1 upper −0.0110R; B2 upper +0.0185R).

**Reading:** the 4–7 AM PT move carries no edge to 1:00 PM PT in either direction after costs. Before costs B1 was +0.0271R and B2 −0.0127R, both well below +0.05R; the spread (median 0.049R a trade) takes the rest. The measured SD (0.81R / 0.76R) matches the 0.8R expected from the 2021–2026 measurement (C8), so the test had the power the spec stated. No side result changes a verdict.

**Output (verbatim):**

```
# GMW-1 result: gold's 4-7 AM PT window (one pre-registered run)

Spec sha256 27d6738ccf8dbdda18417aebc8fc89373f5a8926bbdf1cca69f4ecc24d357326 (signed and frozen 2026-11-17). Šidák α 0.025321 (family of two), lower bound 97.47%, upper bound 90%, m = +0.05R, 20000 resamples, seed 7.

## STUDY

- Days with a complete window and ATR: 1990; skipped {'ATR warm-up': 15, 'missing window bar': 5, 'zero move': 4}
- Verdict population (floor B, d >= 0.30 ATR; cap d <= 1.0 ATR): 1723 days; floor-B skips 116; cap skips 151

### STUDY B1 (continuation); missing exit bar skipped 5
- **Primary (net of $0.50):** N 1718; mean -0.0287R; median -0.0843R; SD 0.808R; mean without best 1% -0.0654R; 97.47% lower -0.0664R; 90% upper -0.0032R -> **REFUTED**
- Without the FOMC days: N 1660; mean -0.0272R; median -0.0802R; SD 0.791R; mean without best 1% -0.0618R; 97.47% lower -0.0655R; 90% upper -0.0016R -> **REFUTED**
- Non-release days only: N 1577; mean -0.0283R; median -0.0838R; SD 0.814R; mean without best 1% -0.0648R; 97.47% lower -0.0681R; 90% upper -0.0017R
- **FINAL VERDICT B1: REFUTED**
- Block bootstrap by month: 97.47% lower -0.0666R; 90% upper -0.0027R

### STUDY B2 (fade); missing exit bar skipped 5
- **Primary (net of $0.50):** N 1718; mean -0.0685R; median -0.0602R; SD 0.759R; mean without best 1% -0.1011R; 97.47% lower -0.1046R; 90% upper -0.0454R -> **REFUTED**
- Without the FOMC days: N 1660; mean -0.0759R; median -0.0611R; SD 0.725R; mean without best 1% -0.1047R; 97.47% lower -0.1104R; 90% upper -0.0533R -> **REFUTED**
- Non-release days only: N 1577; mean -0.0703R; median -0.0610R; SD 0.762R; mean without best 1% -0.1022R; 97.47% lower -0.1080R; 90% upper -0.0454R
- **FINAL VERDICT B2: REFUTED**
- Block bootstrap by month: 97.47% lower -0.1039R; 90% upper -0.0450R

**Exam rule (§4.3):** no cell SUPPORTED: nothing goes to the sealed exam

### STUDY side results (never change a verdict)
- [1] B1 before costs: N 1718; mean +0.0271R; median -0.0333R; SD 0.807R; $1.00 spread: N 1718; mean -0.0845R; median -0.1350R; SD 0.810R; 0.012% spread: N 1718; mean +0.0130R; median -0.0478R; SD 0.807R
- [2] B1 uncapped: N 1869; mean -0.0219R; median -0.0672R; SD 0.786R; the cap removes 151 of 1869 trades (8.1%) carrying total +8.32R of the uncapped total -40.94R
- [3] B1 floor A (d >= 0.15 ATR): N 1808; mean -0.0273R; median -0.0855R; SD 0.824R; mean without best 1% -0.0656R; 97.47% lower -0.0649R; 90% upper -0.0027R -> **REFUTED**
- [4] B1 entry 8:00 AM PT: N 1716; mean -0.0357R; median -0.0694R; SD 0.678R
- [5] B1 exit 10:00 AM PT: N 1721; mean -0.0584R; median -0.0854R; SD 0.655R; exit 12:00 PM PT: N 1716; mean -0.0468R; median -0.0954R; SD 0.759R
- [6] B1 window move >= 0.5 ATR: N 139; mean -0.0666R; median -0.0648R; SD 0.522R; below: N 1579; mean -0.0253R; median -0.0850R; SD 0.829R
- [7] B1 owner's management (net $0.50): N 1718; mean -0.0366R; median -0.0646R; SD 0.700R
- [8] B1 longs: N 844; mean -0.0033R; median -0.0374R; SD 0.777R; shorts: N 874; mean -0.0531R; median -0.1277R; SD 0.837R; 6-month trend up: N 1147; mean -0.0325R; median -0.0737R; SD 0.774R; down: N 474; mean -0.0211R; median -0.0921R; SD 0.887R
  - B1 by year (N, mean R): 2006 167 -0.105; 2007 216 -0.082; 2008 227 +0.008; 2009 238 -0.011; 2010 226 -0.009; 2011 217 +0.021; 2012 218 -0.043; 2013 209 -0.030
- [9] B1 counts: trades 1718; stopped 288 (gap fills 2); timed exits 1430; trades with a missing hold bar 4
- [10] B1 cost per trade: median 0.0494R, mean 0.0558R; share above 0.2R 0.2%
- [11] B1 release days (NFP/CPI; no verdict, outside GNC-1's family): N 141; mean -0.0332R; median -0.0964R; SD 0.746R; other days: N 1577; mean -0.0283R; median -0.0838R; SD 0.814R
- [12] B1 FOMC days: N 58; mean -0.0699R; median -0.3671R; SD 1.202R; with/without verdicts in the primary block above
- [1] B2 before costs: N 1718; mean -0.0127R; median -0.0050R; SD 0.758R; $1.00 spread: N 1718; mean -0.1243R; median -0.1137R; SD 0.760R; 0.012% spread: N 1718; mean -0.0268R; median -0.0172R; SD 0.758R
- [2] B2 uncapped: N 1869; mean -0.0703R; median -0.0629R; SD 0.735R; the cap removes 151 of 1869 trades (8.1%) carrying total -13.76R of the uncapped total -131.39R
- [3] B2 floor A (d >= 0.15 ATR): N 1808; mean -0.0747R; median -0.0676R; SD 0.759R; mean without best 1% -0.1074R; 97.47% lower -0.1088R; 90% upper -0.0521R -> **REFUTED**
- [4] B2 entry 8:00 AM PT: N 1716; mean -0.0487R; median -0.0585R; SD 0.658R
- [5] B2 exit 10:00 AM PT: N 1721; mean -0.0523R; median -0.0358R; SD 0.645R; exit 12:00 PM PT: N 1716; mean -0.0583R; median -0.0391R; SD 0.731R
- [6] B2 window move >= 0.5 ATR: N 139; mean -0.0048R; median +0.0217R; SD 0.560R; below: N 1579; mean -0.0741R; median -0.0672R; SD 0.774R
- [7] B2 owner's management (net $0.50): N 1718; mean -0.0736R; median -0.0422R; SD 0.681R
- [8] B2 longs: N 874; mean -0.0428R; median -0.0208R; SD 0.806R; shorts: N 844; mean -0.0950R; median -0.1135R; SD 0.706R; 6-month trend up: N 1147; mean -0.0683R; median -0.0675R; SD 0.767R; down: N 474; mean -0.0651R; median -0.0349R; SD 0.721R
  - B2 by year (N, mean R): 2006 167 -0.031; 2007 216 -0.125; 2008 227 -0.088; 2009 238 -0.088; 2010 226 -0.063; 2011 217 -0.080; 2012 218 -0.028; 2013 209 -0.033
- [9] B2 counts: trades 1718; stopped 329 (gap fills 0); timed exits 1389; trades with a missing hold bar 4
- [10] B2 cost per trade: median 0.0494R, mean 0.0558R; share above 0.2R 0.2%
- [11] B2 release days (NFP/CPI; no verdict, outside GNC-1's family): N 141; mean -0.0485R; median -0.0494R; SD 0.723R; other days: N 1577; mean -0.0703R; median -0.0610R; SD 0.762R
- [12] B2 FOMC days: N 58; mean +0.1431R; median -0.0142R; SD 1.414R; with/without verdicts in the primary block above
- Days with a missing bar inside the hold (stop checked on bars present): 4: 2007-12-24, 2010-04-02, 2010-11-26, 2012-04-06

## USED

- Days with a complete window and ATR: 1372; skipped {'ATR warm-up': 15, 'zero move': 1}
- Verdict population (floor B, d >= 0.30 ATR; cap d <= 1.0 ATR): 1171 days; floor-B skips 96; cap skips 105

### USED B1 (continuation); missing exit bar skipped 13
- **Learning check only (no event data for this span; conditions not applicable):** N 1158; mean -0.0377R; median -0.0718R; SD 0.705R; mean without best 1% -0.0652R; 97.47% lower -0.0779R; 90% upper -0.0110R -> **REFUTED**
- Block bootstrap by month: 97.47% lower -0.0745R; 90% upper -0.0125R

### USED B2 (fade); missing exit bar skipped 13
- **Learning check only (no event data for this span; conditions not applicable):** N 1158; mean -0.0084R; median -0.0061R; SD 0.705R; mean without best 1% -0.0356R; 97.47% lower -0.0485R; 90% upper +0.0185R -> **REFUTED**
- Block bootstrap by month: 97.47% lower -0.0511R; 90% upper +0.0191R

### USED side results (never change a verdict)
- [1] B1 before costs: N 1158; mean -0.0061R; median -0.0406R; SD 0.705R; $1.00 spread: N 1158; mean -0.0693R; median -0.1018R; SD 0.705R; 0.012% spread: N 1158; mean -0.0230R; median -0.0583R; SD 0.705R
- [2] B1 uncapped: N 1263; mean -0.0311R; median -0.0579R; SD 0.684R; the cap removes 105 of 1263 trades (8.3%) carrying total +4.44R of the uncapped total -39.23R
- [3] B1 floor A (d >= 0.15 ATR): N 1223; mean -0.0285R; median -0.0697R; SD 0.725R; mean without best 1% -0.0580R; 97.47% lower -0.0691R; 90% upper -0.0014R -> **REFUTED**
- [4] B1 entry 8:00 AM PT: N 1158; mean -0.0396R; median -0.0540R; SD 0.553R
- [5] B1 exit 10:00 AM PT: N 1171; mean -0.0263R; median -0.0421R; SD 0.583R; exit 12:00 PM PT: N 1166; mean -0.0410R; median -0.0764R; SD 0.674R
- [6] B1 window move >= 0.5 ATR: N 93; mean +0.0075R; median -0.0781R; SD 0.511R; below: N 1065; mean -0.0417R; median -0.0715R; SD 0.719R
- [7] B1 owner's management (net $0.50): N 1158; mean -0.0408R; median -0.0636R; SD 0.658R
- [8] B1 longs: N 592; mean -0.0271R; median -0.0454R; SD 0.751R; shorts: N 566; mean -0.0488R; median -0.1071R; SD 0.654R; 6-month trend up: N 821; mean -0.0140R; median -0.0413R; SD 0.709R; down: N 242; mean -0.1222R; median -0.1435R; SD 0.703R
  - B1 by year (N, mean R): 2021 138 -0.044; 2022 223 -0.060; 2023 217 -0.050; 2024 223 -0.033; 2025 221 +0.015; 2026 136 -0.068
- [9] B1 counts: trades 1158; stopped 174 (gap fills 0); timed exits 984; trades with a missing hold bar 0
- [10] B1 cost per trade: median 0.0308R, mean 0.0316R; share above 0.2R 0.0%
- [1] B2 before costs: N 1158; mean +0.0232R; median +0.0212R; SD 0.706R; $1.00 spread: N 1158; mean -0.0400R; median -0.0401R; SD 0.705R; 0.012% spread: N 1158; mean +0.0063R; median +0.0068R; SD 0.705R
- [2] B2 uncapped: N 1263; mean -0.0138R; median -0.0169R; SD 0.685R; the cap removes 105 of 1263 trades (8.3%) carrying total -7.68R of the uncapped total -17.39R
- [3] B2 floor A (d >= 0.15 ATR): N 1223; mean -0.0107R; median -0.0186R; SD 0.737R; mean without best 1% -0.0428R; 97.47% lower -0.0521R; 90% upper +0.0163R -> **REFUTED**
- [4] B2 entry 8:00 AM PT: N 1158; mean -0.0109R; median -0.0196R; SD 0.574R
- [5] B2 exit 10:00 AM PT: N 1171; mean -0.0298R; median -0.0263R; SD 0.583R; exit 12:00 PM PT: N 1166; mean -0.0109R; median -0.0009R; SD 0.666R
- [6] B2 window move >= 0.5 ATR: N 93; mean -0.0717R; median +0.0220R; SD 0.509R; below: N 1065; mean -0.0029R; median -0.0076R; SD 0.720R
- [7] B2 owner's management (net $0.50): N 1158; mean -0.0173R; median -0.0010R; SD 0.649R
- [8] B2 longs: N 566; mean -0.0148R; median +0.0045R; SD 0.684R; shorts: N 592; mean -0.0022R; median -0.0234R; SD 0.725R; 6-month trend up: N 821; mean -0.0362R; median -0.0337R; SD 0.686R; down: N 242; mean +0.0920R; median +0.0612R; SD 0.732R
  - B2 by year (N, mean R): 2021 138 -0.022; 2022 223 -0.009; 2023 217 +0.029; 2024 223 -0.029; 2025 221 -0.059; 2026 136 +0.062
- [9] B2 counts: trades 1158; stopped 168 (gap fills 0); timed exits 990; trades with a missing hold bar 0
- [10] B2 cost per trade: median 0.0308R, mean 0.0316R; share above 0.2R 0.0%
- Days with a missing bar inside the hold (stop checked on bars present): 0
```

**Suite (2026-11-17, branch):** 1268 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-17 — GOLD PRICE-ACTION PROGRAM: M41 SCREEN (owner rulings E1–E8; free zone; counts only on STUDY)

`studies/gold_program_screen.py`, one run through `reality_run.py --no-env`: exit 0, stderr empty, project unchanged by hash. Report: `docs/reports/gold_program_screen.md` (output verbatim in its appendix).

- **Episode counts, gold 2006–2013 (no outcomes):** first pullback 38.2% 25, 50% 22; hourly breakout A 1,287, B 1,168, C 877; daily/weekly breaks B ≤ 50, C ≤ 31 (upper bound); double bottom/top break 178, retest 136; head and shoulders 38; pin bar 212 (57 at a level); engulfing 284 (80 at a level); trendline break 300, bounce 243. A 30-bar rule on gold's H4 STUDY bars has at most 403 episodes.
- **M41:** the never-tested patterns have no qualifying estimate. Their smallest detectable effects are +0.19R to +0.95R, against a largest gross price-action effect ever measured here of +0.10R. Recommended reading: nothing survives (owner's call).
- **Horizon (E7), 2021–2026 learning data, GMW-1 B1 direction, no stop:** gross −0.014R same day to +0.012R at ten sessions, never significant; SD 0.77R → 5.17R; always-long drift +0.013R → +1.113R. Multi-day tests need a drift-matched baseline.
- **E5:** hand-drawn-zone scoring (the owner's journal) starts Friday 2026-11-20; exploratory.

**Suite (2026-11-17, branch):** 1268 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-17 — GOLD SUB-HOURLY DATA: WHAT OANDA SERVES (team addition 2; free zone; counts only)

`studies/gold_subhourly_probe.py`, one run through `reality_run.py` (credentials needed): exit 0, stderr empty, project unchanged by hash; finished 10:43 AM PT. Every request was a bounded window inside STUDY or USED/FORWARD passed through `history_study_gate_s3.guard`; no sealed-block candle was requested or returned. 56 two-week windows, 520 requests. Prints counts and dollar differences only.

- **Earliest candle:** 30-minute 2006-03-19 20:00Z, 15-minute 20:15Z, 5-minute 20:25Z (archive H1 starts 2006-03-20 00:00Z). All three timeframes exist for STUDY and USED.
- **Coverage (hours with every sub-bar present), STUDY / USED:** 30-minute 98.1% / 99.9%; 15-minute 96.4% / 99.9%; 5-minute 92.6% / 99.8%. STUDY 5-minute bars: 87.6% of expected in the two mid-2006 windows, at least 95% in every window from October 2006.
- **Agreement with the archive H1 (aggregated sub-bars, within $0.05), STUDY / USED:** 99.8–99.9% / 100%; largest STUDY disagreement $2.00, USED $0.00.
- Definitions for the descriptive catalogue committed before any measurement: `docs/specs/gold_ltf_structure_spec.md` (GLS-1, DRAFT; four questions for the team).


## 2026-11-17 — GLS-1 v2: RULINGS F1–F6 APPLIED; 2021–2026 SUB-HOURLY FETCH AND INPUTS (free zone; no outcome measured)

Spec `docs/specs/gold_ltf_structure_spec.md` amended before any measurement (dated changelog in its header). Runs through `reality_run.py`, project unchanged by hash every time; files outside the repo in `~/intel_study_archives/gold_subhourly_used/`.

- **Fetch** (`studies/gold_subhourly_used_data.py`, 1,124 guarded requests, 2021-04-27 22:00Z → 2026-09-09): 30-minute 63,563 bars, sha256 `3f8636bc08cbfd6e193d21cc01147066524e8ff52975ba7ea697df1f1f18a828`; 15-minute 127,112, `ccc62418068d6f80fde399643b756638750fdd33c05a78bb9f1d882761ddc7f3`; 5-minute 381,285, `92c3957aa1ba9ef50b3cb18071b3a1124ace21c5d92aa228628a513779ca684b`; 5-minute bid/ask 381,285, `2c42103ba35d866ba7ba1223b7861e05bd070d5df5528ccf3bbbc6563b5ad959`.
- **Verify against archive H1: PASS**, 100.000% of fully covered hours within $0.05 on all three (coverage 99.93 / 99.88 / 99.82% of 31,793 hours). Positive control: one 30-minute close moved by $1 in a copy was reported, $1.000. A first control was too weak (moved a bar that was not its hour's high; aggregate moved $0.029).
- **Inputs** (`studies/gold_gls1_inputs.py`; 5 tests, 3 named mutants caught after a fourth test was added for the one that first survived): ρ (daily ATR ÷ 4-hour 14-bar median range) median 3.130 over 8,231 bars; R48 pullback to 38.2% median 6 four-hour bars = 92 fifteen-minute bars (61 legs); spread median $0.350, p90 $0.760, but by year $0.254 (2022) → $0.710 (2026), steady at 0.014–0.019% of price; median structure stop daily $114.20 (67 breaks), 4-hour $38.12, 30-minute $12.86, 15-minute $8.75, 5-minute $4.86; spread ÷ stop at that year's hour median: 0.4%, 0.9%, 2.8%, 4.1%, 7.4%.
- **Corrections to premises in the rulings, reported not resolved:** F6's pooled by-hour spread understates 2025–2026 by about half (spec prices by year and hour; open for signature). F1's "fell 10%": the span's closes rose 205% to $5,418.55 (2026-01-27), fell up to 26.6%, and ended it 18.8% below the high.

**Suite (2026-11-17, branch):** 1273 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-17 — GLS-1 v3: RULINGS G1–G4 APPLIED; ENTRY WAITS AND FINANCING MEASURED (free zone; no trade outcome)

`studies/gold_gls1_window_financing.py` (5 tests; 4 named mutants caught: no confirmed-after-setup filter, no stop invalidation, deadline ignored, session count wrong), one run through `reality_run.py --no-env`: exit 0, stderr empty, project unchanged by hash. Rate file `fred_DFEDTARU.csv` sha256 `8bf90ca4b8af7803315cec97a19bc1547e3369212d5dadcb01f4021eda4e8080`. Spec v3 records the setup (4-hour breaks, 289 long / 231 short), the p75 entry windows (30-minute 6, 15-minute 3, 5-minute 2 four-hour bars; missed 25.8 / 27.3 / 8.3%), and financing as a labelled placeholder.

**Three premises in the rulings did not survive measurement; reported in spec §1.3, not resolved:**
- G2: a 1-session window keeps 74.2 / 91.7 / 97.7% of setups, not about half; the p75 window is shorter than 1 session on 15- and 5-minute entries and drops more slow entries (15-minute: 27.3% missed against 8.3%).
- G3: spread held at 0.014–0.019% of price (recorded as a finding), but structure stops are not price-scaled (5-minute stop 0.159% of price in 2023, 0.379% in 2026), so the cost share of a stop is not constant.
- G4: the 20× financing swing is the policy rate alone; with GNC-1's +2.5% it is 2.9× in rate and 2.6× measured (5-minute long, five sessions: 0.310R 2021, 0.793R 2024). GNC-1 never credits shorts; G4 said shorts may receive; both reported.

Run output, verbatim:

```
# GLS-1 inputs for G2 and G4 (2021-2026 USED only; no trade outcome computed)

Fed upper bound in the span: min 0.25%, max 5.5%

## G2: time from a 4-hour setup to the first valid entry (520 setups; long 289, short 231)
Time in 4-hour bars of trading time from the setup's close to the entry bar's close.
- M30: setups with data 520; entered within 10 sessions 469; 4-hour stop touched first 50; none within 10 sessions 1
    wait (4-hour bars): n 469; p25 2, median 4, p75 6, p90 8
    G2 window = p75 = 6 four-hour bars: entered within it 386 of 520 (74.2%); missed 134 (25.8%)
    entered within 1 session (6 bars): 386 of 520 (74.2%)
    time-to-entry buckets (fixed now): <= 2, 3-4, 5-6 bars
- M15: setups with data 520; entered within 10 sessions 489; 4-hour stop touched first 31
    wait (4-hour bars): n 489; p25 1, median 2, p75 3, p90 5
    G2 window = p75 = 3 four-hour bars: entered within it 378 of 520 (72.7%); missed 142 (27.3%)
    entered within 1 session (6 bars): 477 of 520 (91.7%)
    time-to-entry buckets (fixed now): <= 1, 2-2, 3-3 bars
- M5: setups with data 520; entered within 10 sessions 508; 4-hour stop touched first 12
    wait (4-hour bars): n 508; p25 1, median 1, p75 2, p90 2
    G2 window = p75 = 2 four-hour bars: entered within it 477 of 520 (91.7%); missed 43 (8.3%)
    entered within 1 session (6 bars): 508 of 520 (97.7%)
    time-to-entry buckets (fixed now): <= 1, 2-1, 2-2 bars

## G3: spread and structure stop as shares of price, by year
- spread / price, median: 2021 0.0156%; 2022 0.0146%; 2023 0.0140%; 2024 0.0161%; 2025 0.0185%; 2026 0.0158%
- H4 stop / price, median: 2021 1.470%; 2022 1.724%; 2023 1.495%; 2024 1.539%; 2025 2.076%; 2026 3.286%
- M30 stop / price, median: 2021 0.454%; 2022 0.558%; 2023 0.433%; 2024 0.536%; 2025 0.683%; 2026 1.035%
- M15 stop / price, median: 2021 0.307%; 2022 0.365%; 2023 0.285%; 2024 0.344%; 2025 0.449%; 2026 0.681%
- M5 stop / price, median: 2021 0.165%; 2022 0.203%; 2023 0.159%; 2024 0.188%; 2025 0.251%; 2026 0.379%

## G4: financing as a share of the structure stop (median), by hold, year and side
Longs pay upper bound + 2.5%; shorts (GNC-1) pay 2.5%; shorts (secondary) receive upper bound - 2.5%
(a negative share is a credit). Actual/365 at the entry date's rate. Not from any broker.
### hold to the close of session +1
- H4 long: 2021 +0.006R; 2022 +0.007R; 2023 +0.015R; 2024 +0.014R; 2025 +0.010R; 2026 +0.009R
- H4 short GNC: 2021 +0.006R; 2022 +0.004R; 2023 +0.006R; 2024 +0.006R; 2025 +0.004R; 2026 +0.003R
- H4 short receive: 2021 +0.005R; 2022 +0.001R; 2023 -0.006R; 2024 -0.006R; 2025 -0.003R; 2026 -0.001R
- M30 long: 2021 +0.019R; 2022 +0.026R; 2023 +0.056R; 2024 +0.046R; 2025 +0.035R; 2026 +0.019R
- M30 short GNC: 2021 +0.018R; 2022 +0.015R; 2023 +0.018R; 2024 +0.016R; 2025 +0.011R; 2026 +0.008R
- M30 short receive: 2021 +0.016R; 2022 +0.004R; 2023 -0.019R; 2024 -0.018R; 2025 -0.009R; 2026 -0.004R
- M15 long: 2021 +0.029R; 2022 +0.039R; 2023 +0.087R; 2024 +0.069R; 2025 +0.051R; 2026 +0.029R
- M15 short GNC: 2021 +0.028R; 2022 +0.021R; 2023 +0.027R; 2024 +0.022R; 2025 +0.019R; 2026 +0.012R
- M15 short receive: 2021 +0.025R; 2022 +0.006R; 2023 -0.030R; 2024 -0.025R; 2025 -0.014R; 2026 -0.006R
- M5 long: 2021 +0.054R; 2022 +0.066R; 2023 +0.156R; 2024 +0.131R; 2025 +0.088R; 2026 +0.052R
- M5 short GNC: 2021 +0.049R; 2022 +0.039R; 2023 +0.052R; 2024 +0.043R; 2025 +0.033R; 2026 +0.021R
- M5 short receive: 2021 +0.044R; 2022 +0.009R; 2023 -0.056R; 2024 -0.047R; 2025 -0.025R; 2026 -0.011R
### hold to the close of session +2
- H4 long: 2021 +0.014R; 2022 +0.014R; 2023 +0.034R; 2024 +0.030R; 2025 +0.022R; 2026 +0.017R
- H4 short GNC: 2021 +0.013R; 2022 +0.010R; 2023 +0.013R; 2024 +0.012R; 2025 +0.009R; 2026 +0.006R
- H4 short receive: 2021 +0.012R; 2022 +0.003R; 2023 -0.014R; 2024 -0.014R; 2025 -0.007R; 2026 -0.003R
- M30 long: 2021 +0.040R; 2022 +0.055R; 2023 +0.129R; 2024 +0.108R; 2025 +0.075R; 2026 +0.042R
- M30 short GNC: 2021 +0.042R; 2022 +0.034R; 2023 +0.041R; 2024 +0.034R; 2025 +0.026R; 2026 +0.018R
- M30 short receive: 2021 +0.038R; 2022 +0.010R; 2023 -0.044R; 2024 -0.039R; 2025 -0.020R; 2026 -0.009R
- M15 long: 2021 +0.064R; 2022 +0.081R; 2023 +0.190R; 2024 +0.155R; 2025 +0.109R; 2026 +0.063R
- M15 short GNC: 2021 +0.061R; 2022 +0.048R; 2023 +0.061R; 2024 +0.050R; 2025 +0.041R; 2026 +0.027R
- M15 short receive: 2021 +0.055R; 2022 +0.014R; 2023 -0.066R; 2024 -0.055R; 2025 -0.030R; 2026 -0.013R
- M5 long: 2021 +0.119R; 2022 +0.150R; 2023 +0.344R; 2024 +0.296R; 2025 +0.191R; 2026 +0.114R
- M5 short GNC: 2021 +0.109R; 2022 +0.087R; 2023 +0.114R; 2024 +0.094R; 2025 +0.071R; 2026 +0.048R
- M5 short receive: 2021 +0.098R; 2022 +0.019R; 2023 -0.122R; 2024 -0.106R; 2025 -0.054R; 2026 -0.024R
### hold to the close of session +5
- H4 long: 2021 +0.036R; 2022 +0.046R; 2023 +0.092R; 2024 +0.090R; 2025 +0.062R; 2026 +0.035R
- H4 short GNC: 2021 +0.033R; 2022 +0.028R; 2023 +0.032R; 2024 +0.038R; 2025 +0.025R; 2026 +0.015R
- H4 short receive: 2021 +0.030R; 2022 +0.009R; 2023 -0.038R; 2024 -0.039R; 2025 -0.019R; 2026 -0.008R
- M30 long: 2021 +0.114R; 2022 +0.139R; 2023 +0.332R; 2024 +0.279R; 2025 +0.198R; 2026 +0.117R
- M30 short GNC: 2021 +0.106R; 2022 +0.086R; 2023 +0.110R; 2024 +0.092R; 2025 +0.068R; 2026 +0.046R
- M30 short receive: 2021 +0.095R; 2022 +0.026R; 2023 -0.117R; 2024 -0.105R; 2025 -0.052R; 2026 -0.023R
- M15 long: 2021 +0.167R; 2022 +0.221R; 2023 +0.514R; 2024 +0.433R; 2025 +0.295R; 2026 +0.172R
- M15 short GNC: 2021 +0.160R; 2022 +0.132R; 2023 +0.169R; 2024 +0.139R; 2025 +0.106R; 2026 +0.073R
- M15 short receive: 2021 +0.144R; 2022 +0.037R; 2023 -0.176R; 2024 -0.150R; 2025 -0.079R; 2026 -0.037R
- M5 long: 2021 +0.310R; 2022 +0.391R; 2023 +0.906R; 2024 +0.793R; 2025 +0.516R; 2026 +0.312R
- M5 short GNC: 2021 +0.300R; 2022 +0.233R; 2023 +0.306R; 2024 +0.255R; 2025 +0.195R; 2026 +0.129R
- M5 short receive: 2021 +0.270R; 2022 +0.057R; 2023 -0.327R; 2024 -0.281R; 2025 -0.147R; 2026 -0.064R
### hold to the close of session +10
- H4 long: 2021 +0.071R; 2022 +0.092R; 2023 +0.185R; 2024 +0.182R; 2025 +0.123R; 2026 +0.070R
- H4 short GNC: 2021 +0.066R; 2022 +0.056R; 2023 +0.064R; 2024 +0.075R; 2025 +0.049R; 2026 +0.031R
- H4 short receive: 2021 +0.059R; 2022 +0.019R; 2023 -0.075R; 2024 -0.079R; 2025 -0.038R; 2026 -0.015R
- M30 long: 2021 +0.228R; 2022 +0.278R; 2023 +0.664R; 2024 +0.557R; 2025 +0.395R; 2026 +0.233R
- M30 short GNC: 2021 +0.212R; 2022 +0.172R; 2023 +0.220R; 2024 +0.184R; 2025 +0.136R; 2026 +0.092R
- M30 short receive: 2021 +0.190R; 2022 +0.052R; 2023 -0.234R; 2024 -0.209R; 2025 -0.105R; 2026 -0.046R
- M15 long: 2021 +0.334R; 2022 +0.442R; 2023 +1.028R; 2024 +0.866R; 2025 +0.591R; 2026 +0.344R
- M15 short GNC: 2021 +0.320R; 2022 +0.265R; 2023 +0.338R; 2024 +0.278R; 2025 +0.213R; 2026 +0.146R
- M15 short receive: 2021 +0.288R; 2022 +0.074R; 2023 -0.353R; 2024 -0.299R; 2025 -0.159R; 2026 -0.073R
- M5 long: 2021 +0.620R; 2022 +0.782R; 2023 +1.813R; 2024 +1.586R; 2025 +1.032R; 2026 +0.625R
- M5 short GNC: 2021 +0.600R; 2022 +0.467R; 2023 +0.612R; 2024 +0.509R; 2025 +0.390R; 2026 +0.257R
- M5 short receive: 2021 +0.540R; 2022 +0.114R; 2023 -0.653R; 2024 -0.562R; 2025 -0.294R; 2026 -0.129R

```

**Suite (2026-11-17, branch):** 1278 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-17 — GLS-1 v4 SIGNED (rulings H1–H4); VOLATILITY TERCILES AND BROKER PREMISES MEASURED (free zone; no trade outcome)

Spec `docs/specs/gold_ltf_structure_spec.md` v4: main result keeps every entry within 10 sessions, bucketed by wait (1; 2; 3–6; 7–12; 13–60 four-hour bars); p75 window dropped; 1-session cut secondary (H1). Both-pay financing primary and binding over "shorts receive" (H2). Required split by tercile of daily ATR ÷ price at the setup, cut at 1.206% / 1.480%; dollar ATR ($23.89 / $34.78) secondary (H3).

- `studies/gold_gls1_volatility.py` (1 test; 2 named mutants caught), through `reality_run.py --no-env`, exit 0, stderr empty, project unchanged. Dollar-ATR terciles sort mostly by year (no 2025–2026 setup in the low tercile); ATR ÷ price spreads every year but 2026 (all high) across all three. Cost arithmetic: 5-minute spread ÷ stop median 10.0% low, 8.1% mid, 5.4% high.
- **H4, broker premises** (`studies/broker_financing_probe.py`, read-only, no order placed, through `reality_run.py`, exit 0, project unchanged; OANDA public pages read the same day): XAU_USD is not tradeable on the account (HTTP 404 `INSTRUMENT_NOT_TRADEABLE`; 68 instruments, all currencies), so no broker gold rate exists here. Day count 365 and Wednesday triple match OANDA's US financing page and the API's day schedule. At OANDA either side can be credited (today EUR/USD short +0.45%), so both-pay is a conservative placeholder. Order permission: OANDA's developer page says a token grants access to all sub-accounts and says nothing about scoping or orders; not settleable from documentation.

Volatility run output, verbatim:

```
# GLS-1 H3 input: volatility at the 4-hour setups (2021-2026; no outcome)

setups with a daily ATR: 516
daily ATR in dollars: terciles cut at $23.89 / $34.78; n 516; p25 22.27, median 27.72, p75 41.41, p90 93.12
daily ATR / price:    terciles cut at 1.206% / 1.480%; n 516; p25 1.127%, median 1.334%, p75 1.586%, p90 2.196%

setups by year and tercile (dollars): low / mid / high
  2021: 43 / 19 / 0
  2022: 46 / 56 / 6
  2023: 61 / 40 / 4
  2024: 22 / 42 / 30
  2025: 0 / 15 / 76
  2026: 0 / 0 / 56
  long / short per tercile: low 91 / 81; mid 100 / 72; high 95 / 77

setups by year and tercile (share of price): low / mid / high
  2021: 29 / 29 / 4
  2022: 29 / 39 / 40
  2023: 54 / 39 / 12
  2024: 37 / 31 / 26
  2025: 23 / 34 / 34
  2026: 0 / 0 / 56
  long / short per tercile: low 101 / 71; mid 98 / 74; high 87 / 85

spread / structure stop (that year's hour median), median, by tercile of daily ATR / price at the break:
- H4: low 1.1% (n 172); mid 1.0% (n 172); high 0.6% (n 172)
- M30: low 3.7% (n 1028); mid 3.0% (n 1229); high 2.0% (n 1376)
- M15: low 5.5% (n 2015); mid 4.5% (n 2457); high 3.0% (n 2728)
- M5: low 10.0% (n 5997); mid 8.1% (n 7062); high 5.4% (n 8381)
```

Broker probe output, verbatim:

```
instruments HTTP 200
count 68 types {'CURRENCY': 68}
metal-like names: []
EUR_USD {"longRate": "-0.0247", "shortRate": "0.0045", "financingDaysOfWeek": [{"dayOfWeek": "MONDAY", "daysCharged": 1}, {"dayOfWeek": "TUESDAY", "daysCharged": 1}, {"dayOfWeek": "WEDNESDAY", "daysCharged": 3}, {"dayOfWeek": "THURSDAY", "daysCharged": 1}, {"dayOfWeek": "FRIDAY", "daysCharged": 1}, {"dayOfWeek": "SATURDAY", "daysCharged": 0}, {"dayOfWeek": "SUNDAY", "daysCharged": 0}]}
instruments?instruments=XAU_USD HTTP 404 {"lastTransactionID": "2", "errorMessage": "The Instrument ID(s) specified are not tradeable", "errorCode": "INSTRUMENT_NOT_TRADEABLE"}
summary HTTP 200 {'currency': 'USD', 'marginRate': '0.02', 'hedgingEnabled': False, 'guaranteedStopLossOrderMode': 'DISABLED', 'openTradeCount': 0, 'pendingOrderCount': 0}
```

**Suite (2026-11-17, branch):** 1279 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-17 — GLS-1 COUNTS STAGE logged before the full run (free zone; no outcome computed)

Spec v5 committed af63c76 (rulings J1–J5) before the runner; runner and tests committed 284236c (`studies/gold_ltf_structure_study.py`, sha256 `0f7e8873fca3f2c0506c802047040b6a361499b244f7d4f148ec3dff41d60809`; `tests/test_gold_ltf_structure_study.py`, 19 tests; 16 named mutants caught: gap fill, same-bar target, engulfing loosened, consolidation threshold tight and loose, futures short not credited, futures charging the CFD markup, roll counted extra, missed dropped instead of 0R, bucket edges, drift baseline direction, pullback reversal order and strictness, shorts-receive leading, tercile cut-offs, break-hour spread; two tests were strengthened after their mutants first survived). Engulfing is checked equal to the live engulfing rule on 400 random bars, both directions.

`counts` mode through `reality_run.py --no-env`: exit 0, stderr empty, project unchanged by hash. It prints population sizes only. Spot-check against spec §1.3: 516 setups = 520 less 4 in the daily-ATR warm-up; entries 465 / 485 / 504 and missed reasons (50 + 1, 31, 12) match §1.3 less those 4.

```
# GLS-1 counts stage. DESCRIPTIVE, not tradeable. 2021-2026 only, a regime-specific description. Structures counted on history; none is a signal.

data sha256: XAU_USD_M15_USED.csv ccc62418068d6f80fde399643b756638750fdd33c05a78bb9f1d882761ddc7f3; XAU_USD_M30_USED.csv 3f8636bc08cbfd6e193d21cc01147066524e8ff52975ba7ea697df1f1f18a828; XAU_USD_M5_BA_USED.csv 2c42103ba35d866ba7ba1223b7861e05bd070d5df5528ccf3bbbc6563b5ad959; XAU_USD_M5_USED.csv 92c3957aa1ba9ef50b3cb18071b3a1124ace21c5d92aa228628a513779ca684b

## 4-hour setups (G1): 516 (long 286, short 230); dropped in daily-ATR warm-up 4
- volatility tercile (ATR / price): {('mid', 1): 96, ('low', 1): 102, ('high', 1): 88, ('low', -1): 71, ('mid', -1): 74, ('high', -1): 85}
- volatility tercile (ATR in $):   {('mid', 1): 101, ('low', 1): 91, ('high', 1): 94, ('low', -1): 81, ('mid', -1): 73, ('high', -1): 76}
- M30: entered within 10 sessions 465; missed {'4-hour stop touched first': 50, 'none within 10 sessions': 1}; wait buckets {'3-6': 246, '13+': 7, '7-12': 76, '1': 56, '2': 80}; within 1 session 382
- M15: entered within 10 sessions 485; missed {'4-hour stop touched first': 31}; wait buckets {'2': 118, '1': 150, '3-6': 205, '7-12': 12}; within 1 session 473
- M5: entered within 10 sessions 504; missed {'4-hour stop touched first': 12}; wait buckets {'2': 107, '1': 366, '3-6': 31}; within 1 session 504

## daily setups (side result): 67 (long 41, short 26); dropped in daily-ATR warm-up 0
- volatility tercile (ATR / price): {('low', 1): 16, ('high', 1): 13, ('mid', 1): 12, ('mid', -1): 10, ('low', -1): 7, ('high', -1): 9}
- volatility tercile (ATR in $):   {('low', 1): 12, ('high', 1): 14, ('mid', 1): 15, ('low', -1): 11, ('mid', -1): 5, ('high', -1): 10}
- M30: entered within 10 sessions 67; missed {}; wait buckets {'7-12': 8, '3-6': 33, '1': 8, '2': 14, '13+': 4}; within 1 session 55
- M15: entered within 10 sessions 67; missed {}; wait buckets {'3-6': 35, '1': 15, '2': 16, '7-12': 1}; within 1 session 66
- M5: entered within 10 sessions 67; missed {}; wait buckets {'1': 39, '2': 22, '3-6': 6}; within 1 session 67

## catalogue occurrences (completions), per timeframe
- M30 (63563 bars): consolidation down 842; consolidation up 990; double bottom / top down 709; double bottom / top up 797; engulfing down 4191; engulfing up 4161; engulfing at a level down 622; engulfing at a level up 531; head and shoulders down 102; head and shoulders up 117; pin bar down 1296; pin bar up 1560; pin bar at a level down 230; pin bar at a level up 235; retest failed down 731; retest failed up 758; retest held down 732; retest held up 838
- M15 (127112 bars): consolidation down 1408; consolidation up 1676; double bottom / top down 1553; double bottom / top up 1538; engulfing down 8183; engulfing up 8480; engulfing at a level down 1205; engulfing at a level up 1111; head and shoulders down 204; head and shoulders up 223; pin bar down 2575; pin bar up 3021; pin bar at a level down 390; pin bar at a level up 441; retest failed down 1552; retest failed up 1583; retest held down 1409; retest held up 1580
- M5 (381285 bars): consolidation down 3511; consolidation up 3936; double bottom / top down 4923; double bottom / top up 5032; engulfing down 24465; engulfing up 25404; engulfing at a level down 3653; engulfing at a level up 3483; head and shoulders down 657; head and shoulders up 701; pin bar down 7515; pin bar up 8592; pin bar at a level down 1141; pin bar at a level up 1358; retest failed down 4788; retest failed up 4899; retest held down 4190; retest held up 4584

## 4-hour swing points: highs 669, lows 673 (swing starts and failed swings are outcomes; not split here)

## pullback legs reaching each level (outcomes not computed)
- 38.2%: R48 legs 61; 4-hour swing legs 280
- 50.0%: R48 legs 49; 4-hour swing legs 217
- 61.8%: R48 legs 36; 4-hour swing legs 179
```


## 2026-11-17 — GLS-1 RESULT: R50, DESCRIPTIVE (one run; free zone; 2021–2026 only)

`studies/gold_ltf_structure_study.py full` (runner 284236c, spec v5 af63c76, counts logged 823585c), one run through `reality_run.py --no-env`: exit 0, stderr empty, project unchanged by hash. Output verbatim in `studies/gold_ltf_structure_result.md` (sha256 `ad1a837ce322377d983a2fdc10f62f81e242bda9e0f582dca936118b743ef63e`, 1,427 lines; the embedded copy re-hashed equal). Reading: `docs/reports/gold_ltf_structure_report.md`. Foundation R50.

**Disclosed before the numbers:** one blind crash check of `full` ran first; its output was deleted unread (only exit code 0 and an empty stderr were looked at). The runner is seeded and deterministic, so the counted run printed the same output.

- **Entries:** no 30/15/5-minute entry beat the 4-hour entry in any cell, before or after costs (paired 95% intervals include 0). Two cells worse: long 30-minute +1, −0.136R before costs [−0.254, −0.004] (CFD −0.156R); long 5-minute +10 after CFD costs −0.567R [−0.996, −0.086].
- **Deciding number (selected on the outcome):** worked long setups stopped before the exit, +1 → +10: 5-minute 62.5% → 88.1%; 15-minute 48.9% → 77.3%; 30-minute 29.3% → 65.9%; stopped winners then ran a median 21.0R (5-minute, +1). 84.3% / 88.3% of 5-minute stops (long / short) under the 0.3-ATR minimum.
- **Hindsight ratio:** 1.30–1.60 long, 1.38–2.19 short.
- **Volatility (H3):** long 5-minute +5 in the quiet third −0.489R [−0.813, −0.131]; high third +0.765R [−0.344, +2.123], not established. Shorts show neither.
- **Costs (placeholders; no venue):** realised costs far below the full-hold financing table because tight entries are mostly stopped early (long 5-minute +10: CFD 0.245R, futures 0.149R). Ranking flip: longs same order at every hold; short flips at +1 and +10 within noise. H2 flags: none.
- **Catalogue:** drift baseline outside the structure's interval in 2 of 216 cells (≈11 by chance). Swing-start vs failed-swing shares overlap in 53 of 54 cells. **The pre-registered swing-start rule is weak** (it ignores the swing-start share's own uncertainty; flags 41/54); a stricter reading added after the run flags 11/54, and those appear at failed swings at about the same rate.
- **Pullbacks:** continued once reached, 4-hour swing legs: 38.2% 56.2% [50.3, 62.0], 50% 43.1% [36.6, 49.9], 61.8% 31.6% [25.2, 38.9]. Speed and 15-minute structure separate nothing in any cell.

**Suite (2026-11-17, branch):** 1298 passed, 10 skipped, 3 deselected, 16 xfailed.

## 2026-11-17 — CATCH THE CONFIGURATION: CCD-1 detector spec PROPOSED (Track A), worked example, B1 counts; B2 not started (branch `feat/catch-configuration`; nothing built on the live path)

**Owner brief (2026-11-17):** Track A detects and alerts on a trend-aligned break of a tested range, with no claims. Track B screens whether that configuration is worth trading.

**Track A, spec first (AGENTS 1b; protected-path work):**
- `docs/specs/configuration_detector_spec.md` (CCD-1). Committed bcc444a, before any data run.
- Amendment 1 (ada22bd), also before any data run: touches count from the range's first swing. The prototype's synthetic control showed the first text scoring the leg into the range as a touch.
- **Status: PROPOSED, for the owner's signature.** No live module, wrapper, launchd job, ledger or notification has been built.
- **Disclosure:** tonight's gold hourly bars were printed in this session before the thresholds were written. No study (2006–2013) or 2021–2026 bar was.
- Two open items were added after the data runs, and neither was applied:
  - the stop figures should use R50's simple 14-session ATR, not Wilder's (it changes printed stops only);
  - the worked example's result (below).

**Prototype:** `studies/ccd1_prototype.py` (219ca97), report-only, with the spec's thresholds copied unchanged.
- `tests/test_ccd1_prototype.py`: positive control detected; four near misses fail on their own condition (no close beyond, two touches, a 2.0-ATR range, an opposing 4-hour trend); stop arithmetic checked.
- Mutants, each confirmed applied (1 line) and reverted (`grep -c MUTANT` 0), with bytecode off: touches ≥ 2; zone 0.20 ATR; 4-hour check removed; larger-of becomes smaller-of. **4 of 4 killed;** clean after clearing caches, 6 passed.

**Worked example (spec §9; run once; no threshold changed):** live gold bars from Mon 15:00 PT to Tue 20:00 PT. **The frozen definition did not detect tonight's breakdown.**
- At the 16:00 PT bar (close $3,814.98):
  - the range found was $3,832.46–$3,923.09: 1.03 ATR, 79 hourly bars, from Thu 11-12 05:00 PT;
  - the close below it held;
  - the 4-hour trend was down: highs $3,923.09 → $3,888.95, lows $3,852.58 → $3,832.46.
- **Failed:**
  1. **The hourly trend was mixed:** a higher high ($3,886.89 → $3,891.07) with a lower low ($3,843.68 → $3,836.96).
  2. **The tested boundary ($3,923.09, the range's highest swing) was touched 1 time, not 3.** The owner's $3,872–$3,891 zone lies inside this range, not at its edge.
- The broken level ($3,832.46, from the Sun 11-15 22:00 PT swing) was touched 3 times: Sun 22:00, Mon 10:00 and Tue 05:00 PT.
- Daily ATR (Wilder) was $88.09.
- The owner's "downtrend from $4,150": the latest daily swing high before the leg was $4,148.71, in the session that opened Sun 2026-11-08. The larger decline runs from $4,697.10 (session opened 2026-08-24). OBSERVED.

**B1 counts (no outcome).** Gold archives with pinned hashes, through `reality_run.py --no-env`, project unchanged. Episodes are non-overlapping 60-bar 4-hour horizons on the real index (M34).

| Era | Detections (up / down) | Episodes: pooled | Episodes: up / down | MDE at SD 1.25 | MDE at SD 1.896 |
|---|---|---|---|---|---|
| STUDY 2006-03-20 → 2013-12-30 | 44 (32 / 12) | **31** | 24 / 10 | +0.558R | +0.847R |
| USED 2021-04-26 → 2026-09-09 | 47 (23 / 24) | **30** | 16 / 14 | +0.567R | +0.861R |

- The owner's estimate was 60 to 150. The real STUDY number is 31: above the N < 20 INSUFFICIENT floor, and far below what any believable edge needs.
- Spot-check: the third USED detection (2022-03-04 14:00 UTC, upside) matched the raw rows on every condition. Closes in the run were 1,924.645–1,947.325 inside $1,922.11–$1,951.02; the close was 1,952.025; all 5 touches were inside the zone.

**M41 on gold alone: FUTILE** (INFERRED, from arithmetic).
- The smallest edge detectable at N = 31 is +0.558R.
- Gold alone cannot test this configuration.

**Track B, B2 (ρ̄): not started. Blocked on rulings and on a contradiction with committed work (AGENTS rule 5):**
1. **The universe.** The owner's rulings of 2026-11-17 (peg-to-anchor amendment accepted, EUR/CHF dropped, SGD capped at two pairs) are new. The record still showed them as proposed (2026-11-06). It needs confirming whether amendment (b), dropping same-anchor pairs, is included.
2. **The partition ruling** (`breadth_universe_request.md` §4, decision 3) is still open. The gate's own sequence (`breadth_gate_spec.md` §5) forbids fetching any new pair before it.
3. **The three §4 definitions** (mean of |ρ|, the larger of STUDY and USED, the weekly construction) are still PROPOSED.
4. **Contradiction:** the brief says "> 0.20 NO-GO … say so plainly and stop". The ruled C3 (`breadth_gate_spec.md` §3) says a proxy ρ̄ above 0.11 "does not settle it … a figure such as 0.25 is not a refutation". Not resolved; for the owner.
5. **Gold and non-FX instruments.**
   - Gold is not tradeable on this account (instruments endpoint 404 `INSTRUMENT_NOT_TRADEABLE`, 2026-11-17), and there is no venue (gold plan §0a).
   - All 68 instruments on the account are currencies (broker probe, 2026-11-17).
   - So "any non-FX instrument the owner could actually reach" is none on this account.

**B3 arithmetic, for the record** (INFERRED; it assumes the other instruments match gold's frequency):
- +0.15R at SD 1.25 needs about 430 independent episodes.
- 10 instruments × 31 STUDY episodes is 310 before any correlation discount.

**Suite (2026-11-17, branch):** 1304 passed, 10 skipped, 3 deselected, 16 xfailed.

**Not run here:** any outcome, any R, any sealed-exam bar.

## 2026-11-17 — CCD-1 ADDENDUM (A7–A11): HEADS-UP and ARRIVAL alerts specified; ARRIVAL fire rate calibrated on 2021–2026; HEADS-UP estimated (branch `feat/catch-configuration`; nothing built on the live path)

**Spec:** `docs/specs/configuration_detector_spec.md` §13–§16. Commit 3f83bcc, before any count.
- **Three alert types:** HEADS-UP (scheduled), ARRIVAL (price), BREAK (CCD-1).
- **Five qualifying level types, fixed first:** intact daily swings; intact 4-hour swings; range boundaries; prior session; prior week.
- **ATR:** the simple 14-day ATR (R50's definition). This settles the earlier stop-ATR open item for printed figures.
- **Both sides:** both distances are printed, the other side and the level beyond, because either one alone implies a direction.
- **Language:** banned direction words, and the verbatim window sentence with its source.
- **The window's caveat:** the window is UTC-fixed in the study (4–8 AM PST, 5–9 AM PDT). Whether it follows New York's clock has not been measured.
- **Process slip:** that commit was made after running only the prototype tests (a doc-only change), not the full suite. The full suite was run before this entry's commit (below).

**Arrival logic tests:** `tests/test_ccd1_arrival.py`, 6 tests.
- Covered: one approach fires once and re-arms after leaving; never armed, never fires; outside tolerance; level type not in the list; far on the other side; arrival from below.
- Mutants, applied (1 line each, the source confirmed to parse) and reverted (`diff -q` clean), with bytecode off:
  - R1, the re-arm distance set to 0: 2 failed.
  - R2, the upper half of the tolerance check removed: **survived the first 4 tests**. The two other-side tests were added; then 2 failed.
  - R3, the lower half removed: 2 failed.
- The first R2 attempt raised a syntax error (the marker comment broke the line). That was not counted as a kill.

**ARRIVAL calibration** (`studies/ccd1_arrival_calibration.py`, `studies/ccd1_arrival_calibration_result.md`). Run through `reality_run.py --no-env`, project unchanged. Span 2021-04-26 → 2026-09-09, 281 trading weeks, no FORWARD or sealed bar. Counts only. Fires per week:

| Level list | Tolerance 0.05 | 0.10 | 0.15 | 0.20 |
|---|---|---|---|---|
| all five | 18.9 | 21.4 | 24.2 | 27.5 |
| no 4-hour swings | 14.2 | 16.0 | 18.1 | 20.7 |
| no prior session | 17.3 | 19.4 | 21.9 | 24.8 |
| daily swings + prior week | **6.8** | **7.5** | **8.4** | **9.4** |

- Per instrument, at "daily swings + prior week" and 0.10: gold 2.4 a week. The 90th-percentile week is 12.
- **Tolerance barely moves the rate.** The 0.50-ATR re-arm rule dominates. The level list is the lever.
- **Spot-check:** gold fires 100–102 (2022-02-24, a $42 hourly bar) matched the raw bars and the re-arm rule. Volatile days give bursts of fires.

**HEADS-UP** (estimate; no 2021–2026 calendar history exists). From the live calendar's week of 2026-11-16, read-only:
- **All three instruments:** 7 distinct High-impact times. 2 fall inside 04:00–08:00 PT and go into the morning alert. 5 separate + 5 morning = **10 a week**.
- **Gold only:** **7 a week**.

**The owner's 5–10 target (all three types together) is not reachable with every instrument.**
- HEADS-UP alone is about 10 a week.
- The smallest ARRIVAL list adds about 7.5.
- BREAK adds about 0.2 for gold (47 detections over 281 weeks, 2021–2026).
- **Gold only:** HEADS-UP 7 + ARRIVAL 2.4 (daily swings + prior week, 0.10) + BREAK about 0.2 ≈ **9.6 a week**, inside the band.
- These are reported, not chosen. The final list, tolerance and instrument set are the owner's (§15).

**Premise check (AGENTS rule 5):** the addendum says the 2026-11-16 mute was "for exactly this reason" (fire rate). The record (`validation_log.md` 2026-11-16) gives the owner's reason as "cut all alerts off" and focus on gold. The noise reduction was the separate 2026-11-15 change. Reported; not material to the calibration.

**Suite (2026-11-17, branch):** 1310 passed, 10 skipped, 3 deselected, 16 xfailed.

## 2026-11-17 — OWNER RULINGS M1–M6, L1, L5–L8: gold only; alert budget split; gold-only ARRIVAL list chosen (branch `feat/catch-configuration`)

**M1 — gold only.** The other jobs and alerts are stopped (stopped, not deleted). **Kept running:** `calendar` (gold needs the US rows) and `heartbeat`.

**M2 — the alert budget is split.** BRIEFING (03:45 PT, daily) is not counted. ALERTS (ARRIVAL, RELEASE warnings, BREAK) carry the 5–10 a week band. Spec §14.

**M3 — gold-only rates at tolerance 0.10** (`studies/ccd1_gold_alert_budget.py`, `studies/ccd1_gold_alert_budget_result.md`). Measured on 281 trading weeks, 2021–2026, through `reality_run.py --no-env`, project unchanged. ARRIVAL plus BREAK (47 detections, 0.17 a week):

| Level list | Measured a week | 90th-pct week | + 2 release warnings (estimate, one live week) | 90th-pct + 2 | Weeks over 10 |
|---|---|---|---|---|---|
| all five | 7.1 | 11 | 9.1 | 13 | 26% |
| **no 4-hour swings (chosen)** | 5.2 | 8 | 7.2 | 10 | 6% |
| no prior session | 6.5 | 10 | 8.5 | 12 | 20% |
| daily swings + prior week | 2.5 | 5 | 4.5 | 7 | 1% |

- **Chosen: "no 4-hour swings".** It is the richest list whose average is in the band and whose 90th-percentile week stays at 10.
- "All five" is in the band on average only.
- The release estimate is from one week (2026-11-16: 3 US releases, 1 inside the morning window). It is not a calibration.

**M4:** the four alert types (BRIEFING, ARRIVAL, RELEASE, BREAK) are exempt from ALERTS_MUTED; there is no global unmute. The mute-reason correction is recorded in spec §12.

**M5:** the two-sided distances are accepted.

**M6:** build order is BRIEFING, then ARRIVAL, then BREAK.

**L1:** BREAK is signed as written. No recency variant was declared.

**L5:** C3 governs; the weekly ρ̄ is a screen.

**L6:** EUR_DKK and USD_HKD dropped.

**L7:** the existing partition boundaries.

**L8:**
- |ρ| and the larger era are ACCEPTED.
- The weekly construction is stated in `breadth_gate_spec.md` §4 item 3 for the owner's ruling, with two open choices: the gap-spanning returns and the 3-day minimum.
- The universe re-selection needs a fresh spread probe (the 68-pair table was never stored) and waits on that ruling.

### Gate 3 — PENDING LIVE CONFIRMATION
- **The calendar job** still runs Sun 2026-11-22 12:00 PT.

**Suite (2026-11-17, branch):** 1310 passed, 10 skipped, 3 deselected, 16 xfailed.

## 2026-11-17 — RULINGS N1–N5: weekly construction ruled; in-window release warnings added; seven-day ARRIVAL replay; heartbeat made stop-aware (branch `feat/gold-alert-checks`)

**N1 (L8):** gap-spanning returns are DROPPED, and the 3-return minimum STANDS, with drops reported per era. Recorded in `breadth_gate_spec.md` §4 item 3. Every ρ̄ definition is now ruled. The universe re-selection needs a fresh read-only spread probe; it has not been run.

**N2:** a 30-minute warning before every US release, inside 4–8 AM PT too.
- The release estimate is now 3 a week (one live week).
- The chosen list runs at about 8.2 a week, busy week about 11. Accepted by the owner.
- Spec §14 and §15.

**N3:** the M3 choice and the five-type briefing and distances are confirmed.

**N4 — the chosen ARRIVAL list replayed on the last seven days of live gold** (`studies/ccd1_arrival_lastweek.py`, `studies/ccd1_arrival_lastweek_result.md`). Through `reality_run.py`, project unchanged; run 2026-11-17 23:12 PT. **5 alerts** (sent at the close of the hourly bar):

| Sent (PT) | Level | Type | Bar close |
|---|---|---|---|
| Thu 11-12 06:00 | $3,891.26 | prior week (low of week 45) | $3,890.28 |
| Thu 11-12 07:00 | $3,870.32 | daily swing (session of Thu 10-29) | $3,870.03 |
| Fri 11-13 06:00 | $3,870.32 | daily swing | $3,881.11 |
| Sun 11-15 18:00 | $3,852.58 | hourly range edge | $3,869.45 |
| Tue 11-17 06:00 | $3,832.46 | prior session (low of the session that opened Sun 11-15) **and** hourly range edge | $3,851.36 |

- **$3,832.46: an ARRIVAL was sent at Tue 06:00 PT,** about 10 hours before the break. That hour's low ($3,836.96) came within the $9.64 tolerance.
- **No ARRIVAL at the break (Tue 16:00 PT bar),** and that is the cooldown working as specified:
  - after the 05:00 PT arrival, the level needed an hourly close at least 0.5 × ATR ($48.20) away to re-arm;
  - the highest close before the break was $3,875.80, $43.34 away;
  - BREAK (CCD-1, signed as written) did not fire either (worked example, earlier entry).
- **Premise check:** at the break, $3,832.46 was a range edge, but no longer the prior-session low. The break bar sat in the session that opened Tue 15:00 PT, whose prior session's low was $3,836.96.
- **Defect found and fixed:**
  - The first run showed the same 5 alerts, but listed the two-day-old prior-session low for every hour after Tue 15:00 PT, because OANDA's live daily series omits the session in progress.
  - Fixed: `ccd1_arrival_calibration.session_index`, plus a prior-week index that would otherwise have raised.
  - Test added. Mutant (the fix reverted): 1 failed. Clean after clearing caches: 7 passed.
  - **The archive budget run, re-run after the fix, is byte-identical** to the earlier output (`diff`: no difference). The calibration figures stand.
  - Recorded in spec §13.1 as a live-build rule.

**N5 — the heartbeat is stop-aware** (AGENTS rule 8; free zone).
- **What changed:**
  - `scripts/run_count.py` reads launchd's own disabled set (`launchctl print-disabled`). A disabled job's slots are not expected. A wrapper whose every job is disabled reads "stopped", never SHORTFALL.
  - `scripts/artifact_freshness.py` gives each cadence ledger its writer. While that writer is stopped the ledger reads "stopped:", never STALE.
  - `scripts/weekly_heartbeat.sh` reads "stopped" instead of "NO LOG" for a stopped wrapper.
- **Safeguards:**
  - Re-enabling a job restores every check with no code change.
  - A failed launchd lookup is loud: RUN COUNT UNAVAILABLE, and the cadences apply.
  - `INTEL_LAUNCHD_DISABLED` replaces the lookup for tests only. The behavioural test runner sets it so tests never read this machine's real launchd state.
- **Tests:**
  - New: run_count 5, freshness 2, wrapper behaviour 3. Covered: stopped reads stopped; **positive control:** the same project with jobs enabled and no runs is NEEDS ATTENTION; a partial stop counts only the remaining slots (14 a week); the launchctl output parse; the env override.
  - Mutants, applied and reverted with bytecode off:
    - MH1, the stopped branch removed from the report: 1 failed;
    - MH2, disabled jobs scheduled anyway: 1 failed;
    - MH3, "any" instead of "all" disabled: 2 failed;
    - MH4, the freshness stopped branch removed: 1 failed;
    - MH5, the heartbeat stopped skip removed: 1 failed.
  - The first MH3/MH5 runs selected no tests and were not counted; they were re-run with explicit selection.
  - Clean after clearing caches.
- **Reality (Gate 2), through `reality_run.py`, project unchanged:** the new code against this machine's real launchd state, real plists and the live project's logs and ledgers.
  - calendar.csv read "fresh" (29h).
- **Gate 3 — PENDING LIVE CONFIRMATION:** the Sunday 2026-11-22 12:30 PT heartbeat reports the stopped jobs as "stopped" in `logs/heartbeat_2026-11-22.log`, with no NO LOG, SHORTFALL or STALE line for them. It stays muted (HEARTBEAT is not one of the four exempt alert types).

**Suite (2026-11-17, branch):** 1321 passed, 10 skipped, 3 deselected, 16 xfailed.

## 2026-11-17 — RULINGS P1–P4: LEVEL BREAK alert specified and counted; seven-day replay catches the 2026-11-17 break; completed-period standing check (branch `feat/level-break`)

**P1 / P4 — spec first.** CCD-1 spec §17 was committed (c59b794) before any LEVEL BREAK count.
- **The rule:** a close through a price that produced an ARRIVAL, while any firing-type qualification at that price holds, to the cent. It fires once per arrival, and an arrive-and-close-through in the same hour is one alert.
- **The cooldown** governs approaches only, never a break.
- **A level's qualification can change during the day** (P4).
- **Process slip:** c59b794 was a spec-only commit made without a full-suite run. The suite was run before this entry's commit.

**Logic** (`studies/ccd1_arrival_calibration.py`: `fires_detail`, `level_breaks`). `fires` now wraps `fires_detail`, and the ARRIVAL rate is unchanged: 5.0 a week, as the M3 run printed.
- **Tests:** 8 new in `tests/test_ccd1_arrival.py`. Covered: a break inside the approach cooldown; a qualification lapse ends the watch; a change of qualification at the same price keeps it; a same-hour arrive-and-close-through; a level breaks once; moving away is not a break; a break from below; a 4-hour swing alone does not keep the watch.
- **Mutants, 6 of 6 killed:**
  - LB1, the lapse ignored: 2 failed;
  - LB2, the watch keyed on the level id: 1;
  - LB3, the break limited by the cooldown: 3;
  - LB4, any type keeps the watch: 1;
  - LB5, not removed after the break: 1;
  - LB6, the side taken from the arrival bar's close: 1.
  - Clean after clearing caches.

**P2 — LEVEL BREAK counted on 2021–2026 gold** (`studies/ccd1_level_break_budget.py`, `_result.md`). Through `reality_run.py --no-env`, project unchanged.
- **LEVEL BREAK: 3.31 a week.** 67% of watched prices were closed through while qualifying. The median gap from arrival to break is 1 hour.
- **The total** (ARRIVAL sent 4.13, LEVEL BREAK 3.31, BREAK 0.17, and 3 release warnings as an estimate) is **10.6 a week**. The busy week is **15**, and 39% of weeks exceed 11, against 8.2 / 11 / 6% before.
- **Options measured, none applied:**
  - a break margin of 0.05 / 0.10 / 0.20 ATR gives totals of 10.5 / 10.3 / 10.1, with busy weeks of 15 / 15 / 14;
  - waiting 2 or more hours after the arrival gives 11.2 / 16;
  - the "daily swings + prior week" ARRIVAL list gives 6.7 / 10.
- **Recommendation (spec §17): ship as written.**
  - Tightening the break does not save alerts: a filtered same-hour break is sent as an ARRIVAL instead.
  - The only list that holds the busy week at 10 drops the range-edge and prior-session levels, and so drops the 2026-11-17 event entirely.
  - Re-check after 4 weeks of live alerts.

**Replay of the last seven days with LEVEL BREAK** (`studies/ccd1_arrival_lastweek_level_break_result.md`; live bars, read-only; run 23:28 PT). 5 LEVEL BREAKs, including **Tue 11-17 17:00 PT: $3,832.46 closed through by $17.48 (0.18 ATR), qualifying as a range edge after its prior-session qualification lapsed at 15:00 PT.**
- Three of the five breaks were by cents: $0.98, $0.29, $0.88.
- A render defect was fixed before the result was kept: same-hour breaks first read "told about at 06:00 has given way" at 06:00 itself.

**P3 — the standing check for completed-period fields** (`tests/test_completed_periods.py`; methodology **M42**; incident **I33**).
- **A REGISTRY** lists each such field in the live modules and the gold alert path with the test proving its in-progress period is handled:
  - the feed drops the forming candle;
  - prev_day;
  - prev_week and current_week (existing tests);
  - the Asian range;
  - session high/low, structure swings and closed-bar age (resting on the feed);
  - prior_close (existing);
  - the gold level builder and `session_index`.
- **The gold level builder** is compared hour by hour on live-shaped data (the forming day and 4-hour bar removed) and archive-shaped data. The two must be identical.
- **A scan** of nine files fails the suite on any new `prev_*`, `prior_*`, `current_week_*`, session high/low or similar key without an entry. `prior_timestamp` is listed as not a market period.
- **Mutants, each confirmed applied and reverted:**
  - PC1, the session_index fix reverted: failed;
  - PC2, a 4-hour bar counted closed after 3 hours: failed (the test hour was moved to 3 hours into its bar so it could);
  - PC3, the feed keeps the forming candle: failed;
  - PC4, prev_day taken from the bar before: failed;
  - PC5, the Asian range run to now: failed;
  - PC6, a new unregistered `prev_month_high`: **survived the first scanner** (known names only). The scanner was widened, then it failed.
  - Clean after clearing caches.
  - The protected modules were mutated only in this worktree and were confirmed reverted (`git status` clean for them). They are not changed by this branch.

**Suite (2026-11-17, branch):** 1335 passed, 10 skipped, 3 deselected, 16 xfailed.

## 2026-11-18 — RULINGS Q1–Q2: LEVEL BREAK needs a close at least 0.10 ATR beyond; volume accepted (branch `feat/break-margin`)

**Q1 — the owner overruled the recommendation on accuracy, not volume.** A close $0.29–$0.98 beyond a level (0.003–0.010 ATR) is price on the level, not through it.
- **Spec §17 amended:** a LEVEL BREAK needs a close at least 0.10 × the simple 14-day ATR beyond. A smaller close leaves the level watched, and in the arrival's own hour the bar is reported as an ARRIVAL.
- **Code:** `BREAK_MARGIN = 0.10` in `studies/ccd1_arrival_calibration.py`.
- **Defect caught by the new test before anything was kept:** the comparison was strict (beyond by *more than* the margin). The ruling is "at least". It was fixed, and the exact-margin test now passes.
- **Tests:** 4 new (cents is not a break and the level stays watched; exactly the margin breaks; a same-hour close by cents stays an ARRIVAL; the constant is the ruled value). 19 pass in the arrival tests.
- **Mutants:**
  - QM1, the margin ignored: 2 failed;
  - QM2, strict instead of at-least: 1 failed;
  - QM3, margin 0.05: 1 failed;
  - QM4', the absolute distance (moving away counts): 7 failed.
  - A first QM4 was an equivalent mutant (it left the margin test in place) and was not counted.
  - Clean after clearing caches.
- **2021–2026 re-count after the at-least fix:** byte-identical to the P2 output (no close landed exactly on the margin). The ruled figures: **LEVEL BREAK 2.59 a week; total 10.3 a week with the 3-release estimate; busy week 15; 35% of weeks over 11.**
- **Seven-day replay under the margin** (`studies/ccd1_arrival_lastweek_margin_result.md`; live, read-only, 2026-11-18 07:52 PT):
  - the three by-cents closes are now ARRIVALs (Thu 06:00, Thu 07:00, and the Sun 18:00 hour's $3,870.32);
  - two of those levels broke properly later: $3,891.26 at Thu 07:00 PT by $21.23 (0.24 ATR), and $3,870.32 at Sun 22:00 PT by $33.11 (0.34 ATR);
  - **the 2026-11-17 break still fires at Tue 17:00 PT ($17.48, 0.18 ATR);**
  - the week totals 5 ARRIVAL + 3 LEVEL BREAK, the same 8 alerts as before.

**Q2 — volume accepted** (about 10.3 a week, busy week about 15). The ARRIVAL list is not shrunk now.

### Gate 3 — PENDING LIVE CONFIRMATION
- **The four-week review of live alert volume** against these estimates. It starts when ARRIVAL and LEVEL BREAK go live. If the volume is too much, the ARRIVAL list is the lever (Q2).

**Suite (2026-11-18, branch):** 1339 passed, 10 skipped, 3 deselected, 16 xfailed.

## 2026-11-18 — BRIEFING ADDITIONS: 12-hour PT clock for everything the owner reads; alert history specified for the BRIEFING (branch `feat/owner-clock`; merge held for review of `display_time.py`, a protected module)

**1. The clock.**
- **Spec:** `docs/specs/display_timezone_spec.md`, addendum 2026-11-18.
- **The helper:** `display_time.py` was already 12-hour with AM/PM; it now labels Pacific "PT" all year, and other zones keep zoneinfo's label by date. It gains a `day_date` style ("Thu 12 Nov 6:00 AM PT").
- **Routed through the helper:**
  - the heartbeat's stamp and its calendar line (the calendar line was naive UTC, unlabelled and 24-hour);
  - the freshness STALE line;
  - the latest-run view;
  - the gold alert replay and prototype.
- **Unchanged:** the day logs' `=====` headers (records, parsed in that form), filenames and data timestamps.
- **Defect found and fixed:**
  - **Found by:** the full suite.
  - **The problem:** the digest's "is the view this run?" check compared the view's first line with the raw stamp. Once the view showed 12-hour time, every digest would have opened the day log instead of the view.
  - **The fix:** the wrapper now asks the view's own renderer for the expected line.
  - **The cost:** the match is now to the minute, not the second. Scheduled runs are hours apart.
- **Tests:**
  - `tests/test_owner_clock.py` has 31 tests:
    - the pattern is tested both ways;
    - the helper is swept over every hour of a winter and a summer day, in every style;
    - a clock sweep (24 hours, 24 distinct renders, none 24-hour) covers the freshness line, the view and the replay renderer;
    - the heartbeat is run end to end through the real wrapper.
  - Old pins in four test files (`test_display_time` and `test_wrapper_behavior` among them) were changed old → new, each with a dated comment.
- **Mutants:** 10 of 10 killed, and each revert was confirmed clean, with caches cleared:
  - CM1, the helper on a 24-hour clock: 21 failed;
  - CM2, the label taken from zoneinfo: 19;
  - CM3, the heartbeat stamp not routed: 1;
  - CM4, the calendar line raw: 1;
  - CM5, the freshness time raw: 1;
  - CM6, the view stamp raw: 6;
  - CM7, the view repeating the log header: 2;
  - CM8, the replay renderer on 24-hour time: 1;
  - CM9, the digest check on the raw stamp: 2;
  - CM10, the pattern blind without seconds: 7.
- **REALITY GATE (2026-11-18, about 9:22 AM PT):** each run went through `scripts/reality_run.py`, and the project was unchanged by hash every time.
  - **The heartbeat:** the branch's wrapper, under `/bin/bash`, on a copy of the live project with the real launchd state and `ALERTS_MUTED` present.
    - The header read `===== heartbeat Wed 18 Nov 2026 9:22 AM PT =====`.
    - The calendar line read `newest Wed 18 Nov 2026 4:30 PM PT`.
    - The health line was in PT.
    - A scan found 0 times on a 24-hour clock and 4 in 12-hour PT.
  - **The gold replay:** 0 times on a 24-hour clock and 54 in 12-hour PT. It showed the same 5 ARRIVAL and 3 LEVEL BREAK alerts, now read as, for example, "sent Sun 15 Nov 10:00 PM PT".
- **Not converted:** older report-only studies with 24-hour hour-of-day tables (listed in the addendum). Their results are records, and each is converted before it is run again for the owner.

**2. Alert history in the BRIEFING:** specified in `configuration_detector_spec.md` §14.1, not yet built (the BRIEFING is next by M6).
- **Window:** the trailing 7 days of ARRIVAL and LEVEL BREAK alerts actually sent, read from `notification_log.csv`.
- **Status of each level:**
  - computed by the §17 watch code, as one of broke, still watched, or no longer watched;
  - a break with no alert sent is said as such.
- **Before ARRIVAL is live (AGENTS rule 9):** the section says the alerts are not live yet.
- **No interpretation.**
- **The $3,870.32 case was checked against live bars** (read-only, through `reality_run`):
  - It produced ARRIVALs at Thu 12 Nov 7:00 AM PT and Fri 13 Nov 6:00 AM PT, and broke at Sun 15 Nov 10:00 PM PT.
  - Between the ARRIVALs, the farthest close was 0.52 ATR away, so the level re-armed.
  - After Friday's ARRIVAL it never re-armed before the break.
- **OPEN FOR RULING: what a touch and a hold are.**
  - The replay's history count marks Thursday's visit "not held", because its closes were $0.29 and $0.19 through. Under ruling Q1 that is price on the level.
  - The count also judges "through" by the current close's side, so the same 30 Oct visit was counted as not held on Thursday and held on Friday.
  - Two definitions of a touch (a visit, or an armed approach) and one proposed hold rule (the Q1 margin, measured from the approach side) are set out with these numbers in §14.1.
  - The BRIEFING leaves the counts out until this is ruled.

### Gate 3 — PENDING LIVE CONFIRMATION
- **The first scheduled heartbeat after merge** (Sunday 12:30 PM PT) shows its stamp and calendar line in 12-hour PT.

## 2026-11-18 — Clock merged; RULINGS R1–R3: a touch is every visit, a hold uses the LEVEL BREAK margin, and each outcome is fixed from the approach side (branch `feat/touch-hold-ruling`)

**1. The 12-hour PT clock is merged.** The owner said "merge" on 2026-11-18, which signed off the `display_time.py` change.
- **Before the merge:** the full suite ran on `feat/owner-clock`: 1371 passed, 10 skipped, 3 deselected, 16 xfailed.
- **The merge:** `main` was fast-forwarded 140972a → 7e0e6f5 and pushed. The worktree and branch were removed.
- **REALITY GATE on `main` itself (about 11:02 AM PT):** the live checkout's heartbeat wrapper, under `/bin/bash`, on a copy of the live project with `ALERTS_MUTED` present. It ran through `reality_run`, and the project was unchanged by hash.
  - The header read `===== heartbeat Wed 18 Nov 2026 11:02 AM PT =====`.
  - The calendar line read `newest Wed 18 Nov 2026 4:30 PM PT`.
  - A scan found no time on a 24-hour clock.
- **Gate 3 stays PENDING:** the Sunday 12:30 PM PT scheduled heartbeat.

**2. Owner rulings R1–R3 on touch and hold**, recorded in `configuration_detector_spec.md` §14.1. The open item is kept below the rulings as the record of what was asked.
- **R1:** a touch is each continuous visit inside the 0.10 ATR band, not each ARRIVAL.
- **R2:** a visit broke on any hourly close 0.10 ATR or more beyond the level (the LEVEL BREAK rule, Q1); otherwise it held.
- **R3:** "beyond" is judged from the side price approached from, and an outcome is never revised.

**The build** is `studies/ccd1_arrival_lastweek.history`, the prototype the BRIEFING will reuse.
- It returns each visit with its first and last bar, its approach side, and its break bar.
- Its side and distance expressions are those of `ccd1_arrival_calibration.level_breaks`.
- The ATR is the one in force at each close.

**Tests:** `tests/test_visit_history.py`, 5 tests.
- **R1:** one ARRIVAL against three visits.
- **R2:** a close $0.29 through (0.029 ATR) holds; exactly 0.10 ATR breaks; 0.099 ATR holds.
- **R3, the approach side:** from below, a close under the level is not through, and a close 0.12 ATR above breaks.
- **R3, never revised:** every prefix of the series gives the same outcome for each visit that has ended, and later bars on either side change nothing.
- **Cross-check against `level_breaks`:** 4,000 random hourly bars give 264 visits, 175 held and 89 broke. Each visit's break bar and side equal what `level_breaks` reports when that visit is watched.

**Mutants:** 5 of 5 killed. Each was confirmed applied (the substitution matched exactly once). The file was restored by hash and caches were cleared; afterwards the tests passed 5 of 5.
- VM1, the side taken from the current close: 2 failed.
- VM2, no margin: 2 failed.
- VM3, a strict margin: 1 failed.
- VM4, visits not split on leaving the band: 5 failed.
- VM5, the side re-judged from the latest close: 4 failed.

**Suite:** 1376 passed, 10 skipped, 3 deselected, 16 xfailed.

**REALITY GATE (2026-11-18, about 11:05 AM PT):** branch code on live gold bars, read-only, through `reality_run --code`. The project was unchanged by hash on each run.
- **$3,870.32, every visit from formation (Thu 29 Oct 2:00 PM PT) to the latest bar (Wed 18 Nov 10:00 AM PT).** Times are the hourly bar's start.
  - Fri 30 Oct 11:00 AM–1:00 PM PT, from above: held. It never closed through.
  - Thu 12 Nov 6:00 AM–4:00 PM PT, from above: held. The largest close through was 0.003 ATR.
  - Fri 13 Nov 5:00 AM PT, from above: held.
  - Fri 13 Nov 7:00 AM–Sun 15 Nov 3:00 PM PT, from above: held.
  - Sun 15 Nov 5:00 PM PT–Mon 16 Nov 9:00 AM PT, from above: BROKE. The bar starting Sun 15 Nov 9:00 PM PT closed $3,837.22, 0.341 ATR through. This is the close the LEVEL BREAK alert reports as sent Sun 15 Nov 10:00 PM PT.
  - Mon 16 Nov 11:00 AM–12:00 PM PT, from below: held.
  - Mon 16 Nov 3:00 PM PT–Tue 17 Nov 10:00 AM PT, from below: BROKE. The bar starting Mon 16 Nov 9:00 PM PT closed $3,881.34, 0.114 ATR through, upward.
- **The visits that had ended by each alert were unchanged** in histories cut at Thursday's ARRIVAL, at Friday's ARRIVAL and at the latest bar. This is R3 on real bars.
- **The replay** showed the same 5 ARRIVAL and 3 LEVEL BREAK alerts as before. The Friday 13 Nov 6:00 AM PT alert for $3,870.32 now reads "2 earlier visits, 2 held, 0 broke"; it read "1 held" under the old rule.

**Observed, for the BRIEFING build:**
- **The Monday upward break has no LEVEL BREAK alert.** The §17 watch on $3,870.32 ended at Sunday's break, and no new ARRIVAL at that price restarted it. The history therefore records a break that no alert covered. This follows from R1 (the count is independent of the alert budget) and is not a defect. The BRIEFING shows it as a visit that broke, not as an alert.
- **The visit list gives bar starts; alerts give send times,** one hour later. The BRIEFING must state one of them consistently. The build will use the hour's close (the send time) so the two read alike, with a test.

## 2026-11-19 — The gold BRIEFING built (branch `feat/briefing`; merge held for team review: two new protected modules)

**Spec first:** `configuration_detector_spec.md` §14.2, the build plan, committed before any code.
- **Corrected the same day, before code:** the plan first said four categories are exempt from the mute. §17 adds a fifth, `LEVEL`, so there are five, matched on the subtitle's first word.

**Built:**
- **`gold_levels.py`:** the §13.1 levels, the simple ATR, the live session index and the R1–R3 visit history, ported from the studies, because the live path never imports `studies/`.
- **`gold_briefing.py`:** a pure render plus a `main` that fetches the inputs and applies the market gate.
- **`scripts/scheduled_briefing.sh`:** writes the full text to the day log and sends one BRIEFING notification whose click opens it. A closed market sends nothing. A failed input or a crash is sent as "BRIEFING FAILED".
- **`scripts/notify.sh`:** BRIEFING, ARRIVAL, RELEASE, BREAK and LEVEL are exempt from `ALERTS_MUTED` by first word. Each exempt send while muted is noted in the log.
- **`scripts/launchd/com.quis.intelligence.briefing.plist`:** 3:45 AM local time (America/Los_Angeles). **Not loaded:** that is a live change, made after the merge and on the owner's word.
- **AGENTS.md:** the protected list goes from 21 modules to 23.

**Design facts:**
- **The price:** the close of the latest complete 15-minute bar, with that bar's end time. `get_live_price` returns no time, and `oanda_feed.py` is not changed.
- **A stale price:** over 30 minutes old, it is said as such.
- **The release list:** runs from now to the next BRIEFING. A calendar that ends sooner is said as such in both the text and the summary. It is never a zero (AGENTS rule 9).
- **The history section:** the §14.1 not-live sentence while the ledger holds no ARRIVAL or LEVEL BREAK row. If such a row appears before the ARRIVAL build, the section prints a loud "ALERT HISTORY NOT BUILT".

**Tests:** `tests/test_gold_levels.py` (6) and `tests/test_gold_briefing.py` (53).
- **The port matches the studies exactly** on 2,600 synthetic hours:
  - every hourly level set, with all five types exercised;
  - "levels now" for 43 cut points;
  - the visit history at every level price.
- **The briefing tests cover:**
  - the gate (weekend, Sunday before the open, Friday after the close, gold's daily break, Christmas);
  - the next-briefing time (Friday to Monday, and over Christmas);
  - each render line, and each level type in plain words;
  - the language sweep (§8, §16, the display floor, raw identifiers) and no 24-hour clock;
  - a render sweep in which each changing line follows its input;
  - `main`'s exit codes;
  - should it reach the owner, through the real wrapper under `/bin/bash`: muted and not muted, closed, a failed fetch, a crash;
  - the mute exemption: exactly five, plus nine categories that stay muted.
- **One existing pin changed old → new, with a dated comment:** `test_live_guard`'s wrapper count, 4 → 5.

**Mutants:** 19 of 19 killed. Each substitution matched exactly once. Afterwards the files were restored by hash and caches were cleared, and 59 of 59 passed. The mutants were:
- the daily break ignored; the weekend ignored;
- the stale check removed;
- the calendar-ends note dropped;
- the release window including the next briefing;
- the 4–8 AM mark dropped;
- the history always "not live"; the history matched by prefix;
- an unknown calendar summarised as zero;
- a fixed sentence missing;
- the farthest level picked instead of the nearest;
- the exemption widened to ALERT; the exemption matched on the whole subtitle;
- a closed market notifying; a failure staying silent;
- a crash not caught;
- in the port: the live session index fix reverted, the hold margin dropped, and "levels now" one hour stale.

**Suite:** 1436 passed, 10 skipped, 3 deselected, 16 xfailed.

**REALITY GATE (2026-11-19, 8:04–8:16 PM PT).** Each run went through `reality_run --code`, and the project was unchanged by hash every time.
- **Parity on real OANDA gold bars:** across 1,000 hours, every hourly level set from `gold_levels` equals the studies' (`rows equal: True`). The visit history matched at the lowest level.
- **"Below: none" is true on the raw bars:**
  - The price was $3,550.22. The lowest daily low in the last 220 sessions is $3,619.91, the prior session's low.
  - The day's $3,517.39 low is inside the unfinished session, which is not a qualifying level.
- **The wrapper under `/bin/bash`:** on a copy of the live project with `ALERTS_MUTED` present, a fake home and a recording `osascript`, so nothing reached the owner.
  - The day log held the full BRIEFING ("GOLD BRIEFING — Thu 19 Nov 2026 8:15 PM PT", price $3,543.16, above $3,619.91 at 0.77 ATR, below none, the volatility line, the not-live history sentence, both fixed sentences) and "SENT WHILE MUTED (exempt category) BRIEFING".
  - One notification was recorded under BRIEFING.
  - The copy's notification ledger went from 68 rows to 69.
  - No temporary file was left behind.
- **First real render:** it showed "0 US releases" in the summary while the stored calendar ended Wed 18 Nov 4:30 PM PT. That was a zero from a source that did not cover the window (AGENTS rule 9). It was fixed before commit: the summary now says the calendar ends early.
- **Not checked:** whether this week's source feed really has no High-impact US release after Wednesday. The BRIEFING says only what the stored file holds.

### Gate 3 — PENDING LIVE CONFIRMATION
- After the merge and the plist load on the owner's word: the first scheduled 3:45 AM PT BRIEFING on a trading day, and the first silent weekend morning.

## 2026-11-19 — BRIEFING sign-off and merge (branch `feat/briefing`)
- **Owner instruction, 2026-11-19:** "is everything in the code? main branch? if not do so." This is taken as the sign-off for the two new protected modules, `gold_levels.py` and `gold_briefing.py`. The fast-forward of `main` follows this commit.
- **The plist is not loaded.** Loading it is a separate live change, made on the owner's word.
- **CORRECTION, same entry, before merge:** the AGENTS.md commit 80e5f8b was made without re-running the full suite, on the assumption that a docs change could not fail a test. It failed `test_live_core_is_exactly_the_agents_md_protected_list`, which ties the protected list to the modules the live-path guards scan. That broke standing rule 2 for that commit.
  - **The fix:** `gold_levels.py` and `gold_briefing.py` were added to `LIVE_CORE`. That put them under the guards, which then caught three real gaps:
    - `notification_log.csv` was read by a live module but had no inventory entry. It is now in `READ_SIDE_NO_CADENCE`, as event-driven with a live writer (`notify()`), and the pinned list was changed old → new.
    - `level_sets()` and `visit_history()` have no live caller yet. They are now in `ORPHAN_ALLOWLIST`, with reasons: the parity tests call the first, and the ARRIVAL build wires the second.
  - **The suite after the fix:** 1436 passed, 10 skipped, 3 deselected, 16 xfailed.
  - **What the owner sees is unchanged:** the heartbeat calls `artifact_freshness.check()` only, which never prints no-cadence lines.


## 2026-11-19 — WEEK AHEAD: a read-only Sunday data file for the gold page (free zone; branch `feat/sunday-week-ahead`; not scheduled)

**What:** `scripts/week_ahead.py --out PATH [--now ISO8601] [--calendar PATH]` writes one JSON file (schema 1): price, volatility, the 13-week direction (§4.3 of the first-pullback spec, untested on gold), last week, the §13.1 qualifying levels nearest first (up to 6 each side), the coming Mon–Fri high-impact US releases with the 2026 gold reactions (parsed at run time from the verbatim Appendix B of `docs/reports/gold_spec_remediation_2026-11-16.md` and cross-checked against its own summary lines: FOMC 6/7, CPI 6/11, NFP 8/10), the clock and ten evidence items, each with its source. It recommends nothing. It imports `gold_levels`, `gold_briefing`, `news_gate` and `display_time` read-only and changes no protected module. It writes only PATH, atomically; an input failure exits 2 with the reason on stdout and writes nothing.

**Gate 1:** `tests/test_week_ahead.py`, 25 passed (synthetic bars and calendars, no network). Twelve mutants, each one line, each killed and the file restored byte-identical: coverage flag always true; 24-hour window labels; 13-week sign flipped; farthest levels first; visits 0 instead of unknown; stale price unflagged; weekend levels read at now; non-atomic write; unknown trend as flat 0.0; in-progress session hours counted in last week; an empty side not said; "ATR" in a plain-text field.

**Gate 2:** `scripts/reality_run.py --code <worktree> script <worktree>/scripts/week_ahead.py -- --out <scratch>` on Thu 19 Nov 2026 11:13 PM PT: exit 0, stderr empty, `project files : UNCHANGED (verified by hash)`; the worktree's own hash was also unchanged. The script path was passed absolute (team finding T4); the live folder has no `week_ahead.py`, so only the worktree's could run. Real output: price $3,560.84 (13 minutes old); 14-day average daily range $100.15 = 2.763% of price, high third; 13-week change −$894.32 (down); no qualifying level below price; the stored calendar covers Sat 14 Nov 9:00 PM PT to Sat 21 Nov 8:59 PM PT, so `covers_week` is false and the events list is empty with the note.

**Found, not fixed (protected module, for team review):** `gold_levels.levels_now` at a Sunday hour before the 5 PM New York open names the week before last as "the prior week": `trading_week` puts a Sunday hour in the ISO week just ended. Observed on synthetic bars at Sun 22 Nov 12:31 PM PT: PWEEK = week 46 (9 Nov); at the 2:00 PM PT open: week 47 (16 Nov). The BRIEFING never runs then (market gate), so nothing live is affected. `week_ahead.py` reads the levels for the coming open whenever the weekend close is in force.

**Not built:** visit and hold counts per level (null, said as unknown: §14.2 builds them with ARRIVAL). The R50 tercile boundary at exactly 1.480% is "middle" in `gold_briefing` and "high" in `gold_ltf_structure_study`; this script follows `gold_briefing`.

**Suite (2026-11-19, branch):** 1461 passed, 10 skipped, 3 deselected, 16 xfailed.


## 2026-11-21 — WEEK AHEAD: US market holidays added (free zone; branch `feat/sunday-week-ahead`; not scheduled)

**What:** `scripts/week_ahead.py` gains two top-level fields, `holidays` (one row per US market holiday or early close in the coming Mon–Fri: date, day, name, a plain sentence on the NYSE and SIFMA status with early-close times in 12-hour PT through `display_time`, `gold_hours`, `releases_note`, source URLs) and `holidays_note` (never empty). The table is one tuple, `HOLIDAYS`, covering Mon 16 Nov 2026 to Fri 29 Jan 2027: Thanksgiving, the day after (early close), Christmas Eve (early close), Christmas, New Year's Eve (bond early close only), New Year's Day, MLK Day 2027. A week outside the table is said as "not known", never as holiday-free (rule 9). A week after SIFMA's last published US entry (Fri 1 Jan 2027) says the bond market is not verified.

**Sources, read 2026-11-21 (VERIFIED by fetch):** NYSE https://www.nyse.com/markets/hours-calendars (2026: Thanksgiving Thu 26 Nov closed; Fri 27 Nov and Thu 24 Dec close 1:00 PM ET; Christmas Fri 25 Dec closed; no NYSE early close on 31 Dec. 2027: New Year's Fri 1 Jan closed; MLK Mon 18 Jan closed). SIFMA https://www.sifma.org/resources/guides-playbooks/holiday-schedule and its Thanksgiving 2026 release of 12 Nov 2026 (full close Thu 26 Nov; 2:00 PM ET early close Fri 27 Nov, Thu 24 Dec, Thu 31 Dec; full close Fri 25 Dec and Fri 1 Jan 2027). **NOT VERIFIED:** SIFMA has published no MLK 2027 entry (the row says so); gold's own holiday hours. No 2026 OANDA notice was found, and cmegroup.com refused automated reading (a scraping block returned in place of the PDF), so every row says "not verified for OANDA gold — check before trading". No hours were guessed.

**Gate 1:** `tests/test_week_ahead.py`, 32 passed (7 new). Eight mutants, each killed and the file restored byte-identical: the Friday early-close row dropped; Thanksgiving on Wed 25 Nov; an empty week with an empty note; the NYSE early close at 2:00 PM ET; an out-of-table week said as holiday-free; gold hours guessed; an early-close time printed 24-hour; the 2027 bond-market caveat dropped.

**Gate 2:** `scripts/reality_run.py --code <worktree> script <worktree>/scripts/week_ahead.py -- --out <scratch>` on Sat 21 Nov 2026 10:14 PM PT: exit 0, stderr empty, `project files : UNCHANGED (verified by hash)`. Real output: Week of Mon 23 Nov 2026; holidays Thu 26 Nov Thanksgiving (NYSE and SIFMA closed all day) and Fri 27 Nov (NYSE closing early at 10:00 AM PT, SIFMA at 11:00 AM PT), both with gold hours not verified; the stored calendar covers Sat 14 Nov 9:00 PM PT to Sat 21 Nov 8:59 PM PT, so `covers_week` is false until Sunday's 12:00 PM PT fetch.

**Suite (2026-11-21, branch):** 1468 passed, 10 skipped, 3 deselected, 16 xfailed.

## 2026-11-21 — CORRECTION: gold reopens Sunday 3:00 PM PT, not 2:00 PM PT (branch `feat/sunday-week-ahead`)
- **What was wrong:** `scripts/week_ahead.py` (`week_open`) and `markups/README.md` (the weekly loop) put gold's Sunday open at 5:00 PM New York (2:00 PM PT), the FX open. The same claim was made to the owner in chat on 2026-11-19 and 2026-11-21.
- **Evidence:** OANDA XAU_USD hourly mid candles, read-only pull 2026-11-21: the last bar of the week starts Fri 13 Nov 1:00 PM PT (so the Friday close is 2:00 PM PT, unchanged); the next bar starts **Sun 15 Nov 3:00 PM PT** (6:00 PM New York). Found by the holiday/markup agent; re-pulled and confirmed by the session before the change.
- **Fixed:** `week_open` → 6:00 PM New York; docstrings; the W-loop row now reads "before gold's 3:00 PM PT open (FX opens 2:00 PM PT)". The daily-break clock row (5:00–6:00 PM New York) and OANDA's daily-candle labels (sessions "open" 2:00 PM PT) are unchanged and correct as labels.
- **Test:** `test_gold_reopens_3pm_pt_sunday` pins Sun 22 Nov 3:00 PM PT; the levels-moment pin moved 2:00 → 3:00 PM PT (old → new). Mutant (reverting to 5:00 PM New York) fails 2 tests; restored and checked by grep.
- **Suite:** 1469 passed, 10 skipped, 3 deselected, 16 xfailed.

## 2026-11-21 — BRIEFING plist loaded on the owner's word
- **Owner instruction, 2026-11-21 10:35 PM PT:** the owner pasted the two load commands into the session; they were run as given (copy `scripts/launchd/com.quis.intelligence.briefing.plist` to `~/Library/LaunchAgents/`, then `launchctl load -w` on that copy only; `install.sh` not run).
- **Observed after loading:** `launchctl list` shows `com.quis.intelligence.briefing` beside heartbeat and calendar; `launchctl print` shows the 3:45 schedule, `runs = 0`; `print-disabled` shows briefing, calendar and heartbeat enabled; the installed plist is byte-identical to the repo copy (`diff`).
- **Not yet observed:** any run. A loaded job is not a working job.

### Gate 3 — PENDING LIVE CONFIRMATION
- Sun 22 Nov 2026 3:45 AM PT: the first silent weekend morning (market closed: no notification, the closed line in the log).
- Mon 23 Nov 2026 3:45 AM PT: the first BRIEFING notification on a trading day, with its day log.
- Note: Thu 26 Nov is US Thanksgiving; the market gate knows only weekends, Dec 25 and Jan 1, so a BRIEFING is expected that morning.

## 2026-11-30 — BRIEFING week one: Gate 3 results, three missed mornings, and the catch-up build (free zone; branch `feat/briefing-catchup`)

### Gate 3 — results for the 2026-11-21 entry
- **First silent weekend morning: CLEARED 2026-11-30.**
  - Sun 22 Nov 3:58 AM PT: `exit 3`, "gold market closed".
  - Sat 28 Nov 3:49 AM PT and Sun 29 Nov 3:58 AM PT: the same.
  - `notification_log.csv` has no row dated 21, 22, 28 or 29 Nov.
- **First trading-day BRIEFING: sent; your sighting not confirmed.**
  - Sent Mon 23 Nov at 3:52 AM PT: the day log shows `exit 0`, and a BRIEFING ledger row exists. A row is written only when the sender exits 0.
  - Sent Tue 24 Nov at 3:45 AM PT, the same way.
- **NOT cleared: three trading days failed.**
  - Wed 25 Nov (3:59 AM PT), Thu 26 Nov (3:52 AM PT) and Fri 27 Nov (3:55 AM PT) each logged "BRIEFING FAILED: no D bars for gold (connection failed: network down or OANDA unreachable …)" and `exit 2`.
  - One failure notification was sent each day.
  - So 2 of 5 trading days were delivered. The §14.3 Gate 3 below supersedes this item.
- **What the power log shows (`pmset -g log`), OBSERVED:**
  - The Mac was asleep on battery each morning.
  - Each failing run's log header came 4–6 seconds after a maintenance wake: Wed 3:59:06 → 3:59:10, Thu 3:52:45 → 3:52:51, Fri 3:55:38 → 3:55:42 AM PT.
  - Those wakes lasted from 5 seconds to about 2 minutes.
- **Why the network was down: INFERRED, not shown.** The Thursday wake lasted about 2 minutes and the run still failed.
- **The Sunday 29 Nov heartbeat read "healthy"** and was not sent (muted). It never watched the BRIEFING: `run_count` did not count it.
- **The Mac's system zone is now America/New_York.**
  - `/etc/localtime` was changed Wed 25 Nov at 10:47 AM New York time.
  - launchd still fired at about 3:45 AM *Pacific* through Sun 29 Nov.
  - INFERRED: launchd keeps the zone it started with until a restart. The 3:45 slot would then fire at 12:45 AM PT.
  - The catch-up build does not depend on the zone.

### CORRECTION (chat report of 2026-11-23, recorded here because it was not logged elsewhere)
- **R45 was cited outside its scope.**
  - R45 covers breaks of a *daily swing*, judged on the daily close. $3,636.93 was the previous session's high and not a daily swing: Wednesday's session high, $3,758.72, was higher.
  - Monday closed back below it, at $3,634.80.
  - Corrected: no tested finding covers breaks of a previous day's high on gold.
- **"Reached your phone" was wrong.** The notifications are Mac banners (terminal-notifier, falling back to osascript), not phone pushes.

### The build: spec §14.3 (owner rulings 2026-11-30)
The two rulings:
1. A missed BRIEFING is sent late until 2:00 PM PT.
2. Catch up when the Mac wakes; no always-on machine.

The parts:
- **`scripts/briefing_catchup.py` (new) decides whether the BRIEFING is due, in PT.**
  - The window is 3:45 AM to 2:00 PM PT.
  - Done means a block in the day logs with `exit 0` or `exit 3`; there is no state file.
  - It names missed weekdays (from the first record on) and the time of an earlier failure.
  - It waits up to 120 seconds for a connection to OANDA's host, stamps run headers in PT, and gives the heartbeat a per-trading-day line in which a missed day is a SHORTFALL.
- **The wrapper:**
  - asks the check first, and fails open (a broken check runs the BRIEFING anyway and says so in the day log);
  - runs the live guard only on due runs, and keeps the Mac awake (`caffeinate -i -w`);
  - puts "LATE (due 3:45 AM PT)" first from 4:00 AM PT;
  - sends one failure notification a day.
- **The plist** fires every 5 minutes on minute-only calendar slots (a slot missed during sleep runs on wake, per `man launchd.plist`), plus RunAtLoad. StartInterval is not used: launchd drops those firings during sleep.
- **`scripts/notify.sh`** now trims by character, not byte. See Gate 2.
- **Heartbeat** gains the briefing line, and BRIEFING CHECK UNAVAILABLE counts as needing attention.

**Gate 1:**
- 55 new tests (full suite 1469 → 1524), plus two heartbeat fixtures given a week of BRIEFINGs.
- 23 mutants, all killed. Each edit was confirmed applied by `git diff --numstat`, each file was restored and checked clean, bytecode was cleared, and the tests passed again.
- **M12 (the window read in the Mac's zone) survived the first tests.** In New York the date never differs from PT's between 3:45 AM and 2:00 PM PT, so a New York-only test could not fail. It was killed after adding Tokyo and UTC process-zone cases.

**Gate 2, all through `scripts/reality_run.py` on Mon 30 Nov 2026 about 1:30 AM PT, `project files : UNCHANGED (verified by hash)` each time:**
- **The check on the real day logs, read-only:**
  - 1:27 AM PT: not due.
  - 3:45 AM PT and 9:00 AM PT: due, with "missed: Wed 25 Nov, Thu 26 Nov, Fri 27 Nov" (late only at 9:00 AM).
  - 2:00 PM PT: not due.
- **The heartbeat line on the real logs, with the real LaunchAgents and the real launchctl lookup:** "Mon 23 Nov on time; Tue 24 Nov on time; Wed 25 Nov MISSED (1 failed try); Thu 26 Nov MISSED (1 failed try); Fri 27 Nov MISSED (1 failed try)" and "briefing: SHORTFALL — 3 of 5 trading days missed".
- **The real wrapper on a copy of the project**, with the live venv, `.env`, day logs and ledgers, and the production sender (terminal-notifier) stubbed:
  - At the real time: not due, nothing written or sent.
  - At a simulated 9:00 AM PT: OANDA's host was reachable after 0 seconds, and the real BRIEFING rendered from real OANDA bars. Exactly one notification was sent: "LATE (due 3:45 AM PT) · Gold $3,657.10 at 1:30 AM PT · … · missed: Wed 25 Nov, Thu 26 Nov, Fri 27 Nov → logs/briefing_2026-11-30.log". The ledger copy went 74 → 75 rows.
  - Five minutes later: nothing written or sent.
  - No `caffeinate` was left running.
  - Only the check's clock was simulated: the BRIEFING text used the real time (1:31 AM PT).
- **Found by Gate 2 and fixed:**
  - The first wrapper run's osascript-path notification was invalid UTF-8.
  - Cause: `cut -c` counts bytes when no locale is set (launchd sets none), so the 220-character trim split the "→".
  - Fix: both trims run under `LC_ALL=en_US.UTF-8`.
  - Test: both sending paths are covered, with a one-byte offset. The first version used an even offset and did not catch the byte cut on the 400-character path.

**Suite (2026-11-30, branch):** 1524 passed, 10 skipped, 3 deselected, 16 xfailed.

### Gate 3 — PENDING LIVE CONFIRMATION
These start once the updated plist is reloaded, which is a live change made only on the owner's word. Until then launchd keeps the single 3:45 slot, while the new wrapper (live on merge) still does the due check, the network wait and the labels.
- The first catch-up on a real wake after a missed 3:45 AM PT: one BRIEFING, marked LATE if 4:00 AM PT or later, then silence for the rest of the day.
- The first Sunday heartbeat carrying the briefing line.
- The first morning that is quiet in the day logs while the plist fires every 5 minutes (no blocks outside the window).

---

## 2026-11-30 — CANDLESTICK PATTERNS ON GOLD (R51): mostly penny-driven or near zero; labelling DECLINED. Incident I34: the live engulfing rule's yes/no turns on a hair at the open (free zone; branch `feat/candle-finding`)

**Owner rulings 2026-11-30 (T1–T6, after S1–S5 the same day):** decline every candlestick labelling and tagging build (T1, reversing S4); record the research as a finding; record the live-rule defect with the corrected framing and commit the measuring script (T2); a relative gap tolerance if one is ever needed (T3); TA-Lib's own sizes for any TA-Lib label, median-of-14 for the framework's own measures (T4); accept that labels would not match TradingView (T5); "GBR-1" was shorthand, not a repo id (T6).

**Premises that failed inspection before the T rulings (reported, not worked around):**
- S1 assumed two cases (meaningful rate, or near zero for lack of gaps). Exact TA-Lib has a third: patterns that fire at meaningful rates *because of* penny gaps (15 on 4-hour, 19 on 1-hour).
- S1's reason (agreement with TradingView) fails: TradingView's published library, extracted from its built-in "All Candlestick Patterns", uses a body average, a moving-average trend condition and other engulfing and piercing rules. Its source is not published.
- S1 and S3 contradicted each other: TA-Lib sizes use a mean of 10 and cannot use a median.
- S5 said the live rule runs on gold. On gold it was used only by R50's study.
- S4(b) had nothing to tag: `idea_journal.csv` did not exist.
- T6: no "gold break-and-retest screen" exists under any name in the repo or its branches. The futility arithmetic T1 and S4 lean on is recorded in `docs/reports/gold_program_screen.md` §3.
- T1's "three external studies agree, on three different markets": the record is two US-stock studies (Marshall, Young & Rose 2006; Duvinage, Mazza & Petitjean 2013) and one unpublished gold/EUR-USD thesis, against two Taiwan studies that found some value (Goo, Chen & Chang 2007; Lu et al. 2014). Recorded that way in R51. T1's decision does not rest on it.

**Disclosed (exploratory, not pre-registered):**
- The bucket thresholds were set after the first look.
- In exploration, the 4-hour split (23 / 1 / 15 / 22) was computed from rounded shares, which happens to give the same answer. The hourly split reported to the owner the same day (20 stable, 4 in between) was also rounded; unrounded it is **19 and 5**. The committed script uses unrounded shares.

**Method:** `studies/candle_pattern_occurrence.py` (commits 7b5e0ab, 55a57c7, final 3e6bcc4).
- `live` half: the live engulfing rule's refusals by distance from its own open line. Every candle's call is cross-checked against the imported live rule, and a disagreement aborts the run.
- `talib` half: all 61 TA-Lib 0.8.1 pattern functions, exact definitions. The penny test sets every open within $0.10 of the previous close (or within 5% of the 5-candle mean range) equal to that close, and counts firings that change.
- Data: 2021-04-26 onward only, hash-pinned archives.

**Gate 1:** `tests/test_candle_pattern_occurrence.py`, 16 tests on hand-made candles (gap closers, buckets, near-miss count, cross-check abort, units, hash check). Mutants, each confirmed applied (`git diff --numstat` 1/1) and reverted (`grep -c MUTANT` 0), with bytecode off:
- the open line measured from the body high: 3 failed;
- `<=` in the absolute gap closer: **survived** at first (the boundary test used 2.10 − 2.0, which is not exactly 0.10 in floating point); after switching to binary-exact values, 1 failed;
- `>= 50` in the bucket: 1 failed;
- the open exactly on the line counted as a refusal: 2 failed.
- Clean after clearing `__pycache__`: 16 passed.

**Gate 2:**
- `live`: framework Python 3.14.7 via `reality_run.py --code` (exit 0; project UNCHANGED by hash). Its output was identical to the run before the bucket fix.
- `talib`: Python 3.9.6, from an empty temp directory. The project digest (1,257 files) was identical before and after, and the temp directory stayed empty.
- The 4-hour engulfing numbers in the S2 ruling (557 dropped, 76% under 10 cents) reproduced exactly.

**Result (verbatim in `studies/candle_pattern_occurrence_result.md`):**
- **Buckets at $0.10 (stable / in between / penny-driven / near zero):** D 21 / 4 / 0 / 36; 4-hour 23 / 1 / 15 / 22; 1-hour 19 / 5 / 19 / 18; 30-minute 13 / 10 / 21 / 17; 15-minute 7 / 15 / 23 / 16.
- **Relative tolerance:** daily 3 / 15 / 7 / 36. A fixed $0.10 misses daily noise: daily engulfing changes 10% at $0.10, 96% at the relative tolerance.
- **Engulfing, 4-hour:** exact 60 / 60 per 1,000 candles (bull / bear), close-only 127 / 119. 76% / 84% of the difference opened under $0.10 from the previous close (median $0.045).
- **Live rule, refusals by under $0.10 as a share of flags plus those refusals:** gold 45% (4-hour), 48% (1-hour), 50% (30-minute), 52% (15-minute), 9% (daily).

**Recorded:**
- R51 in `foundation/research_findings.md`;
- a dated caveat on R50's engulfing cells there and in `docs/reports/gold_ltf_structure_report.md`;
- I34 in `foundation/incident_catalogue.md`;
- the candlestick row in `docs/capability_inventory.md`;
- finding counts 50 → 51.

**Also fixed:** the installed `trading-foundation` skill's description carried a sports-edge disambiguation sentence that was never in its repo source (`foundation/skills/trading-foundation/SKILL.md`). A rebuild would have dropped it, so it is now in the source.

**Not built:** no labelling, no tagging, no change to the live rule (T1, S5).

**Suite on the branch:** 1540 passed, 10 skipped, 3 deselected, 16 xfailed.

**Gate 3:** none. Nothing here depends on time.

---

## 2026-11-30 — SKILL FRESHNESS CHECK: the heartbeat hashes each installed skill against a fresh build of its source (free zone, owner ruling U1; branch `feat/skill-freshness`)

**Ruling U1 (2026-11-30):** add a check comparing each installed skill against its built source, in the heartbeat; a hash comparison is enough. It closes the gap recorded 2026-11-05 ("Nothing checks that the installed skill is current with `foundation/`"). The ruling dated that gap to October; this log records it on 2026-11-05. Spec first: `docs/specs/skill_freshness_spec.md` (74195ab); build 6a10645.

**What changed:**
- `scripts/skill_freshness.py` builds `foundation/` with the real `build_skill.sh` into a temp directory. It then compares every file's sha256 with `~/.claude/skills/<skill>` in both directions, ignoring `__pycache__` and `.DS_Store`.
- It reports one line per skill: in step, SKILL DRIFT (naming the files), not installed, or SKILL CHECK UNAVAILABLE. Installed skills with no source here are listed as "not checked", never passed.
- It never repairs anything; which side is right is the owner's call.
- `weekly_heartbeat.sh` adds the lines as section 7. SKILL DRIFT and SKILL CHECK UNAVAILABLE join the NEEDS ATTENTION pattern.

**Gate 1:**
- `tests/test_skill_freshness.py`: 14 tests. They cover a changed byte, extra and missing files, a skill not installed, caches ignored, unbuilt skills listed, a failing or empty build, a missing builder, list capping, the temp build being removed, and the CLI exit codes. Two use the real builder: a build against itself is in step (positive control), and one edited reference is drift.
- `tests/test_wrapper_behavior.py`: 3 new heartbeat tests (rule 12):
  - in step stays "healthy";
  - an installed `SKILL.md` edited by hand gives a notification with NEEDS ATTENTION and SKILL DRIFT;
  - no `foundation/` gives SKILL CHECK UNAVAILABLE and NEEDS ATTENTION.
  - The heartbeat test projects (`_heartbeat_project`, `_stopped_project`) now carry `foundation/` and a matching install in their fake HOME. Without them, the first full run failed `test_m1_stopped_jobs_read_stopped_not_missing_or_short` on SKILL CHECK UNAVAILABLE.
- **Mutants,** each confirmed applied (`git diff --numstat` 1/1) and reverted (`grep -c MUTANT` 0), with bytecode off:
  - content ignored (`changed = []`): 3 failed;
  - SKILL DRIFT removed from the attention pattern: 1 failed;
  - cache names not ignored: 1 failed;
  - a failed build not checked: 1 failed.
  - **Disclosed:** the first attempt at the first two mutants ran no tests. zsh does not word-split an unquoted variable, so pytest got one bad path and reported "no tests ran". They were re-run with the arguments written out, with the results above.
  - Clean after clearing `__pycache__`: 17 passed.

**Gate 2 (real data):**
- **The real check against the real installed skills:** exit 0, three lines:
  - evidence-validation in step with source (3 files);
  - trading-foundation in step with source (11 files);
  - no source in this repo, not checked: daily-slip, no-guess, pick-analysis, synced.
- **Positive control** (a copy of the real installed skills with one byte appended to `evidence-validation/SKILL.md`): `SKILL DRIFT evidence-validation: changed SKILL.md`.
- **The real `weekly_heartbeat.sh`,** branch code, on a copy of the live project (`venv` linked) with the real HOME, under `env -i` and launchd's PATH: exit 0, and the heartbeat log carries the same three `skills:` lines.
  - Its notification was MUTED (`ALERTS_MUTED` present). The MUTED line shows the summary it would have sent: "NEEDS ATTENTION | briefing: SHORTFALL — 3 of 5 trading days missed (Wed 25 Nov, Thu 26 Nov, Fri 27 Nov)". That shortfall predates this change.
- In every run, the live project digest (1,257 files) and the installed-skills digest were identical before and after.

**Known limit (owner's decision):** HEARTBEAT is not exempt from `ALERTS_MUTED`. While the mute stands, SKILL DRIFT reaches the weekly heartbeat log, not the owner's screen. The same is true of the BRIEFING shortfall above.

**Suite on the branch:** 1557 passed, 10 skipped, 3 deselected, 16 xfailed (1540 + 17 new).

### Gate 3 — PENDING LIVE CONFIRMATION
- The scheduled Sunday heartbeat on 2026-12-06 at 12:30 PM PT writes `skills:` lines in `logs/heartbeat_2026-12-06.log`.

---

## 2026-11-30 — HEARTBEAT EXEMPT FROM THE MUTE (ruling V1); the cause of the three missed BRIEFINGs (ruling V3); parked candlestick guide deleted (ruling V4) (free zone; branch `feat/heartbeat-unmuted`)

### V1: the heartbeat is exempt from ALERTS_MUTED
- **Spec first:** the amendment to `docs/specs/alert_mute_spec.md` (bba83e0). Build c11ef14: `scripts/notify.sh` adds `HEARTBEAT` to the exempt first words. Every heartbeat is sent while muted, healthy or not.
- **Pinned list, old → new:** `test_mute_exemption_exactly_five` became `exactly_six`. HEARTBEAT moved from not sent to sent, and XHEARTBEAT was added as not sent.
- **New wrapper tests (rule 12):** a healthy heartbeat is delivered while muted; a NEEDS ATTENTION one (a drifted skill) is delivered while muted.
- **Mutants,** each applied (`git diff --numstat` 1/1) and reverted (`grep -c MUTANT` 0):
  - HEARTBEAT removed from the exemption: 3 failed;
  - clean: 18 passed.
- **Gate 2:** the real `weekly_heartbeat.sh` and branch `notify.sh` on a copy of the live project, with `ALERTS_MUTED` present, the real HOME, the real terminal-notifier and launchd's bare environment.
  - The log shows `SENT WHILE MUTED (exempt category) HEARTBEAT`.
  - The copy's `notification_log.csv` went 74 → 75 rows: `2026-11-30T10:53:29Z,HEARTBEAT,,,"NEEDS ATTENTION | briefing: SHORTFALL — 3 of 5 trading days missed (Wed 25 Nov, Thu 26 Nov, Fri 27 Nov) …"`. A row is written only when the send exits 0.
  - The same run's ALERT (the copy is not a git checkout, so the live guard fired) stayed MUTED.
  - The live project was UNCHANGED (digest of 1,257 files).
- **Suite on the branch:** 1561 passed, 10 skipped, 3 deselected, 16 xfailed (1557, plus 3 new tests and 1 new exemption case).
- **Gate 3, PENDING:** the scheduled heartbeat on Sun 2026-12-06 at 12:30 PM PT is delivered while `ALERTS_MUTED` is present: a `SENT WHILE MUTED (exempt category) HEARTBEAT` line and a HEARTBEAT ledger row dated 2026-12-06.

### V3: what caused the three missed BRIEFINGs (investigation; no code)
**Sources:**
- `pmset -g log`: 36,779 lines, printed in the Mac's current zone (−0500);
- the day logs `logs/briefing_2026-11-2[3-7].log`;
- `notification_log.csv`;
- the wrapper as it ran then (`git show 28dafb5:…/scheduled_briefing.sh`).

**Two corrections to how the earlier entry reads:**
- **The day-log header is the run's *end*, not its start.** The 28dafb5 wrapper ran `gold_briefing.py` first and then wrote `===== briefing $(date)`. The send times agree, 1–2 s after each header: Mon 03:52:20, Tue 03:45:19, Wed 03:59:12, Thu 03:52:52, Fri 03:55:44 PT. A three-attempt failure needs at least 3 s of retry waits (`oanda_feed._RETRY_WAITS`), so a header written at the start could not precede the send by 2 s.
- **The two delivered days ran under the same conditions as the three misses.**

**Every morning, Mon 23 to Fri 27 Nov (OBSERVED):**
- At the 3:45 AM PT slot the Mac was asleep on battery. The last power events before the slot were Sleep entries at 06:37:13, 06:39:07, 06:44:03, 06:34:46 and 06:41:38 ET.
- launchd ran the missed slot at the first wake after it, always a **DarkWake on battery**.
- Each run lasted 3–6 s, inside one dark wake.

| Day | Wake (PT) | Wake length | Wake cause | Run ended (PT) | Result |
|---|---|---|---|---|---|
| Mon 23 | 03:52:15 | 5 s | rtc/SleepService | 03:52:18 | sent |
| Tue 24 | 03:45:14 | 6 s | wifibt wlan | 03:45:18 | sent |
| Wed 25 | 03:59:06 | 5 s | rtc/SleepService | 03:59:10 | FAILED: 3 connection errors |
| Thu 26 | 03:52:45 | 128 s | rtc/SleepService | 03:52:51 | FAILED: 3 connection errors |
| Fri 27 | 03:55:38 | 7 s | wifibt bluetooth-pcie | 03:55:42 | FAILED: 3 connection errors |

**What failed:**
- All three failed the same way. `requests` raised ConnectionError on every attempt, which `oanda_feed._classify` reports as "connection failed: network down or OANDA unreachable". There were three attempts about 3 s apart, all inside the first seconds of the dark wake.
- Thursday's wake lasted 128 s, but the run had given up after about 6 s.

**What the two delivered days did differently:**
- Nothing in their starting conditions: the same sleep, battery and dark wake, and a wake cause that also occurs on failure days (rtc on Mon and Wed/Thu).
- The difference is only that the network answered within those seconds.
- So the design worked by luck. It made one run in whichever dark wake followed 3:45, with about 3 s of retries.

**Not determined:**
- Why the network answered on Mon and Tue but not Wed to Fri. The unified system log (`/usr/bin/log show`) returns nothing for those windows: aged out.
- Candidate, INFERRED and not confirmed: a change of location or network. `/etc/localtime` changed to New York on Wed 25 Nov at 10:47 AM ET, and Thu 26 Nov was Thanksgiving.

**Against the catch-up fix (merged 93c28c0):**
- It targets this cause: it waits up to 120 s for OANDA's host, keeps the Mac awake with `caffeinate -i -w`, and retries every 5 minutes until 2:00 PM PT.
- **Two limits, observed today:**
  1. **The installed plist is still the old one,** with one `Minute` key (the 3:45 slot), against 12 in `scripts/launchd/`. Until the owner's word to reload it, a failed 3:45 run has no retry that day.
  2. **NOT CHECKED:** whether `caffeinate -i` holds a *dark wake* open on battery. If it does not, the 120 s wait runs on across later wakes (the process is frozen in sleep) rather than within one.

### V2: its premise, checked
- **The BRIEFING was already exempt.** Its failures are sent the same day under the BRIEFING subtitle, exempt since 28dafb5.
- **Each failing day's log shows `SENT WHILE MUTED (exempt category) BRIEFING`,** and `notification_log.csv` holds a failure row on Wed, Thu and Fri at 03:59:12, 03:52:52 and 03:55:44 PT.
- They were posted during a dark wake with the screen off. Whether the owner saw them is something only the owner can say.
- **Not covered by any notification:** a day on which the BRIEFING never runs at all (the Mac off, or no wake before 2:00 PM PT). Nothing on this Mac can report that the same day.
- No code changed for V2. Reported to the owner.

### V4: the parked candlestick guide is deleted
- The worktree `/Users/quis/.worktrees/candle-guide` and branch `feat/candle-guide` were removed. The branch had no commits; the worktree held the uncommitted guide and three registration edits.
- No file in `foundation/` or the installed skill names `candlestick_patterns.md`.

---

## 2026-11-30 — THE LATEST BRIEFING ON DEMAND (ruling W2); THE RETRY SCHEDULE RELOADED AND THE KEEP-AWAKE CHECKED (ruling W1) (free zone; branch `feat/briefing-view`; merge held by ruling Y4)

### W1: the schedule reload, and what the keep-awake can do
- **Reloaded on the owner's word** (2026-11-30 about 3:06 AM PT). Only `com.quis.intelligence.briefing.plist`: copied from `scripts/launchd/`, then `launchctl unload` and `load -w`. **Never `install.sh`:** it loads every plist with `load -w`, which would re-enable the stopped jobs.
- **Observed afterwards:**
  - the installed file equals the repo plist;
  - `launchctl print` lists 12 Minute triggers;
  - the RunAtLoad run exited 0 and wrote and sent nothing (not due before 3:45 AM PT); the 3:10 slot did the same (runs 1 → 2);
- **The keep-awake does not hold a dark wake on battery:**
  - `caffeinate -i` creates a PreventUserIdleSystemSleep assertion (`pmset -g assertions`).
  - In `pmset -g log` (2026-11-23 to 11-30), **683 of 1,273** battery sleeps ending a dark wake had `PrevIdle` in the system summary logged 0 to 10 s before. One of them is the 23 Nov BRIEFING run's own wake (06:52:20 ET).
  - Recorded in spec §14.3a. The wrapper comment now says the retries are the fix.
- **How the retries work while asleep:**
  - Missed calendar slots coalesce into one launch on wake (launchd.plist(5)), so the tries come one per wake.
  - The network wait counts `time.monotonic()` = `mach_absolute_time()`, which does not advance in sleep (`time.get_clock_info`, Python 3.14.7 and 3.9.6).
  - INFERRED (documented only for StartInterval): a calendar slot does not start a second instance while one is running.

### W2: `scripts/briefing_view.py` (spec §14.4)
- **Before:** the BRIEFING existed only in day logs. A day with no run has no file, so nothing showed staleness.
- **Now:**
  - The view's first line is the last BRIEFING sent (exit 0). Then comes the last try with its outcome (sent, market closed, or FAILED with its exit and first line), a fixed "if that date is not today…" sentence, and the last sent text.
  - `python3 scripts/briefing_view.py` prints it with "ago"; the wrapper regenerates `logs/latest_briefing.log` after every due run, using absolute times. A failure is logged and never breaks the run.
  - Times go through `display_time.to_display`.
- **Gate 1:** 13 tests (10 unit, 3 through the real wrapper). Mutants, each applied (`git diff --numstat` 1/1) and reverted (`grep -c MUTANT` 0):

  | Mutant | Result |
  |---|---|
  | any block counts as sent | 4 failed |
  | market closed read as a failure | 1 failed |
  | lines after the exit kept | 1 failed |
  | the wrapper never regenerates the view | 3 failed |

  Clean: 13 passed.
- **Gate 2:** the view on the real day logs, read-only, at about 3:00 AM PT. First lines: "LAST BRIEFING SENT: Tue 24 Nov 2026 3:45 AM PT (5 days 23 h ago)" and "LAST TRY: Sun 29 Nov 2026 3:58 AM PT (23 h 11 min ago), market closed, no BRIEFING due", then the 24 Nov text.
- **Suite on the branch:** 1574 passed, 10 skipped, 3 deselected, 16 xfailed.
- **Merge held (ruling Y4)** until today's 3:45 AM PT BRIEFING on the reloaded schedule is confirmed.

### Gate 3 — PENDING LIVE CONFIRMATION
- After merge: the first due run regenerates `logs/latest_briefing.log` in the live project.
- The first battery-sleep morning on the 12-slot schedule (§14.3a).

---

## 2026-11-30 — GATE 3: the first BRIEFING on the reloaded 12-slot schedule (awake Mac) CONFIRMED; W2 view merged (ruling Y4)

- **Mon 30 Nov 2026, 3:45 AM PT:** `logs/briefing_2026-11-30.log` holds exactly one block:
  - header `2026-11-30 03:45:13 PST`;
  - `network: api-fxtrade.oanda.com reachable after 0s`;
  - the full BRIEFING (gold $3,655.07);
  - `catch-up: missed: Wed 25 Nov, Thu 26 Nov, Fri 27 Nov`;
  - `exit 0`;
  - `SENT WHILE MUTED (exempt category) BRIEFING`.
- **`notification_log.csv`:** `2026-11-30T11:45:15Z,BRIEFING,XAU_USD,,"Gold $3,655.07 at 3:45 AM PT · … · missed: …"`. On time (not LATE).
- **launchd:** `runs = 9` since the reload, with last exit 0. The 3:10 to 3:40 slots ran and wrote nothing, as designed (not due). No `caffeinate` process was left.
- **Status of the §14.3 / §14.3a Gate 3 items:**
  - "The first morning quiet in the day logs while the plist fires every 5 minutes": CONFIRMED for the 3:10–3:40 AM PT slots today.
  - The first catch-up on a real wake after a missed 3:45 AM PT, and the first battery-sleep morning: still PENDING. The Mac was awake and charging at 3:45 today.
- **Ruling Y4:** with the brief confirmed, `feat/briefing-view` (W2) is merged.
  - `feat/guard-tiers` (Y1–Y3) stays held until the next BRIEFING (Tue 1 Dec 3:45 AM PT) is confirmed on the merged view. Y4's reason: one change at a time on the BRIEFING path, and the guard runs inside every due run.

## 2026-11-30 — LIVE GUARD TIERS AND TEST-COPY MARKING (rulings Y1–Y3); X1–X5 premise checked; incident I35 (free zone; branch `feat/guard-tiers`; merge held by ruling Y4)

### X1–X5: the premise did not hold
- X2–X5 assumed a detached live checkout. **The live checkout was on `main`:** HEAD 3195906, `refs/heads/main`, equal to `origin/main` (0 ahead, 0 behind), clean working tree (checked 2026-11-30 3:16 AM PT).
- `git reflog` since 2026-11-17 shows 25 HEAD moves, all merges into `main` or commits on `main`: no checkout, switch, reset or detach.
- The real logs hold zero live-guard alerts since 2026-11-17. The same search found the alert twice in each Gate 2 copy's heartbeat log (positive control; neither copy had `.git`).
- **The alert the reviewers saw came from those copies.** The guard reported "detached HEAD or git unavailable" for a folder with no git.
- **X3:** 24 validation_log entries since 2026-11-17 mention runs on the live project or a copy of it. All of them ran either `main` as checked out at the time, or branch code deliberately laid over a copy (pre-merge Gate 2). None was re-run. The sorting into those two groups was by keyword, not a line-by-line audit; the conclusion rests on the reflog.
- **The W1 statement "the new wrapper is live" holds:** 93c28c0 is an ancestor of HEAD, and the wrapper files equal HEAD.
- **X5:** the BRIEFING plist had already been reloaded at 3:06 AM PT under W1, before X arrived.

### Y1–Y3: what changed
- **Spec first:** `docs/specs/live_guard_tiers_spec.md` (969b73d). Build 4601307.
- **Y1:** the guard sends under a new LIVE BRANCH category, both for not on `main` and for modified code. `notify.sh` exempts the first word LIVE. ALERT stays muted.
  - Pinned exemption list, old → new: seven (`LIVE BRANCH` sent, `XLIVE` not sent).
- **Y2:** three tiers, decided by `git rev-parse --is-inside-work-tree` and whether `$PROJ` is the live path:
  - not on `main` (with "on branch X" or "detached at <sha> (committed <date>)"): LIVE BRANCH, exempt;
  - git unavailable on the live checkout: `##ALERT## GUARD BLIND`, sent as ALERT;
  - git unavailable on a copy: one plain line, no notification.
  - The heartbeat gains a `live checkout:` line, and LIVE BRANCH and GUARD BLIND join NEEDS ATTENTION.
- **Y3:** `notify.sh` marks every notification sent from a path other than the live checkout. The title becomes `Intelligence Framework · TEST COPY`, and the message starts `TEST COPY, not the live system · `. The subtitle is unchanged, so the exemption still reads it.
  - **Test change, disclosed:** tests that model the live system now declare their temp project as the live path (`INTEL_LIVE_PROJ_PATH`). Without that, 17 tests failed on the new mark and category; with it, they pass unchanged, and new tests cover the mark.

### Gate 1
- 14 new tests (full suite 1561 → 1575):
  - guard: test copy, GUARD BLIND, detached sha, the fallback when sourced alone;
  - notify: the mark on both sending paths, no mark on the live path, the default live path;
  - exemption: 2 cases;
  - heartbeat: on main, off main, GUARD BLIND, the I35 shape.
- **Mutants,** each applied (`git diff --numstat` 1/1) and reverted (`grep -c MUTANT` 0):

  | Mutant | Result |
  |---|---|
  | LIVE not exempt | 1 failed |
  | GUARD BLIND read as a test copy | 1 failed |
  | every path treated as live | 3 failed |
  | the heartbeat ignores live-checkout trouble | 2 failed |
  | not on `main` sent as ALERT again | 3 failed |

  Clean: 32 passed.

### Gate 2 (2026-11-30, 3:36 AM PT)
- **The branch guard on the real live checkout,** with notify stubbed: treated as live, silent, no log written.
- **The real heartbeat** (branch scripts) on a temp copy without `.git`, with the real HOME and notifier:
  - log lines "guard: not a git checkout (a test copy)" and "live checkout: not a git checkout (a test copy)", with no `##ALERT##`;
  - the copy's ledger row `2026-11-30T11:36:09Z,HEARTBEAT,,,"TEST COPY, not the live system · NEEDS ATTENTION | briefing: SHORTFALL …"`.
- The live project was UNCHANGED (digest of 1,257 files).

### Merge: held (ruling Y4)
- The guard runs inside every due BRIEFING run. This merges only after today's first 3:45 AM PT BRIEFING on the reloaded schedule has run and been confirmed. The W2 view (`feat/briefing-view`) is held for the same reason.

**Suite on the branch:** 1575 passed, 10 skipped, 3 deselected, 16 xfailed.

---

## 2026-12-01 — GATE 3: the Tue 1 Dec BRIEFING and the first `latest_briefing.log` regeneration CONFIRMED; test notification (ruling AA3) delivered and clicked; guard tiers merged (ruling AA4)

### The BRIEFING, Tue 1 Dec 2026, 3:45 AM PT
- `logs/briefing_2026-12-01.log` holds exactly one block:
  - header `2026-12-01 03:45:08 PST`;
  - `network: api-fxtrade.oanda.com reachable after 0s`;
  - the full BRIEFING (gold $3,668.24);
  - `catch-up: missed: Wed 25 Nov, Thu 26 Nov, Fri 27 Nov`;
  - `exit 0`;
  - `SENT WHILE MUTED (exempt category) BRIEFING`.
- **`notification_log.csv`:** `2026-12-01T11:45:09Z,BRIEFING,XAU_USD,,"Gold $3,668.24 at 3:45 AM PT · …"`. On time (not LATE).
- **The macOS log:** the banner was shown at 3:45:09 AM PT with no Focus suppression, and clicked at 3:45:16 AM PT.
- **launchd:** last exit 0.
- **The missed list repeats by design** (§14.3: the weekdays missed in the last 7 days).
  - `briefing_catchup.missed` on the real day logs keeps Wed 25 Nov in the list through Wed 2 Dec.
  - Fri 27 Nov is the last of the three to drop out: it is still listed on Fri 4 Dec.
- **Power:** the Mac woke at 3:02 AM PT on user activity (lid) and stayed awake on battery through the run.
  - So this was not a battery-SLEEP morning, and that §14.3a item stays PENDING.

### `logs/latest_briefing.log` (the W2 Gate 3 item): CONFIRMED
- The file was created at 3:45 AM PT by the due run. Before the run (3:32 AM PT) it did not exist.
- Its first two lines read `LAST BRIEFING SENT: Tue 01 Dec 2026 3:45 AM PT` and `LAST TRY: Tue 01 Dec 2026 3:45 AM PT, sent`.
- Its content equals a fresh `briefing_view.render('logs')`, compared in code.

### Test notification (ruling AA3)
- **Sent** at 3:25:34 AM PT, through the production sender (terminal-notifier):
  - title "Intelligence Framework", subtitle "TEST";
  - body: "Test notification (ruling AA3) … not recorded in the notification ledger";
  - click target `logs/briefing_2026-11-30.log`.
  - No ledger row was written: a test is not a notification of the system.
- **Notification Center database:** record 97883, `presented = 1`, at 11:25:34Z.
- **The macOS log:** "displaying as banner" with interruption suppression "none". Then "notification clicked" at 3:25:40 AM PT, which removed it from Notification Center.
- **The owner** pasted the opened file (the 30 Nov BRIEFING), so the click-through is confirmed end to end.

### Notification Center findings (W3, recorded with this merge as promised)
- **W3, observed 2026-11-30 in the Notification Center database:** the three BRIEFING FAILED notifications (Wed 25, Thu 26, Fri 27 Nov) were delivered and still in Notification Center. They were buried under the sports-edge alerts from the same sender:
  - 23, 24 and 16 more same-sender notifications in the 12 hours after each one;
  - 95 of the 99 notifications since 24 Nov were sports-edge.
  - The owner did not see them (ruling W3 answer).
- **Notification Center keeps the latest 100 records for this sender.** The count was 100 before the test.
  - The Wed 25 Nov failure (11:59Z) had dropped out by 1 Dec 11:25Z; the oldest record left was 25 Nov 15:47Z.
  - With sports-edge on the same sender, a framework notification lasts about six days. This supports ruling AA2: the view, not Notification Center, is the primary channel.
- **The 30 Nov BRIEFING notification:** a Focus mode delayed its delivery from 3:45 to 4:28 AM PT ("interruptionSuppression: delay delivery").
  - What happened to it after that is NOT DETERMINED: the detailed macOS log no longer covers that morning.
- **Between 3:32 and 3:46 AM PT on 1 Dec,** every record from this sender left Notification Center: 0 remain, including the Thu and Fri failures. Cause NOT DETERMINED. Notification Center was opened from the menu at 3:45:15 AM PT.

### Merge (ruling AA4)
- With today's BRIEFING confirmed, `feat/guard-tiers` (Y1–Y3, incident I35) is merged.
- `main` was merged into the branch first. The only conflict was this file: both appended entries, and both are kept, main's first, with no line of `main` removed.
- **Suite on the merged branch:** 1588 passed, 10 skipped, 3 deselected, 16 xfailed.

### Gate 3 — PENDING LIVE CONFIRMATION
- The first BRIEFING after this merge: a due run carrying the new guard on the live checkout (Wed 2 Dec 3:45 AM PT).
- The first battery-SLEEP morning on the 12-slot schedule (§14.3a), and the forced catch-up night (ruling AA5).
- The Sun 6 Dec heartbeat with the live-checkout line (Y3).

## 2026-12-06 — FRT-1 RESULT (R52): gold break-and-retest with Fibonacci −0.27 / −0.618 targets — both cells INCONCLUSIVE; neither beat random same-direction entries

**What:** the owner's method, mechanised and pre-registered (`docs/specs/gold_fib_retest_spec.md`): a close beyond the latest swing, the retest of that level, the fib drawn on the impulse that broke structure, all out at −0.27 (−0.618 the stretch), every trade 1:3 or better. Two cells: S (4-hour structure, limit at the level, stop 0.30 daily ATR) and D (1-hour structure, entry on the close back above after the retest, stop beyond the retest low, held up to 24 h). Verdict data 2006–2013 (STUDY); 2021–2026 (USED) a learning replication.

**Process (in order, all on `feat/gold-fib-retest`):**
- Owner's rules taken 2026-12-06 before any data (fib anchor, entry, timeframes, exits); draft spec e08a6be; runner and tests 59a76ec; outcome-free counts 009f628.
- Independent review by three reviewers (statistics and look-ahead; execution and costs; Fibonacci and chart method), no outcome computed by any. Blocking findings fixed: R on planned risk (a gap fill could score +174R), the order placed from the break close (the draft missed the first retest in 27–38% of setups), the failed-break void removed by owner ruling, untested control and verdict code. Owner rulings on closes inside (tolerated), key level (any same-chart swing), day stop (beyond the retest low), day hold (24 h). Amended spec cea034e; runner cce03d7: 53 tests, 36 of 36 named mutants caught (`studies/gold_fib_retest_mutants.py`).
- Amended counts (no outcome): S 74–231 entries, D 78–116; smallest detectable edges +0.28R to +0.72R; +0.15R out of reach (power 21%).
- **Owner sign-off Sun 6 Dec 2026 ~7:55 PM PT; frozen b744e12**, spec sha256 7e9f46d9fa7b0da888f875c636cbd45848f18d58e0fb1bed84bac86e48d5d152 pinned in the runner.
- **One run**, 7:59 PM PT, `scripts/reality_run.py --no-env --code <worktree> script <worktree>/studies/gold_fib_retest_study.py full …`: exit 0, stderr empty (0 bytes), live project UNCHANGED by hash. No re-run.

**Verdicts (placeholder costs; no venue, J5):**
- **S-TP1: INCONCLUSIVE.** N 178; mean −0.054R; median −1.086R; win 20.2%; without best −0.099R; 97.47% lower −0.361R; 90% upper +0.160R; max drawdown 28.0R. Random same-direction entries with the same stop and target: +0.192R; trade minus control −0.246R (90% lower −0.540R).
- **D-TP1: INCONCLUSIVE, at the REFUTED line.** N 111; mean −0.217R; median −1.165R; win 19.8%; 90% upper **+0.057R** (REFUTED needs < +0.05R); max drawdown 36.9R. Control −0.028R; trade minus control −0.189R (90% lower −0.564R).
- USED replication (seen data, learning only): S +0.041R (control +0.266R); D −0.400R (90% upper −0.177R).

**Plain reading:**
1. Taken every time, the method lost a little on the swing chart and more on the day chart. The −0.27 target was hit on 17% (S) and 11% (D) of trades; a 4:1 trade needs about 20% to break even before costs.
2. **In both cells and both eras, the break-and-retest entry did worse than entering at a random hour of the same month in the same direction** with the same stop and target (−0.19R to −0.29R a trade). The timing added nothing measurable.
3. The −0.618 stretch exit was no better within noise (S +0.042R, D −0.236R).
4. Side results are not findings (selected after the fact, four time blocks × two cells). S entries 3–9 AM PT were +0.247R on STUDY but −0.233R on USED; D shorts +0.251R on STUDY but −0.463R on USED. Nothing replicated.
5. Status: no edge shown; the test could have shown one of +0.3R or more and did not. A modest edge is not excluded, and could not have been at these counts.

**Claims and evidence:**

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | The spec run is the frozen one | VERIFIED | `shasum -a 256` = 7e9f46d9…d152 = runner `SPEC_SHA`; result header prints the same | `test_full_refuses_if_spec_bytes_differ` |
| 2 | The run changed nothing in the live project | VERIFIED | reality_run: "project files UNCHANGED (verified by hash)" | reality_run fails exit 2 on any change |
| 3 | The runner implements the spec | VERIFIED (to the extent of 36 named mutants) | 55 tests pass; 36 of 36 mutants caught; independent re-implementation of every trade's and control's R | each mutant shown to fail a test |
| 4 | No outcome was seen before the freeze | OBSERVED | counts mode computes no R (reviewed by the statistics reviewer; spec diffs before/after counts changed no rule) | not mechanically enforceable |
| 5 | Costs match a real venue | NOT CHECKED | no venue exists (J5) | — |

**Deferred for the team:** FRT-1 cannot be re-run or amended (FRT-2 would be a new id on spent data, with STUDY now seen for this rule). Queued by the owner: the 9–19 Nov pullback-into-fib entry as its own spec. The branch `feat/gold-fib-retest` is not merged.

**Run output (verbatim, `studies/gold_fib_retest_result.md`):**

```
# FRT-1 result (run Sun 06 Dec 2026 07:59 PM PT)

Spec sha256 7e9f46d9fa7b0da888f875c636cbd45848f18d58e0fb1bed84bac86e48d5d152. Costs: spread $0.50 round trip; financing longs Fed target + 2.5%, shorts 2.5%. placeholder costs; no venue (J5).

## STUDY (verdict data)

### Cell S

Counts: breaks 737; cancel_tp 97; cancel_window 75; entered 178; entered_long 86; entered_short 92; gap_fills 1; killed_stop_line 178; no_atr 4; orders 528; skip_slot 205

- TP1 (-0.27), all trades: N 178; mean -0.054R; median -1.086R; SD 2.196R; win 20.2%; mean without best -0.099R; max drawdown 28.0R; 97.47% lower -0.361R; 90% upper +0.160R
- TP1 hit: 30 of 178
- Control (random entry, same month, side and distances): N 178; mean +0.192R; trade minus control mean -0.246R; 90% lower bound -0.540R
- **VERDICT S-TP1: INCONCLUSIVE (placeholder costs; no venue (J5))**

Side results (never change a verdict):
- long: N 86; mean -0.045R; median -1.090R; SD 2.165R; win 20.9%; mean without best -0.115R; max drawdown 22.6R; 97.47% lower -0.479R; 90% upper +0.254R; control mean +0.357R
- short: N 92; mean -0.062R; median -1.084R; SD 2.236R; win 19.6%; mean without best -0.150R; max drawdown 19.5R; 97.47% lower -0.491R; 90% upper +0.242R; control mean +0.038R
- TP2 (-0.618) stretch exit, same entries: N 178; mean +0.042R; median -1.088R; SD 2.614R; win 18.5%; mean without best -0.005R; max drawdown 27.1R; 97.47% lower -0.323R; 90% upper +0.295R
- spread $1.00: N 178; mean -0.149R; median -1.169R; SD 2.201R; win 20.2%; mean without best -0.194R; max drawdown 42.1R; 97.47% lower -0.458R; 90% upper +0.065R
- spread 0.012% of price: N 178; mean +0.017R; median -1.025R; SD 2.191R; win 20.2%; mean without best -0.028R; max drawdown 22.9R; 97.47% lower -0.290R; 90% upper +0.231R
- literal bid/ask triggers (own entries): N 175; mean -0.002R; median -1.000R; SD 2.155R; win 19.4%; mean without best -0.048R; max drawdown 25.2R; 97.47% lower -0.309R; 90% upper +0.212R
- Ran beyond B before the stop or time exit: -0.27 16.9%; -0.618 9.0%; -1.0 5.6%
- news in hold: N 21; mean +0.072R; median -1.095R; SD 2.163R; win 28.6%; mean without best -0.206R; max drawdown 10.7R; 97.47% lower -0.768R; 90% upper +0.673R
- no news in hold: N 157; mean -0.071R; median -1.086R; SD 2.206R; win 19.1%; mean without best -0.122R; max drawdown 26.8R; 97.47% lower -0.403R; 90% upper +0.157R
- with 13-week direction: N 88; mean -0.082R; median -1.085R; SD 2.135R; win 20.5%; mean without best -0.151R; max drawdown 23.9R; 97.47% lower -0.507R; 90% upper +0.212R
- against 13-week direction: N 88; mean -0.002R; median -1.088R; SD 2.285R; win 20.5%; mean without best -0.092R; max drawdown 23.3R; 97.47% lower -0.450R; 90% upper +0.314R
- entries 3-9 PM PT: N 21; mean -0.389R; median -1.074R; SD 1.738R; win 14.3%; mean without best -0.617R; max drawdown 11.5R; 97.47% lower -1.076R; 90% upper +0.088R
- entries 9 PM-3 AM PT: N 27; mean +0.113R; median -1.087R; SD 2.365R; win 22.2%; mean without best -0.110R; max drawdown 9.9R; 97.47% lower -0.694R; 90% upper +0.703R
- entries 3-9 AM PT: N 93; mean +0.247R; median -1.084R; SD 2.464R; win 25.8%; mean without best +0.164R; max drawdown 17.8R; 97.47% lower -0.230R; 90% upper +0.583R
- entries 9 AM-3 PM PT: N 37; mean -0.741R; median -1.103R; SD 1.293R; win 8.1%; mean without best -0.871R; max drawdown 29.2R; 97.47% lower -1.117R; 90% upper -0.477R
- hours from order to entry: median 42; reward:risk at entry median 4.13; exits stop 141, stop_gap 1, target 30, time 6

### Cell D

Counts: below_1to3 1121; breaks 2266; cancel_tp 380; cancel_window 203; end_of_data 1; entered 111; entered_long 53; entered_short 58; killed_origin 277; no_atr 15; orders 2093; skip_slot 158

- TP1 (-0.27), all trades: N 111; mean -0.217R; median -1.165R; SD 2.221R; win 19.8%; mean without best -0.298R; max drawdown 36.9R; 97.47% lower -0.608R; 90% upper +0.057R
- TP1 hit: 12 of 111
- Control (random entry, same month, side and distances): N 111; mean -0.028R; trade minus control mean -0.189R; 90% lower bound -0.564R
- **VERDICT D-TP1: INCONCLUSIVE (placeholder costs; no venue (J5))**

Side results (never change a verdict):
- long: N 53; mean -0.729R; median -1.176R; SD 1.321R; win 13.2%; mean without best -0.835R; max drawdown 38.6R; 97.47% lower -1.044R; 90% upper -0.493R; control mean +0.176R
- short: N 58; mean +0.251R; median -1.139R; SD 2.731R; win 25.9%; mean without best +0.103R; max drawdown 12.9R; 97.47% lower -0.405R; 90% upper +0.722R; control mean -0.214R
- TP2 (-0.618) stretch exit, same entries: N 111; mean -0.236R; median -1.166R; SD 2.416R; win 18.0%; mean without best -0.338R; max drawdown 39.3R; 97.47% lower -0.649R; 90% upper +0.063R
- spread $1.00: N 111; mean -0.405R; median -1.329R; SD 2.240R; win 19.8%; mean without best -0.486R; max drawdown 48.0R; 97.47% lower -0.800R; 90% upper -0.129R
- spread 0.012% of price: N 111; mean -0.081R; median -1.041R; SD 2.206R; win 19.8%; mean without best -0.162R; max drawdown 30.8R; 97.47% lower -0.470R; 90% upper +0.192R
- literal bid/ask triggers (own entries): N 71; mean +0.021R; median -1.000R; SD 2.277R; win 21.1%; mean without best -0.089R; max drawdown 26.3R; 97.47% lower -0.471R; 90% upper +0.371R
- Ran beyond B before the stop or time exit: -0.27 10.8%; -0.618 5.4%; -1.0 2.7%
- news in hold: N 6; mean -1.227R; median -1.220R; SD 0.104R; win 0.0%; mean without best -1.257R; max drawdown 7.4R
- no news in hold: N 105; mean -0.159R; median -1.163R; SD 2.270R; win 21.0%; mean without best -0.244R; max drawdown 34.5R; 97.47% lower -0.567R; 90% upper +0.131R
- with 13-week direction: N 48; mean -0.559R; median -1.170R; SD 1.717R; win 14.6%; mean without best -0.731R; max drawdown 26.9R; 97.47% lower -0.981R; 90% upper -0.233R
- against 13-week direction: N 60; mean +0.105R; median -1.164R; SD 2.569R; win 25.0%; mean without best -0.041R; max drawdown 17.9R; 97.47% lower -0.499R; 90% upper +0.547R
- entries 3-9 PM PT: N 16; mean -0.904R; median -1.186R; SD 1.214R; win 6.2%; mean without best -1.207R; max drawdown 14.5R
- entries 9 PM-3 AM PT: N 19; mean -0.307R; median -1.176R; SD 2.685R; win 10.5%; mean without best -0.807R; max drawdown 13.4R
- entries 3-9 AM PT: N 49; mean -0.019R; median -1.169R; SD 2.480R; win 22.4%; mean without best -0.177R; max drawdown 12.9R; 97.47% lower -0.648R; 90% upper +0.440R
- entries 9 AM-3 PM PT: N 27; mean -0.105R; median -1.104R; SD 1.812R; win 29.6%; mean without best -0.284R; max drawdown 9.1R; 97.47% lower -0.721R; 90% upper +0.348R
- hours from order to entry: median 5; reward:risk at entry median 3.87; exits stop 86, target 12, time 13

## USED (learning only, no verdict)

### Cell S

Counts: breaks 520; cancel_tp 54; cancel_window 50; entered 133; entered_long 73; entered_short 60; gap_through_stop 2; killed_stop_line 144; no_atr 4; orders 383; skip_slot 133

- TP1 (-0.27), all trades: N 133; mean +0.041R; median -1.068R; SD 2.213R; win 24.1%; mean without best -0.013R; max drawdown 25.9R; 97.47% lower -0.329R; 90% upper +0.286R
- TP1 hit: 25 of 133
- Control (random entry, same month, side and distances): N 133; mean +0.266R; trade minus control mean -0.226R; 90% lower bound -0.597R

Side results (never change a verdict):
- long: N 73; mean +0.143R; median -1.067R; SD 2.275R; win 24.7%; mean without best +0.063R; max drawdown 19.7R; 97.47% lower -0.352R; 90% upper +0.484R; control mean +0.310R
- short: N 60; mean -0.084R; median -1.070R; SD 2.148R; win 23.3%; mean without best -0.207R; max drawdown 21.2R; 97.47% lower -0.593R; 90% upper +0.274R; control mean +0.214R
- TP2 (-0.618) stretch exit, same entries: N 133; mean +0.120R; median -1.071R; SD 2.759R; win 20.3%; mean without best +0.040R; max drawdown 25.9R; 97.47% lower -0.337R; 90% upper +0.428R
- spread $1.00: N 133; mean -0.020R; median -1.133R; SD 2.215R; win 24.1%; mean without best -0.074R; max drawdown 27.4R; 97.47% lower -0.390R; 90% upper +0.225R
- spread 0.012% of price: N 133; mean +0.071R; median -1.036R; SD 2.212R; win 24.1%; mean without best +0.017R; max drawdown 25.0R; 97.47% lower -0.299R; 90% upper +0.316R
- literal bid/ask triggers (own entries): N 130; mean -0.102R; median -1.000R; SD 2.075R; win 19.2%; mean without best -0.159R; max drawdown 25.2R; 97.47% lower -0.442R; 90% upper +0.131R
- Ran beyond B before the stop or time exit: -0.27 18.8%; -0.618 13.5%; -1.0 6.0%
- news in hold: N 0
- no news in hold: N 133; mean +0.041R; median -1.068R; SD 2.213R; win 24.1%; mean without best -0.013R; max drawdown 25.9R; 97.47% lower -0.329R; 90% upper +0.286R
- with 13-week direction: N 67; mean +0.198R; median -1.067R; SD 2.385R; win 23.9%; mean without best +0.093R; max drawdown 12.0R; 97.47% lower -0.336R; 90% upper +0.573R
- against 13-week direction: N 60; mean -0.142R; median -1.069R; SD 2.058R; win 23.3%; mean without best -0.245R; max drawdown 17.1R; 97.47% lower -0.630R; 90% upper +0.199R
- entries 3-9 PM PT: N 19; mean +1.254R; median -1.049R; SD 2.843R; win 42.1%; mean without best +1.042R; max drawdown 4.3R
- entries 9 PM-3 AM PT: N 20; mean -0.013R; median -1.066R; SD 2.040R; win 25.0%; mean without best -0.228R; max drawdown 6.5R; 97.47% lower -0.827R; 90% upper +0.568R
- entries 3-9 AM PT: N 67; mean -0.233R; median -1.070R; SD 2.122R; win 17.9%; mean without best -0.345R; max drawdown 21.4R; 97.47% lower -0.708R; 90% upper +0.097R
- entries 9 AM-3 PM PT: N 27; mean -0.094R; median -1.075R; SD 1.872R; win 25.9%; mean without best -0.299R; max drawdown 9.4R; 97.47% lower -0.722R; 90% upper +0.365R
- hours from order to entry: median 29; reward:risk at entry median 3.97; exits stop 100, stop_gap 1, target 25, time 7

### Cell D

Counts: below_1to3 707; breaks 1461; cancel_tp 218; cancel_window 160; entered 104; entered_long 35; entered_short 69; killed_origin 164; no_atr 14; orders 1355; skip_slot 92; stop_too_wide 2

- TP1 (-0.27), all trades: N 104; mean -0.400R; median -1.101R; SD 1.760R; win 17.3%; mean without best -0.463R; max drawdown 43.7R; 97.47% lower -0.716R; 90% upper -0.177R
- TP1 hit: 9 of 104
- Control (random entry, same month, side and distances): N 104; mean -0.111R; trade minus control mean -0.289R; 90% lower bound -0.639R

Side results (never change a verdict):
- long: N 35; mean -0.274R; median -1.122R; SD 1.994R; win 17.1%; mean without best -0.463R; max drawdown 21.1R; 97.47% lower -0.881R; 90% upper +0.166R; control mean +0.266R
- short: N 69; mean -0.463R; median -1.100R; SD 1.640R; win 17.4%; mean without best -0.560R; max drawdown 32.0R; 97.47% lower -0.818R; 90% upper -0.203R; control mean -0.302R
- TP2 (-0.618) stretch exit, same entries: N 104; mean -0.551R; median -1.114R; SD 1.659R; win 14.4%; mean without best -0.639R; max drawdown 59.5R; 97.47% lower -0.842R; 90% upper -0.342R
- spread $1.00: N 104; mean -0.514R; median -1.203R; SD 1.765R; win 17.3%; mean without best -0.577R; max drawdown 55.5R; 97.47% lower -0.832R; 90% upper -0.290R
- spread 0.012% of price: N 104; mean -0.350R; median -1.064R; SD 1.758R; win 17.3%; mean without best -0.414R; max drawdown 38.5R; 97.47% lower -0.665R; 90% upper -0.128R
- literal bid/ask triggers (own entries): N 75; mean -0.424R; median -1.000R; SD 1.523R; win 16.0%; mean without best -0.508R; max drawdown 33.9R; 97.47% lower -0.739R; 90% upper -0.194R
- Ran beyond B before the stop or time exit: -0.27 8.7%; -0.618 2.9%; -1.0 1.9%
- news in hold: N 0
- no news in hold: N 104; mean -0.400R; median -1.101R; SD 1.760R; win 17.3%; mean without best -0.463R; max drawdown 43.7R; 97.47% lower -0.716R; 90% upper -0.177R
- with 13-week direction: N 33; mean -0.289R; median -1.122R; SD 1.955R; win 18.2%; mean without best -0.491R; max drawdown 16.8R; 97.47% lower -0.888R; 90% upper +0.152R
- against 13-week direction: N 66; mean -0.395R; median -1.092R; SD 1.724R; win 18.2%; mean without best -0.495R; max drawdown 28.2R; 97.47% lower -0.778R; 90% upper -0.118R
- entries 3-9 PM PT: N 11; mean -1.153R; median -1.170R; SD 0.068R; win 0.0%; mean without best -1.164R; max drawdown 12.7R
- entries 9 PM-3 AM PT: N 32; mean -0.271R; median -1.094R; SD 1.731R; win 25.0%; mean without best -0.443R; max drawdown 12.7R; 97.47% lower -0.802R; 90% upper +0.134R
- entries 3-9 AM PT: N 31; mean +0.092R; median -1.091R; SD 2.358R; win 22.6%; mean without best -0.110R; max drawdown 12.4R; 97.47% lower -0.681R; 90% upper +0.640R
- entries 9 AM-3 PM PT: N 30; mean -0.769R; median -1.116R; SD 1.186R; win 10.0%; mean without best -0.951R; max drawdown 23.1R; 97.47% lower -1.107R; 90% upper -0.478R
- hours from order to entry: median 4; reward:risk at entry median 3.98; exits stop 84, target 9, time 11

```


## 2026-12-06 — GPF-1 DRAFT: gold pullback into the Fibonacci with a 15-minute entry; 2006–2013 15-minute data fetched; counts (no outcome)

Spec `docs/specs/gold_pullback_fib_spec.md` (DRAFT, not frozen), from the owner's 25 Nov–3 Dec 2026 chart and rulings G1–G5 (signals A and C; Fibonacci from the bottom of the move; stop 0.05 ATR under 50%; target 0.02 ATR before −0.27; wait and hold 30 four-hour bars / 120 hours). The queued pullback-into-fib entry after R52. Free zone; nothing graded.

- **Fetch (prerequisite P1):** `studies/gold_m15_study_data.py`, 407 guarded requests through `history_study_gate_s3.guard`: XAU_USD M15 mid, 189,943 bars, 2006-03-20 00:15Z → 2013-12-30 21:45Z, sha256 `0af8f2e7e0b68695168ce7e617c15dfecdeddf80e6cc29e8c8076c605f13bb59`, in `~/intel_study_archives/gold_m15_study/`. Run via `reality_run.py`; project UNCHANGED by hash.
- **Verify against the archive STUDY H1: PASS.** Fully covered hours 46,220 of 47,989 (96.31%; every hour has at least one bar); within $0.05: 99.849%; 70 larger, almost all Sunday-open hours (largest $10.15, 2008-12-28 23:00Z). Positive control: a $1 plant on one hour's high in a copy raised the count to 71.
- **Positive control on the owner's example** (live OANDA candles Oct–Dec 2026, forward data, grades nothing): the runner finds A 3,426.805, B 3,704.49, Z 3,598.41, stop 3,560.11, target 3,777.25. L entered Mon 30 Nov at 3,598.41 (target, +4.59R); A passed its first signal on 1:3 (2.82) and entered Tue 1 Dec 8:00 PM PT at 3,587.78 (target, +6.76R); C passed all 9 signals on 1:3.
- **Counts** (no R): STUDY 737 setups, 590 reached 38.2%; entries lower/upper: L 198/561, **A 63/203, C 38/118**. USED: A 49/161, C 23/76. C passed 887 signals on 1:3 in STUDY. Smallest detectable edge (α 0.0253, 80%, SD 1.5–2.2R): A +0.29–0.78R, C +0.39–1.00R; +0.15R undetectable in either.
- **Tests:** `tests/test_gold_pullback_fib.py` 41 passed. **Mutants:** `studies/gold_pullback_fib_mutants.py` 36 of 36 caught; G10, G23, G32, G33, G35 first survived and each got a test (crafted paths for the touch-bar spike and the 30-bar signal window).

**Suite (2026-12-06, branch feat/gold-pullback-fib):** 1684 passed, 10 skipped, 3 deselected, 16 xfailed.

PENDING: independent code review; owner sign-off to freeze; the one run.


## 2026-12-06 — GPF-1 independent review: two rule amendments before any outcome; counts re-run

An independent reviewer (code and both specs only; no real outcome read, no R computed) found no look-ahead and no clear spec violation, and four count-changing ambiguities. Applied to the DRAFT spec and runner, each with a test and a named mutant:

- **Too-wide signals are passed, not setup-ending** (a later signal can still be taken; G37). Before: the first signal with risk over 1.5 ATR ended the setup.
- **C: a swing high closed above between its confirmation and the touch is spent** (G38). Before: in a fast pullback C could fire on the touch bar off an old swing the rally had already exceeded.
- Kept as coded, wording fixed in the spec: 1:3 uses the floored stop; the time exit counts from the hour holding the entry bar (FRT-1 S's convention; at most 1 hour on 120). Edge cases recorded in spec §8.
- **Counts re-run** (reality_run, project UNCHANGED, stderr empty): A unchanged (STUDY 63 / 203, USED 49 / 161); C STUDY 37 / 116 (was 38 / 118), USED 21 / 69 (was 23 / 76). C smallest detectable edge +0.69–1.01R / +0.39–0.57R.
- The owner's December example re-run on the amended rules: unchanged (L +4.59R, A +6.76R, C 9 signals passed on 1:3; forward data, grades nothing).
- Tests 44 passed; mutants 38 of 38 caught.

**Suite (2026-12-06, branch feat/gold-pullback-fib):** 1687 passed, 10 skipped, 3 deselected, 16 xfailed.

PENDING: owner sign-off to freeze; the one run.


## 2026-12-07 — GPF-1 RESULT (R53): gold pullback into the Fibonacci with a 15-minute entry — A and C INCONCLUSIVE; the 15-minute signal added nothing over a resting order

One run, Mon 7 Dec 2026 12:13 AM PT, on the frozen spec (`docs/specs/gold_pullback_fib_spec.md`, sha256 `9f71ed77d2588885b3e99534f614bcedd99b896045dfabecf31f854717d74a44`, freeze commit 4eb5c38, owner sign-off "freeze and run" 12:10 AM PT). Via `scripts/reality_run.py --no-env --code <worktree>`: exit 0, stderr empty, live project UNCHANGED by hash. The runner refuses a second run (report exists).

- **A (verdict): INCONCLUSIVE.** N 127; mean −0.113R; median −1.080R; win 21.3%; without best −0.194R; 97.47% lower −0.457R; 90% upper +0.127R. Control +0.298R; trade − control −0.411R (90% lower −0.760R): worse than random same-direction entries.
- **C (verdict): INCONCLUSIVE.** N 64; mean −0.104R; median −1.063R; 90% upper +0.204R. Control −0.244R; trade − control +0.140R (90% lower −0.241R).
- **L (reference, no verdict):** N 350; mean +0.013R; upper +0.157R; control −0.128R; trade − control +0.140R (lower −0.056R).
- **The owner's question, same setups:** A − L −0.004R (90% interval −0.115 to +0.137, 126 setups); C − L −0.003R (−0.102 to +0.098, 64). USED: +0.001R and −0.072R. Waiting for the 15-minute signal changed nothing measurable.
- **Not a finding:** "news in hold" (+1.3 to +1.6R) conditions on the trade surviving to the release, so it is biased toward winners; recorded as such in the playbook, UNTESTED as a rule.
- Recorded: R53 in `foundation/research_findings.md`; `foundation/gold_playbook.md`, the trading-foundation skill source (count 53), `foundation/README.md` (stale 51 → 53) and `docs/capability_inventory.md` updated.

Verbatim output (`studies/gold_pullback_fib_result.md`):

```
# GPF-1 result (run Mon 07 Dec 2026 12:13 AM PT)

Spec sha256 9f71ed77d2588885b3e99534f614bcedd99b896045dfabecf31f854717d74a44. Costs: spread $0.50 round trip; financing longs Fed target + 2.5%, shorts 2.5%. placeholder costs; no venue (J5).

## STUDY (verdict data)

### Cell L (reference, no verdict)

Counts: below_1to3 15; entered 351; entered_long 174; entered_short 177; no_atr_or_A_or_data 4; open_at_end 1; pre_cancel_tp 22; pre_cancel_window 68; setups 737; skip_slot 277; touch 366; watched 456

- Target (-0.27), all trades: N 350; mean +0.013R; median -1.081R; SD 2.145R; win 22.3%; mean without best -0.002R; max drawdown 37.8R; 97.47% lower -0.208R; 90% upper +0.157R
- Target hit: 62 of 350
- Control (random entry, same month, side and distances): N 350; mean -0.128R; trade minus control mean +0.140R; 90% lower bound -0.056R

Side results (never change a verdict):
- long: N 174; mean +0.193R; median -1.076R; SD 2.252R; win 25.9%; mean without best +0.166R; max drawdown 13.0R; 97.47% lower -0.134R; 90% upper +0.410R; control mean -0.283R
- short: N 176; mean -0.166R; median -1.089R; SD 2.024R; win 18.8%; mean without best -0.195R; max drawdown 40.4R; 97.47% lower -0.453R; 90% upper +0.031R; control mean +0.027R
- stretch (-0.618) exit, same entries: N 350; mean +0.039R; median -1.082R; SD 2.437R; win 20.6%; mean without best +0.018R; max drawdown 35.4R; 97.47% lower -0.210R; 90% upper +0.205R
- spread $1.00: N 350; mean -0.081R; median -1.154R; SD 2.152R; win 22.3%; mean without best -0.096R; max drawdown 57.2R; 97.47% lower -0.302R; 90% upper +0.064R
- spread 0.012% of price: N 350; mean +0.082R; median -1.025R; SD 2.139R; win 22.3%; mean without best +0.068R; max drawdown 32.5R; 97.47% lower -0.138R; 90% upper +0.227R
- news in hold: N 55; mean +1.332R; median +0.654R; SD 2.583R; win 50.9%; mean without best +1.265R; max drawdown 5.6R; 97.47% lower +0.653R; 90% upper +1.773R
- no news in hold: N 295; mean -0.233R; median -1.089R; SD 1.962R; win 16.9%; mean without best -0.251R; max drawdown 77.1R; 97.47% lower -0.451R; 90% upper -0.088R
- with 13-week direction: N 183; mean +0.085R; median -1.077R; SD 2.167R; win 24.0%; mean without best +0.058R; max drawdown 23.5R; 97.47% lower -0.219R; 90% upper +0.291R
- against 13-week direction: N 159; mean -0.028R; median -1.089R; SD 2.163R; win 20.8%; mean without best -0.058R; max drawdown 26.6R; 97.47% lower -0.351R; 90% upper +0.194R
- entries 3-9 PM PT: N 32; mean +0.136R; median -1.070R; SD 2.337R; win 21.9%; mean without best -0.018R; max drawdown 18.2R; 97.47% lower -0.579R; 90% upper +0.664R
- entries 9 PM-3 AM PT: N 54; mean -0.182R; median -1.080R; SD 1.952R; win 18.5%; mean without best -0.276R; max drawdown 18.9R; 97.47% lower -0.669R; 90% upper +0.169R
- entries 3-9 AM PT: N 194; mean +0.086R; median -1.082R; SD 2.192R; win 24.2%; mean without best +0.061R; max drawdown 24.7R; 97.47% lower -0.217R; 90% upper +0.290R
- entries 9 AM-3 PM PT: N 70; mean -0.098R; median -1.094R; SD 2.092R; win 20.0%; mean without best -0.168R; max drawdown 22.4R; 97.47% lower -0.557R; 90% upper +0.220R
- hours from touch to entry: median 0.0; reward:risk at entry median 4.07; exits stop 267, stop_gap 2, target 62, time 19

### Cell A

Counts: cancel_tp 50; cancel_window 5; entered 128; entered_long 45; entered_short 83; killed_stop_line 183; no_atr_or_A_or_data 4; open_at_end 1; pre_cancel_tp 22; pre_cancel_window 68; setups 737; signal_passed_1to3 160; signal_passed_too_wide 1; skip_slot 277; touch 366; watched 456

- Target (-0.27), all trades: N 127; mean -0.113R; median -1.080R; SD 2.102R; win 21.3%; mean without best -0.194R; max drawdown 36.2R; 97.47% lower -0.457R; 90% upper +0.127R
- Target hit: 19 of 127
- Control (random entry, same month, side and distances): N 127; mean +0.298R; trade minus control mean -0.411R; 90% lower bound -0.760R
- **VERDICT A: INCONCLUSIVE (placeholder costs; no venue (J5))**

Side results (never change a verdict):
- long: N 45; mean +0.207R; median -1.065R; SD 2.133R; win 28.9%; mean without best +0.098R; max drawdown 9.0R; 97.47% lower -0.386R; 90% upper +0.612R; control mean +0.395R
- short: N 82; mean -0.288R; median -1.094R; SD 2.077R; win 17.1%; mean without best -0.416R; max drawdown 45.1R; 97.47% lower -0.698R; 90% upper +0.012R; control mean +0.244R
- stretch (-0.618) exit, same entries: N 127; mean -0.166R; median -1.080R; SD 2.165R; win 21.3%; mean without best -0.259R; max drawdown 48.6R; 97.47% lower -0.518R; 90% upper +0.082R
- spread $1.00: N 127; mean -0.205R; median -1.146R; SD 2.116R; win 21.3%; mean without best -0.286R; max drawdown 44.4R; 97.47% lower -0.553R; 90% upper +0.036R
- spread 0.012% of price: N 127; mean -0.046R; median -1.026R; SD 2.092R; win 21.3%; mean without best -0.127R; max drawdown 31.8R; 97.47% lower -0.388R; 90% upper +0.193R
- news in hold: N 23; mean +1.640R; median +0.589R; SD 3.024R; win 56.5%; mean without best +1.256R; max drawdown 4.8R; 97.47% lower +0.487R; 90% upper +2.426R
- no news in hold: N 104; mean -0.500R; median -1.089R; SD 1.617R; win 13.5%; mean without best -0.555R; max drawdown 57.1R; 97.47% lower -0.792R; 90% upper -0.294R
- with 13-week direction: N 58; mean +0.368R; median -1.067R; SD 2.487R; win 31.0%; mean without best +0.198R; max drawdown 15.9R; 97.47% lower -0.224R; 90% upper +0.788R
- against 13-week direction: N 67; mean -0.532R; median -1.089R; SD 1.637R; win 11.9%; mean without best -0.618R; max drawdown 35.6R; 97.47% lower -0.885R; 90% upper -0.274R
- entries 3-9 PM PT: N 25; mean +0.183R; median -1.095R; SD 2.874R; win 20.0%; mean without best -0.230R; max drawdown 10.3R; 97.47% lower -0.771R; 90% upper +0.913R
- entries 9 PM-3 AM PT: N 44; mean -0.167R; median -1.072R; SD 1.928R; win 20.5%; mean without best -0.291R; max drawdown 19.3R; 97.47% lower -0.690R; 90% upper +0.211R
- entries 3-9 AM PT: N 39; mean +0.014R; median -1.065R; SD 1.982R; win 28.2%; mean without best -0.118R; max drawdown 13.1R; 97.47% lower -0.560R; 90% upper +0.424R
- entries 9 AM-3 PM PT: N 19; mean -0.636R; median -1.113R; SD 1.515R; win 10.5%; mean without best -0.934R; max drawdown 12.1R
- hours from touch to entry: median 4.2; reward:risk at entry median 4.14; exits stop 98, target 19, time 10

### Cell C

Counts: cancel_tp 58; cancel_window 10; entered 65; entered_long 20; entered_short 45; killed_stop_line 234; no_atr_or_A_or_data 4; open_at_end 1; pre_cancel_tp 22; pre_cancel_window 68; setups 737; signal_passed_1to3 623; signal_passed_too_wide 94; skip_slot 276; touch 367; watched 457

- Target (-0.27), all trades: N 64; mean -0.104R; median -1.063R; SD 1.934R; win 23.4%; mean without best -0.207R; max drawdown 22.0R; 97.47% lower -0.547R; 90% upper +0.204R
- Target hit: 10 of 64
- Control (random entry, same month, side and distances): N 64; mean -0.244R; trade minus control mean +0.140R; 90% lower bound -0.241R
- **VERDICT C: INCONCLUSIVE (placeholder costs; no venue (J5))**

Side results (never change a verdict):
- long: N 20; mean -0.334R; median -1.058R; SD 1.597R; win 20.0%; mean without best -0.557R; max drawdown 9.9R; 97.47% lower -0.942R; 90% upper +0.141R; control mean +0.171R
- short: N 44; mean -0.000R; median -1.069R; SD 2.078R; win 25.0%; mean without best -0.149R; max drawdown 18.6R; 97.47% lower -0.578R; 90% upper +0.404R; control mean -0.433R
- stretch (-0.618) exit, same entries: N 64; mean -0.236R; median -1.063R; SD 1.794R; win 23.4%; mean without best -0.352R; max drawdown 28.8R; 97.47% lower -0.636R; 90% upper +0.055R
- spread $1.00: N 64; mean -0.169R; median -1.117R; SD 1.942R; win 23.4%; mean without best -0.272R; max drawdown 25.2R; 97.47% lower -0.613R; 90% upper +0.141R
- spread 0.012% of price: N 64; mean -0.058R; median -1.021R; SD 1.929R; win 23.4%; mean without best -0.161R; max drawdown 19.9R; 97.47% lower -0.499R; 90% upper +0.250R
- news in hold: N 13; mean +1.544R; median +1.414R; SD 2.311R; win 61.5%; mean without best +1.285R; max drawdown 2.9R
- no news in hold: N 51; mean -0.525R; median -1.067R; SD 1.596R; win 13.7%; mean without best -0.663R; max drawdown 36.4R; 97.47% lower -0.908R; 90% upper -0.234R
- with 13-week direction: N 31; mean +0.067R; median -1.060R; SD 1.993R; win 25.8%; mean without best -0.082R; max drawdown 14.4R; 97.47% lower -0.578R; 90% upper +0.525R
- against 13-week direction: N 32; mean -0.299R; median -1.069R; SD 1.915R; win 18.8%; mean without best -0.515R; max drawdown 21.0R; 97.47% lower -0.878R; 90% upper +0.143R
- entries 3-9 PM PT: N 15; mean -0.556R; median -1.075R; SD 1.295R; win 13.3%; mean without best -0.837R; max drawdown 10.5R
- entries 9 PM-3 AM PT: N 21; mean -0.006R; median -1.064R; SD 2.330R; win 19.0%; mean without best -0.326R; max drawdown 14.2R; 97.47% lower -0.866R; 90% upper +0.653R
- entries 3-9 AM PT: N 17; mean -0.622R; median -1.062R; SD 1.203R; win 17.6%; mean without best -0.887R; max drawdown 10.6R
- entries 9 AM-3 PM PT: N 11; mean +1.123R; median +0.799R; SD 2.369R; win 54.5%; mean without best +0.770R; max drawdown 2.3R
- hours from touch to entry: median 11.6; reward:risk at entry median 3.65; exits stop 48, target 10, time 6

### Does waiting for the 15-minute signal pay? (same setups)
- A minus L: 126 shared setups; mean -0.004R; 90% interval -0.115 to +0.137R
- C minus L: 64 shared setups; mean -0.003R; 90% interval -0.102 to +0.098R

### The precise stop (pullback low - 0.05 ATR), own slots
- A precise: N 167; mean -0.095R; median -1.107R; SD 2.508R; win 17.4%; mean without best -0.171R; max drawdown 61.7R; 97.47% lower -0.456R; 90% upper +0.153R
- C precise: N 99; mean +0.081R; median -1.075R; SD 2.219R; win 24.2%; mean without best +0.004R; max drawdown 25.5R; 97.47% lower -0.338R; 90% upper +0.368R

## USED (learning only, no verdict)

### Cell L (reference, no verdict)

Counts: below_1to3 3; entered 275; entered_long 142; entered_short 133; no_atr_or_A_or_data 4; pre_cancel_tp 15; pre_cancel_window 41; setups 520; skip_slot 182; touch 278; watched 334

- Target (-0.27), all trades: N 275; mean -0.039R; median -1.068R; SD 2.096R; win 20.4%; mean without best -0.057R; max drawdown 59.8R; 97.47% lower -0.274R; 90% upper +0.124R
- Target hit: 49 of 275
- Control (random entry, same month, side and distances): N 275; mean +0.056R; trade minus control mean -0.095R; 90% lower bound -0.318R

Side results (never change a verdict):
- long: N 142; mean +0.166R; median -1.066R; SD 2.249R; win 24.6%; mean without best +0.133R; max drawdown 31.0R; 97.47% lower -0.196R; 90% upper +0.410R; control mean +0.073R
- short: N 133; mean -0.257R; median -1.071R; SD 1.904R; win 15.8%; mean without best -0.296R; max drawdown 45.6R; 97.47% lower -0.568R; 90% upper -0.049R; control mean +0.038R
- stretch (-0.618) exit, same entries: N 275; mean +0.070R; median -1.071R; SD 2.576R; win 18.2%; mean without best +0.044R; max drawdown 51.5R; 97.47% lower -0.222R; 90% upper +0.271R
- spread $1.00: N 275; mean -0.103R; median -1.125R; SD 2.096R; win 20.4%; mean without best -0.121R; max drawdown 68.4R; 97.47% lower -0.338R; 90% upper +0.060R
- spread 0.012% of price: N 275; mean -0.007R; median -1.035R; SD 2.096R; win 20.4%; mean without best -0.025R; max drawdown 55.0R; 97.47% lower -0.243R; 90% upper +0.155R
- news in hold: N 0
- no news in hold: N 275; mean -0.039R; median -1.068R; SD 2.096R; win 20.4%; mean without best -0.057R; max drawdown 59.8R; 97.47% lower -0.274R; 90% upper +0.124R
- with 13-week direction: N 141; mean +0.035R; median -1.068R; SD 2.184R; win 21.3%; mean without best +0.001R; max drawdown 49.6R; 97.47% lower -0.313R; 90% upper +0.273R
- against 13-week direction: N 124; mean -0.144R; median -1.069R; SD 1.992R; win 18.5%; mean without best -0.185R; max drawdown 27.5R; 97.47% lower -0.480R; 90% upper +0.087R
- entries 3-9 PM PT: N 33; mean +0.153R; median -1.045R; SD 2.163R; win 24.2%; mean without best +0.019R; max drawdown 5.2R; 97.47% lower -0.524R; 90% upper +0.637R
- entries 9 PM-3 AM PT: N 58; mean +0.212R; median -1.056R; SD 2.284R; win 24.1%; mean without best +0.130R; max drawdown 12.0R; 97.47% lower -0.341R; 90% upper +0.595R
- entries 3-9 AM PT: N 151; mean -0.260R; median -1.072R; SD 1.933R; win 15.9%; mean without best -0.293R; max drawdown 49.3R; 97.47% lower -0.551R; 90% upper -0.057R
- entries 9 AM-3 PM PT: N 33; mean +0.340R; median -1.084R; SD 2.367R; win 30.3%; mean without best +0.202R; max drawdown 10.5R; 97.47% lower -0.408R; 90% upper +0.866R
- hours from touch to entry: median 0.0; reward:risk at entry median 4.14; exits stop 215, stop_gap 4, target 48, target_gap 1, time 7

### Cell A

Counts: cancel_tp 34; cancel_window 3; entered 105; entered_long 47; entered_short 58; killed_stop_line 136; no_atr_or_A_or_data 4; pre_cancel_tp 15; pre_cancel_window 41; setups 520; signal_passed_1to3 116; signal_passed_too_wide 1; skip_slot 182; touch 278; watched 334

- Target (-0.27), all trades: N 105; mean -0.170R; median -1.057R; SD 2.068R; win 18.1%; mean without best -0.239R; max drawdown 38.9R; 97.47% lower -0.545R; 90% upper +0.085R
- Target hit: 16 of 105
- Control (random entry, same month, side and distances): N 105; mean -0.318R; trade minus control mean +0.148R; 90% lower bound -0.171R

Side results (never change a verdict):
- long: N 47; mean +0.140R; median -1.048R; SD 2.299R; win 25.5%; mean without best -0.008R; max drawdown 13.8R; 97.47% lower -0.475R; 90% upper +0.571R; control mean -0.298R
- short: N 58; mean -0.422R; median -1.067R; SD 1.842R; win 12.1%; mean without best -0.540R; max drawdown 31.3R; 97.47% lower -0.847R; 90% upper -0.108R; control mean -0.335R
- stretch (-0.618) exit, same entries: N 105; mean -0.012R; median -1.057R; SD 2.673R; win 17.1%; mean without best -0.115R; max drawdown 40.8R; 97.47% lower -0.493R; 90% upper +0.323R
- spread $1.00: N 105; mean -0.230R; median -1.100R; SD 2.075R; win 18.1%; mean without best -0.298R; max drawdown 42.7R; 97.47% lower -0.606R; 90% upper +0.027R
- spread 0.012% of price: N 105; mean -0.142R; median -1.036R; SD 2.064R; win 18.1%; mean without best -0.211R; max drawdown 36.8R; 97.47% lower -0.517R; 90% upper +0.113R
- news in hold: N 0
- no news in hold: N 105; mean -0.170R; median -1.057R; SD 2.068R; win 18.1%; mean without best -0.239R; max drawdown 38.9R; 97.47% lower -0.545R; 90% upper +0.085R
- with 13-week direction: N 40; mean +0.162R; median -1.060R; SD 2.516R; win 22.5%; mean without best -0.012R; max drawdown 18.0R; 97.47% lower -0.561R; 90% upper +0.680R
- against 13-week direction: N 65; mean -0.375R; median -1.047R; SD 1.726R; win 15.4%; mean without best -0.468R; max drawdown 27.9R; 97.47% lower -0.765R; 90% upper -0.097R
- entries 3-9 PM PT: N 22; mean -0.845R; median -1.074R; SD 0.841R; win 9.1%; mean without best -0.984R; max drawdown 18.6R; 97.47% lower -1.114R; 90% upper -0.597R
- entries 9 PM-3 AM PT: N 25; mean +0.182R; median -1.021R; SD 2.247R; win 24.0%; mean without best -0.017R; max drawdown 6.5R; 97.47% lower -0.644R; 90% upper +0.767R
- entries 3-9 AM PT: N 26; mean -0.377R; median -1.078R; SD 1.703R; win 15.4%; mean without best -0.549R; max drawdown 15.3R; 97.47% lower -0.924R; 90% upper +0.030R
- entries 9 AM-3 PM PT: N 32; mean +0.186R; median -1.080R; SD 2.652R; win 21.9%; mean without best -0.033R; max drawdown 13.6R; 97.47% lower -0.645R; 90% upper +0.790R
- hours from touch to entry: median 3.0; reward:risk at entry median 4.01; exits stop 84, stop_gap 2, target 16, time 3

### Cell C

Counts: cancel_tp 41; cancel_window 3; entered 47; entered_long 19; entered_short 28; killed_stop_line 187; no_atr_or_A_or_data 4; pre_cancel_tp 15; pre_cancel_window 41; setups 520; signal_passed_1to3 407; signal_passed_too_wide 50; skip_slot 182; touch 278; watched 334

- Target (-0.27), all trades: N 47; mean +0.064R; median -1.057R; SD 2.156R; win 25.5%; mean without best -0.057R; max drawdown 14.0R; 97.47% lower -0.510R; 90% upper +0.472R
- Target hit: 8 of 47
- Control (random entry, same month, side and distances): N 47; mean +0.506R; trade minus control mean -0.441R; 90% lower bound -0.995R

Side results (never change a verdict):
- long: N 19; mean +0.763R; median -1.023R; SD 2.513R; win 42.1%; mean without best +0.492R; max drawdown 5.5R; control mean +0.905R
- short: N 28; mean -0.410R; median -1.061R; SD 1.770R; win 14.3%; mean without best -0.629R; max drawdown 19.4R; 97.47% lower -0.993R; 90% upper +0.023R; control mean +0.234R
- stretch (-0.618) exit, same entries: N 47; mean +0.382R; median -1.057R; SD 2.891R; win 25.5%; mean without best +0.201R; max drawdown 11.9R; 97.47% lower -0.378R; 90% upper +0.932R
- spread $1.00: N 47; mean +0.009R; median -1.107R; SD 2.162R; win 25.5%; mean without best -0.113R; max drawdown 15.9R; 97.47% lower -0.566R; 90% upper +0.418R
- spread 0.012% of price: N 47; mean +0.092R; median -1.033R; SD 2.153R; win 25.5%; mean without best -0.029R; max drawdown 13.0R; 97.47% lower -0.482R; 90% upper +0.499R
- news in hold: N 0
- no news in hold: N 47; mean +0.064R; median -1.057R; SD 2.156R; win 25.5%; mean without best -0.057R; max drawdown 14.0R; 97.47% lower -0.510R; 90% upper +0.472R
- with 13-week direction: N 21; mean +0.666R; median -1.057R; SD 2.713R; win 33.3%; mean without best +0.417R; max drawdown 7.6R; 97.47% lower -0.426R; 90% upper +1.418R
- against 13-week direction: N 26; mean -0.422R; median -1.057R; SD 1.455R; win 19.2%; mean without best -0.589R; max drawdown 17.0R; 97.47% lower -0.899R; 90% upper -0.051R
- entries 3-9 PM PT: N 27; mean +0.197R; median -1.053R; SD 2.271R; win 29.6%; mean without best -0.012R; max drawdown 7.1R; 97.47% lower -0.580R; 90% upper +0.765R
- entries 9 PM-3 AM PT: N 10; mean -1.077R; median -1.071R; SD 0.027R; win 0.0%; mean without best -1.081R; max drawdown 10.8R
- entries 3-9 AM PT: N 6; mean -0.280R; median -1.041R; SD 1.896R; win 16.7%; mean without best -1.054R; max drawdown 5.3R
- entries 9 AM-3 PM PT: N 4; mean +2.535R; median +2.842R; SD 2.780R; win 75.0%; mean without best +1.546R; max drawdown 1.0R
- hours from touch to entry: median 11.0; reward:risk at entry median 3.72; exits stop 33, stop_gap 2, target 8, time 4

### Does waiting for the 15-minute signal pay? (same setups)
- A minus L: 105 shared setups; mean +0.001R; 90% interval -0.079 to +0.087R
- C minus L: 47 shared setups; mean -0.072R; 90% interval -0.193 to +0.047R

### The precise stop (pullback low - 0.05 ATR), own slots
- A precise: N 142; mean -0.284R; median -1.091R; SD 2.278R; win 13.4%; mean without best -0.362R; max drawdown 55.7R; 97.47% lower -0.639R; 90% upper -0.036R
- C precise: N 71; mean +0.112R; median -1.060R; SD 2.353R; win 22.5%; mean without best +0.011R; max drawdown 19.3R; 97.47% lower -0.407R; 90% upper +0.476R

```


## 2026-12-07 — GPF-2 DRAFT: which entry timeframe beats the waiting order (5-, 30-minute, 1-hour); 2006–2013 5- and 30-minute data fetched; counts (no outcome)

Spec `docs/specs/gold_pullback_tf_spec.md` (DRAFT), from the owner's "check each timeframe from 5 min to H1" after R53, rulings H1 (verdict: the signal must beat the waiting order on the same setups) and H2 (A and C on each: six cells, Šidák α 0.00851). GPF-1's runner imported unchanged; only its bar length switches. Free zone; nothing graded.

- **Fetch** (`studies/gold_subhourly_study_data.py`, guarded; files in `~/intel_study_archives/gold_subhourly_study/`): M30 96,493 bars, sha256 `359d1c6a1622482540f4c65338275a7a2a2e7f192e0b4eb22d50f8eb9c00dfc1`, 407 requests; M5 560,243 bars, sha256 `6270f137e750085205a01922229f5a5d63e26da45e8a57155059f0a108daa17b`, 948 requests. Both via reality_run, project UNCHANGED.
- **Verify against the archive STUDY H1: PASS.** M5 93.10% of hours fully covered, 99.877% within $0.05 (55 larger); M30 98.15%, 99.775% (106 larger); larger differences are Sunday opens. Positive control: a $1 plant per file raised each count by one.
- **Counts** (STUDY, signal entries lower / upper): 5-minute A 108/311, C 70/237; 15-minute (reference) A 63/203, C 37/116, identical to GPF-1; 30-minute A 37/131, C 20/68; 1-hour A 20/69, C 9/19 (cannot reach 20: INSUFFICIENT by count).
- **Tests** `tests/test_gold_pullback_tf.py` 15 passed; **mutants** 14 of 14 caught (T7, T8, T14 first survived).

**Suite (2026-12-07, branch feat/gold-pullback-fib):** 1702 passed, 10 skipped, 3 deselected, 16 xfailed.

PENDING: independent review; owner sign-off to freeze; the one run.

## 2026-12-07 — CORRECTION to the GPF-2 DRAFT entry above: 13 tests, not 15; the 15-minute reproduction test did not exist

The GPF-2 DRAFT entry, spec §8 and commit a77290a said `tests/test_gold_pullback_tf.py` had "15 passed". It had **13**. Spec §8 also listed "every timeframe switch reproduces GPF-1's 15-minute cells exactly" among the tests as done. **No such test existed.** The only evidence for that claim was the counts run, whose 15-minute row matched GPF-1. The independent review found the miscount. The counts, pins and verdict rules are not affected. The DRAFT entry stays as written; this entry corrects it.

## 2026-12-07 — GPF-2 independent review: fixes before any outcome; counts re-run unchanged

The reviewer read the runner against the spec. Nothing they found changes a pair count, a paired difference or a verdict rule. Fixes, all before any R was computed:

- **Bar-spacing check** in `load_all`. Each file's commonest gap between bars must equal its timeframe, or the run refuses. Before this, two files swapped by mistake would have run silently.
- **Bar length restored** (`try`/`finally`) after `counts` and `full`, including a failed run.
- **§7 exit split** now reported: both target / both stopped / both timed out / differ. The runner had dropped it.
- **Spec wording:**
  - `open_at_end` listed as an unpaired reason;
  - how missing bars behave;
  - D is not comparable across timeframes; each verdict is "this timeframe's signal against waiting on this timeframe".
- **Tests added:**
  - the 15-minute reproduction (switch to 5, 30 and 60 minutes and back: every 15-minute trade identical, with a control showing each switch changes the reading);
  - the bar length restored after a planted failure in counts and in full;
  - 1-hour and 5-minute cells end to end;
  - L on the signal's touch bar;
  - the file map key by key;
  - each timeframe refused alone when given another timeframe's file;
  - the split names;
  - verdict labels only on the six STUDY cells.
- **Now:** 20 functions, 22 cases, 22 passed.
- **Mutants:** `studies/gold_pullback_tf_mutants.py` **24 of 24 caught**. T15–T24 are new.
  - T16 (the 5-minute file skips the spacing check) first survived: the test swapped two files, so the other file's check caught it. The test now breaks one timeframe at a time.
- **Counts re-run** through `scripts/reality_run.py --no-env --code <worktree>`:
  - project files UNCHANGED by hash, stderr 0 bytes;
  - every STUDY and USED number identical to spec §5;
  - all eight real files pass the spacing check.

**Suite (2026-12-07, branch feat/gold-pullback-fib):** 1711 passed, 10 skipped, 3 deselected, 16 xfailed.

PENDING: owner sign-off to freeze; the one run.

## 2026-12-07 — GPF-2 RESULT (R54): which entry timeframe beats the waiting order — 5-minute A REFUTED; 5-minute C, 30-minute A and C, 1-hour A INCONCLUSIVE; 1-hour C INSUFFICIENT

One run, Mon 7 Dec 2026 1:09 AM PT, on the frozen spec (`docs/specs/gold_pullback_tf_spec.md`, sha256 `08f5ccf0541d93cbb16676720856a5fb594e7dd199e68c35e4ab7269ea5d33d6`, freeze commit 9787a09, owner sign-off "freeze and run" about 1:05 AM PT). Via `scripts/reality_run.py --no-env --code <worktree>`: exit 0, stderr 0 bytes, live project UNCHANGED by hash. The runner refuses a second run (report exists).

Verdicts on D = R(signal) − R(waiting order) on the same setup (Šidák six cells; 99.149% lower / 90% upper bound of mean D):

| Cell | Pairs | Mean D | Lower | Upper | Without largest | Verdict |
|---|---|---|---|---|---|---|
| 5-minute A | 187 | −0.039R | −0.157 | **+0.041** | −0.089 | **REFUTED** |
| 5-minute C | 141 | +0.008R | −0.113 | +0.079 | −0.025 | INCONCLUSIVE |
| 30-minute A | 76 | +0.038R | −0.120 | +0.139 | −0.013 | INCONCLUSIVE |
| 30-minute C | 40 | +0.066R | −0.235 | +0.252 | −0.034 | INCONCLUSIVE |
| 1-hour A | 39 | +0.032R | −0.204 | +0.165 | −0.016 | INCONCLUSIVE |
| 1-hour C | 12 | −0.118R | — | — | −0.285 | INSUFFICIENT |

- **No timeframe's signal beat the waiting order.** No lower bound is above zero. Without the largest D, all six means are negative.
- **The two trades are nearly the same trade.** In the five cells with 20 or more pairs, the signal and the waiting order exited the same way (both target, both stopped or both timed out) in 95.0–97.9% of pairs; in 1-hour C, 11 of 12. Waiting changed the price paid, not the outcome.
- **The 15-minute reference row reproduced R53 exactly:** A −0.004R (126 pairs), C −0.003R (64). This is the timeframe switch checked on real data.
- **The test was sharper than planned.** The SD of D was 0.64–0.92R, below the 1.0–1.5R used for planning in spec §6.
- **USED, 2021–2026 (learning only):**
  - 5-minute A −0.027R, C −0.037R;
  - 30-minute A −0.108R (90% upper −0.026R);
  - 1-hour A −0.220R (90% upper −0.072R).
  - The slower charts leaned toward the signal doing worse.
- **Recorded:**
  - R54 in `foundation/research_findings.md`;
  - `foundation/gold_playbook.md`;
  - the trading-foundation skill source (count 54; skill not rebuilt);
  - `foundation/README.md` (53 → 54);
  - `docs/capability_inventory.md`.

Verbatim output (`studies/gold_pullback_tf_result.md`):

```
# GPF-2 result (run Mon 07 Dec 2026 01:09 AM PT)

Spec sha256 08f5ccf0541d93cbb16676720856a5fb594e7dd199e68c35e4ab7269ea5d33d6. D = R(signal) - R(waiting order) on the same setup. Šidák family of six, lower bound 99.149%. placeholder costs; no venue (J5).

## STUDY (verdict data)

### M5
- **A**: N 187 pairs; mean D -0.039R; median -0.008R; SD 0.837R; mean without largest -0.089R; 99.149% lower -0.157R; 90% upper +0.041R
  - **VERDICT M5-A: REFUTED (placeholder costs; no venue (J5))**
  - signal on the pairs: N 187; mean +0.001R; median -1.083R; SD 2.197R; win 23.0%; mean without best -0.057R; max drawdown 45.4R; 97.47% lower -0.301R; 90% upper +0.205R
  - waiting order on the pairs: N 187; mean +0.041R; median -1.081R; SD 2.153R; win 23.0%; mean without best +0.010R; max drawdown 41.3R; 97.47% lower -0.258R; 90% upper +0.243R
  - signal, all its trades: N 190; mean +0.006R; median -1.083R; SD 2.199R; win 23.2%; mean without best -0.052R; max drawdown 45.4R; 97.47% lower -0.294R; 90% upper +0.212R; random control mean +0.041R
  - exits on the pairs: both target 30, both stopped 141, both timed out 12, differ 4
  - unpaired (waiting order did not enter or the data ended): {'below_1to3': 3}; D > 0: 83, D < 0: 104, D = 0: 0
- **C**: N 141 pairs; mean D +0.008R; median +0.007R; SD 0.660R; mean without largest -0.025R; 99.149% lower -0.113R; 90% upper +0.079R
  - **VERDICT M5-C: INCONCLUSIVE (placeholder costs; no venue (J5))**
  - signal on the pairs: N 141; mean -0.009R; median -1.074R; SD 2.134R; win 22.7%; mean without best -0.061R; max drawdown 32.8R; 97.47% lower -0.347R; 90% upper +0.225R
  - waiting order on the pairs: N 141; mean -0.018R; median -1.081R; SD 2.085R; win 22.7%; mean without best -0.053R; max drawdown 30.0R; 97.47% lower -0.349R; 90% upper +0.213R
  - signal, all its trades: N 143; mean +0.005R; median -1.074R; SD 2.144R; win 23.1%; mean without best -0.046R; max drawdown 34.4R; 97.47% lower -0.329R; 90% upper +0.235R; random control mean -0.282R
  - exits on the pairs: both target 20, both stopped 106, both timed out 8, differ 7
  - unpaired (waiting order did not enter or the data ended): {'below_1to3': 2}; D > 0: 85, D < 0: 56, D = 0: 0

### M15 (reference: R53's data, no verdict)
- **A**: N 126 pairs; mean D -0.004R; median +0.002R; SD 0.873R; mean without largest -0.072R; 99.149% lower -0.150R; 90% upper +0.101R
  - signal on the pairs: N 126; mean -0.101R; median -1.079R; SD 2.106R; win 21.4%; mean without best -0.183R; max drawdown 36.2R; 97.47% lower -0.447R; 90% upper +0.141R
  - waiting order on the pairs: N 126; mean -0.097R; median -1.084R; SD 2.005R; win 21.4%; mean without best -0.137R; max drawdown 33.2R; 97.47% lower -0.433R; 90% upper +0.132R
  - signal, all its trades: N 127; mean -0.113R; median -1.080R; SD 2.102R; win 21.3%; mean without best -0.194R; max drawdown 36.2R; 97.47% lower -0.457R; 90% upper +0.127R; random control mean +0.298R
  - exits on the pairs: both target 16, both stopped 97, both timed out 10, differ 3
  - unpaired (waiting order did not enter or the data ended): {'below_1to3': 1}; D > 0: 64, D < 0: 62, D = 0: 0
- **C**: N 64 pairs; mean D -0.003R; median +0.014R; SD 0.495R; mean without largest -0.031R; 99.149% lower -0.144R; 90% upper +0.075R
  - signal on the pairs: N 64; mean -0.104R; median -1.063R; SD 1.934R; win 23.4%; mean without best -0.207R; max drawdown 22.0R; 97.47% lower -0.547R; 90% upper +0.204R
  - waiting order on the pairs: N 64; mean -0.101R; median -1.076R; SD 1.996R; win 21.9%; mean without best -0.180R; max drawdown 20.9R; 97.47% lower -0.557R; 90% upper +0.218R
  - signal, all its trades: N 64; mean -0.104R; median -1.063R; SD 1.934R; win 23.4%; mean without best -0.207R; max drawdown 22.0R; 97.47% lower -0.547R; 90% upper +0.204R; random control mean -0.244R
  - exits on the pairs: both target 8, both stopped 48, both timed out 6, differ 2
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 43, D < 0: 21, D = 0: 0

### M30
- **A**: N 76 pairs; mean D +0.038R; median +0.006R; SD 0.658R; mean without largest -0.013R; 99.149% lower -0.120R; 90% upper +0.139R
  - **VERDICT M30-A: INCONCLUSIVE (placeholder costs; no venue (J5))**
  - signal on the pairs: N 76; mean -0.088R; median -1.069R; SD 1.964R; win 23.7%; mean without best -0.164R; max drawdown 22.1R; 97.47% lower -0.508R; 90% upper +0.207R
  - waiting order on the pairs: N 76; mean -0.127R; median -1.080R; SD 1.937R; win 22.4%; mean without best -0.194R; max drawdown 23.9R; 97.47% lower -0.536R; 90% upper +0.161R
  - signal, all its trades: N 76; mean -0.088R; median -1.069R; SD 1.964R; win 23.7%; mean without best -0.164R; max drawdown 22.1R; 97.47% lower -0.508R; 90% upper +0.207R; random control mean -0.243R
  - exits on the pairs: both target 8, both stopped 58, both timed out 7, differ 3
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 46, D < 0: 30, D = 0: 0
- **C**: N 40 pairs; mean D +0.066R; median +0.027R; SD 0.918R; mean without largest -0.034R; 99.149% lower -0.235R; 90% upper +0.252R
  - **VERDICT M30-C: INCONCLUSIVE (placeholder costs; no venue (J5))**
  - signal on the pairs: N 40; mean +0.127R; median -1.046R; SD 2.061R; win 27.5%; mean without best -0.033R; max drawdown 13.4R; 97.47% lower -0.459R; 90% upper +0.544R
  - waiting order on the pairs: N 40; mean +0.061R; median -1.076R; SD 2.121R; win 25.0%; mean without best -0.062R; max drawdown 16.7R; 97.47% lower -0.535R; 90% upper +0.496R
  - signal, all its trades: N 40; mean +0.127R; median -1.046R; SD 2.061R; win 27.5%; mean without best -0.033R; max drawdown 13.4R; 97.47% lower -0.459R; 90% upper +0.544R; random control mean -0.616R
  - exits on the pairs: both target 6, both stopped 28, both timed out 4, differ 2
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 28, D < 0: 12, D = 0: 0

### H1
- **A**: N 39 pairs; mean D +0.032R; median +0.016R; SD 0.644R; mean without largest -0.016R; 99.149% lower -0.204R; 90% upper +0.165R
  - **VERDICT H1-A: INCONCLUSIVE (placeholder costs; no venue (J5))**
  - signal on the pairs: N 39; mean +0.008R; median -1.043R; SD 2.038R; win 28.2%; mean without best -0.165R; max drawdown 11.7R; 97.47% lower -0.579R; 90% upper +0.435R
  - waiting order on the pairs: N 39; mean -0.024R; median -1.074R; SD 2.019R; win 25.6%; mean without best -0.153R; max drawdown 12.5R; 97.47% lower -0.603R; 90% upper +0.397R
  - signal, all its trades: N 39; mean +0.008R; median -1.043R; SD 2.038R; win 28.2%; mean without best -0.165R; max drawdown 11.7R; 97.47% lower -0.579R; 90% upper +0.435R; random control mean +0.139R
  - exits on the pairs: both target 5, both stopped 28, both timed out 5, differ 1
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 27, D < 0: 12, D = 0: 0
- **C**: N 12 pairs; mean D -0.118R; median +0.014R; SD 0.783R; mean without largest -0.285R
  - **VERDICT H1-C: INSUFFICIENT (placeholder costs; no venue (J5))**
  - signal on the pairs: N 12; mean +0.186R; median -0.641R; SD 1.721R; win 33.3%; mean without best -0.123R; max drawdown 6.6R
  - waiting order on the pairs: N 12; mean +0.304R; median -0.832R; SD 1.906R; win 41.7%; mean without best -0.101R; max drawdown 7.1R
  - signal, all its trades: N 12; mean +0.186R; median -0.641R; SD 1.721R; win 33.3%; mean without best -0.123R; max drawdown 6.6R; random control mean +0.816R
  - exits on the pairs: both target 1, both stopped 6, both timed out 4, differ 1
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 7, D < 0: 5, D = 0: 0

## USED (learning only, no verdict)

### M5
- **A**: N 177 pairs; mean D -0.027R; median -0.001R; SD 0.598R; mean without largest -0.055R; 99.149% lower -0.125R; 90% upper +0.030R
  - signal on the pairs: N 177; mean -0.077R; median -1.060R; SD 2.151R; win 19.8%; mean without best -0.127R; max drawdown 48.8R; 97.47% lower -0.376R; 90% upper +0.135R
  - waiting order on the pairs: N 177; mean -0.049R; median -1.066R; SD 2.122R; win 19.8%; mean without best -0.077R; max drawdown 47.2R; 97.47% lower -0.346R; 90% upper +0.158R
  - signal, all its trades: N 177; mean -0.077R; median -1.060R; SD 2.151R; win 19.8%; mean without best -0.127R; max drawdown 48.8R; 97.47% lower -0.376R; 90% upper +0.135R; random control mean -0.367R
  - exits on the pairs: both target 29, both stopped 142, both timed out 5, differ 1
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 85, D < 0: 92, D = 0: 0
- **C**: N 111 pairs; mean D -0.037R; median +0.005R; SD 0.594R; mean without largest -0.067R; 99.149% lower -0.162R; 90% upper +0.036R
  - signal on the pairs: N 111; mean +0.089R; median -1.053R; SD 2.225R; win 23.4%; mean without best +0.023R; max drawdown 27.4R; 97.47% lower -0.309R; 90% upper +0.363R
  - waiting order on the pairs: N 111; mean +0.127R; median -1.068R; SD 2.252R; win 23.4%; mean without best +0.083R; max drawdown 23.6R; 97.47% lower -0.273R; 90% upper +0.403R
  - signal, all its trades: N 111; mean +0.089R; median -1.053R; SD 2.225R; win 23.4%; mean without best +0.023R; max drawdown 27.4R; 97.47% lower -0.309R; 90% upper +0.363R; random control mean +0.095R
  - exits on the pairs: both target 21, both stopped 85, both timed out 4, differ 1
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 63, D < 0: 48, D = 0: 0

### M15 (reference: R53's data, no verdict)
- **A**: N 105 pairs; mean D +0.001R; median +0.002R; SD 0.522R; mean without largest -0.028R; 99.149% lower -0.112R; 90% upper +0.067R
  - signal on the pairs: N 105; mean -0.170R; median -1.057R; SD 2.068R; win 18.1%; mean without best -0.239R; max drawdown 38.9R; 97.47% lower -0.545R; 90% upper +0.085R
  - waiting order on the pairs: N 105; mean -0.172R; median -1.071R; SD 2.022R; win 18.1%; mean without best -0.220R; max drawdown 37.2R; 97.47% lower -0.539R; 90% upper +0.079R
  - signal, all its trades: N 105; mean -0.170R; median -1.057R; SD 2.068R; win 18.1%; mean without best -0.239R; max drawdown 38.9R; 97.47% lower -0.545R; 90% upper +0.085R; random control mean -0.318R
  - exits on the pairs: both target 15, both stopped 86, both timed out 3, differ 1
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 59, D < 0: 46, D = 0: 0
- **C**: N 47 pairs; mean D -0.072R; median +0.019R; SD 0.507R; mean without largest -0.111R; 99.149% lower -0.252R; 90% upper +0.021R
  - signal on the pairs: N 47; mean +0.064R; median -1.057R; SD 2.156R; win 25.5%; mean without best -0.057R; max drawdown 14.0R; 97.47% lower -0.510R; 90% upper +0.472R
  - waiting order on the pairs: N 47; mean +0.136R; median -1.086R; SD 2.245R; win 25.5%; mean without best +0.036R; max drawdown 13.0R; 97.47% lower -0.469R; 90% upper +0.560R
  - signal, all its trades: N 47; mean +0.064R; median -1.057R; SD 2.156R; win 25.5%; mean without best -0.057R; max drawdown 14.0R; 97.47% lower -0.510R; 90% upper +0.472R; random control mean +0.506R
  - exits on the pairs: both target 7, both stopped 35, both timed out 4, differ 1
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 32, D < 0: 15, D = 0: 0

### M30
- **A**: N 60 pairs; mean D -0.108R; median +0.002R; SD 0.504R; mean without largest -0.135R; 99.149% lower -0.262R; 90% upper -0.026R
  - signal on the pairs: N 60; mean -0.151R; median -1.055R; SD 1.962R; win 20.0%; mean without best -0.252R; max drawdown 19.5R; 97.47% lower -0.615R; 90% upper +0.174R
  - waiting order on the pairs: N 60; mean -0.044R; median -1.069R; SD 2.171R; win 20.0%; mean without best -0.125R; max drawdown 18.0R; 97.47% lower -0.554R; 90% upper +0.317R
  - signal, all its trades: N 60; mean -0.151R; median -1.055R; SD 1.962R; win 20.0%; mean without best -0.252R; max drawdown 19.5R; 97.47% lower -0.615R; 90% upper +0.174R; random control mean +0.375R
  - exits on the pairs: both target 10, both stopped 48, both timed out 1, differ 1
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 33, D < 0: 27, D = 0: 0
- **C**: N 15 pairs; mean D -0.011R; median +0.033R; SD 0.474R; mean without largest -0.061R
  - signal on the pairs: N 15; mean +0.130R; median -1.060R; SD 2.411R; win 26.7%; mean without best -0.239R; max drawdown 6.3R
  - waiting order on the pairs: N 15; mean +0.141R; median -1.096R; SD 2.351R; win 26.7%; mean without best -0.177R; max drawdown 6.2R
  - signal, all its trades: N 15; mean +0.130R; median -1.060R; SD 2.411R; win 26.7%; mean without best -0.239R; max drawdown 6.3R; random control mean -0.184R
  - exits on the pairs: both target 3, both stopped 11, both timed out 1, differ 0
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 13, D < 0: 2, D = 0: 0

### H1
- **A**: N 23 pairs; mean D -0.220R; median +0.011R; SD 0.576R; mean without largest -0.258R; 99.149% lower -0.520R; 90% upper -0.072R
  - signal on the pairs: N 23; mean +0.113R; median -1.056R; SD 2.170R; win 26.1%; mean without best -0.107R; max drawdown 10.8R; 97.47% lower -0.707R; 90% upper +0.696R
  - waiting order on the pairs: N 23; mean +0.333R; median -1.073R; SD 2.562R; win 26.1%; mean without best +0.133R; max drawdown 11.2R; 97.47% lower -0.649R; 90% upper +1.059R
  - signal, all its trades: N 23; mean +0.113R; median -1.056R; SD 2.170R; win 26.1%; mean without best -0.107R; max drawdown 10.8R; 97.47% lower -0.707R; 90% upper +0.696R; random control mean +0.488R
  - exits on the pairs: both target 6, both stopped 17, both timed out 0, differ 0
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 16, D < 0: 7, D = 0: 0
- **C**: N 4 pairs; mean D -0.390R; median -0.298R; SD 0.533R; mean without largest -0.540R
  - signal on the pairs: N 4; mean +1.898R; median +2.617R; SD 2.538R; win 75.0%; mean without best +1.212R; max drawdown 1.6R
  - waiting order on the pairs: N 4; mean +2.288R; median +3.097R; SD 2.975R; win 75.0%; mean without best +1.518R; max drawdown 1.6R
  - signal, all its trades: N 4; mean +1.898R; median +2.617R; SD 2.538R; win 75.0%; mean without best +1.212R; max drawdown 1.6R; random control mean +1.354R
  - exits on the pairs: both target 2, both stopped 1, both timed out 1, differ 0
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 2, D < 0: 2, D = 0: 0

```

## 2026-12-08 — GPF-3 DRAFT: the owner's structure entry with a structure stop, against the waiting order (5- and 30-minute); counts (no outcome)

The spec is `docs/specs/gold_structure_entry_spec.md` (DRAFT).
- **Where it came from:** after R54 the owner said that "market structure on 5 min – 30 min" gives a precise entry. Their 9–10 Nov 2026 chart was read against OANDA candles.
- **Owner rulings:**
  - (a): the framework's 4-hour setup, not the chart's earlier 15-minute top;
  - K1: enter on the first of a higher low confirmed or a close beyond the last swing high;
  - K2: stop under the latest swing low since the touch;
  - K3: 0.05 daily ATR beyond it;
  - K4: verdict "beat the waiting order", two cells, Šidák α 0.0253.
- GPF-1's and GPF-2's runners are imported unchanged. Free zone; nothing graded.

- **Counts** (STUDY, entries lower / upper): 5-minute 132 / 421; 30-minute 79 / 254.
  - The higher low fires first in 74% / 80% of entries.
  - Planned risk median 0.15 / 0.18 daily ATR; planned reward:risk median 6.0 / 5.8.
  - Run via reality_run: project UNCHANGED, stderr empty.
- **Power:** the planning SD of D is 2.0–3.5R, from the planned reward:risk; the draft's 1.5–3.0R was replaced before any outcome.
  - Smallest detectable mean D: 5-minute +0.27 to +0.85R; 30-minute +0.35 to +1.10R.
  - REFUTED needs a mean D below about −0.23R.
- **Third look at these setups:** GPF-1 and GPF-2 graded the same 2006–2013 setups. The 15-minute chart is left out because its tight-stop result is known (R53).
- **Tests:** `tests/test_gold_structure_entry.py`, 28 functions, 30 cases, 30 passed. These include:
  - the cell runner reproducing GPF-1's C trades exactly;
  - a truncation check with a planted look-ahead caught (positive control);
  - mirror.
- **Mutants** 29 of 29 caught. S2, S5, S12 and S20 first survived and got hand-built tests. S13 is equivalent and was removed, with the reason recorded.

**Suite (2026-12-08, branch feat/gold-pullback-fib):** 1743 passed, 10 skipped, 3 deselected, 16 xfailed.

PENDING: independent review; owner sign-off to freeze; the one run.

## 2026-12-08 — CORRECTION to the GPF-3 DRAFT entry above: mutant S13 is not equivalent; the draft's score was 29 of 30, not 29 of 29

The GPF-3 DRAFT entry, spec §8 and commit c4060dd said S13 ("a swing high usable on its confirming bar") was **equivalent**, and removed it from the mutant count. The reasoning was that the confirming bar of a strict swing high can never close above that high. **That was wrong.**
- **Why:** the confirming bar can close above the *older*, still-armed line. S13 replaces that older line one bar early and hides the break.
- **The case** (independent review; reproduced this session on hand-built bars):
  - swing high 106 at bar 4; touch at bar 9;
  - a newer high, 107, at bar 12, confirmed at bar 16;
  - bar 16 closes at 106.5.
  - The runner breaks at bar 16. The S13 version takes no trade.
- **The runner was right.** The claim about the test coverage was wrong. S13 is restored and caught by a new test. The DRAFT entry stays as written; this entry corrects it.

## 2026-12-08 — GPF-3 independent review: no trade-changing bug; untested rules now tested; costs in R added; counts unchanged

**Review summary.** The reviewer used synthetic bars only and computed no outcome.
- **wait_structure:** an independent reference written from the spec text matched the runner on 2,400 synthetic waits, with 0 mismatches and positive controls caught.
- **Cell runner:** `run_cell_s` reproduced GPF-1's C on 24 synthetic cells.
- **Pairing and verdict:** correct.
- **Findings, all fixed before any outcome:**
  1. **S13 was not equivalent** (correction above).
  2. **Rules no test checked:**
     - the entry bar's own low in the structure;
     - a passed higher low left armed;
     - a passed higher low using up the break line;
     - a break on an equal close;
     - the time exit counted from the touch;
     - deaths at exact equality;
     - a real read of the next bar.

     The truncation control used to shift the bar index; it now plants a real read of the next bar's low. The reproduction test covered only 5 C trades, all stop exits.
  3. **Side-result lines** were untested.
  4. **The fixed $0.50 spread costs a tight stop several times more R than the waiting order,** so part of D is cost. The spec's "compare fairly" sentence was incomplete.
  5. **Ruling K2's wording vs §3.3** on a swing low formed just before the touch (rare). The owner is asked to confirm at sign-off.
  6. **Wording and nits:**
     - the §5 table headers;
     - the plain-English stop sentence;
     - a comment citing a ruling that doesn't exist;
     - an unused news field reading an unpinned file (removed);
     - the report now records the runner's sha256.
- **Fixes:**
  - Tests: 35 functions, 37 cases, 37 passed. They now include:
    - the reproduction of GPF-1's A and C (plain and precise stop) on 15- and 30-minute bars, through stop (61), target (10) and time (3) exits;
    - truncation on both sides, 40 entries, with the planted read caught on 5;
    - the side lines against an independent computation;
    - costs in R adding back to the move over the risk.
  - Mutants: **41 of 41 caught** (S13 and S31–S41 added).
  - **Two mutants are equivalent for trades,** and this is measured, not asserted. On 545 synthetic waits:
    - E1, a passed higher low using up the break line: 0 decision differences (only the passed count differs; S33 catches that);
    - E2, only higher lows moving the anchor: 0 differences.
    - Positive controls on the same paths: 231 and 135 differences.
  - Spec: §3.3 now states the K2 reading and what can follow a pass. §7 adds costs in R and D before costs. The "compare fairly" sentence is corrected.
- **Counts re-run** via `scripts/reality_run.py --no-env --code <worktree>`: identical to §5 in both eras. Project UNCHANGED by hash; stderr 0 bytes.

**Suite (2026-12-08, branch feat/gold-pullback-fib):** 1750 passed, 10 skipped, 3 deselected, 16 xfailed.

PENDING: owner confirms the K2 reading and signs off to freeze; the one run.


## 2026-12-08 — GPF-3 RESULT (R55): structure entry with a structure stop vs the waiting order — REFUTED in both cells as pre-registered, but the paired statistic is biased against S; across all setups the two are about even

**Lead: a design flaw in my spec, found after the run.** GPF-3 kept GPF-1/GPF-2's pairing: D is taken only on setups where S fired. S's trigger (a higher low, or a close above the last swing high) needs price to turn up after the touch of 38.2%. A setup that falls straight through to the stop gives the waiting order a loss and S no trade, so it drops out of the pairs. The pairs are therefore the setups where the waiting order was already winning. The spec did not foresee this, and the independent review did not catch it. The pre-registered verdicts below are computed correctly, but they overstate how much worse S is. The frozen spec is not changed; the verdict of record is recorded as run, together with the qualification.

One run, Tue 8 Dec 2026 6:38 PM PT, on the frozen spec (`docs/specs/gold_structure_entry_spec.md`, sha256 `0c8c79b7552d9039d5b3bc10974e356b4143a9d8e359bfd65d440e122241cabb`, freeze commit 3aa9315, owner sign-off "freeze and run", keeping the K2 reading, about 6:30 PM PT). Via `scripts/reality_run.py --no-env --code <worktree>`: exit 0, stderr 0 bytes, live project UNCHANGED by hash. The runner refuses a second run (report exists). Freeze: pin test added (fails on a one-byte change to the spec, observed; passes on the frozen bytes); suite 1751 passed, 10 skipped, 3 deselected, 16 xfailed.

Pre-registered verdicts on D = R(S) − R(waiting order), pairs only (Šidák two cells; 97.47% lower / 90% upper):

| Cell | Pairs | Mean D | Lower | Upper | Without largest | Verdict |
|---|---|---|---|---|---|---|
| 5-minute S | 272 | −0.488R | −0.752 | −0.320 | −0.522 | **REFUTED** |
| 30-minute S | 165 | −0.871R | −1.244 | −0.626 | −0.929 | **REFUTED** |

**Side check, post-hoc, learning only, NOT pre-registered** (`studies/gold_entry_all_setups.py`, run the same way: exit 0, stderr 0 bytes, project UNCHANGED by hash). Every setup the cell watched (slot free): S's R (0 if no trade) minus the waiting order's R (0 if no fill). Its "both traded" rows reproduce the report's pairs exactly (272 / −0.161 / +0.327; 165 / −0.029 / +0.843), and R53's and R54's pair counts and means for A and C.

| 2006–2013 | Pairs (both traded) | Waiting order only: setups, its mean, stopped | All setups: N, mean (S or 0) − (order or 0), SE | Totals S / order |
|---|---|---|---|---|
| 5-minute S | 272 | 114, −0.957R, 111 stopped | 392, **−0.066R**, 0.102 | −45.8R / −20.1R |
| 30-minute S | 165 | 200, −0.738R, 186 stopped | 367, **+0.004R**, 0.109 | −7.2R / −8.6R |

2021–2026 (learning): 5-minute −0.164R (SE 0.117), 30-minute +0.153R (SE 0.124).

What it shows: S does two things that roughly cancel. Its trigger keeps you out of most setups that fail fast (the waiting order lost on 111 of 114 and 186 of 200 of them). Its tight stop gets shaken out of setups that work (on the pairs S won 15–18% against the waiting order's 29–39%). Over all setups neither beats the other, and neither makes money. On the fair comparison a +0.05R edge for S is not excluded at 30 minutes (mean +0.004R, SE 0.109), so the REFUTED label holds only for the pre-registered paired statistic. **Read R55 as "the structure entry did not beat the waiting order", not "it is worse".**

**R53 and R54 checked the same way: not affected.** For their A and C signals, setups the signal skipped average about zero for the waiting order (2006–2013: +0.003R to +0.074R), and the all-setups difference is −0.053R to +0.002R in all eight cells (SE 0.086–0.117). Their signals did not filter outcomes; GPF-3's trigger does.

**Method lesson (methodology M43):** a paired comparison taken only where the signal fired is biased whenever the signal's trigger depends on the price path after the reference entry. Compare over every setup, with "no trade" scored 0, and pre-register that.

Verbatim side-check output:

```
== STUDY
STUDY M5-A
  both traded 187: signal +0.001R, waiting order +0.041R
  waiting order only (signal never fired) 166: waiting order +0.003R, stopped 130
  signal only 3: signal +0.307R; neither 91
  ALL setups where either traded, N 356: mean (signal or 0) - (waiting order or 0) -0.019R, SE 0.086; totals signal +1.2R, waiting order +8.0R
STUDY M5-C
  both traded 141: signal -0.009R, waiting order -0.018R
  waiting order only (signal never fired) 211: waiting order +0.055R, stopped 164
  signal only 2: signal +0.998R; neither 92
  ALL setups where either traded, N 354: mean (signal or 0) - (waiting order or 0) -0.024R, SE 0.094; totals signal +0.7R, waiting order +9.1R
STUDY M5-S
  both traded 272: signal -0.161R, waiting order +0.327R
  waiting order only (signal never fired) 114: waiting order -0.957R, stopped 111
  signal only 6: signal -0.357R; neither 97
  ALL setups where either traded, N 392: mean (signal or 0) - (waiting order or 0) -0.066R, SE 0.102; totals signal -45.8R, waiting order -20.1R
STUDY M15-A
  both traded 126: signal -0.101R, waiting order -0.097R
  waiting order only (signal never fired) 224: waiting order +0.074R, stopped 173
  signal only 1: signal -1.592R; neither 105
  ALL setups where either traded, N 351: mean (signal or 0) - (waiting order or 0) -0.053R, SE 0.099; totals signal -14.3R, waiting order +4.3R
STUDY M15-C
  both traded 64: signal -0.104R, waiting order -0.101R
  waiting order only (signal never fired) 287: waiting order +0.034R, stopped 223
  signal only 0: signal n/a; neither 106
  ALL setups where either traded, N 351: mean (signal or 0) - (waiting order or 0) -0.028R, SE 0.106; totals signal -6.7R, waiting order +3.3R
STUDY M30-A
  both traded 76: signal -0.088R, waiting order -0.127R
  waiting order only (signal never fired) 266: waiting order +0.048R, stopped 207
  signal only 0: signal n/a; neither 119
  ALL setups where either traded, N 342: mean (signal or 0) - (waiting order or 0) -0.029R, SE 0.106; totals signal -6.7R, waiting order +3.2R
STUDY M30-C
  both traded 40: signal +0.127R, waiting order +0.061R
  waiting order only (signal never fired) 301: waiting order +0.006R, stopped 235
  signal only 0: signal n/a; neither 118
  ALL setups where either traded, N 341: mean (signal or 0) - (waiting order or 0) +0.002R, SE 0.111; totals signal +5.1R, waiting order +4.3R
STUDY M30-S
  both traded 165: signal -0.029R, waiting order +0.843R
  waiting order only (signal never fired) 200: waiting order -0.738R, stopped 186
  signal only 2: signal -1.212R; neither 128
  ALL setups where either traded, N 367: mean (signal or 0) - (waiting order or 0) +0.004R, SE 0.109; totals signal -7.2R, waiting order -8.6R
STUDY H1-A
  both traded 39: signal +0.008R, waiting order -0.024R
  waiting order only (signal never fired) 297: waiting order +0.026R, stopped 232
  signal only 0: signal n/a; neither 134
  ALL setups where either traded, N 336: mean (signal or 0) - (waiting order or 0) -0.020R, SE 0.112; totals signal +0.3R, waiting order +6.9R
STUDY H1-C
  both traded 12: signal +0.186R, waiting order +0.304R
  waiting order only (signal never fired) 323: waiting order +0.013R, stopped 253
  signal only 0: signal n/a; neither 134
  ALL setups where either traded, N 335: mean (signal or 0) - (waiting order or 0) -0.017R, SE 0.117; totals signal +2.2R, waiting order +7.9R
== USED
USED M5-A
  both traded 177: signal -0.077R, waiting order -0.049R
  waiting order only (signal never fired) 103: waiting order -0.072R, stopped 82
  signal only 0: signal n/a; neither 54
  ALL setups where either traded, N 280: mean (signal or 0) - (waiting order or 0) +0.009R, SE 0.078; totals signal -13.6R, waiting order -16.1R
USED M5-C
  both traded 111: signal +0.089R, waiting order +0.127R
  waiting order only (signal never fired) 169: waiting order -0.179R, stopped 139
  signal only 0: signal n/a; neither 54
  ALL setups where either traded, N 280: mean (signal or 0) - (waiting order or 0) +0.093R, SE 0.094; totals signal +9.9R, waiting order -16.1R
USED M5-S
  both traded 202: signal -0.299R, waiting order +0.401R
  waiting order only (signal never fired) 110: waiting order -0.840R, stopped 105
  signal only 2: signal -1.207R; neither 57
  ALL setups where either traded, N 314: mean (signal or 0) - (waiting order or 0) -0.164R, SE 0.117; totals signal -62.9R, waiting order -11.5R
USED M15-A
  both traded 105: signal -0.170R, waiting order -0.172R
  waiting order only (signal never fired) 170: waiting order +0.043R, stopped 133
  signal only 0: signal n/a; neither 59
  ALL setups where either traded, N 275: mean (signal or 0) - (waiting order or 0) -0.026R, SE 0.103; totals signal -17.9R, waiting order -10.7R
USED M15-C
  both traded 47: signal +0.064R, waiting order +0.136R
  waiting order only (signal never fired) 228: waiting order -0.075R, stopped 184
  signal only 0: signal n/a; neither 59
  ALL setups where either traded, N 275: mean (signal or 0) - (waiting order or 0) +0.050R, SE 0.114; totals signal +3.0R, waiting order -10.7R
USED M30-A
  both traded 60: signal -0.151R, waiting order -0.044R
  waiting order only (signal never fired) 219: waiting order -0.041R, stopped 175
  signal only 0: signal n/a; neither 65
  ALL setups where either traded, N 279: mean (signal or 0) - (waiting order or 0) +0.009R, SE 0.112; totals signal -9.1R, waiting order -11.7R
USED M30-C
  both traded 15: signal +0.130R, waiting order +0.141R
  waiting order only (signal never fired) 263: waiting order -0.048R, stopped 211
  signal only 0: signal n/a; neither 65
  ALL setups where either traded, N 278: mean (signal or 0) - (waiting order or 0) +0.045R, SE 0.122; totals signal +1.9R, waiting order -10.5R
USED M30-S
  both traded 102: signal +0.137R, waiting order +0.998R
  waiting order only (signal never fired) 195: waiting order -0.684R, stopped 180
  signal only 0: signal n/a; neither 74
  ALL setups where either traded, N 297: mean (signal or 0) - (waiting order or 0) +0.153R, SE 0.124; totals signal +14.0R, waiting order -31.5R
USED H1-A
  both traded 23: signal +0.113R, waiting order +0.333R
  waiting order only (signal never fired) 247: waiting order -0.034R, stopped 197
  signal only 0: signal n/a; neither 76
  ALL setups where either traded, N 270: mean (signal or 0) - (waiting order or 0) +0.013R, SE 0.123; totals signal +2.6R, waiting order -0.8R
USED H1-C
  both traded 4: signal +1.898R, waiting order +2.288R
  waiting order only (signal never fired) 266: waiting order -0.037R, stopped 213
  signal only 0: signal n/a; neither 75
  ALL setups where either traded, N 270: mean (signal or 0) - (waiting order or 0) +0.031R, SE 0.128; totals signal +7.6R, waiting order -0.8R
```

Verbatim report (`studies/gold_structure_entry_result.md`):

# GPF-3 result (run Tue 08 Dec 2026 06:38 PM PT)

Spec sha256 0c8c79b7552d9039d5b3bc10974e356b4143a9d8e359bfd65d440e122241cabb; runner sha256 f92869661296cda61306d92513d11736ebe8e1fd7ebed83813ac186d5506b204. D = R(S) - R(waiting order) on the same setup. Šidák family of two, lower bound 97.47%. placeholder costs; no venue (J5).

## STUDY (verdict data)

### M5
- **S**: N 272 pairs; mean D -0.488R; median -0.086R; SD 2.198R; mean without largest -0.522R; 97.47% lower -0.752R; 90% upper -0.320R
  - **VERDICT M5-S: REFUTED (placeholder costs; no venue (J5))**
  - S on the pairs: N 272; mean -0.161R; median -1.156R; SD 2.742R; win 15.1%; mean without best -0.211R; max drawdown 55.8R; 97.47% lower -0.472R; 90% upper +0.053R
  - waiting order on the pairs: N 272; mean +0.327R; median -1.078R; SD 2.334R; win 28.7%; mean without best +0.308R; max drawdown 20.1R; 97.47% lower +0.054R; 90% upper +0.508R
  - S, all its trades: N 278; mean -0.165R; median -1.157R; SD 2.732R; win 15.1%; mean without best -0.214R; max drawdown 52.6R; 97.47% lower -0.470R; 90% upper +0.050R; random control mean -0.222R
  - exits on the pairs: both target 33, both stopped 191, both timed out 7, differ 41
  - unpaired (waiting order did not enter or the data ended): {'below_1to3': 5, 'open_at_end': 1}; D > 0: 53, D < 0: 219, D = 0: 0
  - costs in R on the pairs (spread + financing over planned risk): S mean 0.210R, waiting order mean 0.123R; mean D before costs -0.401R
  - trigger higher_low: 197 pairs, mean D -0.658R
  - trigger break: 67 pairs, mean D -0.174R
  - trigger both: 8 pairs, mean D +1.081R
  - S planned risk, daily ATR: median 0.157, floor-bound 53 of 278
  - side, buffer 0.00 ATR: N 274 pairs; mean D -0.536R; median -0.108R; SD 2.508R; mean without largest -0.583R; 97.47% lower -0.827R; 90% upper -0.339R
  - side, buffer 0.10 ATR: N 259 pairs; mean D -0.512R; median -0.037R; SD 1.980R; mean without largest -0.540R; 97.47% lower -0.758R; 90% upper -0.358R

### M30
- **S**: N 165 pairs; mean D -0.871R; median -0.086R; SD 2.459R; mean without largest -0.929R; 97.47% lower -1.244R; 90% upper -0.626R
  - **VERDICT M30-S: REFUTED (placeholder costs; no venue (J5))**
  - S on the pairs: N 165; mean -0.029R; median -1.144R; SD 2.775R; win 17.6%; mean without best -0.112R; max drawdown 37.7R; 97.47% lower -0.426R; 90% upper +0.254R
  - waiting order on the pairs: N 165; mean +0.843R; median -1.074R; SD 2.530R; win 39.4%; mean without best +0.818R; max drawdown 10.1R; 97.47% lower +0.464R; 90% upper +1.092R
  - S, all its trades: N 167; mean -0.043R; median -1.144R; SD 2.762R; win 17.4%; mean without best -0.125R; max drawdown 37.7R; 97.47% lower -0.440R; 90% upper +0.238R; random control mean -0.229R
  - exits on the pairs: both target 26, both stopped 97, both timed out 2, differ 40
  - unpaired (waiting order did not enter or the data ended): {'below_1to3': 1, 'open_at_end': 1}; D > 0: 43, D < 0: 122, D = 0: 0
  - costs in R on the pairs (spread + financing over planned risk): S mean 0.177R, waiting order mean 0.136R; mean D before costs -0.830R
  - trigger higher_low: 138 pairs, mean D -0.979R
  - trigger break: 24 pairs, mean D +0.073R
  - trigger both: 3 pairs, mean D -3.463R
  - S planned risk, daily ATR: median 0.186, floor-bound 19 of 167
  - side, buffer 0.00 ATR: N 176 pairs; mean D -0.953R; median -0.115R; SD 2.789R; mean without largest -1.045R; 97.47% lower -1.359R; 90% upper -0.688R
  - side, buffer 0.10 ATR: N 152 pairs; mean D -0.825R; median -0.039R; SD 2.200R; mean without largest -0.865R; 97.47% lower -1.178R; 90% upper -0.598R

## USED (learning only, no verdict)

### M5
- **S**: N 202 pairs; mean D -0.700R; median -0.060R; SD 2.275R; mean without largest -0.762R; 97.47% lower -1.013R; 90% upper -0.496R
  - S on the pairs: N 202; mean -0.299R; median -1.116R; SD 2.509R; win 12.4%; mean without best -0.381R; max drawdown 67.6R; 97.47% lower -0.623R; 90% upper -0.068R
  - waiting order on the pairs: N 202; mean +0.401R; median -1.061R; SD 2.376R; win 29.2%; mean without best +0.378R; max drawdown 19.3R; 97.47% lower +0.081R; 90% upper +0.620R
  - S, all its trades: N 204; mean -0.308R; median -1.117R; SD 2.499R; win 12.3%; mean without best -0.389R; max drawdown 70.0R; 97.47% lower -0.634R; 90% upper -0.080R; random control mean -0.190R
  - exits on the pairs: both target 25, both stopped 143, both timed out 0, differ 34
  - unpaired (waiting order did not enter or the data ended): {'below_1to3': 2}; D > 0: 45, D < 0: 157, D = 0: 0
  - costs in R on the pairs (spread + financing over planned risk): S mean 0.170R, waiting order mean 0.118R; mean D before costs -0.648R
  - trigger higher_low: 136 pairs, mean D -0.835R
  - trigger break: 59 pairs, mean D -0.340R
  - trigger both: 7 pairs, mean D -1.115R
  - S planned risk, daily ATR: median 0.138, floor-bound 45 of 204
  - side, buffer 0.00 ATR: N 204 pairs; mean D -0.547R; median -0.066R; SD 2.558R; mean without largest -0.621R; 97.47% lower -0.888R; 90% upper -0.318R
  - side, buffer 0.10 ATR: N 196 pairs; mean D -0.679R; median -0.033R; SD 1.961R; mean without largest -0.718R; 97.47% lower -0.956R; 90% upper -0.502R

### M30
- **S**: N 102 pairs; mean D -0.861R; median -0.006R; SD 2.875R; mean without largest -0.976R; 97.47% lower -1.410R; 90% upper -0.500R
  - S on the pairs: N 102; mean +0.137R; median -1.084R; SD 3.142R; win 16.7%; mean without best -0.013R; max drawdown 33.3R; 97.47% lower -0.429R; 90% upper +0.542R
  - waiting order on the pairs: N 102; mean +0.998R; median -1.064R; SD 2.635R; win 40.2%; mean without best +0.960R; max drawdown 9.3R; 97.47% lower +0.502R; 90% upper +1.333R
  - S, all its trades: N 102; mean +0.137R; median -1.084R; SD 3.142R; win 16.7%; mean without best -0.013R; max drawdown 33.3R; 97.47% lower -0.429R; 90% upper +0.542R; random control mean +0.271R
  - exits on the pairs: both target 16, both stopped 61, both timed out 1, differ 24
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 47, D < 0: 55, D = 0: 0
  - costs in R on the pairs (spread + financing over planned risk): S mean 0.152R, waiting order mean 0.148R; mean D before costs -0.857R
  - trigger higher_low: 90 pairs, mean D -0.983R
  - trigger break: 9 pairs, mean D +0.123R
  - trigger both: 3 pairs, mean D -0.142R
  - S planned risk, daily ATR: median 0.164, floor-bound 12 of 102
  - side, buffer 0.00 ATR: N 111 pairs; mean D -0.721R; median -0.018R; SD 3.615R; mean without largest -0.894R; 97.47% lower -1.364R; 90% upper -0.275R
  - side, buffer 0.10 ATR: N 90 pairs; mean D -0.940R; median +0.001R; SD 2.479R; mean without largest -1.029R; 97.47% lower -1.456R; 90% upper -0.608R

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | The run used the frozen spec bytes | VERIFIED | report header sha256 0c8c79b7…cabb = pinned SPEC_SHA; runner refuses otherwise | pin test failed on a one-byte change (observed) |
| 2 | The run left the live project unchanged | VERIFIED | reality_run: "project files: UNCHANGED (verified by hash)" | reality_run fails (exit 2) on any change (its own tests) |
| 3 | Both cells REFUTED on the pre-registered paired statistic | VERIFIED | report above: 90% upper −0.320 and −0.626 < +0.05 | verdict rules tested (test_verdict_rules_and_two_cell_alpha) |
| 4 | The paired statistic is biased against S | OBSERVED | the waiting order loses 0.96R / 0.74R on the setups S skipped vs +0.33R / +0.84R on the pairs | side check reproduces the report's pairs exactly; no mutation test of the side check itself |
| 5 | Over all setups S and the waiting order are about even | OBSERVED | −0.066R (SE 0.102), +0.004R (SE 0.109) | post-hoc, not pre-registered; no confidence bound pre-set |
| 6 | R53/R54 are not affected | OBSERVED | all-setups differences −0.053R to +0.002R; skipped setups about zero | same side-check caveats as row 4 |
| 7 | Structure as a filter with the waiting order's wider stop has an edge | NOT CHECKED | idea suggested by this data; testing it on 2006–2013 would be in-sample | n/a |

---

## 2026-12-09 — GRL-1 and GRW-1 RESULTS (R56, R57): no round-number barrier on gold; the US-release disturbance measured

Owner approval 8 Dec 2026: "yes approve both specs, go with your 2006–2013 choice". Both specs were frozen at rev 2 in `f84bb36`, with the sha256 pinned in each runner. GRW-1 reads Q1 range ratios only on 2006–2013. Each was run once.

### The runs
- **GRL-1:** `scripts/reality_run.py --no-env --code <worktree> script <worktree>/studies/gold_round_levels_study.py full …`, Wed 9 Dec 2026 8:06 AM PT.
- **GRW-1:** `scripts/reality_run.py --no-env --code <worktree> script <worktree>/studies/gold_release_window_study.py full …`, Wed 9 Dec 2026 8:06 AM PT.
- Both: exit 0, stderr empty, live project UNCHANGED by hash. No re-run.
- Each output is copied verbatim to its result file. The sha256 of each file equals that of the run's own output:
  - `studies/gold_round_levels_result.md`: `851b7447…`;
  - `studies/gold_release_window_result.md`: `d536412a…`.
- Each output names its spec and runner sha256. These equal the committed files, unchanged since `f84bb36` (`git diff --quiet f84bb36`):
  - GRL-1: spec `5ac5ead3…`, runner `20bcfbae…`;
  - GRW-1: spec `561a071b…`, runner `43632a71…`.
- **Spans read:**
  - GRL-1: USED (2021-04-27 → 2026-09-09) only.
  - GRW-1: STUDY 2006–2013 (Q1 range ratios only) and USED.
  - Neither read the sealed 2014–2021 block. Both loaders refuse it, and a mutant that lets it through is caught by the tests.

### R56 — GRL-1, round numbers on gold (USED, learning only; descriptive)
- **Data:** 381,285 five-minute bars, 1,387 sessions.
  - First approaches: round 5,842 events, controls 5,888 ($3.37 offset) and 5,929 ($6.63 offset).
- **Q1 primary** (bounce within 15 min, Osler's rule, all round tiers vs the fixed pair of control offsets):
  - round 55.50% vs control 54.95%;
  - difference +0.54 points, 90% interval −0.62 to +1.69;
  - week-block interval −0.59 to +1.63; SE 0.70; two-sided p 0.43;
  - events 5,831 / 11,790.
- **Q2** (clean break runs $1.25 on): round 64.02% vs control 64.62%, difference −0.61, interval −4.07 to +2.90 (events 742 / 1,744).
- **Per tier ($100 / $50 / $10):** no Q1 or Q2 cell passes Holm at a family-wide 10%.
- **Money metric** (signed mid move to the 15-minute close):
  - round −$0.127 vs control −$0.298;
  - difference +$0.171, interval −$0.038 to +$0.382;
  - median spread at round events $0.590.
- **GATE to a STUDY trading test: CLOSED.** All three conditions read "no".
- **Descriptive cells (none opens the gate):**
  - 4 of 20 exclude zero, against about 2 expected by chance.
  - The path-strict rule at 15/30/60 min: +2.11 / +1.60 / +1.14.
  - From below: +2.63, interval +0.99 to +4.28. From above: −1.54, interval −3.24 to +0.13.
  - Random control sets: the round rate minus each set's rate has median +1.05, range −0.05 to +1.72 points.
- **Forward inputs (§10.3):**
  - d_used 0.0054, se_used 0.0070;
  - n_fwd 14,118 sessions, above the 774 cap;
  - so the forward check is **UNABLE TO CONFIRM** at the USED effect size. It takes one descriptive look at 774 forward sessions, labelled INSUFFICIENT.
- **Reading:** under the pre-registered rule there is no round-number barrier on gold that this data can see. The difference is +0.5 points on a 55% base, and its interval spans zero.
  - Gold bounces at about the same rate off a round level as off an arbitrary price $3.37 or $6.63 away.
  - The from-below and path-strict cells are hypotheses from data looked at many times, not findings.

### R57 — GRW-1, gold around US releases (descriptive; STUDY Q1 only, USED Q1–Q4)
- **Window** (contiguous elevated 5-minute bars touching the release bar, above the 2,000-draw noise ceiling and ≥ 1.5× the baseline median):

  | Span | Cell | N | Window | Noise ceiling |
  |---|---|---|---|---|
  | 2006–2013 | NFP | 90 (93 less 3 Good Fridays) | +0 to +35 min | 1.28 |
  | 2006–2013 | CPI | 93 | none | 1.27 |
  | 2006–2013 | FOMC | 19 | INSUFFICIENT, shown only | 1.77 |
  | 2021–2026 | NFP | 62 | +0 to +35 min (isolated +50) | 1.26 |
  | 2021–2026 | CPI | 63 | +0 to +30 min (isolated +40, +45) | 1.25 |
  | 2021–2026 | FOMC | 43 | −5 to +175 min | 1.42 |
  | 2021–2026 | 8:30 pooled (NFP + CPI) | 125 | +0 to +35 min (isolated +50) | 1.18 |

  - FOMC's window ends one bar before the measured range ends (+35 = +175 min). The ratio at +35 is still 1.29, below the ceiling, so the window ends by the rule, but the market is not yet back to normal there.
  - The null profiles averaged 0.95–1.17. The 2021–2026 null minima and maxima are printed per cell.
- **Spread** (2021–2026, at the bar's close, a lower bound):
  - on the last quote before the release (bar −1), NFP 3.22× ($1.31), CPI 2.65× ($1.19), FOMC 4.02× ($1.45);
  - back to 1.08–1.26× of normal by the release bar; NFP and CPI 1.00–1.10 after it, FOMC still 1.12–1.28 through +60 min;
  - flat at 0.98–1.01 on the bars from −60 to −5 min.
- **Move size** (2021–2026, median absolute move from the bar −1 close, session ATR):

  | Cell | +5 min | +15 min | +60 min | +120 min | the hour before |
  |---|---|---|---|---|---|
  | NFP | 0.27 ($9.20) | 0.25 | 0.28 | 0.44 | 0.07 ($2.09) |
  | CPI | 0.25 ($7.55) | 0.24 | 0.22 | 0.28 | 0.07 ($2.34) |
  | FOMC | 0.17 ($5.74) | 0.15 | 0.39 | 0.47 | 0.07 ($2.24) |

- **Direction (Q4)**, 36 cells: 3 events × 2 first moves × 3 horizons × 2 spans (full, 2021–2025):
  - The segmented match falls outside the L-shuffle 5th–95th band in 2 cells: NFP +15 min → +60 min at 35.5% (full) and 35.2% (2021–2025). This is a reversal tilt, and the two spans share most of their releases.
  - The overlapping count falls outside its own null in 1 cell: NFP +5 → +120, 80.6% against 63.9–80.3%.
  - Otherwise there is no sign that the first move's direction carries on.
  - The playbook-style overlapping counts (60–84%) are mostly overlap arithmetic: the late move contains the early one.
  - Q4 cannot be cited for or against GNC-1 (spec).
- **Forward windows (§10.2):** NFP 0..6, CPI 0..5, FOMC −1..34, 8:30 pooled 0..6.
- **Reading:** around an 8:30 AM ET release (5:30 AM PT), gold's 5-minute ranges are elevated from the release to about +35 min. FOMC's are elevated from 5 min before to at least +175 min.
  - The spread widens 2.7–4× on the last quote before the release.
  - In 2006–2013, CPI showed no window. The 2021–2026 CPI window is a recent regime, learning only.

### Mutation record (full step, scratch copies, `PYTHONDONTWRITEBYTECODE=1`)
- **GRL-1:** 27 named mutants. 25 were caught at first; 2 survived:
  - the break search running to t + 4;
  - the morning window including 8 AM.
  - Both now have tests, and all 27 are caught. The unmutated copy passes 51 of 51.
- **GRW-1:** 28 named mutants. 19 were caught at first; 9 survived:
  - the 1.5 line made strict;
  - the noise ceiling removed;
  - the baseline mean used for its median;
  - the shuffle permuting E with L;
  - zero moves counted as matches;
  - the pool ignoring the weekday;
  - the pool admitting table days;
  - "holds" lowered to 1.25;
  - the forward start an hour earlier.
  - All 9 now have tests, and all 28 are caught. The unmutated copy passes 44 of 44.
- Recorded in each spec's §11.

### Corrections
- **Rev 0 of both specs claimed "six mutants caught" with no record of the run.** That was an overclaim. Both specs now say so, and the record above replaces it.
- **My old → new explanation of GRL-1's event counts was wrong when first given to the owner.** It was corrected before commit: the drop equals the excluded first approaches (−182, −184, −183).

### Gate 3 — PENDING LIVE CONFIRMATION
The forward check (spec §10 in each) takes one look per cell, on data from 2026-09-11 onward. The dates below are INFERRED from release frequency and are not promises.
- **GRW-1, 8:30 pooled:** at the first 20 usable forward releases. About July 2027 (two a month).
- **GRW-1, NFP and CPI:** at 20 each. About May 2028.
- **GRW-1, FOMC:** at 20. About early 2029 (eight a year).
- **GRL-1:** **UNABLE TO CONFIRM.** One descriptive look at 774 forward sessions, about late 2029.
- **Prerequisite, NOT BUILT:**
  - a forward gold 5-minute fetch (bid/ask) into the research archive;
  - a forward release table.
  - Until both exist, the `progress` modes count only what is held.

---

## 2026-12-09 — MERGE: `feat/gold-pullback-fib` (R52–R55) and `feat/gold-market-research` (R56, R57) into `main` (owner: "merge both branches")

- **Scope:**
  - Studies, tests, specs and foundation docs only.
  - Neither branch touches a protected module or `scripts/` (`git diff --name-only main...<branch>`), so no team review is required and no live run applies.
  - `feat/gold-fib-retest` (FRT-1, R52) is an ancestor of `feat/gold-pullback-fib` and comes in with it.
- **Order:**
  1. `feat/gold-pullback-fib` was merged into `feat/gold-market-research` first (`c62249d`).
  2. The conflicts were only in this file and `foundation/research_findings.md`. Both sides were kept in full: the pullback-fib entries first, then the 9 Dec results. R52–R55 replace the placeholder row ahead of R56, R57.
  3. No line of either side is missing from the merged file (sorted-line comparison: 0 missing from each).
- **Suites (Wed 9 Dec 2026):**
  - `feat/gold-pullback-fib` alone: 1751 passed, 10 skipped, 3 deselected, 16 xfailed.
  - The merged tree: 1848 passed, 10 skipped, 3 deselected, 16 xfailed (1751 + 1685 − 1588 shared with `main`).
- **Docs updated with the merge:**
  - `foundation/gold_playbook.md` gains round numbers (§3), the release window (§8) and a closed-idea row (§11).
  - The trading-foundation SKILL.md count is now 57; it read 53 in the description and 55 in the table.
  - The installed skill is rebuilt from `foundation/build_skill.sh` after the merge.

---

## 2026-12-09 — GFH-1 RESULT (R58): gold pullbacks do not hold at Fibonacci levels more than at the prices next to them

Owner sign-off Wed 9 Dec 2026: "approve the fib spec". Frozen as rev 2 in `43e9efd`; the spec sha256 (`b8ff2338…`) is pinned in the runner, and the runner refused to run without it (test, and mutant F34). Run once.

- **Run:** `scripts/reality_run.py --no-env --code <worktree> script <worktree>/studies/gold_fib_holds_study.py full ~/intel_study_archives <worktree>/studies/gold_fib_holds_result.md`, Wed 9 Dec 2026 2:25 PM PT.
  - Exit 0, stderr empty, live project UNCHANGED by hash.
  - Runner sha256 `1d326196…`. The report is `studies/gold_fib_holds_result.md`, verbatim.
- **Spans:** STUDY 2006-03-19 → 2013-12-31 (primary); USED 2021-04-27 → 2026-09-09 (replication, learning only). The sealed 2014–2021 block was not read: the loader refuses it, and no bar was refused.

### Primary (12 cells, STUDY, Holm m = 12 at 10%)
- **No level is SUPPORTED, and no cell passed Holm.** The smallest p values were 0.074 (1-hour 78.6, **negative**: −5.3 points) and 0.082 (15-minute 61.8, +2.8 points). The first Holm step needed 0.0083.
- **The estimates, level minus its two neighbours' mean, run −6.0 to +2.8 points.** Six are above zero and six below:
  - 4-hour: −6.0, −2.2, −0.6, −1.7;
  - 1-hour: +2.3, +1.6, +0.6, −5.3;
  - 15-minute: −2.8, +0.0, +2.8, +0.1.
- **Placebo prices beat the fib levels.** On 4-hour, every fib level lost to all 4 usable placebo centres (for example 44: +8.4, 88: +5.7).
- **USED:** no cell is positive with an interval above zero. 4-hour 38.2 is INSUFFICIENT.
- **Reading (spec §6):** DESCRIPTIVE. On gold, Fibonacci levels do not hold more often than the prices next to them.

### Descriptive facts (not evidence; one run)
- **Pullbacks bounce more often than they deepen, at every depth, fib or not.** On STUDY 4-hour, 1-hour and 15-minute, the 1:1 hold rate is 57–78% at both levels and controls, and it rises with depth (15-minute: 57% at 38.2, 68% at 78.6).
  - The same rule gave 40–45% on random walks.
  - It is a property of confirmed gold legs, not of Fibonacci ratios.
- **23.6% held less than its neighbours** on 1-hour (−17.1 points, interval −32.8 to −2.2) and 15-minute (−15.5, −27.2 to −3.6). Descriptive only: 23.6 is rarely tradeable after confirmation (spec §5).
- **Close holds (Q3):** at 38.2–78.6 on STUDY 4-hour, 1-hour and 15-minute, same-timeframe close holds run 68–83% (levels and controls). Level-minus-neighbour differences on the same and next timeframe run −7.5 to +5.0 points (4-hour 50 same timeframe: −7.5; 1-hour 50 on the next timeframe down: +5.0). Nothing repeats across timeframes.
- **Where pullbacks end (Q1):** no consistent Fibonacci bump. Across both spans and all timeframes, 7 Fibonacci-level cells (not INSUFFICIENT) have an interval excluding zero:
  - 4 positive: 4-hour closes 38.2 +1.6; 1-hour wicks 23.6 +0.7 and 61.8 +0.6; 5-minute closes 50 +0.3;
  - 3 negative: 1-hour closes 38.2 −1.0; 15-minute wicks 78.6 −0.4; USED 1-hour wicks 50 −1.1.
  - None repeats in the other span, and the signs are mixed.
- **Chance check:** 104 of 1,684 descriptive cells have an interval excluding zero. The report's "expected about 168" counts INSUFFICIENT cells, which cannot qualify, so the true expectation is lower. Either way there is no excess.

### Corrections and limits (stated first in the owner report)
- **Many touches could not be scored.** Both 8-point lines often fall inside a single bar, so the bar is ambiguous and excluded. Only 41% (4-hour), 55% (1-hour) and 56% (15-minute) of STUDY touches were graded.
  - The counts-step power table assumed every matched touch would be graded.
  - Detectable differences recomputed from the run's own intervals (80% power, single test / Holm first step):
    - 4-hour: 14–17 / 19–24 points;
    - 1-hour: 7–11 / 10–15;
    - 15-minute: 4–7 / 5–10.
  - Before the run I told the owner 4-hour 10–25, 1-hour 6–15 and 15-minute 3–9. The low ends were optimistic by about 1–4 points.
  - The 15-minute cells could still see an effect of Osler's size (4.6 points) at 61.8 and 78.6, and found none.
- **The ambiguous exclusion is not random:** it drops the widest bars. The close version keeps 1.5–1.9 times as many touches and agrees: no Fibonacci difference.

### Tests and mutation record
- 62 tests in `tests/test_gold_fib_holds.py`.
- Full step: 42 named mutants (`studies/gold_fib_holds_mutants.py`). 37 were caught at first; the 5 survivors were fixed by tests; then 42 of 42 caught (spec §8.2).
- **Suite on the branch before the run:** 1910 passed, 10 skipped, 3 deselected, 16 xfailed.

---

## 2026-12-09 — CORRECTION to GFH-1 (R58): STUDY bars were read without the approved weekend rule

- **What was wrong:** GFH-1 read the raw STUDY files (`leg_data/study/XAU_USD_{D,H4,H1}.csv`, the 15-minute and 5-minute STUDY archives, and weekly bars built from the raw daily). It did not apply the approved weekend rule (`study_weekend_candle_spec.md` §6, owner ruling 2026-10-22), under which Saturday-session candles are dropped and Sunday-session candles folded into the next session.
- **How much of the data it touches** (weekend-session bars in the raw STUDY files):

  | Daily | 4-hour | 1-hour | 15-minute | 5-minute |
  |---|---|---|---|---|
  | 14.4% | 5.9% | 2.7% | 0.8% | 0.3% |

  - The USED files hold none, so the 2021–2026 replication is unaffected.
- **Precedent:**
  - R45 and R52–R55 used the converted archive `research_archive_legs` for daily, 4-hour and 1-hour.
  - R53–R55 used the raw 15-minute STUDY archive, as GFH-1 did.
- **What it means for R58:**
  - **The STUDY cells for weekly, daily, 4-hour and 1-hour were computed on bars the approved rule would remove or merge.** That includes the primary 4-hour and 1-hour cells.
  - The 15-minute primary cells (0.8%) match R53's treatment.
  - The recorded verdict ("no level SUPPORTED") is unchanged in the record: the spec allows no re-run.
  - It now carries this label: **STUDY daily, 4-hour and 1-hour on unconverted bars.** Whether a corrected run should be made is the owner's decision. It would need a new id (GFH-2) and would not be blind, because R58's outcome is known.
- **How it was caught:**
  - BRK-1's first counts run gave 186 graded daily STUDY breaks, against R45's 151.
  - Applying the rule reproduced R45's 151 and 96 exactly, and reproduced `research_archive_legs` bar for bar.
  - GFH-1's spec named the raw files, and neither the independent review nor I checked them against the weekend rule.
- **Prevention:** BRK-1 now converts every STUDY instrument with `history_study_convert.convert` before the span cut. Its counts step prints whether the converted bars are identical to `research_archive_legs`. A mutant that skips the rule is caught by a test.

## 2026-12-09 — GFH-2 RESULT (R59): the corrected Fibonacci re-run gives the same answer as R58

- **What ran:** GFH-2 (`docs/specs/gold_fib_holds_v2_spec.md`, frozen rev 0, sha `a2acefa0…`, commit ca35889). GFH-1's frozen runner, imported unchanged (sha `1d326196…` checked at run time), on STUDY bars converted by the approved weekend rule. Owner: "yes do the corrected fib re-run".
- **Not blind:** R58's outcome was known when this was run. It answers one question only: does the weekend-rule correction change R58?
- **Run:** Wed 9 Dec 2026 3:19 PM PT, `scripts/reality_run.py --no-env --code <worktree> script … full ~/intel_study_archives …/gold_fib_holds_v2_result.md`. Exit 0; project files UNCHANGED by hash. The report is in `studies/gold_fib_holds_v2_result.md`, verbatim.
- **Data check printed by the run:** STUDY converted daily, 4-hour and 1-hour bars identical to `research_archive_legs`: True for all three. Dropped Saturday-session bars: D 137, H4 328, H1 562, M15 581, M5 583. Folded Sunday-session bars: D 204, H4 434, H1 771, M15 902, M5 1,125. USED: no weekend bars, nothing changed.

### Primary (12 cells, STUDY, Holm m = 12 at 10%)

| TF | level | R58 (unconverted) | R59 (converted) | R59 p |
|---|---|---|---|---|
| 4-hour | 38.2 | −6.0 [−17.1, +5.4] | −5.1 [−16.3, +5.8] | 0.439 |
| 4-hour | 50.0 | −2.2 [−11.7, +7.1] | +1.1 [−7.9, +9.6] | 0.834 |
| 4-hour | 61.8 | −0.6 [−10.1, +8.7] | −4.4 [−14.1, +5.2] | 0.443 |
| 4-hour | 78.6 | −1.7 [−10.7, +7.2] | −2.0 [−11.0, +6.6] | 0.697 |
| 1-hour | 38.2 | +2.3 [−4.8, +9.2] | +2.0 [−4.8, +8.9] | 0.627 |
| 1-hour | 50.0 | +1.6 [−4.2, +7.2] | +0.8 [−4.9, +6.4] | 0.816 |
| 1-hour | 61.8 | +0.6 [−4.4, +5.8] | +0.4 [−4.5, +5.6] | 0.885 |
| 1-hour | 78.6 | −5.3 [−10.2, −0.4] | −5.3 [−10.3, −0.2] | 0.085 |
| 15-minute | 38.2 | −2.8 [−7.4, +1.6] | −2.5 [−7.0, +1.8] | 0.343 |
| 15-minute | 50.0 | +0.0 [−3.1, +3.1] | +0.3 [−2.9, +3.4] | 0.870 |
| 15-minute | 61.8 | +2.8 [+0.1, +5.4] | +2.6 [−0.0, +5.2] | 0.103 |
| 15-minute | 78.6 | +0.1 [−2.2, +2.5] | +0.1 [−2.2, +2.4] | 0.954 |

(Level hold rate minus its two neighbours' mean, in points; 90% week-block interval.)

- **No level SUPPORTED; no cell passed Holm** (smallest p 0.085 × 12 is far above 0.10). The largest move from R58 is the 4-hour 61.8 cell (−0.6 → −4.4) and the 4-hour 50 cell (−2.2 → +1.1); both stay well inside their intervals. Every cell keeps an interval spanning or touching zero. Six estimates above zero, six below.
- **USED (2021–2026) reproduces R58 exactly:** the USED sections of the two reports (216 lines) and the USED column of the primary table are identical by `diff`. Positive control: the same diff on the STUDY sections reports 270 changed lines.
- **Chance check:** 92 of 1,684 descriptive cells had intervals excluding zero (R58: 104), against about 168 expected by chance.

### Reading

- **R58 stands with the correction applied.** On gold, Fibonacci levels do not hold more often than the prices next to them, on converted and unconverted STUDY bars alike. The R58 CORRECTION label ("STUDY daily, 4-hour and 1-hour on unconverted bars") is answered by R59: the conclusion does not depend on it.

### Tests and mutation record

- 5 tests (`tests/test_gold_fib_holds_v2.py`). Full suite before the commit: 1,937 passed, 10 skipped, 3 deselected, 16 xfailed.
- 10 mutants (`studies/gold_fib_holds_v2_mutants.py`, scratch copies, `PYTHONDONTWRITEBYTECODE=1`): the weekend rule skipped; daily, 15-minute and 5-minute left unconverted; weekly built from the unconverted daily; each run-once guard removed (spec sha, GFH-1 runner sha, existing report); the sealed check, the forward skip and the before-span refusal removed. **10 of 10 caught** before the pin, and again after it.

## 2026-12-09 — BRK-1 RESULT (R60): neither the dollar nor the big trend changes whether gold's 4-hour breaks hold, once direction and size are allowed for

- **What ran:** BRK-1 (`docs/specs/gold_breakout_drivers_spec.md`, frozen rev 1, sha `cac9a1b1…`, commit 99a093e). Owner: "approve rev 1, then build the breakout study". One run, Wed 9 Dec 2026 4:06 PM PT, through `scripts/reality_run.py --no-env --code <worktree> script … full ~/intel_study_archives …/gold_breakout_drivers_result.md`. Exit 0; project files UNCHANGED by hash. The report is in `studies/gold_breakout_drivers_result.md`, verbatim.
- **Data check printed by the run:** gold D, 4-hour and 1-hour, converted by the weekend rule, identical to `research_archive_legs` on both spans (True × 6). 4-hour graded breaks: STUDY 740 (412 up, 328 down), USED 519. Daily: 151 and 96, matching R45.

### Primary (STUDY 4-hour, 2 cells, Holm m = 2 at 10%, shifted-tag placebo)

| tag | stratified difference [90%] | p | placebo (beats of 200; needed 190) | raw pooled | USED stratified | SUPPORTED |
|---|---|---|---|---|---|---|
| T2 the dollar moved with it (0.5) | +1.7 [−3.9, +7.5] | 0.615 | 42 | +9.0 | +8.8 [+2.3, +15.1] | no |
| T3 with the 13-week trend | +1.1 [−5.0, +7.3] | 0.796 | 38 | +3.3 | +0.4 [−7.6, +8.3] | no |

(Held share with the tag minus without, within direction × break-size band, in points. Held = no close back inside within 18 four-hour bars; overall held share 33.5%.)

- **No tag is SUPPORTED.** Neither passes Holm or the placebo. The detection floor set before the freeze was 12.9 points for T2 and 9.7 for T3 (80% power at 10%); both estimates are far below it.
- **The dollar's raw +9.0 points is break size:** dollar-tagged breaks are bigger breaks, and bigger breaks hold more (R45). Within size bands it falls to +1.7.
- **USED (2021–2026) T2 is +8.8 [+2.3, +15.1]:** learning data only. It may reflect a different era, as the spec warned. It is not evidence for STUDY.

### Descriptive (not evidence; 17 of 79 descriptive intervals exclude zero, against about 8 expected by chance)

- **"Is it news?" — baselined:**
  - Breaks happen 1.34× [1.09, 1.60] as often on release bars as on the same weekday and clock slot in weeks with no release (STUDY 4-hour); 1.97× [1.58, 2.38] in USED. The raw 2.27 overstated it, as the review predicted; part is the clock.
  - Daily: 1.07 [0.71, 1.48], no clear tilt.
- **Release-bar breaks held more in STUDY:** +15.5 [+1.6, +29.6] (54 breaks; it beats 95 of 98 week-shifted placebos). By type: NFP +26.6 (22 breaks); release in the hour before the bar +25.5 (22). USED: +5.5 [−7.3, +18.6].
  - STUDY has only 14 FOMC statements with a time on record (the 2005–2013 table has 78 FOMC rows, most without a time), so FOMC is INSUFFICIENT in STUDY.
- **A quiet range before the break held more, in all four cells, after the size control:** STUDY 4-hour +6.0 [+1.0, +10.9]; STUDY daily +19.4 [+9.5, +30.0]; USED daily +22.6 [+11.9, +34.5]; USED 4-hour +4.9 [−0.9, +10.8].
  - The cut for "quiet" uses the whole span (a mild look-ahead, as the spec labels it), and these are descriptive cells.
  - It is the most consistent pattern in the report, and a candidate for its own pre-registered test with a trailing cut.
- **Q1 against the shuffled null:**
  - The quiet-range share at breaks (1.54) equals its null (1.50). So does the dollar's in STUDY (3.13 vs 3.05).
  - Big moves with no scheduled news sit above their null: 5.76 vs 4.52 STUDY, 5.25 vs 4.50 USED.
- **Held share against the shuffled null:** STUDY 4-hour 33.5% vs 28.6% (5th–95th 25.9–31.8%); USED 29.5% vs 28.5%.
- **Plain split (STUDY 4-hour):**

  | bucket | share of breaks | held |
  |---|---|---|
  | scheduled release | 7.3% | 54% |
  | dollar moved with it | 32.3% | 36% |
  | big move, no scheduled news | 21.2% | 43% |
  | trend after a quiet range | 13.0% | 27% |
  | none of these | 26.2% | 21% |

### Reading

- DESCRIPTIVE: on gold's 4-hour swing breaks, the dollar and the 13-week trend do not change how often the break holds, once direction and size are allowed for.
- Breaks are somewhat more common on release bars than at the same clock time on other days.
- Two descriptive patterns, release-bar breaks and breaks after a quiet range holding more, are leads only. Each would need its own frozen spec, and the quiet-range one needs a trailing cut.

### Tests and mutation record

- 51 tests (17 counts step, 34 full step). Full suite before the freeze commit: 1,971 passed, 10 skipped, 3 deselected, 16 xfailed.
- **57 mutants, rerun after the pin: 56 caught.** C2, the known equivalent, survives. The first full run caught 55: F7, resample weights by tagged breaks only, survived until a test with unequal tagged shares was added.
- Writing the tests found three bugs before the run, all fixed:
  - a floating-point Holm threshold;
  - Q1 needing every tag's data to compute one tag;
  - a shuffle count fixed when the function was defined.

### Note on GFH-1 and GFH-2 (R58, R59): the same floating-point Holm threshold

- The frozen GFH-1 runner, which GFH-2 imports, computes Holm's alpha as `1 − 0.90` = 0.0999…, so a p value exactly on a threshold would wrongly fail.
- **It did not affect either verdict.** Holm stops at its first failure; the first-step threshold is 0.10 / 12 ≈ 0.0083, and the smallest p values were 0.074 (R58) and 0.085 (R59).
- Both runners are frozen and are not edited. BRK-1 uses alpha = 0.10 exactly, and a test pins the boundary.

---

## 2026-12-09 — MERGE: `feat/gold-fib-holds` (R58, R59, R60) into `main` (owner: "merge, then draft the quiet-range test")

- **Scope:**
  - Studies, tests, specs and foundation docs only.
  - The branch touches no protected module, nothing in `scripts/` and nothing outside `Intelligence Framework/` (`git diff --name-only main...feat/gold-fib-holds`, 21 files plus the two docs below). So no team review is required and no live run applies.
  - `main` had not moved since the branch was cut (`git log feat/gold-fib-holds..main` empty), so the merged tree is the branch tree.
- **Suite (Wed 9 Dec 2026, branch with the docs below):** 1971 passed, 10 skipped, 3 deselected, 16 xfailed.
- **Docs updated with the merge:**
  - `foundation/gold_playbook.md`:
    - Fibonacci levels are not barriers (§3, R58/R59);
    - trend and dollar don't change whether breaks hold, plus the quiet-range and release-bar leads (§4, R60);
    - breakouts lean toward release bars, clock-matched (§8);
    - quiet before vs after a break (§9);
    - DFII10 and EUR/USD now fetched for research (§10);
    - two closed-idea rows (§11);
    - the quiet-range lead added to the open list (§12).
  - The trading-foundation SKILL.md count goes from 57 to 60 (research_findings has rows R1–R60, no duplicates).
  - The installed skill is rebuilt from `foundation/build_skill.sh` after the merge.

---

## 2026-12-10 — MERGE: `feat/release-actuals` (RAF-1) into `main`, and install (owner: "yes to all four, build it", then "merge it and install")

- **Why:** the system knew when a US release was due and what was
  forecast, but never fetched what came out. `calendar.csv`'s `actual`
  column has always been blank, because the ForexFactory feed has no actual
  field. The owner asked on Thu 10 Dec 2026 that the system check the
  actual numbers right after each release and keep trying until it gets
  them.
- **What merges:**
  - `release_actuals.py`, PROTECTED by ruling D4, so AGENTS.md now lists 24
    modules;
  - `scripts/scheduled_release_actuals.sh` and
    `scripts/launchd/com.quis.intelligence.release-actuals.plist`, run every
    60 s;
  - `notify.sh` exempts the new `NUMBERS` category from the mute (D3);
  - the new ledger `release_actuals_log.csv` is registered in the backups,
    the header check and the freshness inventory;
  - the spec, `docs/specs/release_actuals_spec.md`, rev 0 plus the §10 build
    notes.
- **Gate 1:**
  - 32 new tests (25 unit tests; 7 that execute the real wrapper under
    /bin/bash 3.2).
  - **12 of 12 mutants caught.** M12 (an uncovered event sends a
    notification) survived the first test version. The test was fixed,
    and M12 was re-run and caught.
  - After every revert, the bytecode caches were cleared and the tests
    passed again.
- **Gate 2:**
  - `scripts/reality_run.py --code <worktree>` against the live BLS API and
    the Fed feed, Thu 10 Dec 2026 about 8:42 AM PT.
  - It reproduced the hand fetch exactly: CPI (November) −0.1 / 3.7 / 0.2 /
    2.9%, all equal to forecast, and FOMC 4.25%, raised, 12–0.
  - Both were marked LATE.
  - FOMC Statement, Projections and Press Conference were recorded NOT
    COVERED.
  - A second run found nothing due.
  - Project unchanged by hash.
- **Suite on the branch with main merged in:** see the commit message for
  the dated count.
- **Install:** only this one plist is copied to `~/Library/LaunchAgents`
  and loaded. `scripts/launchd/install.sh` was NOT run: it loads every
  plist, and would restart the jobs stopped by owner ruling M1.

### Gate 3 — PENDING LIVE CONFIRMATION
- [ ] **First on-schedule fetch:** the first covered release after the
      install (CPI, NFP or FOMC) is fetched on the §5 schedule and sent
      once as NUMBERS, with its ledger rows. The LATE catch-up of 10 Dec's
      CPI and FOMC at install proves the live wiring, not the schedule.
- [ ] **NFP calendar names:** the first jobs-report week confirms that
      ForexFactory's event names match the table in release_actuals.py.
      If they don't, the rows are recorded NOT COVERED, which is visible
      in the ledger.

## 2026-12-10 — Gold only: the FX-pair work removed from the tree (owner ruling)

Owner ruling 2026-12-10: the framework is gold only. The earlier FX-pair
work, its code, data and log entries were removed from the tree; the full
prior log is in git history at commit 9e97244.

### Gate 3 — PENDING LIVE CONFIRMATION
- [ ] **First scheduled BRIEFING after the merge** runs from `main` and
      matches the pre-merge format, with no import error in the day log.
- [ ] **First Sunday HEARTBEAT after the merge** reports gold jobs only and
      raises no attention line about the removed jobs.

## 2026-12-10 — Gold only, round 2: everything left that was not gold removed (owner: "Everything in this repo should be gold only")

Branch `feat/gold-only-2`, built in four worktrees (core, studies, docs, this
log) and merged on the branch.

- **Deleted (git):** `trade_management.py`, `risk_config.py`,
  `session_guard.py`, `exclusions.py`, `excluded_rows.csv`,
  `scripts/trader_review.py` (the idea log; gold plan A2 marked REMOVED),
  `scripts/daily_digest.py`, `scripts/crash.sh`, `scripts/trace/`,
  `storylines.md`, 19 retired study files and their tests, 15 specs, 3
  proposals, 2 markups, `foundation/candidates.md` and `trader_review.md`.
- **Moved verbatim (studies):** the helpers gold studies used from retired
  studies now live in seven `studies/gold_*` modules. Old vs new: 155,190
  comparisons, 0 mismatches; a planted mutant in each module was caught.
- **Protected changes:**
  - `calendar_fetch.py` keeps high-impact USD events only. An unreadable
    USD row now fails closed (it was skipped while USD was display-only).
    Tests: 10 pass; two mutants caught (skip-instead-of-fail, a second
    currency).
  - `oanda_feed.py`: every default instrument is `XAU_USD`. A new test fails
    when one default is reverted.
  - Docstrings only: `news_gate.py`, `market_basics.py`.
- **Frozen gold specs:** five (`gold_breakout_drivers`, `gold_fib_holds`,
  `gold_fib_retest`, `gold_morning_window`, `gold_pullback_fib`) had
  background lines about the earlier pair studies. Those lines were removed;
  no rule, number, cell or verdict changed. Each spec carries a dated note.
  Each `SPEC_SHA` (and the GFH-1 runner lock in v2) records
  old (as frozen and run, git 9e97244) -> new. The result files keep the
  hash each study actually ran against. A one-character spec change still
  fails its test (shown on `gold_morning_window`).
- **Kept on purpose:** `GBP_USD` remains one of the four legs of the
  dollar-basket measure in the BRK-1 gold drivers study (R60). It measures
  the dollar for gold, and removing it would change a completed gold
  result's method.
- **Gate 1:** full suite on the branch: **1013 passed, 2 skipped, 0 failed**.
- **Gate 2:**
  - `reality_run.py script gold_briefing.py --code <branch>` against live
    OANDA, Thu 10 Dec 2026 10:34 AM PT: exit 0, empty stderr, project
    UNCHANGED by hash. The output was byte-identical to `main`'s run in the
    same minute.
  - The new `calendar_fetch` on the live ForexFactory feed, written to a
    scratch path, returned 8 rows, all USD. They were identical to the 8
    USD rows of the live `calendar.csv`.

### Gate 3 — PENDING LIVE CONFIRMATION
- [ ] **First Sunday calendar fetch after the merge** writes USD rows only,
      and the BRIEFING's calendar lines read normally.

## 2026-12-10 — BRK-1b RESULT (R61, replacing R60): the dollar measured without the last non-gold pair; same verdict (owner: "remove GBP_USD too", then "Re-run without it")

Branch `feat/brk1b`. The owner asked for GBP_USD to go as well. It was the
fourth leg of BRK-1's dollar basket (R60). Offered the choice between
deleting BRK-1 and re-running it, the owner chose a re-run with three pairs,
and the permanent deletion of the archive's GBP files.

- **What changed:** BRK-1b = BRK-1 rev 1 with one change, T2's basket
  `(r_USDJPY − r_EURUSD − r_AUDUSD) / 3`. Spec
  `docs/specs/gold_breakout_drivers_v2_spec.md` (§0 states the change),
  frozen 5ae3e09, sha `521433fa…`. The spec, runner, tests and mutants were
  moved with `git mv`. BRK-1's result file was removed; all of BRK-1 is in
  git at 5cb485c. **Not blind:** R60 was known before the spec was written.
  The 0.5 threshold was kept, so nothing was tuned to it.
- **Before the freeze (all through `reality_run.py --no-env --code
  <worktree>`, exit 0, stderr empty, project UNCHANGED by hash):**
  - **Counts:** gold's bars and breaks are identical to BRK-1's (4-hour
    STUDY 740, USED 519; daily 151 / 96). Only T2 moved: it tags 271 STUDY
    4-hour breaks (BRK-1: 276).
  - **Detection floor:** T2 SD 5.3 points, so 13.1 points are detectable
    (BRK-1: 12.9). T3 is unchanged at 9.7.
  - **Mutants:** 59 (BRK-1's 57, plus C23 "divided by four" and C24 "a fourth
    pair"). 58 caught; the survivor is C2, the known equivalent mutant.
- **The run, once, Thu 10 Dec 2026 10:54 AM PT:** exit 0, stderr empty,
  project UNCHANGED by hash. The report was copied verbatim to
  `studies/gold_breakout_drivers_v2_result.md` (runner sha `56d010ed…`).
  - **No tag SUPPORTED.** Dollar −1.3 [−6.9, +4.3], placebo beaten 44 of
    200; USED +5.4 [−1.1, +11.7]. Trend +1.1 [−5.0, +7.3], as R60.
  - **DESCRIPTIVE, the same verdict as R60:** the dollar and the big trend
    do not change how often gold's 4-hour breaks hold, once direction and
    size are allowed for.
  - **Differences from R60, all in the dollar cells:**
    - STUDY dollar +1.7 → −1.3;
    - USED dollar +8.8 (excluded zero) → +5.4 (spans zero);
    - the descriptive "dollar moved 1 ATR or more" +11.6 → +17.8
      [+7.7, +27.3] on STUDY 4-hour, +3.2 (spans zero) on USED.
  - Release-bar, quiet-range and trend figures are identical; they do not
    use the dollar.
  - 17 of 78 descriptive intervals excluded zero, against about 8 by chance.
- **Records:**
  - `research_findings.md`: R60 is now a one-line pointer, "superseded by
    R61", and R61 holds the result.
  - Updated to cite R61: `gold_playbook.md`, `chart_reading_method.md`,
    `capability_inventory.md`, the trading-foundation SKILL.md, the specs
    and studies READMEs.
  - `studies/leg_data_report.md`: the dropped pair's lines were removed,
    with a dated note.
  - `markups/gold_forward_calls.md` still cites R60 as it was written at the
    time of that call.
- **Archive (`~/intel_study_archives`, outside git; permanent):**
  - Deleted all 28 GBP files: 6 GBP_USD legs in `leg_data/`, 3 in
    `research_archive_legs/`, and every GBP_AUD and GBP_JPY file.
  - Removed the 5 folders that held nothing else (`m15_study`,
    `modern_data`, `research_archive`, `session_movement_data`,
    `us_event_reaction_data`), with their hash files.
  - Stripped the GBP entries from `leg_data/data_hashes.json` and
    `research_archive_legs/manifest.json`.
  - Checks:
    - before vs after hashes: 501 → 468 files; the other 466 files are
      byte-identical;
    - 0 GBP names or text remain;
    - BRK-1b ran after the deletion, so it needs none of the deleted files.
- **Left on purpose:**
  - this log's round-2 entry naming GBP_USD (the log is append-only);
  - the BRK-1b runner's docstring, which names the removed pair. Editing it
    would break the runner sha the result records.
- **Gate 1:** full suite on the branch: **1013 passed, 2 skipped, 0 failed**
  (the 2 skips are the gitignored ledgers a worktree lacks). Two basket
  mutants were checked by hand before the mutant run: each made the tests
  fail.
- **Gate 2:** `reality_run.py briefing --code <branch>` and the same on
  `main`, Thu 10 Dec 2026 11:00 AM PT, against live OANDA. Both exited 0
  with empty stderr and the project UNCHANGED by hash. The two BRIEFINGs
  were byte-identical. No protected file changed.

## 2026-12-10 — BRK-1b runner docstring: the last named non-gold pair removed (owner: "remove the GBP mention from the runner docstring too")

Branch `feat/brk1b-docstring`. One line of the module docstring of
`studies/gold_breakout_drivers_v2_study.py` changed, so the file's sha256
changed. The code did not change.

- **Runner sha256, old → new:**
  `56d010ed2291b8e56131ca876e7889eba40a747e1825c8e9b9cf18a43310f22f` →
  `45e636959d0b6021c0eb3a529db8da0504eb1d63e10815720cb543637744d8d5`.
  The R61 result (`studies/gold_breakout_drivers_v2_result.md`) was
  produced by the old file and records the old sha; it is left verbatim.
  The old file is `main` at `9188488` in git history.
- **Same code:** the two files' ASTs, with the module docstring removed,
  are identical. Control: flipping one leg's sign in the new file made the
  comparison report a difference.
- **Not re-run:** the frozen run is run-once and its result stands; no
  number in R61 depends on a docstring.
- **Still naming the pair, on purpose:** this log's earlier entries (it is
  append-only). The result file and the spec name no non-gold pair.
- **Gate 1:** full suite on the branch, 1013 passed, 2 skipped.
- **Gate 2:** Thu 10 Dec 2026 3:51 PM PT. `reality_run.py script … counts`
  on the real archive, old runner (`main`) and new runner (branch): both
  exited 0 with empty stderr and the project UNCHANGED by hash; the two
  outputs were byte-identical (5555 bytes). `reality_run.py briefing`,
  branch and `main`, against live OANDA: both exited 0, empty stderr, no
  failure marker, UNCHANGED; the BRIEFINGs were byte-identical.

## 2026-12-11 — Studies reorganized into topic folders (owner: "B, go ahead", then "yes, approved, go ahead")

Branch `feat/studies-reorganize`, from `main` at `faeacc9`. Design
`docs/specs/studies_reorganization_design.md`, plan
`docs/specs/studies_reorganization_plan.md`. No study's logic, numbers or
output changed; no live module, scheduled script, launchd file or ledger
changed.

- **What moved:** all 82 files of `studies/` (README aside) into 11 topic
  folders (`shared_tools`, `event_tables`, `getting_data`,
  `timing_and_move_size`, `pullbacks_and_fibs`, `lower_timeframe_structure`,
  `breakouts_and_levels`, `news_and_releases`, `candle_patterns`,
  `briefing_alert_design`, `rule_screens`), with `git mv`. 21 coded names
  became plain ones (`ccd1_*` → `alert_*`, `gold_gls1_*`/`gold_ltf_*` →
  `gold_lower_timeframe_*`, `brk1_data.py` → `dollar_and_real_yield_data.py`,
  `gold_m15_study_data.py` → `gold_15_minute_study_data.py`,
  `gold_program_screen.py` → `gold_strategy_screen.py`, `leg_data_report.md`
  → `gold_and_dollar_data_report.md`), and 7 test files to match.
  `studies/MOVED_FILES.md` lists every old path; this log's earlier entries,
  the frozen specs, two dated reports and the run records inside result files
  keep their old paths on purpose.
- **How studies find each other now:** `studies/shared_tools/study_paths.py`
  (project root, the folder list, `find(name)`). Each study changed only its
  header loader lines, its project-root and event-table path lines, renamed
  import lines and its module docstring; named exceptions: `check_code_pins`
  in `gold_session_study.py` now finds the pinned files through
  `study_paths.find`, and `GFH1_RUNNER_SHA` in `gold_fib_holds_v2_study.py`
  follows the moved GFH-1 runner.
- **Line-level check:** every changed line of the 53 moved `.py` files,
  `faeacc9` → branch, classified: loader 98, mutation-script paths 76,
  module docstring 83, root path 48, event table 38, renamed import 22,
  named exception 10, **other 0**. Control: a planted one-character body
  change (`MIN_YEAR_N = 19`) was reported as 2 "other" lines.
- **Pinned and unchanged:** `gold_session_runner.py`, `gold_session_data.py`
  and `history_study_convert.py` are byte-identical (git R100) and equal their
  `CODE_PINS`; so are the three detectors, `gold_rule_costs.py` and
  `broker_financing_probe.py`.
- **GFH-1 runner fingerprint, old → new:**
  `39d3a439c0b4f60d6c0fc3023ef694731b8d46ec295c3dd002be457f7ebbedc6` →
  `e217029e1eec7bcee7d7ae57d15133896b8b3fee3c36567a13eab5688240b5cf`
  (only its spec-path, event-table and loader lines changed). The existing
  test `test_pinned_gfh1_runner_is_the_file_on_disk` failed on the move until
  the pin was updated. GFH-2's full mode is run-once and was not re-run.
- **A weakness the move introduced, and fixed:** the data-fetch guard and the
  three 15-minute/subhourly fetchers measured "the repo" as the folder above
  their own, which after the move was `studies/`; tests showed all four
  letting a `docs/data` output folder through. They now use
  `study_paths.PROJECT_ROOT`, and tests refuse an output folder anywhere in
  the project (with `os.makedirs` stubbed so a failing guard writes nothing).
- **Not re-run:** run-once studies stay as run; only their non-final modes
  were compared (below).
- **Gate 1:** full suite on the branch, **1038 passed, 2 skipped** (the two
  skips are the ledger-header tests; the worktree holds no ledgers). New
  tests: `test_study_paths.py` (6), `test_study_folders.py` (7),
  `test_plain_file_descriptions.py` (2), `test_no_dangling_study_paths.py`
  (4), and one each in `test_gold_levels.py`, `test_week_ahead.py` and
  `test_gold_fetch_guard.py` (+3 parametrized). Each was shown able to fail
  on a planted fault: unknown folder, duplicate file name, old loader line,
  old mutation-script path, event-table default in the study's own folder,
  old live-import prefixes, old fetch-guard root, old session-report path,
  a jargon first line (and the same check on `faeacc9` found exactly the four
  files the design named), a dangling path in a document, a deleted or wrong
  MOVED_FILES row, and removed de-duplication in `study_paths`.
- **Gate 2 (reality runs, all through `scripts/reality_run.py`, each exit 0,
  empty stderr, project UNCHANGED by hash):** eight studies run from `main`
  at 11:58 AM PT and from the branch at 12:49 PM PT, Fri 11 Dec 2026, on the
  real archives: `gold_move_size_study`, `gold_breakout_study`,
  `gold_pullback_depth_study`, `alert_arrival_calibration`,
  `alert_levels_prototype counts`, `gold_release_window_study counts` and
  `gold_fib_holds_v2_study check` printed byte-identical output;
  `gold_session_study` differed only in its two "run start (UTC)" lines (and
  passed its code-pin check through `study_paths.find`).
  `gold_fib_holds_mutants.py` from its new folder: "42 of 42 caught", stdout
  identical to `main`'s. `reality_run.py briefing`, `main` then branch, 12:51
  PM PT: no failure marker, both 1300 bytes, byte-identical.
- **Live path:** sha256 of the 9 live modules, `scripts/launchd/*`, the
  scheduled wrappers and every script they call (26 files) identical on
  `main` and the branch (control: a mismatched pair was reported different).
  The branch's only CSV changes are the four event tables, moved unchanged
  (R100).
- **Fingerprints of the 45 study files whose bytes changed** (the old bytes
  stay at `faeacc9` in git history):

| File (new path) | sha256 at faeacc9 | sha256 now | Lines that changed |
|---|---|---|---|
| `studies/getting_data/dollar_and_real_yield_data.py` | `7c6e2861dbaff5db6e3fd089afb663f2c1185648855252184d0c8c42970bd37f` | `4357cb63617f06d97788af30f9d5ffba726c66f9529d4106c1ff21f9c45f51f9` | loader, module-docstring |
| `studies/candle_patterns/candle_pattern_occurrence.py` | `ad7e70d9e92e55beaecffda81282d03b347dc8ac93976cbb69b6d8157791b8de` | `d4f773025bf16a3441b3fbad86c65756025e0413a66fce35247d07464c63ba71` | loader, root-path |
| `studies/briefing_alert_design/alert_arrival_calibration.py` | `ecf80d3a89a4eebcd692a61dfed1531752d6bfb97acec9a1dd3493997042c273` | `bac8d0d10f7b3fb25fa7b2e566feb1a1ccf2828972ef06407e7ab83806fbdcc5` | loader, module-docstring, renamed-import, root-path |
| `studies/briefing_alert_design/alert_arrival_last_week.py` | `bb3d38c7ce3130074d10c2f52c99180cf3495c8c27ad1955813f6e43d25c2354` | `7bce30b11664534b1c977e768a2f1aa69e120001462eb191a47e90f530d4d56c` | loader, module-docstring, renamed-import, root-path |
| `studies/briefing_alert_design/alert_count_budget.py` | `db02c9d05c567c3a23494c5fc230615c43444587c0da145fb5230155a6d86cb3` | `c9651b5397605a7e09d18cf62a19a31c3ca7027403b26524d637d790e7f86fc1` | loader, module-docstring, renamed-import |
| `studies/briefing_alert_design/level_break_alert_budget.py` | `078ffbe51eecc1e5c647fecd25e8b9af0a37b5c0ee716a15f33b4c0897398941` | `9bb03c93d81446bf0a4a8825c524dafeb21ab1aca6ceb3f9ac6515c8eb375284` | loader, module-docstring, renamed-import |
| `studies/briefing_alert_design/alert_levels_prototype.py` | `9634cbca51303057174821baad5ac09af55d9f20094632f5ff6b3daa65bb357f` | `149e8c3988643f1b6f0d26a5d86c6ccac33ff12582ec78d28383c5221a9e04db` | loader, module-docstring, root-path |
| `studies/news_and_releases/gold_2026_release_reactions.py` | `80a72581cd9b8f5da4f1227049597995e766718ab0d59b3aaa78fc2623c9b8c7` | `f75bcb69d073e6132607c56a6ad3d9b86bfb8adfd3f90a891ac39d30a10dd565` | event-table, loader, root-path |
| `studies/breakouts_and_levels/gold_breakout_drivers_v2_mutants.py` | `8a3e2cddf036660c310ce337e0f6c8378681a76319466a7629b06f178960735a` | `c9f77347e0f5e9f0b71ae185cb6f9c478b82f83cadfdd585f6e49f4a5d21f627` | module-docstring, mutants-path |
| `studies/breakouts_and_levels/gold_breakout_drivers_v2_study.py` | `45e636959d0b6021c0eb3a529db8da0504eb1d63e10815720cb543637744d8d5` | `c9e17aa586ec8efee694b346cf6f992644226956437ace5ea5a4a0a746de14cf` | event-table, loader, root-path |
| `studies/breakouts_and_levels/gold_breakout_study.py` | `1f04a0c994c7f543a71e50c46be462f88bc1e6247337202ed390094a6d9d3327` | `5584d01f65210727c10b175b4fb5624334a16faa593cc7c7c96910f9516e5626` | loader |
| `studies/pullbacks_and_fibs/gold_entry_all_setups.py` | `27995a2d3590ba3611e50612d43f7b00f36512c013ff1b99a91c3aa23f3c7e20` | `0beb560a93f31daf213377d40de30fced310fa2ac425002cfb5cea5f9cba3f6e` | loader |
| `studies/shared_tools/gold_fetch_guard.py` | `ad3b9d59df1007b415b25674a70969569fe88d355542781f5c2a839bba8adbfb` | `a8ef8e76efae2f6d14035faaed7d5e637d3f15e5b158dc1cf455834babc34e1a` | loader, module-docstring, root-path |
| `studies/pullbacks_and_fibs/gold_fib_holds_mutants.py` | `2e151d7b781c8c9488d4297416c36342ba1b91c0db9425d03fb75686480350a5` | `a85cd175ec901835c82bd98260bdad3c67d1a36b877543dfc78506bca8670420` | module-docstring, mutants-path |
| `studies/pullbacks_and_fibs/gold_fib_holds_study.py` | `39d3a439c0b4f60d6c0fc3023ef694731b8d46ec295c3dd002be457f7ebbedc6` | `e217029e1eec7bcee7d7ae57d15133896b8b3fee3c36567a13eab5688240b5cf` | event-table, loader, root-path |
| `studies/pullbacks_and_fibs/gold_fib_holds_v2_mutants.py` | `09235b3c874f00ee2e2c5fafc6e5fbad8fc255da66c963541ada5c77d79a5642` | `6ff9f942f2071d92d38cb77d69ad55cda0e70836684e4ed1e11786ada067e22a` | module-docstring, mutants-path |
| `studies/pullbacks_and_fibs/gold_fib_holds_v2_study.py` | `eb87e0a503a1aad721341d4203639d209b3fbe6117768c79380b55b70ea6a0d2` | `0090160a28398f15ca65f198abf23b4852a6fb2af8a6f74acb05db9d98131781` | loader, named-exception, root-path |
| `studies/pullbacks_and_fibs/gold_fib_retest_mutants.py` | `a19bdbd42e4bac86600722bae2d6f16e2195167d8f658b47e31b7bee563da14d` | `8c78c355eeee83b6fe3fd35b9064b564be3d2c260f3b57d0b1e94c4681b5d1e3` | module-docstring, mutants-path |
| `studies/pullbacks_and_fibs/gold_fib_retest_study.py` | `8b168cfc02378293034e181a40c40dfc7c2078cad3db65fefa1c0cf76de6d21d` | `afa2c1ce67f01c72d12d989afbcfa5299d6c8dd73177a4b68e6cd273dcce1f3a` | event-table, loader, root-path |
| `studies/lower_timeframe_structure/gold_lower_timeframe_inputs.py` | `09fac74bae88212f67983bf879c57fa0de71987aab99950ab7462c00ecae3ad8` | `177054b5ec5a3aaf5af0048bea00f976c5d40a9f046e83f47a2809085c373675` | loader, module-docstring |
| `studies/lower_timeframe_structure/gold_lower_timeframe_volatility.py` | `fb0d269f437d57dfda15dfc960aedffa14b2735e95afee2a9bbb4f4f5038e678` | `799b753da53d1e047bb214c3c839c825f04c68ba553e78ad51bcf698068ba758` | loader, module-docstring, renamed-import |
| `studies/lower_timeframe_structure/gold_lower_timeframe_window_financing.py` | `7b0b8e66c25593ab77fdcfd3f76aeb40fb761cc5c2e507541c9a23b8bc57a538` | `e6f8f45931a6fea850e0d0f89a2afc10daf3163bdca7deaf47284d4bcd355c72` | loader, module-docstring, renamed-import |
| `studies/lower_timeframe_structure/gold_lower_timeframe_structure_study.py` | `2d3b17021921ca606a76813de70522a328fd892db39805b196589c94057caa0c` | `59d273811bc076b28d25d1fcbb5c58c3651f710828e76c1affd92b597ac56daa` | loader, module-docstring, renamed-import |
| `studies/getting_data/gold_15_minute_study_data.py` | `8a150060aee8d9d7befc821de30934f413cfb9694ee5d9f368052aae3ba9a368` | `f67335617801b7297ff6bca3bcd51b158165f865349c4373c0f73b82ea447005` | loader, module-docstring, root-path |
| `studies/timing_and_move_size/gold_morning_window_study.py` | `9ee6d59d17688e85bba23c2afcc5e59eca48b5c0772066c44bf60e61bf9188d1` | `344bf34a587e92dc1898b9eee5f5661bd753dbcf78f64a369795e169f6a3fdee` | event-table, loader, root-path |
| `studies/timing_and_move_size/gold_move_size_study.py` | `ce8465ecc10b1bbf4944fe524c04aa560b04406f8b489b48dac5cb42c51e7e02` | `fe4c0239b60761de18f8f68bbf93202f06579db094bddaa85d3e079365b4dc14` | loader |
| `studies/shared_tools/gold_oanda_client.py` | `f9ec63b665f4a0c9197b2eb8f873b6087f4d71e96fc248236704e8dc93f19c24` | `dac7d6544c7cf41945729be2f445d08a910a8006e251b3fcf797504a7e5f6b47` | module-docstring |
| `studies/rule_screens/gold_strategy_screen.py` | `892871896f9a027215783be77dfd1a4a7af5d4757021fd32bd35a825550a007a` | `ea3d74b80210bf3a8775789aad9f1d93f209de417a41e2cfe9a95728e433a1e9` | loader, module-docstring, root-path |
| `studies/pullbacks_and_fibs/gold_pullback_depth_study.py` | `c855e3b1986db6dd471e0ca97a34c961b0d45e08c405d19637e909fdecbec51e` | `c12392376bd7674d266554f845fc5128394e7a1ae0942b65c76f3a0140970797` | loader |
| `studies/pullbacks_and_fibs/gold_pullback_fib_mutants.py` | `bfae9a75e2251be7fe3ecde26d1b33d287dcfd884dc57c9c6a93c1b6c99d90b2` | `0c9126a3a1797a442ea22f2cbe01ffd9fc900c88cd5c75137a3224c6d7213166` | module-docstring, mutants-path |
| `studies/pullbacks_and_fibs/gold_pullback_fib_study.py` | `f56a8a007be49dc5097d4c85624de44691bac814e9c3f2f134c8d36862777423` | `cbf592eb6232bb7c26fa286c1715d4ee66f94969bec748ae247577c502b7af90` | loader, root-path |
| `studies/pullbacks_and_fibs/gold_pullback_tf_mutants.py` | `d81ad90424c4799541e583929209043b69da00ed5fffa8314c2e9635c1d67527` | `a70141c81ba1dd2a09cea08e036fd0e31b846158f80e289de87366533793457f` | module-docstring, mutants-path |
| `studies/pullbacks_and_fibs/gold_pullback_tf_study.py` | `7126741e6e0aab9cd12785bea6a4e550c78a9cbc3d23c285aa14d0c298309208` | `13c53ed4adb3c96b0af272cd7b4f5e3fac594e7b7df57ded7df43f16b60c8d24` | loader, root-path |
| `studies/news_and_releases/gold_release_window_study.py` | `43632a7168988f6901bdb9e52233adbb1aded4b44e48b036b79eae5eff7aadc5` | `ef524a2fe47205e9e1ba9c25806b7ca2e53677fe1f30abfa4cc0422570370ee1` | event-table, loader, root-path |
| `studies/breakouts_and_levels/gold_round_levels_study.py` | `20bcfbaee93639633fc47aa2f461b3eb5c800d3e760ae8d4d6a8b6965885c17f` | `9b7ff8e4db34d1f7f75567d410cc9ac1b6990032d26d5b3cdf813a679d9f8366` | event-table, loader, root-path |
| `studies/timing_and_move_size/gold_session_study.py` | `06dcb8de98956973862f86bf5654b2007ed41e1fa1c412b377778fa84466f0dc` | `1a8810e83989c2d7749a623a5d25d0fca6f97f4aa1b2ea24df58eab89d6a40bb` | loader, named-exception |
| `studies/getting_data/gold_spread_windows.py` | `820a4ef8803c09ef3a6643aeda442091d3db8d3202baac79d1dd2530628215a9` | `8f705bb4fcd6deb02be40a7be0d9fdf073d6fac7df18096bbf5b1b4a6b78f25c` | loader, root-path |
| `studies/pullbacks_and_fibs/gold_structure_entry_mutants.py` | `39d216444e7402c15434601626214276b6f0a727da55093d050191327ae576d1` | `bf09ffd294b827b5868d6d2f3e50ebdb3a6c9b6ee95546f7e87270818ac8d92e` | module-docstring, mutants-path |
| `studies/pullbacks_and_fibs/gold_structure_entry_study.py` | `f92869661296cda61306d92513d11736ebe8e1fd7ebed83813ac186d5506b204` | `58daef19f1d63e1d97333b5b73c85be13d3055cfbdf8123f9bfc5ec7a374030f` | loader, root-path |
| `studies/getting_data/gold_subhourly_probe.py` | `f9d3f53c4be1d1a9e16aa39ed2a3a169b0de7fab2cc2971f105dd708ded0a262` | `cfda590565309f9858d77eebb21b3559f4b617633782033af673e658ea82e801` | module-docstring |
| `studies/getting_data/gold_subhourly_study_data.py` | `ef41dee1fd4c188582bcdfc3c69f60267d837dc1ad39f9cb0104d3e46a90d58c` | `0d8a7fec9ec0d1e8403cdae4f2d3ed3fb56eb6ecf44a05a0e8e9379c43d12570` | loader, module-docstring, root-path |
| `studies/getting_data/gold_subhourly_used_data.py` | `2cc049d2134786f690598a2d29345c10ca063ae835f6fecd6bc922139cec4952` | `d89d2ab046b81e59169dab195dca7cc365e6506682cece160070b5f1fe86c3b6` | loader, root-path |
| `studies/shared_tools/markup_swings.py` | `480b45bbaf23e3e36bad087237403ad02ed2e485c7871b59e368aeca08ed3347` | `df581ceee3a7d2a09052e5670156180f67fbae4a0f9920f69cfb7faf6e0bd8fc` | loader, root-path |
| `studies/getting_data/metals_availability_probe.py` | `9d0467b21e66f5c84e8e89cd6f9a5f6d322fe8d4d6fd92eea82be8f9274d3f3e` | `c06edf4543035352386941d3b833d4b2c7e2040508add5ce8ce25555deff40f8` | loader, root-path |
| `studies/timing_and_move_size/timing_claims_sweep.py` | `c913d43f319a25a4e042367553a451834e76242bd35f783cf9240eabd7af2974` | `6d108eb31ed2b1639b0513601e597a27fc75a1cfc30e74d5792de344cc609eb2` | loader |

---

## 2026-12-11 — Studies reorganization: fixes from the independent review

An independent reviewer read the whole branch (faeacc9..1c9c7e2) after the
entry above. It found nothing critical and one important problem; one of its
minor points was re-graded to important on effect. Both were fixed on the
branch before merge, each with a test that failed first.

**1. The studies map stated four verdicts more strongly than the record.**
`studies/README.md` says its verdicts are copied in short from
`foundation/research_findings.md`. Four were not:
- R52 dropped "at the REFUTED line".
- R54 called every cell but 5-minute inconclusive. The record has 1-hour C
  INSUFFICIENT (12 pairs).
- R55 dropped "qualified": the comparison was biased against the structure
  entry, and it is not shown to be worse.
- R61 dropped "once direction and size are allowed for".

The map also cited R39, R43 and R44, which are not rows on record (they were
removed 2026-12-10). All are corrected. The new `tests/test_studies_map.py`
requires every R-number the map cites to be a row on record. It also requires
every short verdict to keep the record verdict's status words (REFUTED,
INCONCLUSIVE, INSUFFICIENT, SUPPORTED, DESCRIPTIVE, UNINFORMATIVE, SUPERSEDED)
and its listed qualifiers.

**2. Old study paths left in study docstrings and in tests.**
- Three study docstrings named old paths. One was a usage line that fails if
  copied: `python3 -I studies/candle_pattern_occurrence.py`.
- Twenty test files named their study by its old path, or by a path that
  never existed (the alert calibration study named without its folder, written
  by this reorganization's rename step).

All now name current paths. Two new tests in `tests/test_no_dangling_study_paths.py`
require every studies/... path in a study's docstring, and in tests, to exist.
A path listed as moved does not count. Body lines keep their words (§4.2).

**Evidence (all observed Fri Dec 11 2026, 1:00–1:15 PM PT, branch worktree):**
- RED first. The map tests failed on R39/R43/R44 and on R52/R54/R55/R61. The
  path tests failed on 4 docstring paths and 24 test paths.
- GREEN after the fix.
- Mutation checks. Each was confirmed applied (`git diff --numstat` 1/1),
  then restored (`git diff --numstat` empty, `__pycache__` cleared), and the
  test went green again:
  - R54 verdict reverted: caught.
  - "(R43)" re-cited: caught.
  - One test docstring path reverted: caught.
  - One study docstring path reverted: caught.
- **Code unchanged in the three study files.** Their syntax trees, with
  docstrings blanked, are identical before and after. The control (a planted
  extra statement) was reported as DIFF for all three. The only docstring the
  code reads is `gold_morning_window_study.py`'s, which is printed on a usage
  error and now names the current paths. Normal output cannot change.
- Full suite: **1042 passed, 2 skipped**. The skips are the two ledger-header
  tests, which have no gitignored ledger in a worktree.

**New fingerprints** (sha256; "before" is the table above):

| File | Before (1c9c7e2) | After | Change |
|---|---|---|---|
| `studies/candle_patterns/candle_pattern_occurrence.py` | `d4f773025bf16a3441b3fbad86c65756025e0413a66fce35247d07464c63ba71` | `ca37579e594b1387676f3c3cc24f9ce0a54bae87f733bce01240a71d9e4d79ab` | module-docstring |
| `studies/news_and_releases/gold_2026_release_reactions.py` | `f75bcb69d073e6132607c56a6ad3d9b86bfb8adfd3f90a891ac39d30a10dd565` | `edd8a52320e655beb436b11db9eda65885260b0dd1af3919fad7799c32c736af` | module-docstring |
| `studies/timing_and_move_size/gold_morning_window_study.py` | `344bf34a587e92dc1898b9eee5f5661bd753dbcf78f64a369795e169f6a3fdee` | `fedba593001cd7fc13daed1dcd8badd365c4c99c61db73ffd8bde66b4d69f604` | module-docstring |

**Deferred, not fixed (reviewer's minors):**
- `tests/_paths.STUDY_DIRS` is unused, and computing it puts the study folders
  on every test's import path. No module names collide today.
- The new tests have textual blind spots: how the mutation scripts write
  their mutants, unusual spellings of an event-table default, and the imports
  of exempt files.
- The installed skill keeps the old paths until `foundation/build_skill.sh`
  is run from main after merge.

---

## 2026-12-11 — Studies reorganization: one test failed on merged main, fixed before push

**What happened.** After the local merge (489db24, 1:25 PM PT) the suite on
main gave 1 failed, 1043 passed: `test_every_study_folder_is_known`. The live
checkout holds an empty, git-ignored `studies/data_cache/` folder, which a
worktree never has, and the test counted it as an unknown study folder. The
branch run (1042 passed) could not have seen this. Nothing had been pushed.

**Fix.** The test now counts only folders that hold at least one file (git
keeps no empty folders). New test `test_an_empty_folder_is_not_a_study_folder`
failed first (helper missing), then passed; it also shows that one file in a
leftover folder makes it count again, so a real unknown folder is still caught.
With an empty `studies/data_cache/` planted in the worktree: 8 passed.
The empty folder itself is left in place (the owner's to delete).

---

## 2026-12-14 — CORRECTION: main has failed two tests since the empty folder was deleted

**The overclaim.** On 2026-12-11 main at 421f8e5 was reported green (1,045
passed) and pushed. That run was real, but it was made while the live checkout
still held the empty folder the entry above names. The folder was deleted
afterwards on the owner's word, and the suite was not run again. From that
moment main failed two tests, and so did every worktree made from it.

**Observed 2026-12-14** (live checkout, main at 421f8e5, and again in a
worktree): `tests/test_no_dangling_study_paths.py`, 2 failed, 4 passed.
`test_every_named_study_path_exists_or_is_listed` objected to the folder path
in the entry above; `test_tests_name_study_paths_that_exist` objected to the
same path in a comment in `tests/test_study_folders.py`. Both tests were
right: the path no longer exists. No live code is involved; the scheduled
jobs do not run tests.

**Fix** (branch `fix/data-cache-path-tests`). The folder is listed in
`studies/MOVED_FILES.md` under "Removed earlier", with why it has no commit
(it was never tracked). The test comment no longer names the path. This log
is append-only, so the entry above keeps its words. Nothing creates the
folder: a search of the project's code found no other mention.

**Checks.** Before: 2 failed (above). After: the two test files, 14 passed;
full suite in the worktree, count in the commit that adds this entry.

**Lesson kept.** A full run made before a deletion says nothing about the
tree after it. The suite is run again after any change to the checkout,
including removing a file git does not track.

---

## 2026-12-16 — The information desks built (branch `feat/information-desks`, not merged)

**What was built.** Six desks that each write one row every weekday morning
gold is open to a new append-only ledger, `desk_reports.csv`, and a
plain-English page, `logs/desks/latest.txt`. Design:
`docs/specs/information_desks_design.md` (owner-approved 2026-12-14); plan:
`docs/specs/information_desks_plan.md` (owner-approved 2026-12-16, "yes to
both, go ahead").

| Desk | Rule id | What it does |
|---|---|---|
| Rates | `RATES_v1` | 10-year real rate against five published days earlier; 0.05 points |
| Dollar | `DOLLAR_v1` | The dollar against three currencies over five daily closes; 0.5% |
| Positioning | `POSITIONING_v1` | Managed-money net long as a share of open interest, week over week; 1.0 point |
| Chart | `CHART_v1` | Last daily close against the close 65 daily bars earlier |
| News | `NEWS_FACTS_v1` | Facts only: the latest release figures and what is due |
| Evidence | `EVIDENCE_FACTS_v1` | Facts only: the release window (R57), the volatility third (R50), four reminders |

The four lean rules are frozen. They were written before any outcome was
looked at and nothing has tested them: each lean is an INFORMED PRIOR, not a
recommendation. Nothing grades them yet (that is the next project). The new
code is `desks/` (eleven files), `scripts/run_desks.py`,
`scripts/scheduled_desks.sh` and a fifth launchd schedule file. The job is
NOT installed: nothing runs until the branch is merged and
`scripts/launchd/install.sh` is run. No protected module was edited. The
desks send no notification.

### Claims

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | The full suite passes on the branch | VERIFIED | 2026-12-16, worktree at f49f6be: `1266 passed, 3 skipped, 3 deselected` (the skips are the three ledger-header checks: a worktree has no ledgers) | The same suite gave 1 failed twice during the build (below) |
| 2 | Each frozen threshold, sign and look-back is pinned by a test | VERIFIED | 50 single-line mutants, each confirmed applied (numstat 1/1), each restored from git with caches cleared: 48 caught on the first run | Two survived (below) |
| 3 | The two surviving mutants are now caught | VERIFIED | M27 (the page's underscore cleaning) and M37 (the wider release window when two kinds share a minute): a test added for each, then both mutants CAUGHT; after restore the desks' test files gave `217 passed` | Yes: both survived first |
| 4 | The three sources answer and parse | VERIFIED | `pytest -m integration tests/test_desks_sources.py`: `3 passed` against the real Treasury, CFTC and OANDA | The parsers refuse a reply that is not the table (11 unit cases) |
| 5 | A real run writes six rows with real figures and changes nothing in the project | VERIFIED | Reality gate below | The first attempt ran nothing and was read as a failure (below) |
| 6 | The page's rates figures match the Treasury's own table | VERIFIED | Fetched separately with curl: 12/15 2.77, 12/08 (the sixth published row) 2.88; 2-year 4.67. The page says 2.77%, 0.11 lower than 2.88%, 2-year 4.67% | A wrong look-back would show a different earlier figure (mutant M3) |
| 7 | The page's volatility figure matches the briefing's | VERIFIED | The page: 2.84% of price, high third. This morning's briefing (`logs/latest_briefing.log`): "2.84% of price ... the high third" | Independent code paths |
| 8 | The positioning figures match the CFTC's report | OBSERVED | 28.04% and 26.39%, the same as the reply saved 2026-12-14; not re-checked on the CFTC's own page today | n/a |
| 9 | The heartbeat reads a failing desk as NEEDS ATTENTION | VERIFIED | The real `weekly_heartbeat.sh` under `/bin/bash` in a project copy: healthy week reads healthy; a desk NO DATA all week, no ledger, and a broken check each read NEEDS ATTENTION | Mutants M21, M22, M36 |
| 10 | The scheduled job writes six rows before the briefing | PENDING | Gate 3 below | n/a |

### Reality gate (Gate 2), 2026-12-16 11:02 AM PT

`scripts/reality_run.py script <worktree>/scripts/run_desks.py run --code <worktree>`.
The tool reported `exit code : 0`, `ledger copy created: desk_reports.csv`,
`project files : UNCHANGED (verified by hash)`. The temp folder's ledger held
the header and six rows, all `OK`, all stamped `2026-12-16T19:02:08Z` with
gold at 3634.80. The live checkout had no `desk_reports.csv` and no
`logs/desks/` afterwards. The page it printed:

```
GOLD INFORMATION DESKS — Wed 16 Dec 2026 11:02 AM PT
Gold when this was written: $3,634.80

RATES — lean: up
  The 10-year real rate was 2.77% on Tue 15 Dec, 0.11 lower than five published days earlier (2.88%). The 2-year rate was 4.67%.
  Why: The real rate fell 0.05 or more.

DOLLAR — lean: down
  The dollar was up 1.26% over five daily closes to Tue 15 Dec, averaged across three currencies: up 0.66% against the yen, up 0.94% against the euro, up 2.19% against the Australian dollar.
  Why: The dollar rose 0.5% or more.

POSITIONING — lean: up
  Money managers' net long position in gold futures was 28.04% of all open contracts in the report for Tue 8 Dec, 1.65 points higher than the report before (26.39%).
  Why: The net long share rose 1.0 point or more in a week.

CHART — lean: down
  Gold closed at $3,703.68 on Tue 15 Dec. Thirteen weeks earlier, on Tue 15 Sep, it closed at $4,293.89.
  Why: Gold's last daily close is below its close 13 weeks earlier.

NEWS — facts only
  Latest release figures, from Thu 10 Dec 5:30 AM PT: Core CPI m/m 0.2% against a forecast of 0.2% (surprise 0.0); Core CPI y/y 2.9% against a forecast of 2.9% (surprise 0.0); CPI m/m -0.1% against a forecast of -0.1% (surprise 0.0); CPI y/y 3.7% against a forecast of 3.7% (surprise 0.0). No high-impact US release is due before the next briefing.

EVIDENCE — facts only
  No high-impact US release is due in the next 24 hours. Gold's 14-day average daily range is 2.84% of price: the high third by the measured cut points (R50). A trade on gold's busy morning move (4–7 AM PT, held to 1 PM PT) was tested and REFUTED: the move neither carries on nor reverses by enough to pay the spread (R49). On gold, Fibonacci levels do not hold more often than the prices next to them (R58). On the pullback-into-the-Fibonacci setup, no entry signal on a 5-minute to 1-hour chart beat simply resting an order at the level (R53–R55). Round-number prices showed no barrier that the data can see (R56).

These leans are untested rule outputs, one from each desk. They are not a recommendation, and nothing has validated them.
```

**A first attempt that ran nothing.** The plan gave the script as a relative
path. The tool resolves it against the folder it is called from, so Python
could not open the file: the tool printed `exit code : 2` and "UNCHANGED".
Exit 2 is also the tool's own code for "the project changed", so only the
saved error text showed which it was. Nothing was fetched or written. The
run above used the full path.

### Found during the build

- **An existing test and the approved plan disagreed.**
  `test_every_scheduled_wrapper_runs_the_guard` required every scheduled
  wrapper to call the live-branch guard. The plan has the desks wrapper check
  the branch itself, send nothing, and not run off `main`. The test now
  counts five wrappers, exempts `scheduled_desks.sh` by name with the reason,
  and asserts its own main-only check comes before the run. Cost: the desks
  wrapper has no "live code modified" check of its own. **For team review.**
- **The heartbeat must run without pandas.** The heartbeat's tests run it
  under the system Python, which has neither pandas nor requests. The desks'
  health lines therefore live in `desks/health.py`, which reads only the
  ledger, and a test pins that importing the command line pulls in no source.
- **The plain-English pattern has a blind spot.** `BANNED_RAW` matches a
  name with one underscore and passes a name with two or more
  (`daily_treasury_real_yield_curve`). Found when a mutant survived. The
  desks' page is checked for any underscore directly. The floor itself was
  not changed: that needs the owner's authorization.
- **OANDA's real error text would have broken the page.** Its failure note
  names the instrument code. The page now shows error notes with codes put in
  words and underscores removed; the ledger keeps the note untouched.

### Builder's calls beyond the plan (each can be changed)

1. In the first 10 days of January, if the new year's Treasury table cannot
   be read, last year's table is used (the stale check still applies). On the
   first trading morning of a year the new table has no rows yet.
2. The R49 reminder says "4–7 AM PT, held to 1 PM PT", as the finding's row
   does. The design said "4–8 AM" and "carry most of the range"; the row
   holds neither.
3. Releases at the same minute share one stand-aside sentence, and a measured
   name gives the whole minute its measured window (the Fed's statement and
   its rate decision are one moment).
4. A calendar that reads but holds no event is NO DATA for the news desk.
5. A STALE block on the page shows the desk's own sentence naming the newest
   date.
6. One commit (f49f6be, two tests only) was made after running only its two
   test files; the full suite was run immediately after and passed.

### Gate 3 — PENDING LIVE CONFIRMATION

- The first scheduled desks run after merge and install writes six rows to
  the live `desk_reports.csv` before that morning's 3:45 AM PT briefing, and
  `logs/desks_<date>.log` shows the page with `exit 0`.
- The first Sunday heartbeat after install shows a `desks (last 7d):` line
  and `fresh: desk_reports.csv`.
- A real source failure showing as NO DATA on the live page has not happened
  and should not be manufactured.

---

## 2026-12-16 — The information desks: independent review, four fixes (branch `feat/information-desks`, not merged)

A fresh reviewer read the whole branch (commits d98f927..77acc34), ran the
suite (1266 passed, 3 skipped) and three probes of its own, and changed
nothing. Verdict: **ready to merge with fixes.** No critical finding. It
confirmed the four rules match the design for sign, threshold, look-back and
the bar compared; that no failed path can carry a lean; and, with four real
processes started together eight times, that overlapping runs leave six rows.

**The entry above overclaimed in two places; corrected here.**
- It said the Evidence desk's volatility cut points were pinned to "its
  finding's row". R50's row does not print them. They are recorded in
  `docs/specs/gold_ltf_structure_spec.md` §1.4 and the test now pins them
  there.
- Its claim 9 ("the heartbeat reads a failing desk as NEEDS ATTENTION") was
  true, but the heartbeat also read ONE stale desk-day as NEEDS ATTENTION,
  which the design does not want (two or more days). Not tested until the
  reviewer's probe.

| # | Finding | What was done | Evidence |
|---|---|---|---|
| 1 | One STALE desk-day made the heartbeat read NEEDS ATTENTION (the day line used the word STALE, which the heartbeat alarms on); one NO DATA day did not | The day line says "too old". Only a SHORTFALL line can alarm | New test read the heartbeat's own pattern from the script: failed first, passes now; mutant M44 caught |
| 2 | The Evidence desk said "no release is due" from a calendar weeks out of date or empty, while the News desk called the same calendar stale; and it had no age limit on its candles | An empty or week-old calendar reads "releases due are unknown"; candles more than 4 days old make the desk STALE with no third named | Five new test cases failed first, pass now; mutants M43, M45 caught |
| 3 | The dollar and positioning rules compare a figure rounded to 2 places, so +0.4967% counts as 0.5% | Not changed: it is the plan's detail 1, approved by the owner. Now written into the design §5 and each rule's docstring, and pinned by tests | Mutants M41, M42 caught. **Owner to confirm before the job is installed: it cannot change afterwards without a new rule id** |
| 4 | The cut points were said to be in R50's row | Docstring and test corrected (above) | Test failed first, passes now |

**After the fixes.** Full suite on the branch at bcb4f33: `1278 passed, 3
skipped, 3 deselected`. All 55 single-line mutants caught. Reality gate
re-run 2026-12-16 11:20 AM PT on the final code: `exit code : 0`, `ledger
copy created: desk_reports.csv`, `project files : UNCHANGED (verified by
hash)`; header plus six rows, all OK (rates up, dollar down, positioning up,
chart down); gold at $3,644.70; the live checkout still has no
`desk_reports.csv`.

**Deferred, not fixed (the reviewer's minors; each is the owner's to
schedule):**
- A crash between the six appends leaves a partial day that no later run
  completes. The page and heartbeat show it as "no report".
- If git itself fails on the live checkout, the wrapper runs the desks
  without a log line. The desks wrapper also has no "live code modified"
  check of its own; the briefing's guard reports that ten minutes later.
- A broken due check logs every 5 minutes with no reason text.
- When the desks job is uninstalled or stopped, the file-age check still
  reads `desk_reports.csv` as stale. Installing after Friday 2:00 PM PT
  gives one SHORTFALL on the first Sunday.
- Positioning does not check its two reports are one week apart; the dollar
  desk does not check its three pairs' candles are the same days.
- The 2-year rate is shown without its date.
- The News desk leaves out a figure its source could not supply without
  saying so; a week with no high-impact US release leaves it STALE.
- A long network error is shown on the page cleaned but not in plain words.
- A run by hand before 3:35 AM PT uses up the day's set.
- The Evidence desk rounds to 3 places before comparing with the cut points;
  the briefing does not, so the two could name different thirds exactly at a
  boundary.
- No test falls in daylight-saving time.

## 2026-12-16 — The desks merged and installed; the positioning rule amended before its first row (branch `fix/positioning-week-apart`)

**Merged and installed (owner: "yes, merge, push and install").** Merge
commit `a0a9fcb`. Full suite on `main` after the merge: `1280 passed, 1
skipped, 3 deselected` (the skip is the desk ledger header check: no ledger
yet). Pushed `9ec7658..a0a9fcb`. `scripts/launchd/install.sh` loaded five
jobs where `launchctl list` had shown four. The desks job ran once on load at
2:21 PM PT, after the 2:00 PM PT cutoff, and wrote nothing: no
`desk_reports.csv`, no `logs/desks/`, no new notification row.

**What changed at the source.** The CFTC began publishing its positioning
report twice a week on 2026-12-16 (Monday's positions on Wednesday,
Wednesday's on Friday). OBSERVED, not confirmed on cftc.gov: the public
table's gold row dated Mon 2026-12-14 (Report Week 50) was added at
2026-12-16T20:30:09Z, where the four rows before it were added on a Friday
or, after Thanksgiving, a Monday; several news reports say the same.

**Why the rule had to change.** `POSITIONING_v1` compared "the newest two
reports", which were always a week apart. From the second twice-a-week
report on they would be two or five days apart, while the page said "in a
week". The earlier review listed this as a deferred minor ("does not check
its two reports are one week apart"); the source change makes it a real
fault.

**The amendment (owner: "yes, fix it tonight, go ahead"; design §5, commit
`2f37e22` before the code).** The newest report is compared with the earlier
report closest to seven days before it (the later on a tie), which must be 5
to 9 days before; otherwise the row is `NO DATA`. The request asks for six
reports, not two. Rule id, threshold (1.0 point) and direction are unchanged,
because no row had been logged: the live checkout had no `desk_reports.csv`
when this was written.

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | The full suite passes on the branch | VERIFIED | `1287 passed, 3 skipped, 3 deselected` before the first code commit; re-run after this entry (count in the commit) | 7 new tests failed against the old code first |
| 2 | A report two days earlier is passed over for the one a week earlier | VERIFIED | `test_the_report_two_days_earlier_is_passed_over_for_the_one_a_week_earlier` and four more | 10 single-line mutants (gap limits 4/6/8/10, the seven-day aim, the old "second newest", the tie order, the NO DATA branch, the request size, the named day), all caught; the tree was clean and `54 passed` after restoring |
| 3 | Real sources, real code: the rule compares Mon 14 Dec with Tue 8 Dec | VERIFIED | `reality_run.py script <worktree>/scripts/run_desks.py run --code <worktree>` at 4:30 PM PT: `exit code : 0`, `ledger copy created: desk_reports.csv`, `project files : UNCHANGED (verified by hash)`, six OK rows; the page reads "29.50% … in the report for Mon 14 Dec, 1.46 points higher than the report for Tue 8 Dec (28.04%)" | The tool fails on a changed project or a traceback |
| 4 | The live CFTC request returns six reports | VERIFIED | `pytest -m integration tests/test_desks_sources.py`: `3 passed` | It failed (`6 == 2`) until the test was updated; the default suite deselects it, which is why the full run did not show it |
| 5 | The 8 Dec figure on the page matches the CFTC's table | VERIFIED | Table row: long 124,338, short 25,487, open interest 352,525 = 28.04% | Arithmetic from the fetched row |
| 6 | Tomorrow's scheduled run writes this row | PENDING | Needs the merge and the 3:35 AM PT run of 2026-12-17 | n/a |

**Corrections.**
- The build entry above gave the page's positioning figures as checked
  against "the saved reply only". They are now checked against the table
  (claim 5).
- `desks/positioning.py` and `docs/capability_inventory.md` said the report
  "changes once a week". It changes at most twice a week from 2026-12-16;
  both are reworded. Grading still counts this desk by week.
- In conversation on 2026-12-16 I said the gold moves of 2–16 Dec were
  "likely" driven by the three desks not built yet. That was said before any
  check. After checking, one of the three (Fed expectations) has some
  support and the other two have none shown.

**A look-back that is not evidence.** The four rules as frozen were run
backwards over the ten weekday mornings 2–15 Dec 2026, using only data
dated before each morning, against gold's move to the next morning (read
only, through `reality_run.py`, project unchanged by hash): rates 3 right
and 6 wrong, dollar 3 and 4, positioning 3 and 2, chart 5 and 5. N is 5 to
10 per rule: INSUFFICIENT, it shows nothing either way, and it changes no
rule.

### Gate 3 — PENDING LIVE CONFIRMATION
- The first scheduled desks run (3:35 AM PT, 2026-12-17) writes six rows,
  and the positioning row names the reports for Mon 14 Dec and Tue 8 Dec.
- The first run after the CFTC's Friday release (Mon 2026-12-21) compares
  Wed 16 Dec with Tue 8 Dec, not with Mon 14 Dec.

## 2026-12-16 — DRH-1 RESULT (R62): the four desk rules do not say where gold goes next (branch `feat/desk-rules-history`, not merged)

**Result: all four live lean rules are REFUTED** as a call on gold's next
morning (positioning: its next week). Spec
`docs/specs/desk_rules_history_spec.md` rev 2, frozen at `edbbbd6` before
any outcome was computed; run once, 10:43 PM PT. Full report:
`studies/rule_screens/desk_rules_history_result.md`.

| Rule | Stage 1 edge, 2006–2013 (95% range) | p | Leans | Hit rate / chance | Stage 2 edge, 2021–2026 (95% range) | Leans |
|---|---|---|---|---|---|---|
| RATES_v1 | +0.019 ATR a day (−0.023 to +0.061) | 0.37 | 1,285 | 49.6% / 50.1% | +0.001 (−0.047 to +0.047) | 888 |
| DOLLAR_v1 | −0.000 (−0.036 to +0.034) | 0.97 | 1,289 | 49.0% / 50.1% | −0.025 (−0.070 to +0.018) | 792 |
| POSITIONING_v1 | +0.111 ATR a week (−0.094 to +0.317) | 0.28 | 240 | 49.2% / 49.7% | −0.194 (−0.420 to +0.022) | 170 |
| CHART_v1 | +0.017 ATR a day (−0.014 to +0.048) | 0.31 | 1,944 | 50.5% / 50.6% | +0.025 (−0.014 to +0.061) | 1,321 |

**What REFUTED covers.** An edge of 0.07 ATR a day or more (0.35 a week) is
ruled out for stage 1's years. A smaller one is not: the review's simulations
put a true 0.04 at about even odds of coming out REFUTED or SUPPORTED. Trading
costs are not included. The verdict is about direction, not about whether the
desks' facts are right.

**Why (described, no verdict).** Gold's daily change runs against the
dollar's on the same day (−0.400 in stage 1, −0.484 in stage 2) and the real
rate's (−0.156, −0.313). The driver's move the day before, or over the five
days before, shows nothing: −0.030 to +0.020, all within two standard errors
(0.045 to 0.055). INFERRED from that: by the time a rule reads a move, gold
has already had its share of it. Three or more rules agreeing had no edge either (+0.017 ± 0.029 on 714 mornings;
−0.006 ± 0.032 on 464).

**What follows (spec §6).** No rule qualifies for the final exam, so the
sealed years (2014 to 26 Apr 2021) stay shut. The live rules keep their ids
and keep logging as a baseline. Project 4's combined read may not use them as
evidence of direction. No change was made to `desks/`.

**The independent review before the freeze:** no Critical, 6 Important, 9
Minor, "freeze after fixes"; the Important findings were fixed before the
freeze. Its own rewrite of the rules matched ours on all 3,404 mornings.

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | The frozen spec, live rules and data are what ran | VERIFIED | Spec and runner hashes are printed in the result and written to the marker before the run | The runner stops on any changed hash; a test covers it |
| 2 | Nothing sealed was read | VERIFIED | The reader refuses any row dated 31 Dec 2013 to 26 Apr 2021 | It did stop: the counts run halted on a saved real-rate row dated 31 Dec 2013, which is now dropped |
| 3 | The test's code catches faults | VERIFIED | 52 of 52 single-fault mutants caught | 3 of the first 30, then 1 of 52, survived until tests were added |
| 4 | The result in the repo is the run's own output | VERIFIED | Same sha256 as the archive's `drh1_result.md` (`72fe5530…`) | A changed byte changes the hash |
| 5 | The rules have no edge at all | NOT CLAIMED | Only 0.07 ATR a day or more is ruled out | n/a |
| 6 | The dollar or rates cause gold's same-day move | NOT CHECKED | The correlation is same-day only and shows no direction of cause | n/a |

### Reality gate (Gate 2), 2026-12-16 10:43 PM PT
`reality_run.py script <worktree>/studies/rule_screens/desk_rules_history_study.py
full --code <worktree>`: exit code 0, `project files : UNCHANGED (verified by
hash)`, output read in full: four verdicts, no traceback.

### Earlier look-backs are not evidence
The December 2026 look-backs (2–16 Dec) were seen before this spec and lie
outside stages 1 and 2. Release surprises went the textbook way 3 times out of
3 in that window, but were picked out afterwards: an idea for DRH-2, no more.

### Open
- The desks' page still closes with "These leans are untested rule outputs".
  That is out of date from this result. `desks/report.py` is protected, so the
  wording waits for the owner.
- The installed `trading-foundation` skill does not carry R62 until
  `foundation/build_skill.sh` is run.
- DRH-2 (release surprises): check the past-forecast data and its terms
  first, then its own spec.

## 2026-12-17 — GST-1 RESULT (R63): gold's own 12-month direction paid, after placeholder costs (branch `feat/gold-slow-trend`, not merged)

**Result: SUPPORTED**, the first gold rule in this project to be. Not
VALIDATED. Spec `docs/specs/gold_slow_trend_spec.md` rev 2, frozen at
`fde2f55` before any rule result was computed; run once, 12:15 AM PT. Full
report: `studies/rule_screens/gold_slow_trend_result.md`.

| Check (all five needed) | Result | Passes |
|---|---|---|
| 1976–2005 above zero after costs | +5.96% a year above bills, Sharpe +0.53 (90% +0.26 to +0.80), p 0.0013 | yes |
| Both halves | +7.50% to 1990, +4.42% after | yes |
| Without its best 12 months | +2.76% | yes |
| Against copies shifted in time | beat all 334 | yes |
| 2006–2013 and May 2022–2026 | +8.34% over 143 months | yes |

**What weakens it.**
- **Interest on shorts.** 210 of 358 months are short. If the broker pays no
  interest on them, the 1976–2005 Sharpe is 0.28, not 0.53.
- **Few independent bets.** 26 stretches in 30 years; 13 made money. The best
  four, 51.5 months of typical risk, are about five sixths of the net total.
- **Recent years.** In May 2022–2026 it made less than holding gold at the
  same sizing (Sharpe 0.54 against 0.93), and its 9 short months lost 1.1% a month.
- **Long losing spells.** Worst drop 29%; 74 months below an earlier high.
- **Partly blind.** Gold's 1980 peak and decline are common knowledge, and
  papers cover 1985 on. Luck passes these checks up to 3.5% of the time.
- **Costs are placeholders.** No broker is chosen.

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | The runner computes the rule as written | VERIFIED | The reviewer's own version matched all 501 decisions; a third version, written after the run, gives the same +5.96% and 0.527 | 72 of 72 planted faults caught by the tests |
| 2 | The result is not a Perth Mint data error | VERIFIED | The same rule on London's fixes: +5.79%, Sharpe 0.48; 2 of 358 directions differ. After the fact, not part of the verdict | A separate source with its own errors |
| 3 | The frozen spec, data and code are what ran | VERIFIED | Hashes in the result and the marker | The runner refuses a changed file (tested) |
| 4 | Nothing sealed was read | VERIFIED | Rows after 2005 were dropped in the download; the reader refuses 31 Dec 2013 to 26 Apr 2021 | Tested at both edges |
| 5 | It will pay from here | NOT CLAIMED | Needs a frozen forward log | n/a |

### Reality gate (Gate 2), 2026-12-17 12:15 AM PT
`reality_run.py script <worktree>/studies/rule_screens/gold_slow_trend_study.py
full <archives> --code <worktree>`: exit code 0, `project files : UNCHANGED
(verified by hash)`; the report was read in full, one verdict, no traceback.

### The review before the freeze
Nothing Critical, 5 Important, 6 Minor, "freeze after fixes". All Important
findings fixed first. The main one: a bad Perth Mint price on 30 Apr 1986, a
decision day, flipped that decision. Nine such prices are now dropped by a rule
against London's fixes, written before any result.

### The sealed years stay shut
The rule qualifies to ask for the exam, but 7.3 years would see a true Sharpe
of 0.5 only about 38% of the time (one-sided 5%, normal approximation). M40
says not to spend it on that. A forward log is the better next proof.

### Also merged since the last entry
- `a70d28a`: DRH-1 (R62). Full suite on main: 1350 passed, 1 skipped, 3 deselected; pushed.
- `dafe5e2`: the desks' page now ends "Use the facts, not the leans. Tested on
  gold's history, the leans did not predict gold's next move…" (owner: "yes, merge
  the new last line and push it"). Suite on main 1350 passed, 1 skipped, 3 deselected; pushed. This closes
  the wording item left open by R62.

## 2026-12-17 — The monthly trend record built: candidate `GOLD_TREND12_v1` (branch `feat/trend-record`, not merged, not installed)

Owner: "yes, approved, no phone message, log my call too". Spec:
`docs/specs/trend_record_spec.md`. Once a month, before the month's entry price
exists, it writes which side of gold the R63 rule is on; a month later, the result.
It is a record, not a signal, and sends nothing. The first line is January 2027's;
November and December 2026 do not count, because nothing was written beforehand.

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | The live code is the tested rule | VERIFIED | On saved gold prices with the study's bill returns: 54 of 54 months from May 2022 have the same side, size, dates and result (largest gap 0.000003 of the account). 2006–2013: 80 of 80 sides and sizes; 6 entry or exit dates differ because the record refuses closes on 1 January (2008–2010) | Before a fix, one 2013 month did not match and the check showed it |
| 2 | A late line never counts | VERIFIED | 1:59 PM PT is OK and 2:00 PM is LATE, in winter and summer time; a run that starts in time and ends late is LATE | Planted faults at each edge are caught |
| 3 | The tests catch breakage | VERIFIED | 52 planted faults, 0 survived, clean copy passing before and after | Earlier rounds had survivors (2, then 1); each got a test |
| 4 | The Sunday heartbeat keeps working after the start date | VERIFIED | Its tests pass with the start moved to November 2026 | The first version broke it under bash 3.2; 21 tests failed |
| 5 | It sends no notification | VERIFIED | Every wrapper test checks a stub notifier | The stub records any call |
| 6 | It runs on schedule on this Mac | PENDING | Not installed | Gate 3 below |

### The independent review
No must-fix. Four should-fix and six minor findings. All fixed except two minor points:
the page is left untouched, still naming the month it was written for, when a run stops for no network or a
checkout off main; and a month nobody wrote alarms only on that month's own Sundays (the page keeps listing it). The two that mattered most: a hole in the prices at
the year-old month end could flip the side, and a stray close could date an entry before
its line was written. Both now wait.

### Reality gate (Gate 2), 2026-12-17
`reality_run.py script trend_real.py --code <worktree>`: exit code 0, `project files :
UNCHANGED (verified by hash)`. Real OANDA and Treasury replies, with only the start month and the clock
moved back: November 2026 short, size 0.43 (gold $3,876 against $4,003, −3.2%; bills 3.8%);
December short, size 0.40 ($3,627 against $4,216, −14.0%); November's result +3.78%
(gold $3,947 to $3,606). With the real start and clock it wrote nothing. With the clock at
4 Jan 2027 it waited for 31 December's close and wrote no row. These rows are a check of the code, not evidence.

### Found on the way: the shared calendar calls Good Friday an open day
OBSERVED in the saved gold candles: no daily close on Good Friday in 2022–2026, nor on
24 Dec 2021, 26 Dec 2022 and 2 Jan 2023. `market_basics.is_trading_day` and
`foundation/market_data_facts.md` call those days open. INFERRED from the code: on Fri
26 Mar 2027 the BRIEFING and the desks would run as on a normal day. The trend record has its own check; the shared
calendar is protected and unchanged. Fix to be proposed separately.

### Gate 3 — PENDING LIVE CONFIRMATION
- The first scheduled line: Mon 4 Jan 2027 from 4:00 AM PT, one OK row for 2027-01 in `trend_record.csv`.
- The first result: Mon 1 Feb 2027 from 2:05 PM PT, one row for 2027-01 in `trend_results.csv`.
- The Sunday heartbeat's line: "trend record: not started; the first line is due Mon 04 Jan 2027 4:00 AM PT", from the first Sunday after install.

## 2026-12-17 — GPF-4 RESULT (R64): the owner's pullback on the 12-month trend's side — GO ON, both ways, not proven

Owner: "yes, write the plan for my pullback entries", then "yes, approved, include both ways, go ahead". Spec
`docs/specs/gold_fib_with_trend_spec.md`, frozen 0f6a7e2; runner sha256 f4388fbd…c859. A screen on prices already seen:
it could say STOP or GO ON, never SUPPORTED. Way 1 ran as an owner-approved exception to M41.

| | Trades | Average | Top of the 90% range | Line | Answer |
|---|---|---|---|---|---|
| Way 1, the owner's stop and target | 316 | +0.408R | +0.575R | +0.20R | **GO ON** |
| Way 2, stop under the whole move, up to 480 hours | 149 | +0.362R | +0.580R | +0.25R | **GO ON** |
| Against the trend, Way 1 / Way 2 (described only) | 320 / 155 | −0.251R / −0.286R | | | |

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | The numbers are computed as the plan says | VERIFIED | The reviewer's separately written trade code gives the same 316 and 149 trades on the real prices; 145 of 145 monthly sides match a hand calculation | The same comparison caught a real fault before the freeze (below) |
| 2 | The setup code is R53's | VERIFIED | No filter, $0.50: R53's 350 and 275 trades, trade for trade | A changed rule breaks the match |
| 3 | The tests catch breakage | VERIFIED | 79 planted faults, 0 survived, clean copy passing first and last | Earlier rounds had 5, then 1 survivor; each got a test |
| 4 | The setup pays with the trend | **NOT SHOWN** | Seen prices, mostly buys, placeholder costs. Sells with the trend +0.08R | Needs prices nobody has looked at |

- **My forecast was wrong.** The plan said Way 1 was "most likely too small to be worth it", and the known figures pointed to about +0.13R. It came in at +0.41R.
- **Way 1 is steadier than Way 2.** Way 2 without its best 10 trades is −0.02R, and it did not clearly beat random same-side entries (+0.16R, range −0.07 to +0.40).
- **Hard to live with:** 29% of Way 1 trades win, and the longest losing streak was 13.

### The independent review, before the freeze
Nothing Critical, 3 Important, 6 Minor. Fixed: Way 2 booked a trade still open at the data's end as a "side change"; the random entries came from the
whole calendar month and flattered Way 2 by +0.08R on made-up prices with no edge (now zero within error); Part 1 now says Way 1 was likely to get GO ON. 22 new faults added.

### Reality gate (Gate 2), 2026-12-17
`reality_run.py --no-env --code <worktree> script gold_fib_with_trend_study.py full`: exit code 0, `project files : UNCHANGED (verified by hash)`,
stderr empty. Verbatim output: `studies/pullbacks_and_fibs/gold_fib_with_trend_result.md`. The sealed years were not read.

### A rule I broke
Commit 53c675c (the first build, on the branch) was made after running only this study's tests, not the full suite. The next full run failed one
house-rule test about fault scripts. Fixed before the freeze commit, which followed a green full run (1548 passed, 5 skipped).

## 2026-12-17 — Gate 3: the desks' first scheduled run CLEARED; the trend record merged and installed

- **Desks, OBSERVED:** launchd ran them at 3:35 AM PT on Thu 17 Dec. Six rows, all OK, in `desk_reports.csv`; positioning compares Mon 14 Dec with Tue 8 Dec, as expected. The
  BRIEFING followed at 3:45 AM PT. This clears the first-run item only; Mon 21 Dec's positioning row and Sunday's heartbeat are still PENDING.
- **Trend record:** merged 7c59caf (owner: "yes, merge, push and install after the desks finish'"), suite on main 1508 passed, 2 skipped, pushed, installed. Six jobs loaded. The new
  job ran at install and again at 4:00 AM PT (runs 1, then 2), wrote nothing, and reports its first line due Mon 4 Jan 2027 4:00 AM PT. No ledger changed during the install (hashes).

## 2026-12-17 — EDGE SEARCH (R65): six families, 55 frozen rules, none survived

Owner: "look into each and every year that we have available ... find out what's our edge ... go and do it". The same day the owner closed GPF-5 before
anything was bought or sent. Six research agents, one family each, worked under one rulebook (`~/intel_study_archives/edge_search/RULES.md`).

**Method.** Explore on 2006–2013; freeze at most 12 rules by sha256; confirm once on 2021-04-26..2026-09 (real spreads) and on Perth 1975–2005 for daily rules.
Holm within each family. Summary: `docs/reports/gold_edge_search_2026-12-17.md`.

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | The sealed years were not read | VERIFIED for gold prices | Gold came only through a loader that refuses them, and it refused a planted 2017 row. A date-only count found no sealed-dated row in 20 archive files. Two agents read the first or last lines of permitted files directly (2006, 2021, 1975 rows) | the planted row was refused |
| 2 | Each family froze its rules before confirming | VERIFIED | I re-hashed all six families' frozen files after the runs: they match the hashes logged before confirmation | a changed file would not match |
| 3 | No project file changed | OBSERVED | Every agent run reported `project files: UNCHANGED (verified by hash)` | reality_run fails on a change |
| 4 | None of the 55 rules survived | OBSERVED | Each family's confirmation output (`log.txt`, results files); I read the results files for B, D and E, and the freeze hashes for all six | the runners showed they can detect an edge: planted jumps, look-ahead signals, coin-flip nulls |
| 5 | No edge exists in these families | **NOT SHOWN** | 40–300 trades a rule leaves +0.15–0.30R unseen | — |

- **The pattern:** what looked strongest in 2006–2013 faded or reversed in 2021–2026, in every family. Negative results are logged with the same care as positives (AGENTS rule 3).
- **Corrected in my own relay:** family A said "almost all" of 2021–2026's rise came overnight. Its own table says about half (+3.34 of +6.31 basis points a day).
- **Not done:** no independent code review and no planted-fault tests of the agents' code. Because nothing survived, a bug could only have hidden an edge, not created one.
- R63 and R64 stand unchanged. Nothing goes to the sealed exam from this search.

## 2026-12-17 — A rule I broke again: committed on a red suite (4c210fe)

Commit 4c210fe (`foundation/how_we_trade.md`, a draft) was made after a full run that showed `1 failed`. My command chained the commit
after `pytest ... | tail -1`, and a pipeline's exit status is `tail`'s, so the failure did not stop the commit. The failing test was
`test_skill_build.py::test_shipped_equals_documented`: every `foundation/*.md` is shipped into the trading-foundation skill and must be listed
in its SKILL.md. Fixed in the next commit by moving the draft to `docs/how_we_trade.md` until the owner approves it. The second time on this branch
family (53c675c was the first). From now on the commit step checks pytest's own exit status, not a pipe's.

## 2026-12-17 — Branch clean-up: 13 unmerged branches archived by tag, Call 3 saved; owner decided buys and sells

Owner: "We want to now do buys and sells ... Let's make sure we're cleaning up the branches. If we need to go in there and pull out important
things, let's make sure we do that." List of tags and what each holds: `docs/archived_branches.md`.

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | Every archived branch's commits are still in the repository | VERIFIED | Each `archive/*` tag matched its branch's tip before `git branch -D` (13 of 13). `archive/feat-gold-arrival` restored as a test branch showed the same diff (11 files, +1,448), then was removed | a mismatched tag stopped that branch's deletion (scripted check) |
| 2 | The owner's Call 3 text was not lost | VERIFIED | It is in `markups/gold_forward_calls.md` on this branch and in `~/intel_study_archives/branch_cleanup_2026-12-17/call3_uncommitted.patch`. Compared byte for byte (`diff`, `cmp`) before its worktree was removed with `--force` | the force-remove was gated on `cmp` matching |
| 3 | No other worktree held unsaved or ignored work | OBSERVED | `git status --porcelain -uall` and `git ls-files --others --ignored` per worktree. Only gold-call-3 had a change | `git worktree remove` without `--force` would refuse a dirty tree |
| 4 | Nothing remote was changed | OBSERVED | `git branch -r` lists only `origin/main`. The tags were not pushed | — |

- `docs/how_we_trade.md` §1 now records the owner's decision: buys and sells, each on the 12-month trend's side.
- The evidence at the time of the decision is kept beside it: sells on the trend's side +0.08R on 77 trades (R64).

## 2026-12-17 — AF-1: one answer for gold's hours, holidays and ATR; the trend record protected (built, NOT merged: owner review)

Owner: "yes, fix the four audit items too". Spec `docs/specs/one_source_fixes_spec.md` (committed with the build on `feat/one-source-fixes`).
Found by the read-only code audit of 17 Dec (`~/intel_study_archives/foundation_rebuild/5_code_audit/report.md`).

**What the candles showed** (OANDA gold 5-minute, 20 Dec 2021 – 9 Sep 2026; scripts in `~/intel_study_archives/foundation_rebuild/6_gold_hours/`):
- Gold opens Sunday 6:00 PM New York: 239 of 241 Sundays, 2 at 6:05 PM, none at 5:00 PM.
- Zero candles in the 5–6 PM New York hour.
- No candles on any Good Friday 2022–2026, nor on Fri 24 Dec 2021 (Christmas on a Saturday).
- Mon 26 Dec 2022 and Mon 2 Jan 2023 had candles only from 6 PM, the next day's session.
- Fri 31 Dec 2021 traded normally.
- Under the old calendar exactly 7 trading days disagreed with the candles, all of them holidays. Under the new calendar, 0.

| # | Claim | Status | Evidence | Could it fail? |
|---|---|---|---|---|
| 1 | `is_trading_day` matches gold's candles on every weekday 3 Jan 2022 – 8 Sep 2026 | VERIFIED | `test_calendar_matches_the_candles_2022_to_2026` passes | it failed on the old calendar, with exactly 7 days, all holidays |
| 2 | `gold_open` is the one answer: the BRIEFING's gate, the desks' gate and `_market_status` agree with it | VERIFIED | Sweeps every 30 minutes of 2026 (briefing, desks) and of 2026–2027 (`_market_status`) | planted faults: the break hour 17→16 (9 failed), the reopen hour 18→17 (5 failed) |
| 3 | The trend record's first and last day of every month 2000–2060 is unchanged | VERIFIED | `test_trend_record_first_and_last_days_unchanged_2000_to_2060` | planted fault: weekday-only calendar (21 failed) |
| 4 | The heartbeat no longer counts gold's holidays as missed BRIEFINGs | VERIFIED | 3 new tests in `test_briefing_catchup.py` | all 3 failed with the old `weekday() < 5` restored |
| 5 | The shared true range and simple ATR give the same numbers as the copies they replace | VERIFIED | Random bars: exact. Desks' rounded figure: 0 of 1,237 windows differ on 2022–2026 gold daily candles | planted faults: the ATR window off by one (2 failed); dropping the low's leg of the true range at first SURVIVED (my test bars never gapped down). Gap bars were added and it then failed |
| 6 | The BRIEFING is unchanged on live prices | VERIFIED | `reality_run.py --code <branch> briefing` and the same on main, 9:44 PM PT 17 Dec: `diff` of the two outputs is empty. Both runs: project files UNCHANGED (verified by hash) | the two codes read the same live prices, so a changed figure would show in the diff |
| 7 | The desks run on the branch | OBSERVED | `reality_run.py --code <branch> script run_desks.py run`: exit 4 (already written today), page shown, project UNCHANGED by hash | this exercised the gate and the page, not a fresh desk calculation |
| 8 | No BRIEFING or desk rows on Fri 25 Dec 2026 and Fri 1 Jan 2027, and the heartbeat misses nothing | PENDING | Gate 3, after merge and once those days pass | — |

- **What you could see:**
  - The closed-market note now says "Next open Sun 3:00 PM PT". It said 2:00 PM PT, the FX open, an hour before gold opens.
  - Two tests changed, old → new: `test_display_time.py` and `test_owner_clock.py`.
  - The banned-token floor is untouched.
- **AGENTS.md:** `trend_record.py` and `scripts/run_trend_record.py` are added to the PROTECTED list, and to the guards' scanned list
  (`tests/test_live_path_connections.py` LIVE_CORE). The first full run failed on exactly this, because the two lists must match.
  A planted unlisted file name in `trend_record.py` then failed 2 guard tests.
- **`foundation/market_data_facts.md`:** the holiday and FX-week lines are corrected, with the old wording quoted.
- **Not done:** `scripts/briefing_catchup.py` was not added to the protected list. The audit raised it too; it is the owner's call.

## 2026-12-17 — CORRECTION to the AF-1 entry above: two claims overstated (found by the independent review)

- **Claim 4 overstated what changed.** Before AF-1 the heartbeat already showed 25 Dec and 1 Jan as "market closed", because exit 3 counts as
  done (`DONE_EXITS = {0, 3}`). The visible change is that gold's holidays drop out of the heartbeat's list of trading days. On Good Friday the
  BRIEFING no longer runs at all. The three tests stand: they failed on the old code.
- **Claim 8 named the wrong days.** 25 Dec 2026 and 1 Jan 2027 were closed under the old calendar too, so they prove nothing new. The pending
  check is now Good Friday, 26 Mar 2027, and Fri 24 Dec 2027, added to PENDING LIVE CONFIRMATION above.
- **One changed day was missing from the spec's list:** Mon 2 Jan when New Year's Day is a Sunday (next: 2 Jan 2034). It was already closed in
  the trend record, but not for the BRIEFING, desks and heartbeat. The reviewer's sweep of 2026–2035 found exactly 14 days that differ, all of
  them holidays.
- **`_market_status` has no live caller left** (only tests). Its "Next open Sun 3:00 PM PT" note is therefore shown to the owner nowhere, and
  the spec's "changes you could see" line overstated it.
- **A desks run by hand at 2:00–3:00 PM PT now prints "closed"**: it uses gold's daily break. The scheduled run is unaffected, because it is due
  only until 2:00 PM PT.
- Stale wording fixed in the same commit: the headers of `market_basics.py`, the `_market_status` docstring, `briefing_catchup.py`,
  a `test_trend_record.py` docstring, and the week-ahead line "Gold's own holiday hours are not verified".
## 2026-12-17 — CORRECTION: "your phone buzzes" was wrong (second time)

I told the owner, in the watcher design, that the phone would get a message at each stage. `scripts/notify.sh` posts Mac banners
(terminal-notifier, falling back to osascript), not phone pushes. The same overclaim was corrected on 30 Nov ("Reached your phone was
wrong"). It was caught by the independent builder check of GW-1 and told to the owner the same day. The watcher plan now says so
(`gold_watcher_spec.md` §2.9), and delivery to the phone is the owner's open decision. Also told: the Mac sleeps on battery after 1 minute
(`pmset -g`), so nothing is watched while it sleeps. Rule for me: never say "phone" for a notification without naming the channel and checking it.

## 2026-12-18 — GW-1 final review: the watcher would have written phantom orders (C1), fixed; and a correction

**Correction first.** I told the owner that Task 1's check, "315,490 window replays, 0 problems", proved the watcher's record. It proved
only the frozen rule's copy, through the test's own narrower call (`play_job` asks the replay only for setups from the oldest unfinished
row on). The live writer, `record_step`, was never driven that way. The independent final review did it and found C1.

**C1, critical.** The live job sees the last 4,999 candles (about 52 days of 15-minute candles), and the rule takes one order or trade
at a time. `record_step` replayed each window from an empty slot, so an order that began before the window was forgotten, and a setup it
had blocked was written as a new order, LATE, then graded. Same check, before and after (the real `record_step`, a run every 8 hours of
candles, against one replay of every candle from the first window):

| Candles | Orders the rule takes | Written, old code | Written, fixed | Ends | Shown on the page / messaged, not the rule's |
|---|---|---|---|---|---|
| Archive STUDY 2006–2013 (GPF-4's pinned files) | 246 | 387 | 246, same keys | identical | old 141, fixed 0 |
| Archive USED 2021-04-27 to 2026-09-09 | 154 | 217 | 154, same keys | identical | old 63, fixed 0 |
| Made-up seeds 11 / 12 / 13 (the reviewer's script) | 8 / 13 / 14 | 9 / 13 / 16 | 8 / 13 / 14 | — | — |

The slot was held across the window's edge in 2,020 and 1,110 of those runs, so the case is exercised. No sealed year was read.
Nothing was merged or live, so no ledger row is affected.

**The fix** (`gold_watcher.py`, 6d5f3d9): `slot_free_at` gives when the slot frees: the written end of the last order that began
before the window, or, when no end was written, the latest it could end (filled in the last 15 minutes before its deadline, held 120
one-hour candles). The replay is told there is no side before then. `replay()` skips a setup with no side before it looks at the slot,
and a skipped setup never moves the slot, so this is the full replay's own state at the edge. **The frozen rule file and RULE_SHA
(dc73fedfca98) are unchanged.** Tests: 4 sliding-window tests on made-up prices, 6 by-hand `slot_free_at` tests, 1 for a blocked setup
not listed as waiting; all failed on the old code or a mutant (5 mutants, all caught).

**Also fixed:** I1, a page made while gold is closed now says when the next run is ("runs again when gold opens, Sun 20 Dec 3:00 PM PT")
instead of "an old time means not running" (tests for a Friday close, Christmas and the daily break). M5, once an ending is in the message
log, an order gets no second message, so a revised candle cannot send "won" after "stopped" (rule 12).

**Deferred minors (owner's call):** M1, `live_guard` runs each 15 minutes, so a live checkout off `main` gives a banner every 15 minutes.
M2, `simple_atr` and `true_ranges` live in `market_basics.py` (protected, tested), outside RULE_SHA. M3, no check that the day's daily
candle is served before a setup after the 5 PM New York close; one order's daily range would be off and the later replay's disagreement
is logged in `watcher_disagreements.csv`. M4, the Fed rate changes at the release, not the effective date. Never-reported messages are
counted, not named.

**Checks:** suite 1980 passed, 13 skipped, 3 deselected (RC 0). Gate 2, `reality_run.py --code <worktree> script run_gold_watcher.py
run`, Fri 18 Dec 12:56 AM PT: project files UNCHANGED (verified by hash); PRACTICE side short; 6 orders, 6 trade rows, 1 check; 0
messages (first run: everything is history); the open sell filled $3,722.89 Fri 11 Dec 1:15 AM PT; total +1.09 R; page shows the new
open-market wording. Pending live: see GW-1 items in PENDING LIVE CONFIRMATION.

## 2026-12-21 — CNF-1 CLOSED (R66): too few stacked touches to test (INSUFFICIENT at the counts step)

**Owner, Sun 20 Dec 2026:** "let's test the confluence", "does the conflicts help with precision on entry", "yes, write the
test plan with the precision measure". **Mon 21 Dec:** "yes, merge and push both and run the counting step", then "yes, close
it, log it and merge and push".

**What was asked.** At a touched fib line, does a stack of 3 or more lines (other moves' fibs on the daily, 4-hour, 1-hour and
30-minute charts, plus unbroken daily and 4-hour swing levels, within 0.07 of a day's range) do better than a single line, on the
owner's 3-to-1 trade and on how far price overshoots the line, by more than shifted (x ± 6) lines do? Spec
`docs/specs/gold_confluence_spec.md` rev 0 (draft, never frozen).

**The counts step** (§8.1 of the spec, the full record): `scripts/reality_run.py --no-env --code <worktree> script
studies/pullbacks_and_fibs/gold_confluence_study.py counts ~/intel_study_archives`, Mon 21 Dec 9:00 AM PT. Exit 0, stderr
empty, project files UNCHANGED (verified by hash). No trade, overshoot or hold was computed. STUDY 2006–2013 with the approved
weekend rule; USED 2021–2026; the sealed years were not read.

- About 1 STUDY touch in 14 has a 3-or-more stack (382 of 5,402). At the primary levels: 4-hour 51 of 706, 1-hour 119 of 1,540,
  30-minute 208 of 2,946.
- Weeks with a 3-or-more stack on the real lines, 38.2 / 50 / 61.8 / 78.6 (20 needed at each): 4-hour 10 / 15 / 18 / 8 (both
  outcomes); 1-hour 14 / 35 / 28 / 22 (trade) and 18 / 38 / 32 / 26 (precision); 30-minute 5 / 31 / 28 / 41 and 9 / 43 / 49 / 76.
- **All six primary cells are INSUFFICIENT on the real lines alone.** By the spec's §8 the study stops: "too few stacked touches
  to test". USED is thinner (4-hour 1 / 2 / 3 / 1).

**Verdict: INSUFFICIENT (R66).** This says nothing about whether stacking works: on this data the question cannot be answered.
The owner's trade log line "Lines stacked" (added 20 Dec 2026) measures it forward. Opening the sealed years is not proposed
(M40).

**Checks.** 26 tests (`tests/test_gold_confluence.py`); 13 of 13 planted faults caught after one weak test was fixed (its planted
low also reached the level itself). Three random real 1-hour stacked touches listed with their sources and checked by hand: each
had exactly two other sources within the tolerance. Suite in the worktree: 2006 passed, 13 skipped, 3 deselected, RC 0, 0 ALERT.

**Rulings at the counts step** (spec §8.1): the weekend-rule loading; one source per move (the same move on two charts counts
once); market levels take the touch's side; a bar closes at the next bar's open; shifted stops past the next shifted line.
**Found on the way, for any new spec:** the shifted-line trade at 72.6 has its stop past the origin, so few qualify (1-hour 153 of
612 against 505 of 558 at 78.6); moves sharing an extreme with a different origin count separately; R58 §3.4's "rally windows on
one timeframe never overlap" does not hold for live lines.

**A slip, caught before commit:** three figures in the spec's first record were written by eye (a share of "1 in 10", a 1-hour
total of 1,407 and qualifying counts read from one column). They were recomputed from the run's output and corrected before the
commit.
