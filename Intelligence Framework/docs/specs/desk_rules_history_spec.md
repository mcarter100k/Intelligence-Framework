# Spec DRH-1: do the four desk rules say where gold goes next, 2006 to the present? (pre-registration)

**Status: rev 2, FROZEN Wed 16 Dec 2026.** Approved by the owner ("yes, approved,
keep the sealed years shut, go ahead"; then "go ahead, fix the review findings and
run stages 1 and 2"). The sha256 of this file, of the live rules and of every
data file is pinned in the runner, which runs once. At the freeze only counts had
been taken (§4): no lean had been compared with what gold did next in stage 1 or 2.
- **Rev 1:** late futures reports dated from the CFTC's own records; each statistic stated exactly (§6).
- **Rev 2 (independent review, "freeze after fixes"):** what REFUTED means; BACKWARDS
  needs the same checks as SUPPORTED; a rule that passes the main test but fails a check is
  INCONCLUSIVE, never REFUTED; the live rules are pinned too; a marker makes a second run
  impossible; the disclosures in §1a; one futures report dated later. What SUPPORTED needs did not change.

**Owner's request (16 Dec 2026):** "we need plans for 2006 - present. find a way".

## 1. Why

A look at gold's eight swings of $100 or more, 2–16 Dec 2026, suggested the
rules describe what the dollar and rates have already done, and do not
forecast. Eight swings cannot show that. The design says of the rules' directions
"none is tested here" (`docs/specs/information_desks_design.md` §5). The rules
were frozen on 14 Dec 2026 without testing this question on history.

## 1a. What was already known (house rules M11 and M41)

- **No earlier estimate exists** of these rules' next-day edge on 2006–2013 or 2021–2026.
- **An estimate does exist for 2–15 Dec 2026** (10 mornings, 14 right and 17 wrong; and the
  eight swings). It is why this study exists, and it lies in stage 2b, which is never counted.
- **The years are not untouched.** Earlier studies (R45–R61) used both spans. `CHART_v1` is
  the same 13-week trend that R61 used to ask whether breakouts hold. The question here
  is new; the data is not.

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
  - one report (3 Jan 2007), after two closed days: the next Monday, to be cautious;
  - the rest (457): the Friday of the week, or the next weekday after the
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
| POSITIONING_v1, by week | 114 / 126 / 156 | 82 / 88 / 107 | 10.8 points, about 0.35 ATR **a week** |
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
- **The outcome:** gold's move from 3:30 AM PT to 3:30 AM PT on the next morning that has
  a price (nearly always the next weekday),
  divided by ATR. A morning more than 4 days before the next one has no outcome.
  Positioning: from the week's first morning to the next week's.
- **The edge (primary):** the average move in the leaned direction, after
  taking out gold's average move over the span. Gold rose strongly in
  2006–2011, so without this a rule that mostly says "up" would look clever.
- **Also printed:** hit rate beside its chance rate, the raw average, the
  median, each year, up and down leans apart, and the result without the five
  best days.

**Testing the diagnosis (described, no verdict):**
1. **Same time or ahead?** On daily closes (2 PM PT), the link between gold's day and the dollar's and
   real rate's move on the same day, the day before, and the past five days.
   The diagnosis predicts a clear same-day link and almost nothing ahead.
2. **Old news?** The edge on a lean's first morning against its later mornings. A lean that
   drops out for one morning and returns counts as starting again.
3. **Agreement:** results when three or more rules lean one way. This is for
   project 4's planning and cannot be used as a signal.

## 6. Verdicts (fixed now)

How each number is made:
- **Range and p:** 10,000 resamples of the whole span in circular blocks of
  20 neighbouring mornings (positioning: 4 weeks), seed 20261216. Gold's
  average move is taken out again inside each resample. The range is the middle
  95%. p is two-sided: twice the smaller share of resamples on one side of zero.
- **Holm:** across the four stage 1 p-values, at 5%.
- **"Beats" and "without its five strongest"** are read on the edge's own side of zero: for an
  edge below zero, lower than 95% of the copies, and still below zero without its five worst.
- **Shifted copies:** the rule's own leans moved in time, around the circle, by
  every shift of at least 60 mornings (8 weeks for positioning).

Checked in this order:

| Verdict | Needs |
|---|---|
| **SUPPORTED** | Stage 1 edge above zero and passes Holm; beats at least 95% of the shifted copies; still above zero without its five best mornings (weeks); and stage 2 edge above zero |
| **BACKWARDS** | The same four checks, all below zero. The opposite rule is then a new idea with a new id, not a pass |
| **INCONCLUSIVE** | Edge above zero and passes Holm, but another check fails |
| **REFUTED** | Otherwise, the top of the stage 1 range is below 0.07 ATR a day (positioning: 0.35 ATR a week) |
| **INCONCLUSIVE** | Anything else |

- **What REFUTED means here:** an edge of 0.07 ATR a day or more is ruled out. A smaller one is
  not, and could matter. 0.07 is about what stage 1 can reliably see, not a line below which
  an edge is worthless.
- **What the review's simulations showed** (real lean sequences, made-up gold): with no edge at
  all, 93–99% of rules come out REFUTED and some rule is SUPPORTED in 0.8% of runs. With a
  true edge of 0.067 ATR, 83–95% are SUPPORTED. With 0.04, REFUTED and SUPPORTED are about
  equally likely, so a small real edge can be missed. (These gave every rule the edge at once, which
  flatters the figures a little.)
- **Stage 2 is a light check:** a rule with no edge passes it half the time.
- **One-sided rules:** taking out gold's average move shrinks the chart rule's edge slightly
  (about 5% in stage 1 and 13% in stage 2).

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
- **Missing:** what forecasters expected at the time. Two leads, documentation read only:
  a public GitHub dataset (`superpilot69/fred-us-macro-open-data`) with Investing.com
  forecasts for retail sales from Jan 2008, jobs from Feb 2008, and yearly inflation and
  producer prices from Apr 2012, with no licence file; and the San Francisco Fed's measure of
  Fed surprises from market moves. Neither the data nor the terms have been checked.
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
3. Done: independent review of this spec and the runner, fixes, then the freeze: the sha256 of
   the spec, of the live rules and of every data file goes into the runner, which refuses anything else.
4. Run once through `scripts/reality_run.py`. A marker is left at
   `~/intel_study_archives/desk_rules_history/drh1_run_started.json` before anything is
   computed, and the result goes beside it. Log the result in
   `validation_log.md` whichever way it goes, and add it to `foundation/research_findings.md`.

No live file changes and no protected module is touched.

## 9. Owner's rulings (16 Dec 2026: "yes, approved, keep the sealed years shut, go ahead")

1. **The sealed years stay shut** until a rule passes stages 1 and 2, and then open
   only with a new yes.
2. **Stage 2b is shown but never counted,** because part of it was already examined.
3. **DRH-1 runs first;** the search for past forecasts (DRH-2) goes on alongside it.
