# Live guard tiers and test-copy marking (owner rulings Y1–Y3, 2026-11-30)

**Zone:** free zone (`scripts/notify.sh`, `scripts/live_guard.sh`,
`scripts/weekly_heartbeat.sh`, tests, docs).

## What happened

- On 2026-11-30 two pre-merge Gate 2 runs of the real heartbeat used
  temporary copies of the project. The copies had no `.git`, so the live
  guard reported "Live checkout is on (detached HEAD or git unavailable),
  not main". The live checkout itself was on `main` throughout (reflog since
  2026-11-17: merges and one commit on `main` only).
- The guard cannot tell "git unavailable" from "detached". The owner's
  reviewers read it as a detached live checkout and issued urgent rulings
  (X1–X5).
- One of those runs, testing the V1 mute exemption, put a heartbeat on the
  owner's screen. Its content was real, and its text was word for word what
  a production heartbeat says ("… → logs/heartbeat_2026-11-30.log"),
  although the file was in the temp copy, not `logs/`. Nothing told the
  owner it was a test (incident I35).

## Rulings

- **Y1:** the guard gets its own LIVE BRANCH category, exempt from the mute.
  The general ALERT category stays muted: it also carries the GBP trade
  alerts.
- **Y2:** "git unavailable" and "not main" are different conditions, with
  different messages and different severity. A temp copy with no `.git` is
  normal; a detached live checkout is not.
- **Y3:** test runs must not be mistakable for production.

## The guard, after (`scripts/live_guard.sh`)

| Condition | Log | Notification |
|---|---|---|
| git works, on `main`, code unchanged | nothing | none |
| git works, on another branch | `##ALERT## LIVE BRANCH: Live checkout is on branch <name>, not main …` | **LIVE BRANCH**, exempt from the mute |
| git works, detached | `##ALERT## LIVE BRANCH: Live checkout is detached at <short sha> (committed <date>), not main …` | **LIVE BRANCH**, exempt |
| git works, tracked code differs from HEAD | `##ALERT## LIVE CODE MODIFIED: …` (as before) | **LIVE BRANCH**, exempt. The same principle: the system is running code nobody approved |
| git unavailable, `$PROJ` is the live checkout | `##ALERT## GUARD BLIND: cannot check the live checkout: git unavailable (<reason>)` | ALERT (muted while muted); and the weekly heartbeat flags it (below) |
| git unavailable, `$PROJ` is not the live checkout | `guard: not a git checkout (a test copy); branch and code not checked` | none |

- **"The live checkout"** means `$PROJ` equals the live path,
  `/Users/quis/Intelligence Framework` (`INTEL_LIVE_PROJ_PATH` in
  `notify.sh`; the environment variable overrides it for the behavioural
  tests only, like `INTEL_PROJ`).
- **"git works"** means `git -C "$PROJ" rev-parse --is-inside-work-tree`
  succeeds.

## The mute exemption (`scripts/notify.sh`)

- First words exempt: BRIEFING, ARRIVAL, RELEASE, BREAK, LEVEL, HEARTBEAT,
  **LIVE** (new; only the guard sends a subtitle starting with LIVE).
- The pinned list in `tests/test_gold_briefing.py` becomes seven:
  `LIVE BRANCH` sent, `XLIVE` not sent, ALERT still not sent.

## Test-copy marking (`scripts/notify.sh`)

- When `$PROJ` is not the live checkout, every notification is marked:
  - title `Intelligence Framework · TEST COPY` (instead of `Intelligence
    Framework`);
  - message starting `TEST COPY, not the live system · `.
- The subtitle is unchanged, so the mute exemption still matches it.
- The mark depends only on where the run is, so it covers any test copy,
  however it was made.

## The weekly heartbeat (`scripts/weekly_heartbeat.sh`)

- A new section prints one `live checkout:` line:
  - `live checkout: on main at <short sha>`;
  - `live checkout: LIVE BRANCH, <branch or detached at sha>`;
  - `live checkout: GUARD BLIND (git unavailable: <reason>)` (the live path
    only);
  - `live checkout: not a git checkout (a test copy)`.
- `LIVE BRANCH` and `GUARD BLIND` join NEEDS ATTENTION.

## Tests (AGENTS rule 12)

- Guard: each row of the table, including detached with its sha, and both
  git-unavailable cases. The live case uses `INTEL_LIVE_PROJ_PATH` pointed
  at a non-git temp directory.
- notify: a test-copy notification carries the mark; a live-path
  notification does not (the pinned invocation test runs both ways). LIVE
  BRANCH is sent while muted; ALERT is not.
- Heartbeat: each `live checkout:` line, and NEEDS ATTENTION for LIVE
  BRANCH and GUARD BLIND.

## Gate 2 and merge

- Gate 2: the guard on the real live checkout (on `main`: silent); the
  real heartbeat on a temp copy, whose notification must carry TEST COPY.
- **Not merged until today's 3:45 AM PT BRIEFING has run and been
  confirmed** (ruling Y4: one change at a time on the BRIEFING path; the
  guard runs inside every due BRIEFING run).
