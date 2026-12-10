# Spec addendum: session movement study, the wrapper method (definitions)

**What this file is now (2026-12-10).** It began as the frozen addendum
(2026-11-05, commit 9d0365f) that replicated the session movement study on
the retired currency-pair data's 2021–2026 span. That replication's data,
control run, comparison and results were removed on 2026-12-10 (owner
ruling: the repo is gold only); the full original is in git history at
9e97244. Kept here, under its original number, is the part of §3 the gold
session study (gold_session_study_spec.md §3) reuses: the wrapper that
rebinds the unmodified runner's inputs, and the code pins it checks first.
Steps 3–5 of the original §3 (a byte-for-byte control on the retired data,
the modern run and the comparison) were dropped; the gold study declares
why it needs no control run.

## 3. Method: the unmodified runner, driven by a wrapper, proven by a control

The runner cannot run on another span or instrument as written: its data hashes and day
window are constants. The approved method:

1. **The wrapper.** `studies/session_movement_replication.py` imports the
   runner and rebinds only three inputs, then calls the runner's own
   `run()`:
   - `session_movement_study.EXPECTED_HASHES`;
   - `session_movement_data.STUDY_FIRST_DAY`;
   - `session_movement_data.STUDY_LAST_DAY`.
2. **Code pins, checked by the wrapper before any computation.** It
   refuses to run if any of these differ (they are the values at the
   original run, 2f7c68b):
   - `session_movement_study.py` `2302ab4203419186ca3341906bad017aed4b81e5a653c5ae78dd60883724935d`
   - `session_movement_data.py` `3f2d43145eca863ace4ad30a2b7af542747f1ad2bf105bb91bc613c61b655ff1`
   - `history_study_convert.py` `584ff76da113d3ab8d8eae277f95b6596981badfb8923634063b87de044ea553`
