# AGENTS.md — operating contract for AI agents in this repo

**Mission context:** quantitative decision framework for **gold (XAU/USD)
only**. The GBP/AUD and GBP/JPY framework was stopped 2026-11-17 (owner
ruling M1) and removed from the repo 2026-12-10 (owner ruling; validation_log
2026-12-10; it lives on in git history). Core philosophy: nothing is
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
```

(History: `gold_levels.py` and `gold_briefing.py` were added 2026-11-19 per
configuration_detector_spec.md §14.2. `market_basics.py` was added 2026-12-10:
it holds the price helpers the gold path used to import from the GBP
`regime_detection.py` and `entry_confirmation.py`, moved verbatim. The GBP
modules on this list until 2026-12-10 were removed with the GBP framework.
`news_gate.py` now holds only the calendar's coverage rule.
`release_actuals.py` added 2026-12-10 per docs/specs/release_actuals_spec.md
ruling D4: it runs every minute under launchd and sends the NUMBERS
notification after each covered US release. Protected-path specs become
repo artifacts before building.)

**Held, not on any live path (2026-12-10):** `exclusions.py`,
`session_guard.py`, `risk_config.py`, `trade_management.py` and
`scripts/daily_digest.py` stay only because `scripts/trader_review.py` (the
idea log that takes gold as a practice instrument, gold_plan A2) imports
them, pending the owner's ruling on it. Changes to them still need review.

**Frozen candidate specs.** Any future shadow candidate is FROZEN once
logging starts. Parameter changes are NEVER edited in place: any change starts
a **new candidate id** (e.g. `NAME_v2`) with a **fresh ledger**. Review gates:
FLAG at N=30 graded episodes, DECISION at N=60. Episodes = non-overlapping
horizons, not raw rows. **FUTILITY checkpoint (team review 2026-10-19,
docs/specs/futility_rule_spec.md):** once, when a candidate first reaches
N=20 graded independent episodes, compute the 90% one-sided upper bound on
mean R (`power_check.bootstrap_upper_bound`, each episode's first-fire R).
Below +0.15R → REFUTED and retired; otherwise it runs to N=30. Never
re-evaluated. (The three GBP candidates were retired 2026-11-17 and their
code and ledgers removed 2026-12-10; `foundation/candidates.md` keeps the
record.)

**Data ledgers are evidence — append-only via their writers, never by hand:**
`notification_log.csv` (gold_briefing reads it for ARRIVAL and LEVEL BREAK)
and everything under `logs/`. Agents never edit, regenerate, or delete them.
(The GBP ledgers were removed with the GBP framework by owner ruling,
2026-12-10.)
(`logs/archive_prerebuild/` and the GBP job logs were permanently deleted
by owner ruling 2026-12-10, with the GBP ledgers.)
**Every write goes through `ledger_io.py`** (added 2026-09-30,
docs/specs/safe_ledger_writes_spec.md). Use `append_row` for appends,
`atomic_write_rows` for rewrites, and `migrate_header` for schema changes,
and hold `locked(path)` from the read to the write of any read-modify-write.
A bare `open(ledger, "w"/"a")` loses concurrent rows, and a crash mid-write
empties the file; both were reproduced. `scripts/backup_ledgers.py` writes
hash-verified copies to `backups/<UTC stamp>/`; never edit them. (The GBP-era
backups, 2026-09-30 to 2026-11-17, were permanently deleted by owner ruling
2026-12-10.)

**`validation_log.md` is append-only.** Corrections are new dated entries,
never rewrites of old ones (see the Honesty Correction banner for the format).

**Former quarantine zones — REMOVED 2026-09-29** (owner-approved audit,
`docs/audit_2026-09-29.md`). `shadow/` (the legacy signal stack; 0
comparisons ever logged, superseded by `shadow_signals.py`) and
`legacy_validators/` (invalidated overlapping-window methodology) are gone
from the tree and live only in git history. Their priors are not evidence;
restoring either requires team review and a concrete evidence path.

---

## FREE ZONE — agents may build with tests green

- `studies/` — report-only research scripts (the methodology record; never
  deleted, never imported by the live path)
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
   documented old → new in the test and its spec. So far: 2026-09-30
   (docs/specs/decision_logic_spec.md) tightened the stand-down matrix.
   2026-12-10 (owner ruling, GBP removal): the **stand-down consistency
   matrix** (`tests/test_regime_detection_p1.py` T34–T41, `apply_filter` as
   the single stand-down authority) was removed with `apply_filter` and the
   GBP decision path it guarded; the banned-token patterns moved verbatim
   from `tests/test_brief_display.py` (a GBP brief test, removed) to
   `tests/_plain_english.py`.

3. **Evidence honesty.** No VALIDATED label without non-overlapping N. Every
   study reports honest N (flag N<20 as INSUFFICIENT). No shadow candidate is
   ever proposed from in-sample grid selection. Negative results get logged in
   `validation_log.md` with the same care as positives.

4. **Plain-English rendering.** Anything a trader reads (REASON, EXIT IF,
   MARKET STATE, DATA BASIS, THE FULL PICTURE, notifications) uses plain
   words — enforced by test, not convention. Internal names, logs, and CSVs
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
     exit 0 (the GBP brief did, on an error page), and the tool treats a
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
   a channel that always screams is to stop reading it. Precedents:
   `trades.csv` (2026-09-16), `trade_log.csv` (2026-09-16).

9. **A ZERO FROM AN UNVERIFIED PATH IS NOT DATA (adopted 2026-09-16).**
   Every ledger-derived display must distinguish **"no observations"** from
   **"path not proven live."** Three times a can't-fire has rendered as a
   no-setup: `log_regime` (2026-09-09), THRUST_PULLBACK, and
   `trade_signal_log` (2026-09-16 — an empty ledger graded nightly read as
   a framework that issued no signals, when it had issued at least one).
   A zero never shown capable of being non-zero is absence of evidence,
   not evidence of absence, and the display must say which.

10. **VERIFICATION RUNS MUST NEUTRALIZE EVERY SIDE EFFECT ON THE PATH THEY
    EXERCISE (adopted 2026-09-16)**, not only the one under test.
    `get_decision_brief` writes three ledgers; a Gate-2 run that redirects
    one contaminates two. Precedents: `trades.csv` test spill
    (2026-09-11), `session_context_log` + `regime_classification_log`
    contamination (2026-09-16). Use `scripts/reality_run.py` for any run
    that touches real code and real data. It runs the target from a temp
    working directory with copies of the ledgers and the `.env` credentials,
    then hashes the whole project before and after and fails (exit 2) if
    anything changed. It needs no knowledge of which writers exist, which is
    exactly what the 2026-09-16 run lacked. Add `--code <worktree>` to verify
    a branch against the live ledgers. A contaminated evidence row can
    never be removed — the ledgers are append-only — so the only remedy is
    a registry entry (`exclusions.py`) keeping it out of every tally
    forever. Prevention is the whole of the cure.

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

**Gold only (GBP stopped 2026-11-17, owner ruling M1; removed 2026-12-10).**
launchd runs four jobs from `scripts/launchd/`:
- `briefing` — `scripts/scheduled_briefing.sh` → `gold_briefing.py`, the
  morning gold BRIEFING (5-minute catch-up slots, `scripts/briefing_catchup.py`).
- `calendar` — `scripts/scheduled_calendar.sh` → `calendar_fetch.py`.
- `release-actuals` — `scripts/scheduled_release_actuals.sh` →
  `release_actuals.py`, every minute (RAF-1).
- `heartbeat` — `scripts/weekly_heartbeat.sh`, Sunday proof of life.

The GBP jobs (`brief-asia`, `brief-london`, `brief-ny`, `outcomes`) were
unloaded with `launchctl unload -w` on 2026-11-17; their plists and wrappers
were removed 2026-12-10. launchd runs `/bin/bash` 3.2 (see
`test_shell_syntax.py`). Anything not reachable from these jobs is research
(`studies/`) or a manual tool (`scripts/week_ahead.py`,
`scripts/trader_review.py`).

**Circuit-breaker prerequisite (team review 2026-10-18).** Before the first
real-money trade, a circuit breaker must be wired to the live path and
exercised. `session_guard.py` and `risk_config.py` were built for the GBP
pairs (pips, the shared-GBP-leg rule) and were never wired; gold needs its
own. Until then the stated risk limits are unenforced and must never be
described as active.
