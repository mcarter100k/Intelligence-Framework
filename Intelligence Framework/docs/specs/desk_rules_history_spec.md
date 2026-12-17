# Spec DRH-1: do the four desk rules say where gold goes next, 2006 to the present? (pre-registration, DRAFT)

**Status: rev 1, Wed 16 Dec 2026. Approved by the owner ("yes, approved, keep
the sealed years shut, go ahead"); not yet frozen.** Only counts have been taken
(§4): how often each rule leans. No lean has been compared with what gold did
next in stage 1 or stage 2. Rev 1 was written before any such look. It dates late futures
reports from the CFTC's own records and states each statistic exactly (§6).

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
| 1 | Jun 2006 – 30 Dec 2013 | **The test.** Verdict by §6 | After the freeze, once |
| 2 | May 2021 – 9 Sep 2026 | **The repeat.** Must point the same way. Earlier studies used these years, so they are never proof | Same run as stage 1 |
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
| Gold at 3:30 AM PT | OANDA 15-minute bars, on disk | yes | yes | Done: from 10 Sep 2026 saved for stage 2b |
| Gold and the three dollar pairs, daily | OANDA, on disk; weekend candles handled by `studies/shared_tools/history_study_convert.py` | yes | yes | Done |
| 10-year real rate | Federal Reserve series DFII10, on disk | yes | yes | Done: it equals the Treasury's own table, which the live desk reads, on all 501 days of 2008 and 2023. Stage 2b reads the Treasury table |
| Futures positions | CFTC table, gold, futures only | 394 reports from 13 Jun 2006 | 295 reports to 14 Dec 2026 | Done, with each report's publication day |

- **The seal holds in code.** Every request names its own dates and every
  loader refuses a row dated 31 Dec 2013 to 26 Apr 2021. The check was seen to
  work: it stopped on the saved yield file's row for 31 Dec 2013, which is now
  dropped.
- **Only what was known that morning.** Prices and rates must be dated before
  the morning, and a futures report must have been **published** before it.
- **When each futures report was published:**
  - reports added to the CFTC's table since 26 Aug 2022 (226): the table's own time;
  - the five reports held up by the October 2013 shutdown: the latest day the CFTC's
    schedule allowed (release 6745-13);
  - the rest (458): the Friday of the week, or the next weekday after the
    weekend when a US holiday fell on that Wednesday, Thursday or Friday.
  - Check: the usual-day rule gives the table's true day for 204 of the 226. The
    22 others are the known late spells (the early-2023 ION outage, the
    9 Jan 2025 day of mourning, the autumn 2025 shutdown) and the first
    twice-a-week report.
  - A late report goes stale under the live rule's own 10-day limit, so those
    weeks give no positioning lean.
- **A limit:** this futures report was first published in September 2009, with
  earlier weeks filled in afterwards. Before then, stage 1 tests the rule, not
  something a trader could have done.

## 4. Counts (no outcomes)

Taken 16 Dec 2026 through `scripts/reality_run.py` (exit 0, project unchanged
by hash), calling the live rule functions in `desks/`, with true publication
dates.

| Rule | Stage 1 up / down / no lean | Stage 2 up / down / no lean | Smallest edge stage 1 can see |
|---|---|---|---|
| RATES_v1 | 684 / 601 / 675 | 388 / 500 / 486 | 4.7 points of hit rate, 0.067 ATR a day |
| DOLLAR_v1 | 673 / 616 / 671 | 359 / 434 / 581 | 4.7 points, 0.067 ATR a day |
| POSITIONING_v1, by week | 115 / 126 / 155 | 82 / 88 / 107 | 10.8 points, about 0.35 ATR **a week** |
| CHART_v1 | 1,196 / 749 / 15 | 904 / 418 / 52 | 3.8 points, 0.054 ATR a day |

- Mornings: 1,960 and 1,374 (stage 2b: 70). ATR here is the plain average of the last
  14 daily high-to-low ranges. Stage 2 starts on 17 May 2021, the first morning
  with 14 daily bars behind it; the chart rule needs 66 and starts later.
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
  divided by ATR. A morning more than 4 days before the next one has no outcome.
  Positioning: from the week's first morning to the next week's.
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

How each number is made:
- **Range and p:** 10,000 resamples of the whole span in circular blocks of
  20 neighbouring mornings (positioning: 4 weeks), seed 20261216. Gold's
  average move is taken out again inside each resample. The range is the middle
  95%. p is two-sided: twice the smaller share of resamples on one side of zero.
- **Holm:** across the four stage 1 p-values, at 5%.
- **Shifted copies:** the rule's own leans moved in time, around the circle, by
  every shift of at least 60 mornings (8 weeks for positioning).

Checked in this order:

| Verdict | Needs |
|---|---|
| **SUPPORTED** | Stage 1 edge above zero and passes Holm; beats at least 95% of the shifted copies; still above zero without its five best mornings (weeks); and stage 2 edge above zero |
| **BACKWARDS** | Stage 1 edge below zero and passes Holm. The opposite rule is then a new idea with a new id, not a pass |
| **REFUTED** | Neither, and the top of the stage 1 range is below 0.07 ATR a day (positioning: 0.35 ATR a week) |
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

1. Done: `studies/getting_data/desk_rules_history_data.py` saved the futures reports and
   the recent prices and rates outside the repo, with hashes.
2. Done: the runner, `studies/rule_screens/desk_rules_history_study.py`, and its tests: seal refusals, nothing dated on or after the
   morning, a planted edge that must be found, random leans that must not pass,
   and single-line mutants.
3. Independent review of this spec and the runner, then freeze: the sha256 of the
   spec and of every data file goes into the runner, which refuses anything else.
4. Run once through `scripts/reality_run.py`. Log the result in
   `validation_log.md` whichever way it goes, and add it to `foundation/research_findings.md`.

No live file changes and no protected module is touched.

## 9. Owner's rulings (16 Dec 2026: "yes, approved, keep the sealed years shut, go ahead")

1. **The sealed years stay shut** until a rule passes stages 1 and 2, and then open
   only with a new yes.
2. **Stage 2b is shown but never counted,** because part of it was already examined.
3. **DRH-1 runs first;** the search for past forecasts (DRH-2) goes on alongside it.
