# AGENTS.md — operating contract for AI agents in this repo

**Mission context:** quantitative decision framework for **gold (XAU/USD)
only** (owner ruling 2026-12-10: everything in this repo is about gold).
Core philosophy: nothing is
VALIDATED without honest non-overlapping sample sizes; everything unproven is
INFORMED PRIOR; the framework stands aside rather than trade without evidence.

**Success metric for agents: zero unreviewed changes to the tradeable path.**
Not lines shipped. Build capacity is not the bottleneck; discipline is.
Idle agents are correct behavior when the queue is empty.

---

## PROTECTED — team review required before any merge

**The live core modules** (the gold path: the scheduled BRIEFING, the levels it
reads, the calendar it is built on, and the shared infrastructure under them):

```
gold_briefing.py         gold_levels.py           market_basics.py
oanda_feed.py            calendar_fetch.py        news_gate.py
display_time.py          ledger_io.py             release_actuals.py
desks/                   scripts/run_desks.py     trend_record.py
scripts/run_trend_record.py                       gold_watcher.py
gold_pullback_rule.py    scripts/run_gold_watcher.py
```

(History: `gold_levels.py` and `gold_briefing.py` were added 2026-11-19 per
configuration_detector_spec.md §14.2. `market_basics.py` was added 2026-12-10:
it holds the shared price helpers, moved verbatim. `news_gate.py` holds the
calendar's coverage rule. `calendar_fetch.py` keeps high-impact US events
only (2026-12-10).
`release_actuals.py` added 2026-12-10 per docs/specs/release_actuals_spec.md
ruling D4: it runs every minute under launchd and sends the NUMBERS
notification after each covered US release.
`desks/` (every file in the folder) and `scripts/run_desks.py` added
2026-12-14 per docs/specs/information_desks_design.md §10.6: the six
information desks and their frozen lean rules. A lean rule is never edited;
a change is a new rule id with its rows graded separately.
`trend_record.py` and `scripts/run_trend_record.py` added 2026-12-17 (owner:
"yes, fix the four audit items too"; docs/specs/one_source_fixes_spec.md
§2.3, as trend_record_spec.md proposed): the monthly trend record, candidate
GOLD_TREND12_v1. The same day `market_basics.py` became the one home of
gold's hours (`gold_open`), holidays (`is_trading_day`) and the simple ATR.
`gold_watcher.py`, `gold_pullback_rule.py` and `scripts/run_gold_watcher.py`
added 2026-12-18 per docs/specs/gold_watcher_spec.md §2.7 item 3 (GW-1; owner,
17 Dec: "build the watcher"): the gold watcher, which records candidate
GOLD_PULLBACK_TREND_v1 forward and messages its stages. `gold_pullback_rule.py`
is the frozen rule, pinned by its hash (`gold_watcher.RULE_SHA`): the watcher
writes nothing while the file differs, and a changed rule is a new candidate
id with fresh ledgers.
Protected-path specs become repo artifacts before building.)

**Frozen candidate specs.** Any future forward-test candidate is FROZEN once
logging starts. Parameter changes are NEVER edited in place: any change starts
a **new candidate id** (e.g. `NAME_v2`) with a **fresh ledger**. Review gates:
FLAG at N=30 graded episodes, DECISION at N=60. Episodes = non-overlapping
horizons, not raw rows. **FUTILITY checkpoint (team review 2026-10-19):**
once, when a candidate first reaches N=20 graded independent episodes,
compute the 90% one-sided upper bound on mean R
(`foundation/tools/power_check.py` `bootstrap_upper_bound`, each episode's
first-fire R). Below +0.15R → REFUTED and retired; otherwise it runs to
N=30. Never re-evaluated.

**Data ledgers are evidence — append-only via their writers, never by hand:**
`notification_log.csv` (gold_briefing reads it for ARRIVAL and LEVEL BREAK),
`release_actuals_log.csv`, `trend_record.csv` and `trend_results.csv` (the
monthly trend record), `desk_reports.csv` (the information desks' daily
rows), the gold watcher's `pullback_orders.csv`, `pullback_trades.csv`,
`pullback_checks.csv` (the graded record), `practice_orders.csv`,
`practice_trades.csv`, `practice_checks.csv` (its practice run, never graded),
`watcher_messages.csv` (every message and how it went) and
`watcher_disagreements.csv` (revised candles against written rows), and
everything under `logs/`. Agents never edit,
regenerate, or delete them. (One exception, by owner ruling 2026-12-10: every
non-gold ledger, log, backup and row was permanently deleted, so the
evidence on disk is gold only.)
**Every write goes through `ledger_io.py`** (added 2026-09-30,
docs/specs/safe_ledger_writes_spec.md). Use `append_row` for appends,
`atomic_write_rows` for rewrites, and `migrate_header` for schema changes,
and hold `locked(path)` from the read to the write of any read-modify-write.
A bare `open(ledger, "w"/"a")` loses concurrent rows, and a crash mid-write
empties the file; both were reproduced. `scripts/backup_ledgers.py` writes
hash-verified copies to `backups/<UTC stamp>/` (run by hand); never edit
them.

**`validation_log.md` is append-only.** Corrections are new dated entries,
never rewrites of old ones (see the Honesty Correction banner for the format).
It was rewritten once, on 2026-12-10, by owner ruling, to remove non-gold
history; the original is in git history. The append-only rule applies again
from that rewrite on.

---

## FREE ZONE — agents may build with tests green

- `studies/` — report-only research scripts (the methodology record; never
  deleted, never imported by the live path), in topic folders (map:
  `studies/README.md`; older paths: `studies/MOVED_FILES.md`). A study loads
  `studies/shared_tools/study_paths.py` to find the project and other studies.
- `scripts/` — automation wrappers and launchd config
- Tests (new tests are always welcome; see the two floors below)
- `foundation/` — the curated "what is proven good" knowledge base and the
  source of the `trading-foundation` skill (`foundation/build_skill.sh`).
  Add new findings, incidents and rules here with citations.
- Docs (`*.md`), this file included — but `validation_log.md` is append-only

---

## STANDING RULES

1. **Git safety.** The git repo root is the user's HOME directory
   (`/Users/quis`), not this project folder. Consequences: **explicit
   `git add` per file, NEVER blanket staging** (`git add -A` from the wrong
   cwd stages personal files); `git mv` for moves so history follows; after
   staging, verify nothing outside `Intelligence Framework/` and no
   gitignored ledgers are staged.

1b. **Branch workflow (adopted 2026-07-30). Never build directly on `main`.**
   - **The project folder is the LIVE checkout and stays on `main`**
     (amended 2026-09-29). launchd runs whatever is checked out there; from
     2026-09-16 to 2026-09-29 it ran an unmerged branch for 13 days.
     `scripts/live_guard.sh` alerts on every scheduled run when it is not
     on `main`.
   - Each task starts a feature branch off up-to-date `main` **in a git
     worktree outside the project folder**, including doc-only changes:
     `git -C /Users/quis worktree add -b feat/<short-name> <dir> main`.
     Remove the worktree after merge (`git worktree remove <dir>`).
   - Verification runs that call real code from a worktree must still
     neutralize side effects (rule 10). Run from a temp working directory
     so relative ledger paths land there, and hash the project before and
     after.
   - All commits happen on the branch (spec artifact first for protected-path
     work, then build commits). The branch is where testing AND team review
     happen.
   - Merge to `main` only when: full suite green on the branch, live
     verification done (brief/wrapper runs where relevant), and — for
     PROTECTED files — team review given.
   - Then push `main`; delete the merged branch locally. Branches stay local
     unless review needs them remote. `main` is never the testing ground.

2. **Suite green before any commit.** Full run: `python -m pytest -q`
   (no expected count is kept here: a hand-written number went stale three
   times; the run's own summary line is the count, and a dated count goes in
   the validation_log entry for the change). `conftest.py` isolates EVERY test:
   each runs in its own tmp_path (relative ledger paths land there), the
   absolute-path writers are redirected, unit tests cannot reach the network
   (mark real-network tests `@pytest.mark.integration`), and the session
   FAILS if ANY file in the project (logs/ included; caches, venv/ and .git
   excepted) was created, changed or deleted. Never weaken these to make a
   test pass. The floor that must never be weakened to make something pass:
   - the **banned-token display floor** (`tests/_plain_english.py`, checked
     against the gold BRIEFING in `test_gold_briefing.py` and the week-ahead
     plan in `test_week_ahead.py`) — rendered output stays plain-English: no
     ADX / pivot / HH-HL / LH-LL / ATR-ratio, no raw snake_case tokens
   Floor changes happen only with the owner's explicit authorization, each
   documented old → new in the test and its spec. (2026-12-10, owner ruling:
   a second floor was removed together with the decision path it guarded,
   and the banned-token patterns moved verbatim to `tests/_plain_english.py`.)

3. **Evidence honesty.** No VALIDATED label without non-overlapping N. Every
   study reports honest N (flag N<20 as INSUFFICIENT). No forward-test candidate is
   ever proposed from in-sample grid selection. Negative results get logged in
   `validation_log.md` with the same care as positives.

4. **Plain-English rendering.** Anything a trader reads (the BRIEFING, the
   week-ahead plan, notifications) uses plain words — enforced by test, not
   convention. Internal names, logs, and CSVs
   keep technical terms.

5. **Premise inspection before destructive or assumption-based action.** If
   the stated premise of an instruction fails inspection — the file isn't
   what it was described as, the target belongs to another project, the spec
   being "executed" doesn't exist — **STOP and report instead of proceeding.**
   Precedent: crontab entries assumed to be this repo's stale producers were
   inspected, found to belong to other projects, and left untouched.

6. **Report every run.** End with: files touched, diffstat, tests run and
   result, anything deferred for team review. A blocked task reported cleanly
   is a success; an unreviewed change to the tradeable path is the only
   failure mode that matters.

7. **Two-Gate Verification Standard (adopted 2026-07-31).**
   - **Gate 1 — controlled-input tests:** failure paths, rare conditions,
     pinned values. Required, NEVER sufficient. No merge on Gate 1 alone.
   - **Gate 2 — pre-merge reality verification (mandatory):** real OANDA,
     real files, real scheduled paths. Every run report carries a
     **REALITY GATE** section showing actual output. Mock results may never
     appear in it. Run it with `scripts/reality_run.py briefing|script`,
     which neutralizes every side effect and certifies it (see rule 10). An
     exit code is not a certification: a target can print a failure and
     exit 0 (an earlier brief did, on an error page), and the tool treats a
     `BRIEFING FAILED:` line or a traceback as a failure (exit 3).
   - **Gate 3 — PENDING LIVE CONFIRMATION:** anything only time can prove
     (a scheduled job firing, an alert on a real flip, a ledger graded by
     the market) gets an entry in `validation_log.md`'s PENDING LIVE
     CONFIRMATION section; entries are cleared with date + evidence when
     reality performs them. Never claim a time-dependent behavior works
     until reality has performed it.

8. **A CADENCE REQUIRES A LIVE WRITER (adopted 2026-09-16).** Artifacts
   with no live producer are inventoried (`READ_SIDE_NO_CADENCE` in
   `scripts/artifact_freshness.py`) and never alarmed on — a permanent
   alarm is indistinguishable from a broken one, and the first response to
   a channel that always screams is to stop reading it. Precedent: two
   writer-less ledgers were alarmed on until 2026-09-16.

9. **A ZERO FROM AN UNVERIFIED PATH IS NOT DATA (adopted 2026-09-16).**
   Every ledger-derived display must distinguish **"no observations"** from
   **"path not proven live."** Three times a can't-fire has rendered as a
   no-setup (2026-09-09 to 2026-09-16; once an empty ledger graded nightly
   read as a framework that issued no signals, when it had issued at least
   one). The gold BRIEFING's "ARRIVAL and LEVEL BREAK alerts are not live
   yet" line is this rule at work.
   A zero never shown capable of being non-zero is absence of evidence,
   not evidence of absence, and the display must say which.

10. **VERIFICATION RUNS MUST NEUTRALIZE EVERY SIDE EFFECT ON THE PATH THEY
    EXERCISE (adopted 2026-09-16)**, not only the one under test.
    A target that writes three ledgers, run by a Gate-2 check that redirects
    one, contaminates two (precedents 2026-09-11 and 2026-09-16). Use
    `scripts/reality_run.py` for any run
    that touches real code and real data. It runs the target from a temp
    working directory with copies of the ledgers and the `.env` credentials,
    then hashes the whole project before and after and fails (exit 2) if
    anything changed. It needs no knowledge of which writers exist, which is
    exactly what the 2026-09-16 run lacked. Add `--code <worktree>` to verify
    a branch against the live ledgers. A contaminated evidence row can
    never be removed — the ledgers are append-only — so prevention is the
    whole of the cure.

11. **NO CLAIM WITHOUT OBSERVED EVIDENCE (owner-directed 2026-09-29).**
    Nothing is reported as done, fixed, working, safe or validated unless it
    was observed this session with a check shown able to fail. That means a
    positive control for "found nothing" and a mutation test for "the test
    catches it". Label every claim VERIFIED / OBSERVED / INFERRED / PENDING /
    NOT CHECKED; only VERIFIED may be called done. Exit codes, counts and `ls`
    are not certification. When an overclaim is discovered, lead with it and
    log a dated correction. Precedent: Phase 1 was reported finished with six
    inferred claims (validation_log 2026-09-29 CORRECTION). Method and report
    format: the `evidence-validation` skill (`foundation/skills/`).

12. **A NOTIFICATION IS TESTED FOR WHETHER IT SHOULD REACH THE OWNER**
    (adopted 2026-10-19, team review). Not only whether its
    content is correct: market status, unchanged state and actionability
    are tested the same way. A notification path with no such test does
    not merge.

---

## Live entry points (what "reachable" means)

launchd runs seven jobs from `scripts/launchd/`:
- `briefing` — `scripts/scheduled_briefing.sh` → `gold_briefing.py`, the
  morning gold BRIEFING (5-minute catch-up slots, `scripts/briefing_catchup.py`).
- `calendar` — `scripts/scheduled_calendar.sh` → `calendar_fetch.py`
  (Sunday; high-impact US events).
- `release-actuals` — `scripts/scheduled_release_actuals.sh` →
  `release_actuals.py`, every minute (RAF-1).
- `desks` — `scripts/scheduled_desks.sh` → `scripts/run_desks.py` → `desks/`,
  the six information desks: one set of six rows in `desk_reports.csv` each
  weekday morning gold is open, due from 3:35 AM PT (5-minute catch-up
  slots). It sends no notification; a failing desk shows on its page
  (`logs/desks/latest.txt`) and in Sunday's heartbeat.
- `trend-record` — `scripts/scheduled_trend_record.sh` →
  `scripts/run_trend_record.py` → `trend_record.py`: the rule of R63, one line
  in `trend_record.csv` on the first day of each month gold trades, due from
  4:00 AM PT, and the finished month's row in `trend_results.csv` after that
  day's 2:00 PM PT close (docs/specs/trend_record_spec.md). Candidate
  `GOLD_TREND12_v1`, first line 4 Jan 2027. It sends no notification; its page
  is `logs/trend/latest.txt`.
- `gold-watcher` — `scripts/scheduled_gold_watcher.sh` →
  `scripts/run_gold_watcher.py` → `gold_watcher.py` → `gold_pullback_rule.py`:
  every 15 minutes while gold is open, and once after each close, it records
  candidate `GOLD_PULLBACK_TREND_v1` (R64's Way 1, on the month's trend side
  only; graded from 4 Jan 2027, a practice run before) in the `pullback_*`
  files, keeps the page `logs/watcher/latest.txt`, and sends each new stage
  once by iMessage (`scripts/imessage.sh`), falling back to a WATCHER banner
  through `notify.sh` (docs/specs/gold_watcher_spec.md). It places no trades.
- `heartbeat` — `scripts/weekly_heartbeat.sh`, Sunday proof of life.

launchd runs `/bin/bash` 3.2 (see `test_shell_syntax.py`). Anything not
reachable from these jobs is research (`studies/`) or a manual tool
(`scripts/week_ahead.py`, `scripts/backup_ledgers.py`,
`scripts/reality_run.py`).

**Circuit-breaker prerequisite (team review 2026-10-18).** Before the first
real-money trade, a gold circuit breaker (risk limits enforced in code) must
be built, wired to the live path and exercised. None exists today, so no
risk limit is enforced and none may be described as active.
