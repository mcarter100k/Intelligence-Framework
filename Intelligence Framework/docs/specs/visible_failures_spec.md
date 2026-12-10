# Spec: make failures visible (Phase 2 of the 2026-09-29 audit plan)

Status: this spec is committed before any build commit on
`feat/phase2-visible-failures`. The owner directed Phase 2 in session
2026-09-29.
Protected files touched: `oanda_feed.py`, and the regime reader of the
retired currency-pair framework.
Merge is HELD for owner review.
Everything else (`scripts/`, tests, docs) is free zone.

> **2026-12-10:** the parts about the retired currency-pair framework were
> removed or made generic (owner ruling: the repo is gold only). The
> original is in git history at 9e97244.

## Why

AGENTS.md M32: "the error path must not look like a quiet market". The
39-day outage showed what happens otherwise: failures that look like normal
operation go unnoticed for weeks. The audit found seven places where they
still do.

**Each defect below was reproduced on `main` (58433b4) before any change,**
by running the real wrapper scripts in a throwaway project with stub
targets, and by driving the real regime reader with simulated OANDA failures.
The raw output is in the Phase 2 entry of validation_log.md.

| # | Defect (reproduced) | Observed on main |
|---|---|---|
| D1 | The grader crashing with a traceback is recorded as a SUCCESS | health after the crash: `consecutive_failures: 0`, `last_success_utc` set |
| D2 | The brief's non-`##ALERT##` stderr (e.g. "regime logger failed") is discarded | the line was absent from the day log |
| D3 | A brief crash's traceback is lost; it is only counted as "no output" | no Traceback in the day log |
| D4 | Both jobs share one failure counter, so a grader success sends a false RECOVERED for a failing brief | notifications: UNHEALTHY, then "RECOVERED after 2 failed runs" from the grader |
| D5 | A stale owner-written notes file (since removed) fails every healthy brief run | health: 1 failure, reason `STALE: <that file>` |
| D6 | Freshness uses file mtime, so a grader rewrite hides a ledger whose newest row is 2000h old | `fresh: <ledger>.csv — 0h old` |
| D7 | A revoked key (401), an OANDA outage (503) and a timeout all read "Not enough data to calculate regime indicators", after exactly 1 attempt | all three cases, attempts=1 |

## Changes

1. **Per-job health (`scripts/health_state.py`).**
   - Usage becomes `record-failure <job> <reason>` / `record-success <job>`.
     Jobs are `brief` and `outcomes`.
   - Each job keeps its own streak, its own daily alert, and its own RECOVERED
     line, prefixed with the job's name.
   - The old flat state migrates into the `brief` job on first read, because
     the stored streak today comes from brief failures.
   - `status` prints every job.
   - **Fixes D4.**
2. **Wrappers record crashes and keep error output.**
   - `scheduled_brief.sh` appends the full stderr to the day log, not only
     `##ALERT##` lines.
   - Both wrappers capture the Python exit code. A nonzero exit, or
     "Traceback" in the output, is a FAILURE with a reason naming it.
   - The outcome wrapper's failure grep gains "Traceback" and the nonzero
     exit check.
   - **Fixes D1–D3.**
3. **Human-cadence artifacts remind; they never fail a run.**
   - An owner-written notes file (since removed) has no live writer. Per rule 8
     ("a cadence requires a live writer"), past-due renders as a `DUE:` line
     that shows in the day log and the Sunday heartbeat, not as a `STALE:`
     line that fails the run.
   - **Fixes D5.**
4. **Freshness by the newest row.** For the four CSV ledgers written by the
   live path, age is measured from the newest row's `timestamp` column. mtime
   remains the fallback only for files with no parseable row timestamp
   (the calendar). **Fixes D6.**
5. **OANDA errors say what happened, and transient ones retry (protected).**
   - `oanda_feed._get_bars` classifies every failure: HTTP 401/403 as
     credentials rejected, HTTP 429 as rate limited, HTTP 5xx as an OANDA
     server error, a timeout, a connection failure, or missing credentials.
     The latest classification is exposed through `oanda_feed.last_error()`.
   - Transient failures (timeout, connection, 429, 5xx) retry twice, waiting
     1s and then 2s. Credential errors never retry.
   - The regime reader (retired since) reports `OANDA unreachable —
     <classification>` when the D1 fetch returned nothing, and keeps "Not
     enough data" for genuinely short history. Its dead retry is removed;
     the callee never raises, so it could not run.
   - **Fixes D7.**
6. **Carried from Phase 1, item 6.**
   - The static substring pins on the wrapper sources
     (`test_notify_helper::test_wrappers_source_helper_and_use_categories`
     and one in a retired digest test) are replaced
     by behavioral tests that run the real wrappers.
   - To make that possible, the wrappers read their project directory from
     `INTEL_PROJ`, defaulting to the current hardcoded path. launchd sets
     nothing, so production is unchanged.

## Out of scope (recorded)

- `get_live_price` error classification. It has no live caller.
- A transient H4 failure still yields STAND_DOWN for that run. The retry
  reduces how often; the underlying logic is Phase 5.

## Verification (evidence-validation standard, AGENTS.md rule 11)

- **Gate 1.**
  - Behavioral wrapper tests for D1–D6, and feed/regime tests for D7.
  - Every new test must FAIL against `main`'s code (controlled comparison)
    and pass on the branch.
  - Mutation tests on each fix.
  - The full suite, under the whole-project guard.
- **Gate 2.**
  - Re-run the same BEFORE measurement scripts against the branch: all 7
    defects must now report ok.
  - `scripts/reality_run.py brief` and `grader` against the live ledgers
    with the branch code: project UNCHANGED, no failure markers.
  - A real OANDA call with a deliberately invalid key, in a reality_run with
    a scratch `.env`, must show the credentials classification and exactly
    1 attempt.
- **Gate 3 (PENDING).**
  - The first scheduled brief and grader runs after merge record per-job
    health.

## Addendum (2026-09-29): `/code-review` findings, verified before fixing

The review was run on this branch after the build. Its ten findings were
reported unverified, so each was reproduced on the branch first
(AGENTS.md rule 11).

| # | Finding | Verdict | Fix |
|---|---|---|---|
| F1 | The grader's crash reason could name buffered stdout | NOT REPRODUCED (the reason was correct) | Defensive: stderr is captured separately, and the reason is parsed only from it (`scripts/crash.sh`) |
| F2 | An empty response left `last_error` from another fetch | CONFIRMED (one instrument's timeout was reported for another instrument's empty D1) | Every return path records its own cause |
| F3 | The brief cut the reason at 60 chars and labelled a 401 "unreachable" | CONFIRMED | Short classification first; the reason is kept to 200 chars; the prefix is "OANDA data unavailable" |
| F4 | Retries on every fetch during an outage | CONFIRMED (about 33s per fetch, about 8 min per brief) | Outage breaker: 1 attempt per fetch for 120s after a fetch exhausts its retries |
| F5 | A mistyped job name was folded into `brief` | CONFIRMED | Any job name is its own job; only the legacy reason-only call maps to `brief` |
| F6 | A header-only ledger fell back to mtime | CONFIRMED (read fresh at 0h) | No timestamped rows means STALE |
| F7 | The heartbeat said "STALE (>7d)" inside the 216h cadence | CONFIRMED (code) | A DUE reminder at 216h |
| F8 | `{"brief": null}` silenced health tracking permanently | CONFIRMED (no output after 2 failures) | Malformed job entries are treated as zero state |
| F9 | The heartbeat had no behavioral test | CONFIRMED | Four heartbeat tests execute the real script |
| F10 | Crash parsing was duplicated | CONFIRMED (code) | One helper, `scripts/crash.sh` |
