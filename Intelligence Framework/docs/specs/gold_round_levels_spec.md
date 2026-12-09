# Spec GRL-1: do round-number prices act as barriers on gold? (descriptive pre-registration draft)

**Status: FROZEN Wed 9 Dec 2026** (rev 2 with §11; the owner approved on
8 Dec 2026: "yes approve both specs"; sha256 pinned in the runner). Not
yet run. Rev 2 added the forward check, §10, on the owner's instruction. No outcome
has been computed for this spec (see the reviewer's disclosure in §9).
- The owner approved the study on 8 Dec 2026 ("yes … round numbers"),
  following `docs/reports/gold_market_research_2026-12-08.md` §5 item 3.
- **Descriptive:** no trading rule and no verdict.
- **Free zone:** a study, its tests, and data outside the repo.

**Why.** It is the one chart idea with outside evidence that this framework
has never checked.
- **Osler (2000), FX, 1996–98:** prices bounced off published
  support/resistance levels 60.8% of the time, against 56.2% at arbitrary
  levels. 70% of those levels ended in 0. (VERIFIED in the paper's text.)
- **Osler (2003), real order data:** take-profit orders cluster *at* round
  numbers, and stop orders *just beyond* them. So price should turn at a
  round number a little more often, and run further once it breaks
  through (READ).
- **Gold:** barrier effects are found at prices ending in 0 and 00, but on
  London fix prices, not intraday (READ).
- **We found no study** of this on intraday gold with an arbitrary-level
  control. That is a search result, not proof that none exists.

**This is a fixed-grid adaptation inspired by Osler, not a replication.**
Osler used 1-minute bid/ask data from 9 AM to 4 PM New York, levels
published by firms, and random controls drawn each day. This study uses
5-minute mid prices around the clock, round numbers, and same-density
grids. Osler's bounce rule (the side of the level at the horizon) is the
primary rule here (§4).

---

## 1. Questions

- **Q1. Bounce.** When gold's price reaches a round level, is it back on
  its original side 15 minutes later more often than at an arbitrary
  level?
- **Q2. Run after a break.** When gold closes just through a round level,
  does it carry on further than after closing through an arbitrary level?
  Q2 **cannot identify stop clustering.** A difference could also come
  from selection: if weak approaches turn back, the breaks that remain are
  the strong ones.

## 2. Data

- **USED, 2021-04-27 → 2026-09-09** (learning only, never evidence):
  XAU_USD M5 mid
  (`~/intel_study_archives/gold_subhourly_used/XAU_USD_M5_USED.csv`), and
  M5 bid/ask (`XAU_USD_M5_BA_USED.csv`, same folder) for the spread.
- The runner refuses a file whose name contains STUDY, and any bar
  outside the span (tested).
- **STUDY 2006–2013 is not read.** It is kept clean for a possible later
  pre-registered trading test, written only if this study passes the gate
  in §6. Running this on STUDY first would make that later test
  in-sample.
- **2014–2021 is sealed and is never read.**

## 3. Levels

- **Round tiers** (disjoint):
  - **$100:** multiples of 100.
  - **$50:** multiples of 50 that are not multiples of 100.
  - **$10:** multiples of 10 that are not multiples of 50.
- **Controls** (arbitrary levels with the same density):
  - **Fixed pair (the main control).** For each $10 multiple M, the
    levels M + $3.37 and M + $6.63. Each is a $10 grid like the round
    family, and neither lies within $1.50 of any $5 multiple.
  - **Random sets (robustness only).** 20 sets. Each set is one offset
    drawn uniformly from [$1.50, $3.50] ∪ [$6.50, $8.50] (seed 20261208),
    applied to every $10 multiple. The spread across the 20 sets is shown
    as robustness. It is not a sampling interval.
- All tiers are compared with the same controls. The price-regime split
  (§5) is the price-region check.

## 4. Events

Prices are mid, in integer milli-dollars, so every tie is exact. Bar t is a
5-minute bar labelled by its open time. Its close is the last quote of the
bar.

- **Tolerance:** tol = |L| ÷ 10,000 (0.01% of the level: about $0.20 at
  $2,000 and $0.40 at $4,000; Osler's "hit" width).
- **Approach from below** to level L at bar t:
  - the previous bar's close is below L − 5·tol (strictly);
  - bar t's high reaches L − tol or higher.

  Approach from above is the mirror. Directions are reported together and
  apart.
- **Several levels in one bar:** only the **first** level in the bar's path
  counts on each side. The levels it skips are not approaches.
- **One event per level per session.** The first approach to a level in a
  session, from either side, decides that level for the session. A session
  runs 3:00 PM PT to 2:00 PM PT the next day (gold's trading day; no bars
  fall in the 2 PM PT hour).
- **Exclusions (counted and printed).** A first approach is dropped, and
  still uses up its level for the session, when:
  - bar t does not follow the previous bar by exactly 5 minutes (a time
    gap), or
  - bar t opens already at or beyond L − tol (a gap open: nothing traded
    toward the level).
- **Horizons (by bar, not by clock arithmetic):** H = 15, 30, 60 minutes
  is the close of bar t + 3, t + 6, t + 12. An event is used at horizon H
  only if bars t+1 … t+H/5 exist, each 5 minutes after the last, all in
  bar t's session. Otherwise it is dropped for that horizon and counted.
- **Bounce (Q1), primary rule (Osler's):** the close at t + H is on the
  original side of L itself: below L for an approach from below, above L
  from above. A close exactly at L is not a bounce.
- **Bounce, path-strict rule (secondary):** additionally, no close in bars
  t … t+H/5 is at or beyond L + tol (L − tol from above).
- **Break (Q2).** Only after an approach event: the first close in bars
  t … t+3 at or beyond L + tol (L − tol from above). That bar is b. A
  close at exactly L + tol is a break.
- **Clean break:** b closes less than $0.75 beyond L.
- **Run (Q2):**
  - **Primary:** among clean breaks, the share where price reaches
    $1.25 beyond L (high ≥ L + $1.25 from below) within bars b+1 … b+3,
    before any close back across L.
    - The $1.25 target lies inside the $1.50 gap between any round level
      and any control level. A run toward it therefore never meets a
      level of the other family, which removes the spacing confound
      (review H1).
  - **Descriptive:** the largest further excursion beyond b's close over
    bars b+1 … b+3 and b+1 … b+12:
    - in session ATR (primary unit);
    - and in dollars.
    - These carry the spacing caveat. A control break can meet a round
      level after $1.50, and a round break meets nothing for $10.
  - No event reads a bar after t + 15.
- **Session ATR** (M42): the mean true range of the 14 completed sessions
  before the event's session. It is built from the M5 bars, with session
  high, low and the previous session's close. The in-progress session is
  never used (tested). Events with fewer than 14 completed sessions before
  them are skipped and counted.

## 5. Statistics and honesty

- **Unit:** an approach event. Events in one session share a market, so
  every interval is a **bootstrap over sessions** (10,000 resamples, seed
  20261208).
- **Estimator:** a pooled rate in each resample. Bounces ÷ events at round
  levels, minus bounces ÷ events at the fixed-pair controls, with all
  events of the resampled sessions. The 90% interval is percentile-based.
- **Primary cells. Only these can open the gate in §6:**
  - **Q1:** all round tiers pooled, 15 minutes, both directions, full
    sample, Osler's rule. Round minus fixed-pair rate.
  - **Q2:** the same pooling, the primary run share. Round minus
    fixed-pair.
- **Per tier ($100, $50, $10):** the same figures with Holm's correction
  across the three tiers at a family-wide 10%. They are descriptive unless
  they pass Holm.
- **Everything else is descriptive:**
  - the 30- and 60-minute horizons;
  - the path-strict rule;
  - the random sets;
  - the splits: from below vs from above; 4–8 AM PT vs the rest; by year;
    price regime below $2,500 vs above; the resolution subset (bar t's
    range under $3.37);
  - the release split: events with bar t within 15 minutes of a release in
    `studies/us_events_2021_2026.csv` vs the rest. Osler's window excluded
    the 8:30 releases.
- The report prints, next to the descriptive table, **the number of cells
  and the expected count of chance exclusions** (cells × 0.10).
- **Sensitivity:** the primary cells again with a week-block bootstrap
  (whole Monday–Friday weeks), because the same level is often revisited
  on consecutive days.
- **Any cell under 20 sessions is reported INSUFFICIENT.**
- **Power** (80% power, two-sided 10%, binomial approximation without the
  session design effect, so optimistic), against the fixed-pair controls
  (11,817 events):

  | Cell | Events | Smallest detectable difference |
  |---|---|---|
  | Pooled round (primary) | 5,842 | about 2.0 points |
  | $10 | 4,721 | about 2.1 points |
  | $100 | 556 | about 5.4 points |
  | $50 | 565 | about 5.4 points |

  - Osler's difference was 4.6 points. The $100 and $50 tiers alone
    cannot detect it reliably.
  - Q2's N is unknown until the run, because counting breaks would reveal
    the bounce rate.
- **M41 does not apply.** There is no estimate in the spec's unit on
  non-verdict data, and no verdict.
- **Hindsight warning,** printed in the report: 2021–2026 has been looked
  at many times. A difference here is a hypothesis, not evidence.

### 5.1 Counts (counts-only run rev 1, Tue 8 Dec 2026; no bounce, break or run computed)

**Run:** `scripts/reality_run.py --no-env --code <worktree> script <worktree>/studies/gold_round_levels_study.py counts …XAU_USD_M5_USED.csv`.
- Exit 0; stderr empty; project files UNCHANGED (verified by hash).
- Output directory: `reality_run_dyi78g8w`.

**Data:** 381,285 five-minute bars, 2021-04-27 → 2026-09-09, 1,387
sessions.

| Family | Events | From below | From above | Sessions with one | Usable at 15 / 30 / 60 min |
|---|---|---|---|---|---|
| Round $100 | 556 | 288 | 268 | 491 | 556 / 555 / 555 |
| Round $50 | 565 | 281 | 284 | 502 | 564 / 562 / 559 |
| Round $10 | 4,721 | 2,426 | 2,295 | 1,343 | 4,711 / 4,697 / 4,676 |
| Control +$3.37 | 5,888 | 2,992 | 2,896 | 1,376 | 5,878 / 5,868 / 5,837 |
| Control +$6.63 | 5,929 | 2,964 | 2,965 | 1,371 | 5,912 / 5,897 / 5,866 |

**Excluded first approaches** (time gap / gap open):
- Round: 179 / 3.
- Control +$3.37: 182 / 2.
- Control +$6.63: 181 / 2.
- The reviewer counted about 156–162 gap opens per family. INFERRED: most
  of those follow a time gap and are counted here as time gaps (the time
  gap is checked first). NOT CHECKED directly.

**Random control sets** (20, offsets $1.56–$8.32): median 5,876 events,
range 5,847–5,940.

**Bars with a range under $3.37** (the resolution subset), by year:

| Year | Bars under $3.37 | All bars |
|---|---|---|
| 2021 | 47,385 | 48,599 |
| 2022 | 68,164 | 70,963 |
| 2023 | 68,737 | 70,684 |
| 2024 | 65,889 | 71,208 |
| 2025 | 47,631 | 70,922 |
| 2026 | 12,613 | 48,909 |

2026 is mostly too coarse for this grid.

**Consistency check:** the three round tiers together (5,842) and each
control family (5,888 and 5,929) are each one level every $10, and their
counts agree.

**Every cell clears 20 sessions.** The thinnest is $100, with 491.

**Old → new (rev 0 → rev 1):** $100 578 → 556; $50 578 → 565; $10 4,868 →
4,721; controls 6,072 / 6,112 → 5,888 / 5,929.
- The drop equals the new exclusions exactly (review M5):
  - round 6,024 → 5,842 is −182 = 179 + 3;
  - +$3.37: −184 = 182 + 2;
  - +$6.63: −183 = 181 + 2.
- Rev 0 already deduped per level and already took the first level from
  above. The reviewer's surviving mutants showed those paths were
  untested, not wrong (review M3). Tests now cover them.

**Tests and mutants.** The counting code has 22 tests (22 passed). 16
named mutants were each caught on a scratch copy (run with
`PYTHONDONTWRITEBYTECODE=1`; the unmutated copy passed 22/22):
- signed tolerance;
- the last level of a sweep down;
- the last level of a sweep up;
- no gap rule from above;
- no gap rule from below;
- dedupe per direction;
- dedupe per level across sessions;
- session boundary off by an hour;
- STUDY file accepted;
- no span check;
- no gap-open exclusion;
- no time-gap exclusion;
- an excluded approach not using up its level;
- window check without the session;
- window check without contiguity;
- strict reach.

**Correction.** Rev 0's "six mutants were caught" had no record in the
validation_log or the archive (review L5). It is replaced by the list
above, which will be logged.

## 6. What a result would and would not mean

- **The money metric (one, pinned):** the mean signed mid move from
  L − tol (L + tol from above) to the close at t + 3.
  - It is signed so that a move back to the original side is positive.
  - Round minus fixed-pair, in dollars and in % of price, with its 90%
    session-bootstrap interval.
  - It is compared with the per-event spread: the bid/ask spread at bar t's
    close from `M5_BA`, taken as its median over round events.
  - The spread at a close is a lower bound on the bar's widest spread.
  - It rose to about $0.63–0.71 in 2025–26 (`foundation/market_data_facts.md`),
    more than tol, so a mid "hit" often would not fill a resting order at
    L.
- **Gate: worth a pre-registered trading test on STUDY** only if **all**
  of these hold:
  - the Q1 primary cell's 90% interval excludes zero (round above);
  - the money metric's round-minus-control interval excludes zero;
  - the mean signed move at round levels exceeds the median per-event
    spread.
  - Q2's primary cell is reported beside the gate but does not open it.
    Fading a round level could lose more on breaks.
- **Otherwise:** recorded as a negative descriptive result.
- **Never a live rule** without that later test.

## 7. Tests (written before the run)

1. **Tiers are disjoint.** No control level lies within $1.50 of a $5
   multiple. *(written)*
2. **Approach detection** on hand-built bars:
   - from below and from above, each with its gap rule;
   - an exact tie at L − 5·tol is not an approach (integer arithmetic);
   - the tolerance uses |L|. *(written)*
3. **First approach per level per session** from either side; a new
   session counts again; the 3:00 PM PT boundary. *(written)*
4. **A multi-level sweep** counts only the first level, up and down.
   *(written)*
5. **Exclusions:** gap open and time gap are dropped, counted, and use up
   the level; the window needs contiguous bars in the session. *(written)*
6. **Bounce and break at exact equality:**
   - a close at exactly L is not a bounce;
   - a close at exactly L + tol is a break;
   - a clean break at exactly $0.75 is not clean.
7. **Positive control (Q1):** a random walk with a planted reflecting
   barrier at $10 multiples, tuned to a +4.6-point bounce difference at
   the real primary-cell N. The interval excludes zero in at least 80 of
   100 seeds (the expected power is above 99% at about 2.0 points'
   detectable difference).
8. **Null control:** on a plain random walk, the primary-cell interval
   covers zero in **at least 84 of 100 seeds**.
   - If coverage is exactly 90%, P(≥ 84/100) = 0.979, and P(≥ 90/100) is
     only 0.583. That was rev 0's threshold, which fails a correct
     procedure 42% of the time (review H3).
9. **Reflect-only barrier (Q2):** a random walk where round levels
   reflect but nothing cascades shows **no** Q2 primary difference (the
   interval covers zero in at least 84 of 100 seeds). If it shows one,
   the Q2 design is measuring the spacing.
10. **Mirror:** mirrored prices swap the above and below results exactly.
    *(written for events)*
11. **Truncation:** no event reads a bar after t + 15. A planted peek is
    caught.
12. **ATR (M42):** the in-progress session is excluded, and fewer than 14
    sessions means skip-and-count.
13. **STUDY refusal** by file name and by date. *(written)*
14. **Spec pin and run once;** named mutants, each caught.

## 8. Process

1. Draft → counts-only run → independent review (done, REQUEST CHANGES)
   → rev 1 (this) → owner sign-off.
2. The full step (bounce, break, run, bootstrap, money metric) and tests
   6–12 and 14 are written. Named mutants are run.
3. sha256 pinned, then one run through `scripts/reality_run.py --no-env`.
4. The verbatim output is kept in `studies/gold_round_levels_result.md`
   and the validation_log.
5. The forward check (§10) is frozen with this spec, under the same sha.
   Its look is entered in the validation_log's PENDING LIVE CONFIRMATION
   section when the spec is frozen.

## 9. Review record

- **Independent review, 8 Dec 2026: REQUEST CHANGES.**
  - **HIGH:**
    - H1: Q2 confounded by spacing.
    - H2: no primary cell or multiplicity control.
    - H3: null test miscalibrated.
  - **MEDIUM:**
    - M1: Osler fidelity.
    - M2: the "within $50" rule did nothing; estimator unpinned.
    - M3: from-above paths untested; three mutants survived.
    - M4: bar resolution.
    - M5: gaps and windows.
    - M6: the money metric.
    - M7: power and M41.
  - **LOW:** L1 float ties, L2 early-2021 data, L3 week blocks, L4
    release bars, L5 unchecked claims.
  - Every finding is addressed above. M43 is cited nowhere here: it exists
    only on the unmerged `feat/gold-pullback-fib` branch.
- **Reviewer's disclosure (rule 11):** while checking bar coarseness, the
  reviewer computed one near-outcome statistic on USED. That was the share
  of hit bars whose own close is already through L ± tol, per family. They
  kept the numbers out of the report so the drafter stays blind. The
  numbers exist only in the review transcript. The drafter has not read
  them. Whether anyone reads them is the owner's decision.
- **Rev 0 → rev 1** (old → new):
  - bounce rule: path-strict primary → Osler's side-of-L primary,
    path-strict secondary;
  - horizons: 15 and 60 → 15, 30 and 60, by bar;
  - Q2: run from L, 60 minutes, 0.10-ATR share → break pinned after an
    approach, run from the break close, clean-break $1.25 share primary,
    ATR run descriptive;
  - controls: "within $50" → removed; fixed pair main, random sets
    robustness;
  - gate: "the interval excludes zero" → the primary cell plus the money
    metric (§6);
  - null test: ≥ 90/100 → ≥ 84/100; positive control at +4.6; the
    reflect-only test added;
  - exclusions, integer ties, the span check on every bar, week-block
    sensitivity, the release split, the resolution subset, power, M41 and
    M42 lines added;
  - counts rerun (§5.1).
- **Rev 1 → rev 2** (owner, 8 Dec 2026: "write the forward check into both
  specs"): §10 added; §8 step 5 added. Nothing else changed.

## 10. Forward check (added rev 2, owner 2026-12-08)

**Why.** 2021–2026 has been looked at many times, so a USED difference is
a hypothesis. The forward span is the only recent data nobody has seen.
The check confirms or refutes the USED result on it, with the test and its
sample size fixed before the USED run.
- The sealed exam (2014-01-02 → 2021-04-22) stays sealed. This
  descriptive study does not qualify to open it (`data_map_spec.md`
  §11.6).
- STUDY 2006–2013 stays kept for the trading test in §6.

### 10.1 Data
- **Span:** FORWARD, from the first FORWARD session, 2026-09-11 (bars from
  2026-09-10 22:00 UTC, 6:00 PM ET), to the last complete session before
  the fetch.
  - The 2026-09-10 boundary session belongs to no span
    (`data_map_spec.md` §11.6 rule 5). It is refused.
  - So is anything before it.
- **Candles:** XAU_USD M5 mid and M5 bid/ask, from the same forward fetch
  as GRW-1 §10.1.
  - That is a new script modelled on `studies/gold_subhourly_used_data.py`,
    with files in `~/intel_study_archives/gold_subhourly_forward/`, hashed.
  - The files are verified against a separately fetched forward H1 file.
  - **No forward gold candle exists in the repo's archives today.**
- The release split uses the extended release table from GRW-1 §10.1.

### 10.2 What is checked
- **The Q1 primary cell only:** all round tiers pooled, 15 minutes, both
  directions, Osler's rule, round minus the fixed-pair controls. It uses
  the frozen code, unchanged, with the same session bootstrap.
- **It is run only if the USED primary cell came out positive** (round
  above control).
  - If USED shows no positive difference, there is nothing to confirm.
  - That is recorded, and the forward check is not run as a test.
- **Pass (the one pass/fail line):** the forward 90% interval's lower end
  is above zero. That is a one-sided test at 5%, in the USED direction.
- **Printed beside it, with no pass/fail:**
  - the forward Q2 primary cell;
  - the money metric, against the forward per-event spread;
  - the three tiers;
  - the forward resolution subset.

### 10.3 When (one look, its size fixed by the USED run)
- **Required forward sessions:**
  N_fwd = N_used × (2.487 × SE_used ÷ d_used)².
  - d_used is the USED primary difference, and SE_used its
    session-bootstrap standard error.
  - N_used is 1,387 sessions.
  - 2.487 is the 80%-power multiplier at one-sided 5%.
  - The sample-size step of the full run computes N_fwd and prints it.
- **Examples** (INFERRED arithmetic, with SE_used set from the optimistic
  2.0-point detectable difference in §5; gold trades about 258 sessions a
  year):

  | USED difference | Forward sessions needed | About |
  |---|---|---|
  | 4.6 points (Osler) | 262 | 1 year |
  | 3.0 points | 616 | 2.4 years |
  | 2.0 points | 1,386 | 5.4 years |

- **Cap: 3 years of forward sessions (774).** If N_fwd exceeds it:
  - the forward check is declared **unable to confirm** at the USED
    effect size, and that is recorded at once;
  - a single descriptive look is taken at 774 sessions, labelled
    INSUFFICIENT.
- **Counts-only progress reports** (sessions and approaches, no bounce)
  may run at any time.
- **One look.** It is taken the first time the forward span reaches N_fwd
  sessions. There is no second look.

### 10.4 What a forward result means
- **Pass:** the round-level difference held on unseen data.
  - It strengthens the case for the STUDY trading test in §6. The §6 gate
    still applies in full.
  - It is not a VALIDATED trading claim.
- **Fail:** recorded as a negative result in the validation_log, beside
  the USED result. The §6 STUDY trading test is then not written without
  the owner's ruling.
- **Forward bars are research only,** labelled FORWARD. The live path never
  reads them.

### 10.5 Tests (written with the full step)
1. The forward loader refuses any bar before 2026-09-10 22:00 UTC,
   including the boundary session.
2. The N_fwd formula on pinned inputs. A USED difference ≤ 0 means no
   test. N_fwd above 774 means "unable to confirm".
3. The one-look rule: a second forward run refuses.
4. The progress report computes no bounce (a planted read is caught).
5. Named mutants for each rule, each caught.


## 11. Implementation decisions (recorded 9 Dec 2026, before the sha pin)

The owner approved rev 2 on 8 Dec 2026 ("yes approve both specs"). These
decisions were made while writing the full step. They fill gaps the text
left open, and they are pinned with it. No outcome had been computed when
they were made.

**Rules**
- **Run target inside a bar:** a bar whose high reaches the $1.25 target
  counts as reached even if that bar then closes back across L. The close
  comes at the bar's end.
- **A break must come by bar t + 3.** A first close beyond L + tol at
  t + 4 or later is not a break.
- **INSUFFICIENT:** a cell's round events or its control events come from
  fewer than 20 sessions.
- **Bootstrap:**
  - One multinomial resample matrix over the sessions holding any event,
    shared by every cell (10,000 resamples, seed 20261208).
  - The week-block version resamples whole ISO weeks of session dates.
  - The interval runs from the 5th to the 95th percentile.
  - The two-sided p used for Holm is 2 × the smaller of the shares of
    resampled differences ≤ 0 and ≥ 0, capped at 1.
- **Session true range:** the largest of H − L, |H − previous close| and
  |L − previous close|, using the previous session in the data. ATR is the
  mean over the 14 sessions before, and needs 14 true ranges.
- **Random sets:** point estimates only. The round rate minus each set's
  rate, reported as the median and range over the 20 sets.
- **Q2 descriptive excursions:** medians, round vs control, no interval.
- **Splits:**
  - Release split: bar t opens within 15 minutes either side of a
    scheduled release time.
  - 4–8 AM PT: bar t's open time in PT.
- **Forward:**
  - The USED result prints one `FORWARD INPUTS` line (d_used, se_used,
    n_used, n_fwd). The forward mode reads it.
  - The forward look uses exactly the first N_fwd forward sessions, or 774
    when capped, however many exist at the time.

**Tests, old → new (§7)**
- **§7.7 and §7.8 (positive and null controls):**
  - Old: a random walk at the real primary-cell N, 100 seeds.
  - New: synthetic events at the real N, run through the production
    statistic: 1,387 sessions, about 4.2 round and 8.5 control events per
    session, and a shared session effect with SD 0.05. 400 resamples per
    seed, 100 seeds.
  - Plus two end-to-end random-walk tests of the whole pipeline: a planted
    reflecting barrier is detected, and a plain walk covers zero.
  - Reason: 100 full walks at the real N take too long for the suite. The
    statistic layer is where power and coverage are decided.
- **§7.9 (reflect-only barrier):**
  - The planted barrier reflects the first touch of a round level in a
    session with probability 0.6, and is inert afterwards (no cascade).
  - Each of the 100 seeds is a 12,000-bar walk, with about 40 round clean
    breaks.
  - At 3,000 bars (about 10 breaks), percentile intervals under-cover even
    with no barrier at all (88 of 100, observed 9 Dec). The reflect-only
    case gave 83 of 100, with a mean difference of +2.5 points (SE 2.0
    points): under-coverage, not bias.
  - Added: one 120,000-bar walk, whose interval must cover zero. Observed
    −3.2 points, interval −7.7 to +1.6.
- **§7.10 (mirror):**
  - Old: mirrored prices swap the results exactly.
  - New: exactly, with the tolerance shrunk below one milli-dollar.
  - Reason: tol scales with the level, so mirroring 2,030 into 1,970 changes
    the band, and touches at its edge flip.
- **Added tests:**
  - the path-strict rule when bar t itself closes beyond;
  - the money metric's sign from both sides;
  - the release, morning and spread fields;
  - week-block weights shared within a week;
  - the two-sided p;
  - the break window's edge at t + 3.
  - the morning window's end at 8:00 AM PT;
  - the forward start, pinned as a literal date.
- **Full-step mutants (9 Dec 2026):** 27 named mutants were run on
  scratch copies, with `PYTHONDONTWRITEBYTECODE=1`.
  - 25 were caught at first. Two survived: the break search running to
    t + 4, and the morning window including 8 AM.
  - Both now have tests, and all 27 are caught. The unmutated copy passes
    51 of 51.
