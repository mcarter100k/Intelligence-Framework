# Spec GPF-3: the owner's structure entry with a structure stop, against the waiting order (pre-registration)

**Status:** FROZEN. **Signed off by the owner Tue 8 Dec 2026, about 6:30 PM
PT** ("freeze and run"), after independent review and the owner's rulings
K1–K4, keeping the §3.3 reading of K2. The freeze commit pins this file's
sha256 in the runner (`SPEC_SHA`). No R of a paired difference was computed
before the freeze; counts (§5) and power (§6) are outcome-free. It runs
once. Any change after freezing is a new id and a fresh run.

**Where it comes from.** After R54 the owner said: "when we are looking for
entry there is market structure on 5 min – 30 min timeframes where you can
find a good precise entry". GPF-1 and GPF-2 kept the stop beyond the 50%
line on every timeframe, so a lower-timeframe entry could only change the
fill price: the signal and the waiting order exited the same way in 95–98%
of pairs (R54). The owner's chart of 9–10 Nov 2026 (two shorts at
lower highs after a 15-minute double top, stops above the lower highs) puts
the stop at the structure. This spec tests that: **the framework's setup
(ruling: option a), entry and stop on 5- or 30-minute structure.**

**Owner rulings (2026-12-07/08, before any outcome):**

| # | Question | Ruling |
|---|---|---|
| K1 | Entry trigger ("a mix of all") | **The first of two**: a higher low confirmed, or a close beyond the last swing high. (A retest can only follow a break, so "the first of all three" is this.) |
| K2 | Stop structure | **The latest swing low** on the entry chart at entry (§3.3) |
| K3 | Stop distance | **0.05 daily ATR beyond** that structure; never nearer the entry than 0.10 ATR |
| K4 | Verdict | **Beat the waiting order** on the same setups (§4), as GPF-2 |
| — | Setup | Option (a): the framework's 4-hour setup, not the chart's earlier 15-minute top |
| — | Timeframes | 5- and 30-minute (the owner's "5- or 30-minute") |

## What you are deciding (plain English)

- Everything about the setup stays as GPF-1: a 4-hour close beyond the last
  4-hour swing, the Fibonacci from the bottom of the move, the touch of
  38.2%, the target just before −0.27, the 1:3 rule, the 30-bar windows,
  the 120-hour hold.
- **New:** after the touch, on the 5- or 30-minute chart, buy at the close of
  whichever comes first:
  - **a higher low:** a swing low (lower than the 4 bars on each side) that is
    above the pullback's lowest point so far, known when its 4th bar after
    closes;
  - **a break:** a close above the last swing high (GPF-1's signal C).
- **The stop goes under the structure:** under the latest swing low formed
  since the touch (under the pullback's lowest point if none has formed yet,
  and under any lower price made since), by 0.05 of a daily range. That makes
  the risk small, so the same target becomes a much bigger multiple of it,
  and the stop is hit more often.
- The verdict asks: **on the same setups, does this entry earn more R than
  the order resting at 38.2% with its stop beyond 50%?** R is per unit
  risked, which is what a fixed percentage risk pays. **Costs are not equal
  in R, though:** the $0.50 spread is the same in dollars, so on a stop a
  quarter the size it costs four times as much R. Part of D is therefore a
  cost difference, not a signal difference; the report shows each side's
  costs in R and D before costs (§7). The verdict is on D after costs, as
  in GPF-2.
- **Expectation, stated before the run:** R50 found 5-minute structure stops
  took out 63–88% of trades that went on to work; GPF-1's one tight-stop
  side result (15-minute, stop at the pullback's lowest point) was C +0.08R
  (N 99), A −0.10R (N 167). A null or negative result is the likely outcome;
  a positive one would be new.

## 1. Data

GPF-2 §1 unchanged: the 5- and 30-minute STUDY files
(`gold_subhourly_study/`, sha256 `6270f137…a17b` and `359d1c6a…dfc1`), the
FRT-1/GPF-1 4-hour, 1-hour and daily archive, and for learning only the USED
5- and 30-minute files (`92c3957a…`, `3f8636bc…`). GPF-2's loader is used
unchanged: pins, the sealed-span refusal, and the bar-spacing check. The
15-minute file is loaded (the loader reads it) but not used. Costs: GPF-1's
placeholders (J5).

**Third look at these setups.** STUDY 2006–2013 decided GPF-1 (15-minute)
and GPF-2 (5, 30, 60 minutes) on the same 4-hour setups. Their outcomes are
known; this signal's are not. Stated so the result is read with that in
mind: three pre-registered tests on one set of setups. The 15-minute chart
is left out because its tight-stop outcome is already known (R53 side
result).

## 2. The setup and the waiting order

GPF-1 §3.1–3.4 unchanged (swings, break, Fibonacci, touch), read on the
cell's bars. The paired waiting order is GPF-2 §2's (GPF-1's L on the same
setup and the same chart, no slot of its own, unpaired setups counted by
reason).

## 3. Signal S (written for a BUY; a SELL is the exact mirror)

### 3.1 Swings on the entry chart
Strict, k = 4 on every timeframe (R50, GPF-1/2): a swing high is a high
above the 4 highs on each side; a swing low a low below the 4 lows on each
side. Either is known at the close of its 4th bar after.

### 3.2 The trigger (ruling K1)
From the touch bar, each bar in turn, after the deaths (§3.4):
- **Break:** the bar closes above the line of GPF-1's signal C (the most
  recent swing high confirmed before this bar; one already closed above
  between its confirmation and the touch is spent; each swing high arms one
  signal; a newer one replaces it).
- **Higher low:** a swing low formed after the touch bar is confirmed at this
  bar's close, and its low is above the lowest low from the touch bar to the
  bar before it. Each swing low arms once.
- The first bar with either is the signal; both on one bar is one signal
  (labelled "both"). Entry at that bar's close.

### 3.3 The stop (rulings K2, K3)
- **Structure low** = the lowest low from the latest swing low confirmed since
  the touch (formed at or after the touch bar) through the entry bar; if
  none has been confirmed, from the touch bar through the entry bar. (For a
  higher-low entry this is the higher low itself; price that has since gone
  lower is taken, so the stop is never above a low already made.)
- **How this reads ruling K2** ("the latest swing low on the entry chart at
  entry"): only swing lows formed at or after the touch bar count. A swing
  low formed just before the touch and confirmed after it belongs to the
  move down into the zone, not to the turn, so it is not the structure. This
  can happen only when the running top B rose after that low (raising the
  38.2% line). The owner kept this reading at sign-off (8 Dec 2026).
- **Stop** = structure low − 0.05 daily ATR, moved down to entry − 0.10 ATR if
  nearer (GPF-1's floor).
- Taken only if (target − entry − spread) ÷ (entry − stop + spread) ≥ 3 and
  the risk is at most 1.5 ATR; otherwise the signal is passed (counted) and
  the next one can be taken. (A break that comes after a passed higher low,
  on the same structure, is at a higher price with the same or a lower
  stop, so it fails too; what can follow a pass is a later, higher low.)

### 3.4 Deaths before entry, exits, slot, R
GPF-1 §3.5–3.8 unchanged: the setup dies if a bar trades at or below the
50%-line stop, reaches the target, or the 30-bar window ends; exits at the
target, the stop (gaps and ties as FRT-1; a bar touching both counts the
stop) or the time exit (120 archive 1-hour bars after the hour holding the
entry bar); managed from the bar after the signal; one slot per cell;
R = [exit − entry − spread − financing] ÷ planned risk.

## 4. Verdicts (per cell, on the paired differences D = R(S) − R(L))

Cells: **5-minute S, 30-minute S**. Šidák α = 1 − 0.95^½ = **0.0253**.
Statistics: N pairs; mean, median, SD of D; mean of D without the largest
D; percentile bootstrap (20,000 resamples, seed 7): **one-sided 97.47% lower
bound** and **one-sided 90% upper bound** of mean D.

1. **INSUFFICIENT** if N < 20.
2. **SUPPORTED** (the structure entry beats the waiting order) if the 97.47%
   lower bound > 0 **and** mean D without the largest > 0.
3. **REFUTED** (it does not beat the waiting order by +0.05R) if the 90%
   upper bound < +0.05R.
4. Otherwise **INCONCLUSIVE**.

A SUPPORTED cell says only that S beat the waiting order on these setups;
neither may be profitable (R53: L made +0.01R). Each verdict compares S with
waiting on the same chart, not the charts with each other. Every verdict
line carries "placeholder costs; no venue (J5)".

## 5. Expected trades (counted 2026-12-08; no outcome)

Run through `scripts/reality_run.py --no-env --code <worktree>`: exit 0,
stderr empty, live project UNCHANGED by hash. Entries lower (slot held to
every deadline and time exit) / upper (no slot); pairs are at most these.
Risk and reward:risk are planned at entry, before any outcome.

| | Touches | Entries (slot floor / no slot) | Trigger (no slot): higher low / break / both | Signals passed, no slot: 1:3 / too wide | Setups killed at the 50% line (no slot) | Planned risk, median (slot-floor trades) | Planned reward:risk, median (quartiles; slot-floor trades) |
|---|---|---|---|---|---|---|---|
| **5-minute, STUDY** | 606 | **132 / 421** | 310 / 99 / 12 | 160 / 2 | 177 | 0.152 ATR | 5.99 (4.21–8.37) |
| **30-minute, STUDY** | 576 | **79 / 254** | 204 / 44 / 6 | 241 / 2 | 288 | 0.182 ATR | 5.76 (3.97–8.61) |
| 5-minute, USED | 436 | 87 / 288 | 199 / 79 / 10 | 146 / 0 | 141 | 0.139 ATR | 7.29 (4.89–11.38) |
| 30-minute, USED | 418 | 41 / 155 | 136 / 15 / 4 | 174 / 2 | 238 | 0.170 ATR | 5.36 (3.76–8.67) |

- **The higher low fires first in 74% (5-minute) and 80% (30-minute) of
  entries.** S is mostly a higher-low entry; the break alone (GPF-2's C)
  decides 24% and 17%.
- **The stops are tight:** a median 0.15–0.18 of a daily range, against GPF-2's
  stop beyond 50%. The reward multiple is about 6, so a target hit is worth
  about +6R and the stop −1R; S needs to win about one trade in seven to
  break even.

## 6. Power (Šidák α 0.0253, 80% power, `power_check.py`)

The SD of D is a nuisance parameter. **Planning range 2.0–3.5R**, set from
the outcome-free planned reward:risk above: a trade paying k to 1 that breaks
even has an SD of about √k, 2.0–2.9R for k = 4.2–8.4, before the waiting
order is subtracted (D's SD falls if the two move together, rises if not).
GPF-2's observed 0.64–0.92R came from a 50% stop and does not carry over.
(The draft's first range, 1.5–3.0R, was set before the reward multiple was
counted; replaced 2026-12-08, before any outcome.)

| Cell | Smallest detectable mean D, at lower N / upper N |
|---|---|
| 5-minute | +0.49–0.85R (N 132) / +0.27–0.48R (N 421) |
| 30-minute | +0.63–1.10R (N 79) / +0.35–0.61R (N 254) |

- The test can see only a large improvement over the waiting order: about
  half an R a trade or more.
- **REFUTED is hard to reach.** At SD 2.5R and 132 pairs the 90% upper bound
  sits about 0.28R above the mean, so REFUTED needs a mean D below about
  −0.23R. A mean near zero will read INCONCLUSIVE.

## 7. Side results (reported; never change a verdict)

Per cell: S's own R (GPF-1 statistics) and its random same-month control;
L's R on the pairs; the exit split (both target / both stopped / both timed
out / differ); unpaired reasons; pairs and mean D by trigger (higher low,
break, both); S's planned risk in daily ATR (median, number held by the
floor); **costs in R on the pairs** (spread plus financing over planned risk,
the mean for S and for the waiting order) **and mean D before costs**; mean
D with the buffer at 0 and at 0.10 ATR (the Monday-night trade was stopped
by 3 cents with no buffer); USED with the same lines. The report header
carries the runner's own sha256.

## 8. Tests and run discipline

- Tests (`tests/test_gold_structure_entry.py`), synthetic bars only:
  - the higher low: fires at its confirmation, stop under it and not under
    the bottom, unknown before confirmation, the bottom itself never a
    higher low, a pre-touch swing low ignored, each arms once;
  - the break: GPF-1's C line including the spent rule;
  - the structure low: from the touch when no swing low is confirmed, from
    the latest swing low otherwise, lower lows after it taken;
  - floor, too wide, buffer, a 1:3 pass leaving the break line armed and a
    later higher low taken;
  - a newer swing high replaces the line only after its confirming bar
    (S13), the entry bar's own low in the structure, an equal close not a
    break;
  - deaths before entry, including at exact equality;
  - the cell runner reproduces GPF-1's A and C trades (plain and precise
    stop) exactly when given them, on 15- and 30-minute bars, through stop,
    target and time exits;
  - management from the bar after the signal; the time exit counted from
    the entry bar;
  - one slot, every trade's rules, mirror (longs = mirrored shorts);
  - no read after the entry bar (truncation, both sides, 40 entries), with a
    planted read of the next bar's low caught (positive control);
  - the side lines (by trigger, floor-bound count, buffers) against an
    independent computation; costs in R adding back to the move over the
    risk for S and for the waiting order;
  - 5- and 30-minute cells end to end with pairing;
  - verdict rules, the two-cell α, report labels, bar length restored after
    a failed run, refuse unfrozen or changed bytes, run once.
- Named mutants (`studies/gold_structure_entry_mutants.py`), each caught.
- Draft, 2026-12-08: 28 test functions, 30 cases; mutants reported "29 of
  29 caught". First run 25 of 30: S2, S5, S12 and S20 survived and got
  hand-built tests.
- **Correction 2026-12-08 (independent review).** The draft called S13 (a
  swing high usable on its confirming bar) **equivalent** and removed it,
  reasoning that the confirming bar can never close above the swing high.
  **That was wrong:** the confirming bar can close above the *older* line,
  which S13 replaces one bar early. The true score was 29 of 30. S13 is
  restored, with the reviewer's case as a test (validation_log, same date).
- After review: 35 test functions, 37 cases, 37 passed; mutants **41 of 41
  caught** (S13 and S31–S41 added for the review's untested rules).
- **Two equivalent mutants, measured, not asserted.** On 545 synthetic waits
  (40 walks, both sides), each decision (status, bar, entry, stop) compared
  with the original:
  - E1, a passed higher low uses up the break line: 0 differences. Only the
    passed-signal count differs, which S33 catches.
  - E2, only higher lows move the anchor: 0 differences.
  - Positive controls on the same paths: an anchor that never moves, 231
    differences; a 1:3 pass ending the setup, 135.
- Independent review, owner sign-off, sha256 pinned in the runner, one run
  through `scripts/reality_run.py --no-env --code <worktree>`, verbatim
  output kept in `studies/gold_structure_entry_result.md` and the
  validation_log.
