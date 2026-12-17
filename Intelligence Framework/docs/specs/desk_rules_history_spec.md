# Spec DRH-1: do the four desk rules say where gold goes next, 2006 to the present? (pre-registration, DRAFT)

**Status: DRAFT rev 0, Wed 16 Dec 2026. Not frozen, nothing run.** Only counts
have been taken (§4): how often each rule leans. No lean has been compared
with what gold did next, in any span below. Needs the owner's rulings (§9).

**Owner's request (16 Dec 2026):** "we need plans for 2006 - present. find a way".

## 1. Why

A look at gold's eight swings of $100 or more, 2–16 Dec 2026, suggested the
rules describe what the dollar and rates have already done, and do not
forecast. Eight swings cannot show that. The design says of the rules' directions
"none is tested here" (`docs/specs/information_desks_design.md` §5). The rules
were frozen before any look at history, so history is a fair test of them.

## 2. How every year gets covered

| Stage | Years | Job | When it runs |
|---|---|---|---|
| 1 | Jun 2006 – 27 Dec 2013 | **The test.** Verdict by §6 | After the freeze, once |
| 2 | 28 Apr 2021 – 9 Sep 2026 | **The repeat.** Must point the same way. Earlier studies used these years, so they are never proof | Same run as stage 1 |
| 2b | 10 Sep – 16 Dec 2026 | Printed separately, no verdict. Two weeks of it were examined before this spec | Same run |
| 3 | 2014 – 26 Apr 2021 (sealed) | **The final exam.** One run, then spent for good | Only for a rule that passes stages 1 and 2, under its own frozen spec, with the owner's explicit yes |
| Live | From 17 Dec 2026 | The desks' own daily rows (project 3 grades them) | Every weekday |

**Why the sealed years wait.** They are the only large block of gold history
nobody has looked at, and they can be used once. House rule M40
(`foundation/methodology.md`) lets a rule into them only after it is
SUPPORTED on study data. A rule that fails stage 1 does not need them: it has
failed. Opening them now would leave nothing to check the next idea on.

**What the exam could detect (INFERRED: no sealed data was read).** Assuming
about 1,880 mornings and the same lean rate as stage 1 (about 66%), a rates or
dollar rule gives about 1,240 leans. A one-sided 5% test with 80% power then
sees a hit rate about 3.5 points better than chance.

## 3. Data

| Input | Source | 2006–2013 | 2021 on | Still to do |
|---|---|---|---|---|
| Gold at 3:30 AM PT | OANDA 15-minute bars, on disk | yes | to 9 Sep 2026 | Fetch from 10 Sep (stage 2b) |
| Gold and the three dollar pairs, daily | OANDA, on disk; weekend candles handled by `studies/shared_tools/history_study_convert.py` | yes | to 9 Sep 2026 | Same |
| 10-year real rate | Federal Reserve series DFII10, on disk | yes | to 9 Sep 2026 | Compare with the Treasury's own table, which the live desk reads: they agree on the 3 days checked (27–29 Dec 2006) |
| Futures positions | CFTC table, gold, futures only | 394 reports from 13 Jun 2006 | 295 reports to 14 Dec 2026 | Save to the archive with hashes |

- **The seal holds in code.** Every request names its own dates and every
  loader refuses a row dated 31 Dec 2013 to 26 Apr 2021. The check was seen to
  work: it stopped on the saved yield file's row for 31 Dec 2013, which is now
  dropped.
- **Only what was known that morning.** Prices and rates must be dated before
  the morning. A futures report counts from the second weekday after its
  normal Friday release if that week has a US holiday, otherwise the Monday.
- **Late futures reports.** The CFTC published late around the October 2013
  shutdown, the early-2023 ION outage and the October–December 2025 shutdown.
  Positioning gives no lean from a report dated in those stretches until its
  real publication date. The dates are taken from the CFTC's announcements page
  before the freeze.
- **A limit:** this futures report was first published in September 2009, with
  earlier weeks filled in afterwards. Before then, stage 1 tests the rule, not
  something a trader could have done.

## 4. Counts (no outcomes)

Taken 16 Dec 2026 through `scripts/reality_run.py` (exit 0, project unchanged
by hash), calling the live rule functions in `desks/`. These counts use Monday
as the first day for every futures report; the holiday and late-report rules in
§3 will lower the positioning row slightly and it will be recounted.

| Rule | 2006–2013 up / down / no view | 2021–2026 up / down / no view | Smallest edge stage 1 can see |
|---|---|---|---|
| RATES_v1 | 684 / 601 / 674 | 394 / 500 / 488 | 4.7 points of hit rate, 0.067 ATR a day |
| DOLLAR_v1 | 673 / 616 / 670 | 362 / 436 / 584 | 4.7 points, 0.067 ATR a day |
| POSITIONING_v1 | 639 / 660 / 638 | 482 / 500 / 395 | 10.4 points, 0.33 ATR **a week** (about 260 weeks) |
| CHART_v1 | 1,196 / 748 / 2 | 904 / 418 / 0 | 3.8 points, 0.054 ATR a day |

- Mornings: 1,959 and 1,387. ATR is the 14-day average daily range.
- The last column assumes 80% power, a two-sided 5% test and a correction for
  four rules. A real but smaller edge could be missed, and the verdict must
  say so.
- Next-day moves are almost unrelated from one day to the next (correlation
  −0.007 and +0.020), so daily leans count as separate observations even when a
  lean repeats. Positioning is counted by week, as the desks design requires.

## 5. What is measured

- **The rules:** `RATES_v1`, `DOLLAR_v1`, `POSITIONING_v1` and `CHART_v1`,
  called from `desks/` and not rewritten, so the test covers the code that runs
  live. No threshold or look-back is changed or searched.
- **The outcome:** gold's move from 3:30 AM PT to 3:30 AM PT the next weekday,
  divided by ATR. Positioning: from the week's first morning to the next week's.
- **The edge (primary):** the average move in the leaned direction, after
  taking out gold's average move over the span. Gold rose strongly in
  2006–2011, so without this a rule that mostly says "up" would look clever.
- **Also printed:** hit rate beside its chance rate, the raw average, the
  median, each year, up and down leans apart, and the result without the five
  best days.

**Testing the diagnosis (described, no verdict):**
1. **Same time or ahead?** The link between gold's day and the dollar's and
   real rate's move on the same day, the day before, and the past five days.
   The diagnosis predicts a clear same-day link and almost nothing ahead.
2. **Old news?** The edge on a lean's first morning against its later mornings.
3. **Agreement:** results when three or more rules lean one way. This is for
   project 4's planning and cannot be used as a signal.

## 6. Verdicts (fixed now)

Ranges come from a bootstrap that resamples 20-morning blocks (positioning:
4-week blocks), 10,000 draws, seed 20261216, Holm correction across the four rules.

| Verdict | Needs |
|---|---|
| **SUPPORTED** | Stage 1 range wholly above zero; beats at least 95% of 2,000 copies of its own leans shifted in time; still positive without its five best days; and stage 2 edge above zero |
| **BACKWARDS** | Stage 1 range wholly below zero. The opposite rule is then a new idea with a new id, not a pass |
| **REFUTED** | Not supported, and the top of the stage 1 range is below 0.07 ATR a day |
| **INCONCLUSIVE** | Anything else. Likely for positioning, which can only see large effects |

**What follows.** SUPPORTED: write the exam spec and ask the owner. Otherwise the
live rule keeps its id and keeps logging as a baseline, and the combined read
(project 4) may not use it as evidence of direction. No verdict here is
VALIDATED, and none covers trading costs.

## 7. Release surprises, 2006 to the present (DRH-2, later, its own spec)

The December look raised a second idea: gold follows how far a US figure lands
from its forecast. It was noticed after the moves were seen, so it is only an
idea.

- **On hand:** release dates and times for jobs, inflation and the Fed, for both open spans
  (`studies/event_tables/`).
- **Missing:** what forecasters expected at the time. No free, documented source
  back to 2006 has been found. Trading Economics may sell one; its terms were
  not checked.
- **Order of work:** find and check a forecast source; compare it with the
  forecasts we already stored; write the spec; then use the same stages as §2.
- **If no source is found:** start saving forecasts and figures now, adding
  producer prices and retail sales, which the system does not collect today.

## 8. Build and checks

1. Save the CFTC history and the prices and yields since 10 Sep 2026, outside the repo, with hashes.
2. Build the runner and its tests: seal refusals, nothing dated on or after the
   morning, a planted edge that must be found, random leans that must not pass,
   and single-line mutants.
3. Repeat the counts, fill in the late-report dates, independent review of this spec and
   the runner, then freeze with the spec's sha256 in the runner.
4. Run once through `scripts/reality_run.py`. Log the result in
   `validation_log.md` whichever way it goes, and add it to `foundation/research_findings.md`.

No live file changes and no protected module is touched.

## 9. Owner's decisions

1. **The sealed years stay shut until a rule passes stages 1 and 2 (recommended).**
   The alternative is to open them now for these four rules. Cost: they are spent
   for good, and no later idea, surprises included, can get a clean final exam.
2. **Stage 2b is shown but never counted (recommended),** because part of it was
   already examined.
3. **DRH-1 runs first, and the search for past forecasts (DRH-2) starts alongside it (recommended).**
