# Spec GPF-2: which entry timeframe, if any, beats the waiting order? (pre-registration)

**Status:** FROZEN. **Signed off by the owner Mon 7 Dec 2026, about 1:05 AM
PT** ("freeze and run"), after independent review and the owner's rulings
H1–H2. The freeze commit pins this file's sha256 in the runner (`SPEC_SHA`).
No R of a paired difference on any timeframe was computed before the freeze;
counts (§5) and power (§6) are outcome-free. It runs once. Any change after
freezing is a new id and a fresh run.

**Where it comes from.** After R53 (GPF-1), the owner asked to "check each
timeframe from 5 min to H1". GPF-1 already measured 15 minutes on the same
data: signal minus the waiting order was −0.004R (A) and −0.003R (C). This
spec tests the other three: **5-minute, 30-minute and 1-hour**.

**Owner rulings (2026-12-07, before any outcome):**

| # | Question | Ruling |
|---|---|---|
| H1 | What decides each timeframe's verdict | **Beat the waiting order** on the same setups (§4) |
| H2 | Which signals | **A and C** on each timeframe, as in GPF-1: six cells |

## What you are deciding (plain English)

- Every rule of GPF-1 stays the same: the 4-hour break, the Fibonacci from
  the bottom of the move, the touch of 38.2%, the stop 0.05 daily ATR beyond
  50%, the target 0.02 ATR before −0.27, the 1:3 rule, the 30-bar windows,
  the 120-hour hold. Only the chart the signal is read on changes.
- For every trade a signal takes, the waiting order (L) on **the same setup**
  is graded too. The verdict asks one thing: **is the signal's R higher than
  the waiting order's R on the same setups, by more than chance?**
- **Expectation, stated before the run:** R50 found no 30/15/5-minute entry
  better than the 4-hour entry; R53 found 15-minute signals within about
  ±0.1R of the waiting order. A null result is the likely outcome. The test
  closes the question for these three timeframes.

## 1. Data

- **4-hour, 1-hour, daily:** the FRT-1 / GPF-1 archive files and pins. The
  1-hour signal cells read the archive H1 bars directly.
- **5- and 30-minute, verdict span:** `~/intel_study_archives/
  gold_subhourly_study/`, fetched 2026-12-07 by
  `studies/gold_subhourly_study_data.py` through the sealed-span guard:
  - M5: 560,243 bars, 2006-03-20 00:15Z → 2013-12-30 21:55Z, sha256
    `6270f137e750085205a01922229f5a5d63e26da45e8a57155059f0a108daa17b`;
    every archive STUDY hour has a bar, 93.10% have all twelve; 99.877% of
    fully covered hours within $0.05 of the archive H1 (55 larger, Sunday
    opens).
  - M30: 96,493 bars, 2006-03-20 00:00Z → 2013-12-30 21:30Z, sha256
    `359d1c6a1622482540f4c65338275a7a2a2e7f192e0b4eb22d50f8eb9c00dfc1`;
    98.15% fully covered; 99.775% within $0.05 (106 larger, Sunday opens).
  - Positive control: a $1 plant on one hour's high in a copy raised each
    count by one (55 → 56, 106 → 107).
- **Replication (learning only):** `gold_subhourly_used/` M5 `92c3957a…`
  and M30 `3f8636bc…` (GLS-1), and the archive's USED H1.
- The sealed span 2014–2021 is never read. Costs: GPF-1's (placeholders, J5).

## 2. The rule

GPF-1 §3 unchanged, with every "15-minute" read as the cell's timeframe:
the running B, the touch, signals A and C (swing k = 4 on every timeframe,
R50's rule), the deaths before entry, the exits, and the time exit (the
close of the last signal-timeframe bar ending by the close of the 120th
archive 1-hour bar after the hour holding the entry bar). Each cell has its
own slot (GPF-1 §3.7).

**The paired waiting order.** For each trade of a signal cell, the waiting
order on the same setup and the same timeframe's bars: GPF-1's L (buy at Z on
the touch bar, 1:3 required, the same stop, target and exits), graded with
no slot of its own. L reads the same touch bar as the signal (tested). A
setup where L has no graded trade has no pair and is counted by reason:
`below_1to3` (1:3 failed), `gap_through_stop` (the touch bar opened through
the stop), `open_at_end` (the data ended before L's exit).

**Missing bars.** The time exit counts 120 archive 1-hour bars, so an hour
missing from the archive is skipped, as in GPF-1. A 5- or 30-minute bar
missing inside an hour is simply not read: no touch or signal can happen on
it, and the time exit is the last bar that exists by the close of the 120th
hour. Each file must also have the cell's bar length as its commonest gap
between bars, or the run refuses (a file loaded under the wrong timeframe).

**What D can and cannot compare.** Each cell's D is measured against L on
that timeframe's own bars: the touch, L's fill and both exits are read on
the same chart. L's own result therefore differs a little between
timeframes, and the D of one timeframe is not a baseline for another. The
verdicts answer "does this timeframe's signal beat waiting on this
timeframe", never "which timeframe is best".

## 3. Cells

Six verdict cells: {5-minute, 30-minute, 1-hour} × {A, C}. Šidák α =
1 − 0.95^(1/6) = **0.00851**. The 15-minute cells are recomputed the same way
on the GPF-1 data as a reference row, with no verdict (already reported in
R53).

## 4. Verdicts (per cell, on the paired differences D = R(signal) − R(L))

Statistics: N pairs; mean, median, SD of D; mean of D without the largest D;
percentile bootstrap (20,000 resamples, seed 7): **one-sided 99.149% lower
bound** and **one-sided 90% upper bound** of mean D.

1. **INSUFFICIENT** if N < 20.
2. **SUPPORTED** (the signal beats the waiting order) if the 99.149% lower
   bound > 0 **and** mean D without the largest > 0.
3. **REFUTED** (the signal does not beat the waiting order by +0.05R) if the
   90% upper bound < +0.05R.
4. Otherwise **INCONCLUSIVE**.

A SUPPORTED cell says only that waiting for that signal beat the waiting
order on these setups; neither may be profitable (R53: L made +0.01R). Every
verdict line carries "placeholder costs; no venue (J5)".

## 5. Expected trades (counted 2026-12-07; no outcome)

Run through `scripts/reality_run.py --no-env --code <worktree>`: exit 0,
stderr empty, live project UNCHANGED by hash. Signal entries, lower (slot
held to every deadline and time exit) / upper (no slot). Pairs are at most
these (a setup where the waiting order does not enter has no pair).

| Timeframe | Touches (STUDY) | A, STUDY | C, STUDY | A, USED | C, USED |
|---|---|---|---|---|---|
| 5-minute | 606 | **108 / 311** | **70 / 237** | 83 / 275 | 51 / 170 |
| 15-minute (reference) | 590 | 63 / 203 | 37 / 116 | 49 / 161 | 21 / 69 |
| 30-minute | 576 | **37 / 131** | **20 / 68** | 27 / 89 | 9 / 25 |
| 1-hour | 557 | **20 / 69** | **9 / 19** | 14 / 35 | 2 / 8 |

- The 15-minute row equals GPF-1's counts exactly: the timeframe switch
  changes nothing else.
- **1-hour C cannot reach 20** (at most 19): it will be INSUFFICIENT. It stays
  in the six-cell family (owner ruling H2), which keeps the correction
  conservative.
- Slower timeframes fire later in the turn, so more signals fail 1:3 and more
  setups die at the stop line first (1-hour A: 381 killed of 557 touches).

## 6. Power (Šidák α 0.00851, 80% power, `power_check.py`)

The SD of D is a nuisance parameter; the planning range 1.0–1.5R is stated
here (R53's 15-minute interval implies about 0.8R, an outcome on this data,
not used). Smallest detectable mean D, at the lower / upper N:

| Cell | A | C |
|---|---|---|
| 5-minute | +0.31–0.47R / +0.18–0.27R | +0.39–0.58R / +0.21–0.31R |
| 30-minute | +0.53–0.80R / +0.28–0.42R | +0.72–1.08R / +0.39–0.59R |
| 1-hour | +0.72–1.08R / +0.39–0.58R | INSUFFICIENT by count |

The 5-minute cells can see a fairly small improvement over the waiting order;
the slower cells only a large one.

## 7. Side results (reported; never change a verdict)

Per cell: the signal's own R (GPF-1 statistics) and its random same-month
control; the paired L's R; the number of pairs where both hit the target,
both stopped, both timed out, or they exited differently (a gap exit counts
as its kind); the unpaired reasons; USED with the same lines.

## 8. Tests and run discipline

- Tests: every timeframe switch reproduces GPF-1's 15-minute cells exactly
  when given 15-minute bars; the paired L equals GPF-1's own L trade on the
  same setup whenever L's slot was free; the 1-hour time exit is 120 bars;
  verdict rules in order; pins; run once; refuse unfrozen. Named mutants,
  each caught.
- **Correction 2026-12-07.** This section first said "15 tests" and listed
  the 15-minute reproduction test as done. There were 13 tests, and the
  reproduction test did not exist (validation_log, same date).
- Done 2026-12-07, after review: `tests/test_gold_pullback_tf.py`, 20 test
  functions, 22 cases with parameters. They include:
  - the 15-minute reproduction: switching to 5, 30 and 60 minutes and back
    reproduces every 15-minute trade exactly, with a control showing each
    switch does change the reading;
  - the bar length put back after a failed counts or full run;
  - 1-hour and 5-minute cells end to end;
  - L on the signal's touch bar;
  - the file map key by key;
  - each timeframe refused alone when given a file of another timeframe;
  - the exit split;
  - verdict labels only on the six STUDY cells.
- An autouse fixture puts GPF-1's runner back on 15-minute bars after each
  test. `studies/gold_pullback_tf_mutants.py`: 24 of 24 caught.
  - T7, T8 and T14 first survived; they got exit-level, fill-bar-stop and
    unpaired-count tests.
  - T16 (the 5-minute file skips the spacing check) first survived because
    the test swapped two files; it now breaks one timeframe at a time.
- Counts re-run after review (same reality-run discipline): every number in
  §5 unchanged, and all eight real files pass the spacing check.
- Owner sign-off, sha256 pinned in the runner, one run through
  `scripts/reality_run.py --no-env --code <worktree>`, verbatim output kept
  in `studies/gold_pullback_tf_result.md` and the validation_log.
