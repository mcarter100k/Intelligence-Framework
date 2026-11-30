# Installed-skill freshness check (owner ruling U1, 2026-11-30)

**Ruling U1:** "Add a check that compares each installed skill against its
built source and reports any difference - in the heartbeat is fine, a hash
comparison is enough."

**Zone:** free zone (`scripts/`, tests, docs). No protected module and no
ledger is touched.

## Why

- On 2026-11-30 the installed `trading-foundation` skill opened with a
  sentence that was never in its source,
  `foundation/skills/trading-foundation/SKILL.md`. Someone had edited the
  installed copy directly. A rebuild would have reverted it silently, and
  nothing would have noticed either the edit or the revert.
- The gap was first recorded on 2026-11-05 (validation_log, "SKILL REBUILT
  with M40": "Nothing checks that the installed skill is current with
  `foundation/`").
- `tests/test_skill_build.py` cannot close it. It compares file *names*
  between a fresh build and what `SKILL.md` documents, never the installed
  copy, and never contents.

## What it does

`scripts/skill_freshness.py`:

1. **Builds the source** with the real `foundation/build_skill.sh` into a
   temp directory, so the check uses exactly what a rebuild would install.
   It does not reimplement the build.
2. **Compares, for each skill the build produced:** every file's sha256 in
   the build against `~/.claude/skills/<skill>/`, in both directions.
   - Ignored: `__pycache__/` and `.DS_Store`. A skill's Python scripts
     write bytecode caches when they run; those are not drift.
3. **Reports one line per state:**
   - `skills: <name> in step with source (<n> files)`;
   - `skills: SKILL DRIFT <name>: changed <files>; only installed <files>;
     only in source <files>` (files listed, capped at 5 per kind with a
     count);
   - `skills: SKILL DRIFT <name>: not installed`;
   - `skills: SKILL CHECK UNAVAILABLE (<reason>)` when the build fails or
     the check itself errors;
   - `skills: no source in this repo, not checked: <names>`, for installed
     skills the build does not produce (for example `pick-analysis`,
     `no-guess`, `daily-slip`). Names starting with `_` (the archive) are
     skipped. This line is never a pass: those skills cannot drift from a
     source that does not exist here (AGENTS rule 9).
4. **Writes nothing** to the installed skills or the project. The temp
   build is removed.
5. **Can be run by hand:** `python3 scripts/skill_freshness.py` prints the
   lines and exits 1 on drift or when unavailable, 0 otherwise.

## In the heartbeat

- `weekly_heartbeat.sh` adds the lines as section 7 of its report.
- `SKILL DRIFT` and `SKILL CHECK UNAVAILABLE` join the NEEDS ATTENTION
  pattern, so either one becomes the notification's summary line.
- **Direction is not judged.** A drift line says the installed copy and the
  source differ. Whether to rebuild (the source wins) or to copy the edit
  into the source (the installed copy wins) is the owner's call. The check
  never rebuilds.

## Known limit: the heartbeat is muted

- `ALERTS_MUTED` has been present in the live project since 2026-11-17.
  HEARTBEAT is not an exempt category (`scripts/notify.sh`).
- So until the owner unmutes or exempts it, a drift line reaches the weekly
  heartbeat log (`logs/heartbeat_<date>.log`) but not the owner's screen.
- This spec does not change the mute. That is the owner's decision.
- **Resolved 2026-11-30 (ruling V1):** the heartbeat is now exempt from
  the mute (`alert_mute_spec.md` amendment), so a drift line reaches the
  owner every Sunday.

## Tests (AGENTS rule 12: whether it should reach the owner)

Unit (`tests/test_skill_freshness.py`), on hand-made trees:
- an identical tree is in step;
- a changed byte, an extra installed file, a missing installed file and a
  missing skill are each reported as drift, naming the file;
- `__pycache__` and `.DS_Store` are ignored;
- skills with no source are listed as not checked, and `_archive` is
  skipped;
- a failing build is SKILL CHECK UNAVAILABLE, never in step;
- the real build into a temp directory compared with itself is in step (a
  positive control for the build path).

Wrapper (`tests/test_wrapper_behavior.py`), using the real heartbeat with
a fake HOME:
- skills built into the fake HOME: the heartbeat stays "healthy";
- one installed file edited: the notification says NEEDS ATTENTION and
  SKILL DRIFT;
- no `foundation/` in the project: SKILL CHECK UNAVAILABLE and NEEDS
  ATTENTION.

## Gate 2 and Gate 3

- **Gate 2:** run the real check against the real installed skills, plus a
  positive control on a copy with one byte changed. Run the real heartbeat
  wrapper on a copy of the live project with the real HOME.
- **Gate 3, PENDING:** the next scheduled Sunday heartbeat (12:30 PM PT)
  writes a `skills:` line in its log.
