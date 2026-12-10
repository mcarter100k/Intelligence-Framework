# Chart reading method: top-down structure, Fibonacci and zones

> **Status: INFORMED PRIOR, written 2026-11-04.** This is a way of reading a
> chart, not a tested edge. Each rule is tagged with its evidence: a finding
> number (`R..`, see `research_findings.md`) where the framework has tested
> something close, or **UNTESTED** where it has not. Nothing here is
> VALIDATED, and none of it runs in the live code.

The framework's code does not draw this markup: it produces no zones or
Fibonacci lines for the trader. This file is for the trader reading a chart
by hand, and for an agent asked "how would you mark this up?". Gold's tested
facts behind it are in `gold_playbook.md`.

## 1. Top-down order

Read weekly, then daily, then 4-hour, then hourly. At each timeframe answer
three questions before moving down:

1. **Which way is the structure pointing?** Higher highs and higher lows (up),
   lower highs and lower lows (down), or neither.
2. **What was the last break?** The most recent close beyond a prior swing
   high or low, and when it happened.
3. **Where does that read fail?** The swing level whose break would flip it.

Then write one line per timeframe and look for disagreement. When they
disagree, the higher timeframe sets the direction to trade and the lower
timeframe sets the timing (**UNTESTED**). A hand read should at least name
the conflict.

## 2. Swings and structure

- **A swing high** is a bar whose high is the highest of the k bars on each
  side; a swing low is the mirror. It is only confirmed k bars later. The
  owner's markups use k = 2 monthly and weekly, 3 daily, 4 on the 4-hour and
  5 hourly (`markups/README.md`; **UNTESTED** choice; any fixed k is fine if
  it is used every time).
- **Labels:** higher high, higher low, lower high, lower low. The first lower
  low after a run of higher lows (or the mirror) is the first crack in a trend.
- **On gold, only a close counts as a break, and even a close is a coin
  flip.** A wick through the latest daily swing was back inside within 3 days
  about half the time in 2006–2013 and 2 times in 3 in 2021–2026. A daily close
  beyond came back inside 43–45% of the time in both eras. Closes half a day's
  range or more beyond held more often in the older data (R45, descriptive).

## 3. Fibonacci

**When to draw (UNTESTED as a rule):**
- Only after an **impulse that broke structure**: for a long, a move that took
  out a prior swing high.
- Only once the **extreme is confirmed**: price has pulled away from it and the
  timeframe below is making lower highs.
- The only mechanical definition the framework has tested is the first
  pullback study's: an H4 move of at least 2 daily ATR off a new 120-bar
  extreme (`docs/specs/first_pullback_study_spec.md` §4; on gold, R48).

**How to anchor:**
- 0% at the wick of the swing that launched the move (the impulse origin).
- 100% at the wick of the new extreme.

**When to redraw or delete:**
- **New extreme:** move the 100% anchor to it. The old lines are stale.
- **Price breaks the origin:** the impulse failed. Delete the fib.
- **Same anchors rule every time.** Choosing anchors after seeing where price
  reacted makes any fib look right in hindsight.

**How deep the first pullback goes on gold (R48, descriptive):** that
detector on gold, rallies and falls apart, 2006–2013 / 2021–2026:

| Pullback reached | Gold rallies | Gold falls (bounce) |
|---|---|---|
| 23.6% | 93.3% / 100% | 100% / 100% |
| 38.2% | 71.1% / 78.1% | 89.5% / 81.8% |
| 50% | 62.2% / 59.4% | 75.4% / 68.2% |
| 61.8% | 55.6% / 43.8% | 59.6% / 50.0% |
| Whole move given back | 20.0% / 18.8% | 24.6% / 25.0% |

Most gold pullbacks reach 38.2%; 50% and 61.8% are about even (50% is reached
by most fall bounces); about 1 move in 5 is wholly given back within 10
sessions. A stop at 61.8% is reached by the first pullback alone about half
the time. Legs: 32–57 per cell. **Reaching a level is not holding it:** a
pullback holds at a Fibonacci line no more often than at the prices beside
it (R58), and buying the 38.2% touch showed no edge (R53–R55).

**Gold's sizes in percent (R47):** a typical day is 1.4–1.6% of price, a
4-hour bar about a third of a day, an hour about a sixth. Keep gold thresholds
in daily ranges, not dollars: the dollar size of "half a day" changes with
gold's price and mood (2.26% of price on 2026-11-16, 1.63× the 2021–26 median).

## 4. Zones

- **Build a zone where several reasons overlap** (**UNTESTED** that overlap
  beats a single level). Examples: an old breakout level, a Fibonacci line
  and a recent spike low within a few cents of each other.
- **Levels give location, not timing.** On gold, round numbers bounce no
  more than arbitrary prices (R56) and Fibonacci lines hold no more than the
  prices beside them (R58); fading the live alert levels roughly broke even
  over 90 days (HINDSIGHT, `gold_playbook.md` §3). Use levels for where to
  watch, where to put stops and where to take profit; do not treat a touch as
  a signal.

## 5. Trading a zone

Every step here is **UNTESTED** unless a finding is named.

1. **Only in the direction of the bigger structure.** On gold, the 13-week
   trend did not change how often 4-hour breaks hold (R60); as an entry
   filter it is untested.
2. **Wait for the timeframe below to turn** (a higher low, then a close back
   above its last lower high) rather than resting a limit order at the line.
   On gold's 38.2% pullback setup this was tested and did not beat the
   resting order on any chart from 5 minutes to 1 hour (R53–R55).
3. **Stop beyond structure, not beyond a Fibonacci line.** The stop must sit
   between 0.3 and 1.5 daily ATR (`risk_and_execution.md`).
4. **Target the next higher-timeframe level.** It must pay at least 1.5R
   after spread (`risk_and_execution.md`).
5. **Do not pick the exact line.** Treat 38.2–50% as one zone. A split entry
   (half at each, one stop) avoids betting on a single line.
6. **First pullback only.** A second or third pullback in the same leg is a
   different setup and has not been tested.
7. **Log every setup, taken or passed.** Without the log, none of the above
   can ever be graded.

## 6. Worked examples

The owner's gold markups, with the swing rule and labelling, are in
`markups/` (see `markups/README.md`).

## 7. Open questions worth a pre-registered study

- What makes a first pullback stop shallow or go deep: momentum of the
  impulse, higher-timeframe resistance in its path, the trend filter?
- Does waiting for the timeframe below to turn beat a limit order at the zone?
  (On gold's 38.2% pullback setup: no, R53–R55; other setups untested.)
- Do zones built from several overlapping reasons turn price more often than
  a single level?
