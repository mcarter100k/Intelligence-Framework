# Spec CNF-1: do stacked lines turn gold more often, and more precisely, than a single line? (descriptive pre-registration draft)

**Status: CLOSED Mon 21 Dec 2026 at the counts step (R66): INSUFFICIENT, "too few stacked touches to test".** Owner: "yes, close it, log it and merge and push". The counts step (§8.1 below) found every primary cell INSUFFICIENT, so by §8 the study stopped. No trade, overshoot or hold was computed, no independent review or freeze took place, and this spec is never run. A later question about stacking is a new spec with a new id.
- **Owner request, Sun 20 Dec 2026:** "let's test the confluence", then, asked
  whether stacking helps entries: "does the conflicts help with precision on
  entry", then "yes, write the test plan with the precision measure".
- **Descriptive:** no trading rule and no verdict on a strategy. A result that
  passes §6 earns one entry test with costs on data not used to choose it; it
  does not become a rule.
- **Free zone:** a study, its tests, and data outside the repo. Nothing on the
  live path changes.

---

## The plan in plain English (for the owner)

**The question.** When several lines land in the same spot (fibs from different
moves, old highs and lows), does price turn there better than at a spot with
only one line? "Better" is measured two ways:
1. **Your actual trade:** sell (or buy) at the line, stop past the next fib,
   target just before the −0.27, 3 to 1 or better. Did it make money, after
   costs?
2. **Precision:** how far did price go past the line before it turned back?
   Small means you got in close to the turn, which is what lets you use a
   small stop.

**How.** On 2006–2013 gold prices (the main test) and 2021–2026 (a check), the
computer draws every fib you could have drawn at the time, on the daily,
4-hour, 1-hour and 30-minute charts, plus old highs and lows. Each time price
touches a fib line, it counts how many other lines stack within $7-equivalent
(0.07 of a day's range), the same rule as your Gold Weekly page. Then it
compares touches with 3 or more lines against touches with just 1.

**The fair-test part.** Busy areas of the chart might act differently just
because they're busy. So the whole thing is run a second time with every fib
line moved slightly off the real fib ratio. If real stacks beat fake stacks,
it's the fibs. If both look the same, it's not.

**Honesty rules.** No looking at results until the plan is frozen. First we
only count how many stacked touches exist; if there are too few, we stop and
say so. An independent reviewer checks the plan before you sign. The code is
checked by planting mistakes. It runs once, and the result is recorded
whatever it says. 2014–2021 stays sealed.

**What it can't tell you.** Why stacking works if it does; how your broker's
costs compare; whether your own eye picks better stacks than the computer's
rule. Your trade log measures that last one.

---

## Why

- **R58/R59 (gold):** a single fib line holds no more often than the prices
  6 ratio points either side. R58 named confluence out of scope (its §3.3).
- **`foundation/chart_reading_method.md` §4** lists the open question: "Do
  zones built from several overlapping reasons turn price more often than a
  single level?"
- **The owner's method stacks lines** (Gold Weekly W52: zone 2 had three moves'
  fibs within $6) and wants entries "where we're hardly losing".
- **R50:** tight 5-minute structure stops were hit by 63–88% of trades that
  would have won. If stacks turn price closer to the line, a smaller stop
  might survive there; that is what the precision measure checks.

## 1. Questions

- **Q1 (primary). The owner's trade.** At a touched fib line, does the trade
  (§4.1) earn more, in R after costs, when 3 or more lines stack there than
  when the line is alone, by more than the same comparison with shifted
  (non-fib) lines?
- **Q2 (primary). Precision.** Does price go less far past a stacked line
  before turning (§4.2), by more than the shifted-line comparison?
- **Q3 (descriptive).** R58's 1:1 hold rate by stack size; stack size 2; the
  tolerance at 0.04 and 0.10 of a day; fib-only stacks against stacks that
  include an old high or low; stacks across timeframes against stacks within
  one.

## 2. Data and spans

R58's spans, loader and session rule, unchanged (`gold_fib_holds_spec.md` §2):
- **STUDY 2006-03-19 → 2013-12-31, primary.** Daily, 4-hour, 1-hour from
  `~/intel_study_archives/leg_data/study/`; 30-minute
  `gold_subhourly_study/XAU_USD_M30_STUDY.csv`; 15-minute
  `gold_m15_study/XAU_USD_M15_STUDY.csv`.
- **USED 2021-04-27 → 2026-09-09, replication** (learning only, never
  evidence). The same timeframes from `leg_data/modern/` and
  `gold_subhourly_used/`.
- **2014-01-01 → 2021-04-26 is sealed and never read.** The loader refuses any
  bar in it (tested, as in R58).
- Forward bars and the 2026-09-10 boundary session are skipped and counted.

## 3. Lines

### 3.1 Legs and fib lines

- **Swings and legs:** R58 §3.1–§3.4 exactly (rallies; falls mirror). k: daily
  3, 4-hour 4, 1-hour 5, 30-minute 5. Minimum leg 1 ATR14 of its timeframe.
- **Fib lines of a leg:** F = {23.6, 38.2, 50, 61.8, 78.6}, at
  `p(x) = h[B] − x/100 × (h[B] − l[A])` (rallies; mirrored for falls).
- **Live:** a leg's lines exist from the close of its confirmation bar B + k
  to the end of its pullback window (R58 §3.4: resumed, failed or 60 bars).

### 3.2 Market levels

- A **market level** is a confirmed swing high or low (§3.1's swing rule) on the
  daily or 4-hour chart, from the last 60 bars of that timeframe, that no later
  bar has traded through (no high above a swing high, no low below a swing
  low) by the moment of the touch.

### 3.3 The stack count

At a touch of line x of leg L (§4), at the touch bar's open:
- **Tolerance** τ = 0.07 × the daily ATR14 of the 14 daily bars completed
  before the touch's session (the owner's Gold Weekly rule, 20 Dec 2026).
- **Stack count** = 1 + the number of **other sources** with a line within τ
  of p(x). A source is one live leg on any of the four timeframes (other than
  L), or one market level. **One line per source:** a leg counts once however
  many of its lines are within τ.
- Only lines that exist at the touch bar's open count (no hindsight).
- **Role:** for a fall leg's touch (a bounce into resistance), only other
  **fall** legs' lines and market levels count; rallies mirror. A rally leg's
  fib near a fall leg's fib is support for one and resistance for the other,
  so it is not stacking.
- **Buckets:** S1 (count 1), S2 (2), S3+ (3 or more).

### 3.4 Shifted lines (the placebo world)

- The same legs, with every fib line drawn at x − 6 and, separately, x + 6
  (R58's controls). Market levels are not shifted.
- Touches, stack counts (shifted lines stacking with shifted lines and market
  levels), trades and precision are computed in each shifted world exactly as
  in the real one.

## 4. What is measured

**Touch:** R58 §4.2: the first bar after B + k, inside the pullback window,
that reaches p(x), on the leg's own timeframe; the matched-leg and gap
exclusions apply. **Entry timeframes (primary):** 4-hour, 1-hour, 30-minute.
Daily touches are descriptive. **Levels (primary):** 38.2, 50, 61.8, 78.6;
23.6 descriptive (R58: a k-confirmed swing has usually passed it).

All outcomes are graded on **15-minute** bars from the touch bar's open. A
15-minute bar that reaches two barriers is graded stop-first, and counted.

### 4.1 Q1: the owner's trade

- **Entry:** a resting order at p(x), filled at the touch.
- **Stop:** past the leg's next deeper line by 0.05 daily ATR (23.6 → 38.2,
  38.2 → 50, 50 → 61.8, 61.8 → 78.6, 78.6 → the origin). The owner's rule,
  `markups/gold_trade_log.md`.
- **Target:** 0.02 daily ATR before the leg's −0.27 extension (beyond B).
- **Qualifying:** reward ÷ risk, after a $0.50 spread, at least 3. Only
  qualifying touches are in the primary cells; all touches are reported.
- **Time limit:** 120 hours (R53), then out at the 15-minute close.
- **R after costs:** (exit − entry ∓ 0.50) ÷ risk, with the sign for the side.
  Financing is not included; the report says so.

### 4.2 Q2: precision (overshoot)

- **Overshoot:** the furthest price goes past p(x) against the trade, from the
  touch, until price first comes back 0.10 daily ATR from p(x) in the trade's
  direction. In daily ATR units.
- If price goes 1.0 daily ATR past p(x) first, or 120 hours pass, the touch's
  overshoot is recorded as 1.0 (capped).
- **Statistics:** the **median** overshoot (primary), and the share of touches
  with overshoot ≤ 0.05 daily ATR, "hardly losing" (descriptive).
- On all touches, qualifying or not (precision is about the line, not the
  target).

### 4.3 Q3 (descriptive)

R58's 1:1 hold (D = 8 ratio points) by bucket; S2 against S1; τ at 0.04 and
0.10; fib-only stacks against stacks with a market level; stacks with a line
from another timeframe against stacks within one timeframe; rallies against
falls; daily and 23.6 cells; USED.

## 5. Statistics and honesty

- **Stack effect** for a timeframe and outcome: (S3+ minus S1), computed within
  each level and averaged with equal weight over 38.2, 50, 61.8 and 78.6 (so a
  different level mix in the buckets can't make the effect).
  - Q1: mean R. Q2: median overshoot (a smaller overshoot is better, so the
    sign is reversed for reading).
- **Primary statistic:** the real stack effect minus the mean of the two
  shifted worlds' stack effects.
- **Primary cells:** STUDY, 4-hour, 1-hour and 30-minute, × Q1 and Q2:
  **6 cells, Holm at a family-wide 10%, m = 6 fixed.** An INSUFFICIENT cell
  counts in m and cannot pass.
- **Intervals:** block bootstrap of weeks (R58 §5 and §8.3: each touch in the
  week of its leg's B + k; block length 4-hour 4 weeks, 1-hour and 30-minute
  1 week; 10,000 resamples, seed 20261221; percentile 90% intervals;
  two-sided p).
- **INSUFFICIENT:** fewer than 20 weeks with an S3+ touch, or with an S1 touch,
  at any of the four levels, in the real world or either shifted world.
- **Everything else is descriptive.** The report prints the number of
  descriptive cells and the chance exclusions expected (cells × 0.10).
- **Power:** entered after the counts step (§8), before any outcome: the
  smallest stack effect each cell could see at 80% power, using an SD of
  1.7 R for Q1 (a 3-to-1 trade that wins 25% of the time) and the counts.
- **Hindsight warning,** printed: USED has been read many times; STUDY was
  used for R52–R55 and R58/R59 (fib touches and holds, never stack counts).

## 6. Reading rules (fixed before the run)

- **A stack effect is SUPPORTED on STUDY for a timeframe and outcome** if all
  three hold:
  - its primary statistic passes Holm (m = 6), in the favourable direction
    (more R, or a smaller overshoot);
  - the real stack effect is favourable in both shifted comparisons separately;
  - on USED, the same cell is not INSUFFICIENT and its estimate has the same
    sign. USED's interval is printed.
- **SUPPORTED earns one pre-registered entry test with costs** on data not used
  to choose it (its own spec). SUPPORTED is not VALIDATED and not a rule.
- **If nothing is SUPPORTED:** DESCRIPTIVE, "on gold, stacked lines do not turn
  price more often, or more precisely, than single lines, once busy areas are
  allowed for". The descriptive cells are still reported.
- **Q1 without Q2,** or Q2 without Q1, is reported as exactly that: stacking
  that pays without precision, or precision that doesn't pay after costs.

## 7. Tests (written before the run)

- R58's swing, leg, window, touch and loader tests, re-run on the shared code.
- **Lines:** a leg's lines appear at B + k's close and disappear at its window's
  end; a market level disappears when traded through.
- **Stack count:** a planted touch with two other fall legs' lines within τ
  counts 3; a second line of the same leg does not add; a rally leg's line at
  the same price does not add to a fall touch; a line confirmed one bar after
  the touch does not count; a line exactly at τ counts and one just beyond
  does not.
- **Q1 trade:** stop and target prices from a hand-worked leg; stop-first in a
  bar reaching both; the 120-hour exit; the 3-to-1 filter at exactly 3.
- **Q2 overshoot:** a hand-worked path gives the expected overshoot; the cap at
  1.0; the return line at exactly 0.10.
- **Shifted worlds:** the shift moves fib lines only, not market levels.
- **Statistics:** equal-weight level averaging; the real-minus-shifted
  statistic; a planted effect (S3+ overshoot half of S1's, only at real fib
  lines) is detected (positive control); random walks give intervals spanning
  zero (null control); Holm on known p-values.
- **Run once:** the full step refuses unless this file's sha256 matches the
  pinned value, and refuses if the report exists.
- **Mutation testing** of the full step before the pin, recorded here.

## 8. Process

1. **Counts step:** touches by timeframe, span, level, direction and bucket,
   in the real and shifted worlds, qualifying or not. **No trade, overshoot
   or hold is computed.** Run through `scripts/reality_run.py --no-env`. If
   every primary cell is INSUFFICIENT, stop: the result is "too few stacked
   touches to test", reported as such.
2. **Independent review** of this spec and the counts, including an outside
   search for studies of confluence or level clustering.
3. Power entered; amendments applied; **owner sign-off**; freeze, with the
   sha256 pinned in the runner.
4. **Full run once** through `scripts/reality_run.py --no-env`. Its output goes
   verbatim to a new result file, `gold_confluence_result.md`, in the pullbacks-and-fibs study folder, the
   validation_log, and `foundation/research_findings.md` with a new finding
   number, whatever it says. No re-run and no amendment after it.

### 8.1 Counts rev 0 (Mon 21 Dec 2026, 9:00 AM PT; no trade, overshoot or hold computed)

- **Owner, Mon 21 Dec 2026:** "yes, merge and push both and run the counting step".
- **Run:** `scripts/reality_run.py --no-env --code <worktree> script <worktree>/studies/pullbacks_and_fibs/gold_confluence_study.py counts ~/intel_study_archives`.
  Exit 0, stderr empty, live project UNCHANGED by hash. The output's first lines name each data
  file's sha256.
- **Code:** `studies/pullbacks_and_fibs/gold_confluence_study.py` (counts step only) and
  `tests/test_gold_confluence.py` (26 tests). R58's swing, leg, window, eligibility and touch
  functions are imported unchanged.
- **Mutants (scratch, `PYTHONDONTWRITEBYTECODE=1`, file restored byte-identical after):** 13 of 13
  were killed by a failing test. They covered:
  - the tolerance edge;
  - one line per move;
  - falls not mirrored;
  - lines one bar early;
  - a market level dropped one bar early;
  - the stop line not shifted;
  - the gap test;
  - ATR including the touch's session;
  - shifted worlds not shifted;
  - the matched rule on x only;
  - 61 market-level bars;
  - INSUFFICIENT checked on the real world only;
  - the touched move counting itself.

  The first try at the matched-rule mutant survived. Its test planted a low that also reached the
  level itself; the test was fixed to reach only x − 6, and the mutant is now killed. A first
  "one line per move" mutant was a syntax error, not a kill; it was replaced.
- **Rulings made at the counts step (for the review; each applies equally to every world):**
  1. **Loading:** STUDY bars go through the approved weekend rule, as R59 loads them, not R58's raw
     loader (R59 superseded it). USED passes through unchanged (0 drops, 0 folds).
  2. **A source is a move:** the same extreme and origin found on two timeframes is one source,
     and the touched move found on another timeframe is not a second source (§3.3 said "one live
     leg"; the owner's Gold Weekly rule says "one line per other move").
  3. **Market levels take the touch's role:** swing lows (support) for buys, swing highs
     (resistance) for sells, computed in the direction's frame like the fib legs. A daily and a
     4-hour swing at the same price count once.
  4. **A bar's close** is the next bar's open (the last bar: open + its length). It is never
     earlier than the true close, so no line is known early.
  5. **Shifted worlds' stop:** past the next deeper shifted line. For 78.6 ± 6 it is past the
     origin, as for 78.6.
  6. **Ambiguous and truncated legs** give no touches (R58) but their lines count as sources
     while live.
- **Bars:**
  - STUDY: D 2,025; H4 12,111; H1 47,989; M30 95,091. The weekend rule dropped 137 Saturday
    daily bars and folded 204 Sunday ones.
  - USED: D 1,388; H4 8,321; H1 31,816; M30 63,563.
- **Tolerance:** τ at real touches, median $1.36 on STUDY (10th–90th percentile $0.72–$2.21) and
  $2.05 on USED ($1.35–$6.93).
- **How often lines stack:** on STUDY, about 1 real touch in 14 has 3 or more lines (382 of
  5,402, all timeframes and levels). At the primary levels: 4-hour 51 of 706, 1-hour 119 of 1,540,
  30-minute 208 of 2,946.
- **Weeks with an S3+ touch, real world, STUDY, 38.2 / 50 / 61.8 / 78.6** (20 needed at each):

  | TF | Q1 (qualifying) | Q2 (all) | Fewest weeks in any world, level or bucket (Q1 / Q2) |
  |---|---|---|---|
  | 4-hour | 10 / 15 / 18 / 8 | 10 / 15 / 18 / 8 | 2 / 5 |
  | 1-hour | 14 / 35 / 28 / 22 | 18 / 38 / 32 / 26 | 1 / 16 |
  | 30-minute | 5 / 31 / 28 / 41 | 9 / 43 / 49 / 76 | 1 / 9 |

- **Result: all six primary cells are INSUFFICIENT,** and each is INSUFFICIENT on the real world
  alone, before the shifted worlds are looked at: every cell has a level with fewer than 20 weeks
  with a 3-or-more stack (4-hour at every level; 1-hour and 30-minute at 38.2). By §8 step 1 the
  study stops here: **"too few stacked touches to test"**. USED is thinner still (4-hour S3+ weeks
  1 / 2 / 3 / 1).
- **Spot check (observed):** three random real 1-hour S3+ touches were listed with their sources.
  Each showed exactly two other sources within τ, checked by hand (for example $929.13 against
  $928.13 with τ $1.42).
- **Found at the counts step, for any later version:**
  - **Near-duplicate moves:** in two of the three spot checks one source shared the touched move's
    extreme with a different origin, so its fib sat within cents of the touched one. A rule that
    merges moves sharing an extreme would make S3+ rarer still; the stop above does not depend on
    it.
  - **Q1's shifted worlds trade differently:** at 78.6 − 6 = 72.6 the stop goes past the origin, so
    few touches qualify (1-hour 153 of 612, 30-minute 92 of 1,284, against 505 of 558 and 720 of
    1,157 at the real 78.6). The real-minus-shifted comparison for Q1 would compare unlike trades.
  - **R58 §3.4's "rally windows on one timeframe never overlap"** does not hold for live lines: the
    first spot check had two 1-hour rally moves live together (a lower extreme after a pullback
    forms a new leg while the higher one's window is still open). This code counts other moves on
    the same timeframe, as §3.3 says.
- **Not proposed:** opening the sealed 2014–2021 block (methodology M40; this is not a SUPPORTED
  candidate).

## 9. Not in this spec

- The owner's own eye for stacks (which lines they would draw). The trade log's
  "Lines stacked" line (added 20 Dec 2026) measures that forward.
- Lower-timeframe triggers at the stack (R53–R55 found none beat a resting
  order at 38.2%).
- Round numbers as lines (R56: no barrier).
