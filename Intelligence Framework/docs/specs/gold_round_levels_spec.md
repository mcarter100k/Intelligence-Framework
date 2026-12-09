# Spec GRL-1: do round-number prices act as barriers on gold? (descriptive pre-registration draft)

**Status: DRAFT 2026-12-08.** Not frozen, not run. No price has been read
for this spec.
- The owner approved the study on 8 Dec 2026 ("yes … round numbers"),
  following `docs/reports/gold_market_research_2026-12-08.md` §5 item 3.
- **Descriptive:** no trading rule, no verdict.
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
- **No one has measured this on intraday gold** with an arbitrary-level
  control.

---

## 1. Questions

- **Q1. Bounce.** When gold's price reaches a round level, does it turn
  back more often than when it reaches an arbitrary level nearby?
- **Q2. Run after a break.** When gold closes through a round level, does
  it travel further in the next hour than after closing through an
  arbitrary level?

Each question is answered per tier ($100, $50, $10) and against controls.

## 2. Data

- **USED, 2021-04-27 → 2026-09-09** (learning only, never evidence):
  XAU_USD M5 mid
  (`~/intel_study_archives/gold_subhourly_used/XAU_USD_M5_USED.csv`).
- **STUDY 2006–2013 is not read.** It is kept clean for a possible later
  pre-registered trading test, which is written only if this study shows a
  difference large enough to pay the spread (§6). Running this on STUDY
  first would make that later test in-sample.
- **2014–2021 is sealed and is never read.**

## 3. Levels

- **Round tiers** (disjoint):
  - **$100:** multiples of 100.
  - **$50:** multiples of 50 that are not multiples of 100.
  - **$10:** multiples of 10 that are not multiples of 50.
- **Controls** (Osler's design: arbitrary levels with the same density):
  - **Fixed offsets.** For each $10 multiple M, the levels M + $3.37 and
    M + $6.63. Their spacing matches the $10 tier, and neither lies within
    $1.50 of any $5 multiple.
  - **Random offsets.** 20 sets. Each set is one offset drawn uniformly
    from [$1.50, $3.50] ∪ [$6.50, $8.50] (seed fixed), applied to every $10
    multiple, so every random level stays at least $1.50 from any $5
    multiple. The control rate is the median across sets, with its spread.
  - The $50 and $100 tiers are compared with the same controls, restricted
    to levels within $50 of the round level, so the price region matches.

## 4. Events

Prices are mid; t is a 5-minute bar; P is the bar's close.

- **Tolerance:** tol = 0.01% of the level (about $0.20 at $2,000 and $0.40 at
  $4,000; Osler's "hit" width).
- **Approach from below** to level L at bar t:
  - the previous bar's close is below L − 5·tol;
  - bar t's high reaches L − tol or higher.

  Approach from above is the mirror. Both directions are reported
  together and apart.
- **One event per level per session.** Only the first approach to a given
  level in a session counts. A session runs 3:00 PM PT to 2:00 PM PT the
  next day, gold's trading day.
- **Several levels in one bar:** a bar that passes several levels in one
  sweep counts an approach only for the **first** level in its path. The
  levels it skips are not approaches.
- **Bounce (Q1)** at horizon H (15 and 60 minutes; 15 is primary, as in
  Osler): no 5-minute close beyond L + tol (L − tol from above) in bars t
  … t + H, and the close at t + H on the original side.
- **Break (Q2):** a 5-minute close beyond L by at least tol. The run is the
  largest further excursion beyond L over the next 60 minutes:
  - in dollars, and in daily ATR (14-day, from completed days);
  - plus the share of breaks that go 0.10 ATR beyond L before closing back
    across L.

## 5. Statistics and honesty

- **Unit:** an approach. Approaches in one session share a market, so
  every interval is a **bootstrap over sessions** (10,000 resamples, seed
  fixed), not over approaches.
- **Main figure, per tier:** the bounce rate at round levels minus the rate
  at controls, from sessions that hold events of both kinds, with its 90%
  interval. Q2 the same, on median run.
- **Splits:**
  - from below vs from above;
  - the 4–8 AM PT window vs the rest of the day;
  - by year;
  - by price regime (below $2,500 vs above).
- **Any cell under 20 sessions is reported INSUFFICIENT.**
- **Counts** of sessions and approaches per tier are confirmed by a
  counts-only run before freezing (no bounce or run computed). The $100
  tier is expected to be the thinnest.
- **Hindsight warning,** printed in the report: 2021–2026 has been looked
  at many times. A difference here is a hypothesis, not evidence.

### 5.1 Counts (counts-only run, Tue 8 Dec 2026; no bounce or run computed)

Via `scripts/reality_run.py --no-env --code <worktree>`: exit 0, stderr 0
bytes, project UNCHANGED by hash. The counting code has 13 tests, and six
mutants were caught (signed tolerance, no per-session dedupe, last level of a
sweep, no gap rule, session boundary off by an hour, STUDY accepted).

Data: 381,285 five-minute bars, 2021-04-27 → 2026-09-09, 1,387 sessions.

| Family | Approaches | From below | From above | Sessions with one | Sessions shared with the fixed controls |
|---|---|---|---|---|---|
| Round $100 | 578 | 305 | 273 | 511 | 511 |
| Round $50 | 578 | 291 | 287 | 514 | 514 |
| Round $10 | 4,868 | 2,525 | 2,343 | 1,348 | 1,347 |
| Control +$3.37 | 6,072 | 3,105 | 2,967 | 1,381 | — |
| Control +$6.63 | 6,112 | 3,076 | 3,036 | 1,378 | — |

- 20 random control sets (offsets $1.56–$8.32): median 6,073 approaches,
  range 6,046–6,123.
- Round approaches inside the 4–8 AM PT window / the rest: $100 154 / 424;
  $50 167 / 411; $10 1,274 / 3,594.
- **Consistency check:** the three round tiers together (6,024) and each
  control family (about 6,070) are both one level every $10, and their
  counts agree.
- **Every cell clears 20 sessions.** The thinnest is $100, with 511
  sessions.

## 6. What a result would and would not mean

- **A bounce difference of a few points (Osler's was 4.6)** is not a trade.
  The report translates it into money:
  - the difference × the median bounce size, against the median spread
    (about $0.35, `foundation/market_data_facts.md`);
  - so a reader can see whether it could ever pay.
- **Worth a pre-registered trading test on STUDY:** if the interval
  excludes zero and the money translation exceeds the spread.
- **Recorded as a negative descriptive result:** if not.
- **Never a live rule** without that later test.

## 7. Tests (written before the run)
1. **Tiers are disjoint.** No control level lies within $1.50 of a $5
   multiple.
2. **Approach detection** on hand-built bars: from below, from above, and
   an exact touch at L − tol.
3. **First approach per session only.** A second touch the same session
   is ignored.
4. **A multi-level sweep** counts only the first level.
5. **Bounce and break** at exact equality: a close at exactly L + tol is a
   break.
6. **Positive control.** On a random walk with a planted reflecting
   barrier at $10 multiples (60% reflection), the bounce difference is
   detected.
7. **Null control.** On a plain random walk, the round–control difference
   interval covers zero in at least 90% of 100 seeds.
8. **Mirror.** Mirrored prices swap the above and below results exactly.
9. **Truncation.** No event reads a bar after t + 60 minutes. A planted
   peek is caught.
10. **STUDY refusal.** Pointing the runner at the STUDY archive raises an
    error.
11. **Spec pin and run once;** named mutants, each caught.

## 8. Process
1. Draft (this) → counts-only run → independent review → owner sign-off.
2. sha256 pinned, then one run through `scripts/reality_run.py --no-env`.
3. The verbatim output is kept in `studies/gold_round_levels_result.md`
   and the validation_log.
