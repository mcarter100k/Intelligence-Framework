# Spec GRW-1: gold around US releases, measured on our own data (descriptive pre-registration draft)

**Status: FROZEN Wed 9 Dec 2026** (rev 2 with §11; the owner approved on
8 Dec 2026: "yes approve both specs"; sha256 pinned in the runner). Not
yet run. Rev 2 added the forward check, §10, on the owner's instruction. No price
around any release has been computed for this spec. The counts step reads
bar times only.
- The owner approved the study on 8 Dec 2026 ("yes gold around US releases
  measured on our own data"), following
  `docs/reports/gold_market_research_2026-12-08.md` §5 item 2.
- **Descriptive:** it states no trading rule and returns no verdict.
- **Free zone:** a study, its tests, and data outside the repo. Nothing
  live changes.

**Why.** Published studies put gold's reaction to US releases mostly inside
90 seconds to 5 minutes. They find volatility back to normal in about 10
minutes, and liquidity thinning 5–15 minutes before. But they use COMEX
futures from 1992–2018, not our OANDA quote. This study measures four things
on our own feed:
- the stand-aside window;
- the spread around releases;
- the size of the move;
- whether the first minutes' direction lasts.

---

## 1. Questions

- **Q1. Window.** At each 5-minute bar from 60 minutes before to 180
  minutes after a release (offsets −12 … +35), how large is gold's bar
  range compared with normal days at the same clock time? Which bars are
  elevated beyond what noise produces?
- **Q2. Spread** (2021–2026 only; the only span with bid/ask data). How
  wide is the bid-ask spread at each 5-minute close from offset −12 to +12,
  against normal days?
- **Q3. Size** (2021–2026 only, §2.3). What is the median absolute move
  from the release to +5, +15, +60 and +120 minutes, in session ATR and in
  dollars? And the absolute move over the 60 minutes before?
- **Q4. Direction** (2021–2026 only, §2.3). Does the first 5 or 15
  minutes' direction carry on over the **following**, non-overlapping
  stretch?

Each question is answered separately for **payrolls (NFP), CPI and FOMC**.

## 2. Data

### 2.1 Spans
- **STUDY, 2006-03-21 → 2013-12-30:** XAU_USD M5 mid
  (`~/intel_study_archives/gold_subhourly_study/XAU_USD_M5_STUDY.csv`,
  hashes in its `data_hashes.json`). **Q1 only** (§2.3).
- **USED, 2021-04-27 → 2026-09-09** (learning only, never evidence):
  XAU_USD M5 mid and M5 bid/ask
  (`~/intel_study_archives/gold_subhourly_used/XAU_USD_M5_USED.csv`,
  `XAU_USD_M5_BA_USED.csv`). **Q1–Q4.**
  - The bid/ask file has the same 381,285 timestamps as the mid file. No
    spread is zero, negative or unparseable. The mid close equals
    (bid + ask) ÷ 2 within $0.0005 in every row (VERIFIED by the reviewer).
- **2014–2021 is sealed and is never read.**
- **Bar labels:** OANDA labels each bar by its open time. A bar labelled
  12:30 UTC covers 12:30:00–12:34:59. The close of bar −1 is therefore the
  last quote before the release (VERIFIED by the reviewer: every daily
  break runs from a last bar at 16:55 ET to a first bar at 18:00 ET).

### 2.2 Release times
- **2006–2013:** `us_events_2005_2013.csv`, scheduled rows only.
  - NFP and CPI at 8:30 AM ET.
  - FOMC only where `studies/fomc_statement_times_2006_2013.csv` gives a
    sourced time (19 meetings, per GNC-1). The untimed meetings are
    excluded, never given a blanket time.
  - 4 of the 19 times come from a posting time (12:20–12:35 PM ET), so the
    release bar may be up to 2 bars off. They are reported with and
    without those 4.
- **2021–2026:** a new table, `studies/us_events_2021_2026.csv`. It is built
  the way the 2005–2013 table was:
  - each NFP and CPI date comes from the BLS release archive;
  - each FOMC statement date and time comes from the Fed's statement page;
  - every row carries its source;
  - scheduled releases only.

  **Failing check:** inside the USED price span (through 2026-09-09), its
  2026 rows must equal `studies/us_events_2026.csv` exactly (date, event,
  time). Any difference stops the run, and both one-sided differences are
  printed. Rows after the span cannot enter a measurement. The runner lists
  the ones that are in only one file. Rows after the span that are in both
  files agree and are not listed.
  - *Amended 2026-12-08, old → new:* "all 2026 rows" → "2026 rows inside the
    price span". The full comparison failed only on NFP 2026-11-06 and CPI
    2026-11-10. Both are in `us_events_2026.csv` but not yet in the saved BLS
    sources, and both fall after the price data ends.
- **How the 2021–2026 table was built (8 Dec 2026).** It is archived at
  `~/intel_study_archives/us_events_2021_2026/` (raw pages, scripts, NOTES,
  checks, planted errors: 16 of 16 caught).
  - 177 rows: FOMC 45, CPI 66, NFP 66.
  - **Every FOMC date and its 2:00 PM ET time** is read from the Fed's own
    statement page.
  - **CPI and NFP dates** come from the BLS archive index pages saved on
    1 Nov 2026, cross-checked against ALFRED vintage dates.
  - **The 8:30 AM ET time for CPI and NFP is assumed, not read.**
    - bls.gov blocked every request (HTTP 403).
    - Inside 2026 the times agree with the separately sourced
      `us_events_2026.csv`.
    - For 2021–2025 the time is NOT CHECKED against a source. It matches
      long-standing BLS practice (INFERRED).
    - Whether `us_events_2026.csv`'s own times were read from the page is
      also NOT CHECKED.
  - The October 2025 CPI and jobs reports were not published (the
    shutdown), so they are absent.
  - Five jobs reports fell on a day other than Friday; each is listed in the
    archive's checks.
- **Time conversion:** ET → UTC through `zoneinfo` (US Eastern), so
  daylight-saving weeks are handled (tested).
- **Good Friday releases are excluded and listed in both spans.**
  - Gold is shut, or nearly empty, on Good Friday.
  - The STUDY payrolls on Good Friday (2007-04-06, 2010-04-02,
    2012-04-06) have a release bar but 28–42 of 48 window bars missing.
  - The USED ones (2023-04-07, 2026-04-03) have no bar at all.
- **A release whose 5-minute bar is missing** is excluded and counted.

### 2.3 What may be read on 2006–2013, and why
GNC-1 (`gold_news_continuation_spec.md`, DRAFT, not frozen, not run) owns
"does the first 30 minutes' direction after NFP or CPI carry on" on
2006–2013. Anything that reveals that direction, or the size of GNC-1's
stop window, would spend its data before it runs.

- **Bar ranges alone are direction-free.** But Q3's absolute moves at
  several horizons, combined with Q1's per-bar ranges, form a
  variance-ratio test (review H3).
  - Var(0→60) = Var(0→15) + Var(15→60) + 2·Cov.
  - So comparing them reveals the sign of the covariance between the first
    15 minutes and the next 45. That is continuation versus reversal over
    the start of GNC-1's holding period: weak, but it is direction
    information.
  - Q1 and Q3 in ATR over the first 15–30 minutes would also show the size
    of GNC-1's stop window, and so its floor and cap skip rates (GNC-1
    §3.2).
- **Rule:** on STUDY the full step computes **only Q1's range ratios.**
  - These are dimensionless, one per offset.
  - There is no move (signed or absolute), no dollar or ATR figure, and no
    statistic that combines offsets.
  - Q2, Q3 and Q4 run on USED only.
  - The full step (not yet written) will refuse anything else on STUDY,
    and a test with a named mutant will enforce it.
- **Residual, accepted:** the range ratio near bar 0 says something about
  how much the first bars move relative to normal days, but nothing about
  their size in ATR or their direction.
- **Any later GNC-1 change** to its window, floors, caps or exit is
  GNC-2, and must cite GRW-1 as seen.
- **If GNC-1 is frozen first** (sha pinned), a later GRW-2 may add Q3 on
  STUDY.

## 3. Definitions

- **Release bar (bar 0):** the 5-minute bar that opens at the release time.
  Offsets are counted in bars from it: bar −12 opens 60 minutes before.
- **Reference price:** the close of bar −1 (the last quote before the
  release).
- **Horizons, as bar closes:**
  - +5 is bar 0, +15 is bar 2, +60 is bar 11, +120 is bar 23.
  - The 1:00 PM PT close is the close of the bar that opens at 3:55 PM ET.
  - The pre-release move runs from the close of bar −13 to the close of
    bar −1.
  - For USED FOMC (2:00 PM ET) the 1 PM PT close is the same bar as +120.
    FOMC therefore has two distinct Q4 horizons, and both include the
    2:30 PM ET press conference.
- **A missing horizon bar** means that statistic is skipped and counted for
  that release.
- **Bar range:** high − low of the bar (mid prices).
- **Normal-day baseline:**
  - For each release, up to 10 trading days within ±15 trading days
    (nearest first, ties to the earlier day).
  - "Trading days" are the dates holding a bar at the release's ET clock
    time. One fixed set is chosen at that clock time.
  - Then, at each offset, a baseline day missing that bar is skipped for
    that offset. Fewer than 5 baseline days at an offset leaves the offset
    blank for that release.
  - **Excluded from every baseline:**
    - every date in the event tables, scheduled or not, timed or not
      (review M1);
    - early-close weekdays: the last bar before 5 PM ET opens before
      4 PM ET. That is 28 in STUDY and 44 in USED. All 44 in USED are US
      market holidays or holiday eves (OBSERVED in the listed dates).
  - Fewer than 5 baseline days at the release clock makes the release
    unusable.
- **Range ratio** at offset k = the release's bar range at k ÷ the median
  of its baseline bar ranges at k.
  - A zero baseline median leaves that offset blank for that release, and
    it is counted. STUDY has zero-range bars: 7.4% of 2006 afternoon bars
    on non-release days, per the reviewer.
  - The profile is the **median across releases** of the ratio, with the
    25th and 75th percentiles.
- **Noise ceiling (review H2):**
  - Take N pseudo-releases, with N the cell's usable count.
  - They sit at the same ET clock on days in the same span that are
    neither table dates, early closes nor Good Fridays. They have the
    weekday mix of the cell's releases and the same baseline rule.
  - 2,000 draws, seed 20261208.
  - Each draw gives a median-ratio profile. The ceiling is the 95th
    percentile of the profile's maximum over offsets −12 … +35.
- **Elevated offset:** median ratio ≥ 1.5 **and** above the noise ceiling.
- **Window (the one headline per event):** the contiguous run of elevated
  offsets that contains or touches bar 0 (starts at bar +1 or ends at
  bar −1).
  - Elevated offsets outside that run are listed as isolated. They never
    stretch the window.
  - The 1.25 and 2.0 lines are shown as context only.
  - The bootstrap intervals are pointwise, so the window is never read
    from them.
- **Spread** at a bar = ask close − bid close.
  - The profile covers offsets −12 … +12: the median across releases,
    as a ratio to the same baseline days and in dollars.
  - "At the release" means the close of bar −1 and the close of bar 0.
  - Honest limit: this is the spread at the bar's close, a lower bound on
    the widest spread inside the bar.
- **Session ATR** (USED only):
  - the mean true range of the 14 completed sessions before the release's
    session;
  - sessions run 3:00 PM PT to 2:00 PM PT (gold's trading day), and are
    built from the M5 bars;
  - the in-progress session is never used (M42; tested);
  - a release with fewer than 14 completed sessions before it is skipped
    for ATR figures and counted (1 per event, at the start of the span).
  - **ATR is the headline unit.** Gold rose from about $1,800 to over
    $4,000 across 2021–2026 (figures from the GRL-1 review), so dollar
    sizes are dominated by recent years.
- **Direction (Q4), on non-overlapping segments (review H1):**
  - E = close of bar e − reference, with e = 0 (5 min) or e = 2 (15 min).
  - L = close of the horizon bar − close of bar e. Horizons: +60, +120 and
    the 1 PM PT close.
  - Match = sign(E) = sign(L). A zero E or a zero L counts as no match, in
    every control.
  - **Chance is 50%.** Control: L shuffled across the cell's releases,
    10,000 shuffles, seed 20261208.
  - **The overlapping count** (the playbook's measure: sign(E) against
    sign(E + L)) is reported only beside its own null. That null takes
    each release's own E plus another release's L, scaled by the ratio of
    their session ATRs, over 10,000 shuffles.
    - It is never compared with 50%.
    - Under a random walk its chance rate is 0.5 + arcsin(ρ)/π, with
      ρ = √(Var E ÷ Var(E + L)): about 0.6–0.7 here (INFERRED, review H1;
      GNC-1's amendment gives 59–65%).
  - Q4 is reported for 2021–2025 alone beside the full span. The 2026
    releases are where GNC-1's idea came from
    (`gold_2026_release_reactions.py` read about 21 of them).
  - **Q4 cannot be cited for or against GNC-1.**
  - Releases whose horizon spans another table event that day are flagged:
    - CPI 2024-06-12, whose +120 and 1 PM PT horizons span that day's
      FOMC;
    - the STUDY CPI days with an afternoon FOMC, listed in §4.1 (STUDY
      runs no Q4).

## 4. Counts and honesty

- **Each release is one observation.** Releases are days apart, so they are
  non-overlapping by construction. Volatility regimes are handled by the
  local baseline.
- **Any cell under 20 is reported INSUFFICIENT,** with its numbers shown
  but not summarised. STUDY FOMC (19) falls here.
- **Same-day releases:** a release on a day holding another table event is
  counted under its own event and listed. Every table date is kept out of
  every baseline.
- **Uncertainty:** each profile point carries a pointwise bootstrap 90%
  interval across releases (10,000 resamples, seed 20261208).
- **M41 does not apply:** a descriptive spec with no effect estimate and
  no verdict.

### 4.1 Counts (counts-only run rev 1, Tue 8 Dec 2026; bar times only, no price read)

**Run:** `scripts/reality_run.py --no-env --code <worktree> script <worktree>/studies/gold_release_window_study.py counts <STUDY M5> <USED M5>`.
- Exit 0; stderr empty; project files UNCHANGED (verified by hash).
- Output directory: `reality_run_o6kxx4md`.
- 2026 check passed: 22 rows inside the price span. The rows after the
  span, in one file only, are NFP 2026-11-06 and CPI 2026-11-10.

| Span | Event | Releases | Good Friday (excluded) | Release bar | Usable | Usable missing a horizon bar (+5/+15/+60/+120/1 PM) | Usable with a window bar missing | Usable with < 14 ATR sessions | Status |
|---|---|---|---|---|---|---|---|---|---|
| STUDY | NFP | 93 | 3 | 90 | 90 | 0/0/0/0/0 | 4 | n/a | ok |
| STUDY | CPI | 93 | 0 | 93 | 93 | 0/0/0/0/0 | 2 | n/a | ok |
| STUDY | FOMC | 19 | 0 | 19 | 19 | 0/0/0/0/0 | 0 | n/a | **INSUFFICIENT** |
| USED | NFP | 64 | 2 | 62 | 62 | 0/0/0/0/0 | 0 | 1 | ok |
| USED | CPI | 63 | 0 | 63 | 63 | 0/1/0/0/0 | 1 | 1 | ok |
| USED | FOMC | 43 | 0 | 43 | 43 | 0/0/0/0/0 | 0 | 1 | ok |

- The USED CPI missing its +15 bar is 2022-10-13 (bars +1 and +2 are
  missing in both the mid and bid/ask files, per the reviewer).
- **Early-close weekdays kept out of baselines:** 28 in STUDY and 44 in
  USED.
- **Release days holding another table event:**
  - STUDY: 2008-09-16, 2008-12-16, 2009-03-18 and 2009-12-16 (CPI, with
    an untimed FOMC that afternoon), and 2013-10-30 (CPI and timed FOMC);
  - USED: 2024-06-12 (CPI and FOMC).
- **STUDY FOMC times from a posting time:** 4.

**Old → new (rev 0 → rev 1):**
- STUDY NFP usable 93 → 90: the three Good Fridays, now excluded.
- Every other usable count is unchanged.
- Excluding every table date and the early closes from baselines removed
  no release (the reviewer had predicted this for the table dates).
- The same-day list grew from 2 to 6 dates: rev 0 listed only pairs of
  releases it used.

**Tests and mutants.** The counting code has 22 tests (22 passed). 18
named mutants were each caught on a scratch copy (run with
`PYTHONDONTWRITEBYTECODE=1`; the unmutated copy passed 22/22). Six of
them are the ones the reviewer saw survive rev 0's tests:
- the USED span filter removed;
- unscheduled rows kept;
- the ±15-day bound removed;
- the bound off by one;
- the tie-break flipped;
- the post-span list no longer subtracting rows found in both files.

The other twelve:
- the table dates ignored in baselines;
- early closes ignored;
- early closes counted on weekends;
- the table dropping unscheduled rows;
- no Good Friday exclusion;
- the 5-day minimum made strict;
- no event-date exclusion;
- a wrong horizon bar;
- the window one bar short;
- the ATR minimum broken;
- the 2026 check's difference made a set;
- daylight saving ignored.

Three mutants first "failed" only because the edit broke the syntax. They
were rerun as valid code and caught. The window mutant survived until a
window-edge test was added.

**Correction.** Rev 0's "six mutants were caught" had no record in the
validation_log or the archive (review M6). It is replaced by the list
above, which will be logged.

## 5. Output

- One report, `studies/gold_release_window_result.md`, written once.
- **Tables:**
  - Q1 profile per event and span, with the noise ceiling, the null
    maximum and minimum, the window and the isolated offsets;
  - Q2 spread profile (USED);
  - Q3 sizes (USED), in ATR first;
  - Q4 match rates against 50% and the shuffle control. The overlapping
    count goes beside its own null. Each is shown for the full span and
    for 2021–2025.
- **A plain-English paragraph per event**, for example: "on our feed,
  gold's 5-minute range is above normal from X minutes before to Y minutes
  after; the spread is Z times normal at the release. After the first 5
  minutes, the next stretch went the same way in A of B releases (chance:
  half)."
- **What it is for:** the input to a later stand-aside spec (a gold
  RELEASE window), which would be written and reviewed separately. This
  study changes nothing live.

## 6. What it cannot say

- Nothing about trading the reaction: no entries, stops or costs.
- Nothing about surprise against the forecast: we hold no forecast or
  actual values.
- Nothing finer than 5 minutes. The first 90 seconds, where the literature
  puts most of the move, sit inside the release bar.
- **"Normal days" are not quiet days** (review M5).
  - They still carry other 8:30 releases (weekly jobless claims every
    Thursday, PPI, retail sales, GDP).
  - They mix weekdays, while payrolls fall on Fridays.
  - A ratio near 1 at 8:30 therefore means "like an ordinary 8:30", not
    "like nothing happening".
- FOMC's two Q4 horizons both include the press conference. They cannot
  separate the statement from the press conference.
- 2021–2026 is learning data. A pattern there is a hypothesis for a later
  pre-registered test, not evidence.

## 7. Tests

**Written (counts step, 22):**
- time alignment across daylight saving;
- STUDY FOMC uses only timed meetings;
- the nearest-ten baseline;
- days without a bar at the clock;
- missing release bars and thin baselines;
- exactly 5 days is usable;
- same-day listing;
- the 2026 check: a planted difference, rows after the span, and
  duplicate-only differences;
- Good Friday dates and exclusion;
- every table date excluded;
- the STUDY table holds unscheduled and untimed rows;
- early closes kept out, and their rule;
- the USED span and scheduled filter;
- the ±15 bound;
- the tie-break;
- the missing horizon, window and ATR-history counts;
- the window edges at −12 and +35.

**To write with the full step (before the run):**
1. **Ratio arithmetic** on hand-built bars, including a zero baseline
   median (blank and counted).
2. **Positive control (Q1):** on a synthetic series with a planted range
   spike at bars 0 to +2, the window found is exactly 0 to +2. A planted
   stray spike at −11 is listed as isolated and does not stretch it.
3. **Null control (Q1):** the pseudo-release profile, averaged across
   draws, lies within 0.95–1.05 at every offset. The report prints the
   null maximum and minimum.
   - *Old → new:* rev 0's "every offset within 0.9–1.1" fails at about
     probability 1 under a true null at these N (review H2, simulated).
4. **Noise-ceiling calibration:** under the null, an offset passes the
   ceiling in about 5% of draws, matched to each cell's N.
5. **Q4 positive control:** a synthetic random walk with an inflated first
   bar.
   - The overlapping count lands near 0.5 + arcsin(ρ)/π.
   - The segmented count lands near 50%.
   - The overlapping count's own null matches the former.
6. **STUDY guard:** the STUDY output holds only Q1 range ratios. No move,
   dollar or ATR field and no multi-offset statistic. Asking for Q2–Q4 on
   STUDY raises an error. A named mutant (the guard removed) is caught.
7. **ATR (M42):** the in-progress session is excluded; fewer than 14
   sessions means skip-and-count.
8. **Truncation:** no statistic reads a bar after +35, or after the
   3:55 PM ET bar for Q4. A planted peek one bar beyond is caught.
9. **Spec pin and run once:** refuse unfrozen or changed bytes; refuse a
   second run.
10. **Named mutants,** each caught, as in GPF-1/2/3.

## 8. Process

1. Draft → counts-only run → independent review (done, REQUEST CHANGES)
   → rev 1 (this) with counts rerun → owner sign-off.
2. The full step and the tests in §7 are written. Named mutants are run.
3. sha256 pinned in the runner, then one run through
   `scripts/reality_run.py --no-env`.
4. The verbatim output is kept in the result file and the validation_log.
5. The forward check (§10) is frozen with this spec, under the same sha.
   Its looks are entered in the validation_log's PENDING LIVE
   CONFIRMATION section when the spec is frozen.

## 9. Review record

- **Independent review, 8 Dec 2026: REQUEST CHANGES.**
  - **HIGH:**
    - H1: Q4's null was wrong, because the late move contained the
      early one.
    - H2: the null control could not pass, and the window had no noise
      guard.
    - H3: Q3's horizons on STUDY leaked direction information into
      GNC-1's data.
  - **MEDIUM:**
    - M1: baselines excluded only the events used.
    - M2: definitions were not pinned.
    - M3: Good Fridays, missing bars, early closes and zero medians.
    - M4: Q4 included the 2026 releases behind GNC-1.
    - M5: what "normal day" means.
    - M6: weak tests (six mutants survived), and an unrecorded mutant
      claim.
  - **LOW:**
    - wording;
    - the `check_2026` docstring and its set difference;
    - the 2021–2025 times;
    - the same-day list;
    - the POSTED_TIME rows;
    - dollars vs ATR;
    - M41;
    - tense;
    - zero moves.
  - Every finding is addressed above.
- **Rev 0 → rev 1** (old → new):
  - **Q3:**
    - STUDY and USED → USED only.
    - Dollars and daily ATR → session ATR first (M42), then dollars.
  - **Q4:**
    - The overlapping match against 50% and a sign shuffle → segmented
      match against 50% and an L shuffle.
    - The overlapping count is kept only beside its own null.
    - Reported for 2021–2025 alone as well.
  - **Window:**
    - The first and last offsets ≥ 1.5 → the contiguous run around bar 0
      that also passes a noise ceiling.
    - Isolated offsets are listed.
  - **Null control:** 0.9–1.1 at every offset → the averaged profile
    within 0.95–1.05.
  - **Baselines:**
    - The events used → every table date, plus early closes.
    - The fixed-set-then-skip rule is stated.
  - **Exclusions:** Good Friday releases are excluded in both spans;
    missing horizon bars are skip-and-count; a zero median leaves the
    offset blank.
  - **Definitions pinned:**
    - the reference price;
    - the horizons as bar closes;
    - Q1 offsets −12 … +35;
    - Q2 offsets −12 … +12;
    - the 1 PM PT bar and the FOMC press-conference note.
  - Counts rerun (§4.1).
- **Rev 1 → rev 2** (owner, 8 Dec 2026: "write the forward check into both
  specs"): §10 added; §8 step 5 added. Nothing else changed.

## 10. Forward check (added rev 2, owner 2026-12-08)

**Why.** 2021–2026 has been looked at many times, so whatever this study
finds there is a hypothesis. The forward span is the only recent data
nobody has seen. Checking the USED findings on it, with nothing chosen
after the USED run, is the cheapest honest confirmation available.
- The sealed exam (2014-01-02 → 2021-04-22) stays sealed. This
  descriptive study does not qualify to open it (`data_map_spec.md`
  §11.6).
- The forward check does not use the live shadow ledger. It reads its own
  candles.

### 10.1 Data
- **Span:** FORWARD, from the first FORWARD session, 2026-09-11 (bars from
  2026-09-10 22:00 UTC, 6:00 PM ET), to the last complete session before
  the fetch.
  - The 2026-09-10 boundary session belongs to no span
    (`data_map_spec.md` §11.6 rule 5). It is refused.
  - So is anything before it.
- **Candles:** XAU_USD M5 mid and M5 bid/ask.
  - A new fetch script, modelled on `studies/gold_subhourly_used_data.py`
    with its start pinned to the FORWARD start. It needs OANDA
    credentials, so it is not a `--no-env` run.
  - Files go outside the repo
    (`~/intel_study_archives/gold_subhourly_forward/`) with
    `data_hashes.json`.
  - They are verified the way the USED files were: sub-bars aggregated to
    the hour and compared with a separately fetched forward H1 file, with
    at least 99% of hours within $0.05.
  - **No forward gold candle exists in the repo's archives today** (the
    USED files end at 2026-09-09 21:00 UTC).
- **Releases:** the 2021–2026 table extended by the same method (BLS and
  Fed sources, every row sourced, scheduled only). Where it overlaps
  `us_events_2026.csv` it must match, or the check stops.

### 10.2 What is checked (fixed now; filled in mechanically from the USED result)
The frozen code runs unchanged on the forward data, per event, with the
same baselines, exclusions, noise ceiling (drawn from forward non-release
days, N = the forward usable count) and window rule.

- **Window holds** (the one pass/fail line per event). Let [a, b] be the
  USED window. Both of these must be true:
  - **Still elevated:** the forward median range ratio, pooled over
    offsets a … b, is at least 1.5.
  - **Not too short:** none of the 3 offsets just before a or just after b
    is elevated on forward data (≥ 1.5 and above the forward noise
    ceiling).
  - If USED found no window for an event, the forward check for it is
    "no window expected". It holds if forward also finds none.
- **Printed beside it, with no pass/fail:**
  - the forward spread ratio at bar −1 and bar 0, against the USED
    interval;
  - the forward Q3 sizes in session ATR, against USED;
  - the forward Q4 segmented match rate with its shuffle control.
    Q4 still cannot be cited for or against GNC-1.

### 10.3 When (one look per cell)
- **Counts-only progress reports** may run at any time. They read bar
  times and release dates only, never a price.
- **Each cell is looked at once,** the first time it reaches 20 usable
  forward releases:
  - **8:30 AM ET pooled** (NFP and CPI together, the same clock time).
    This is the first look: about 2 releases a month, so about 10 months
    from 11 Sep 2026, around July 2027 (INFERRED from the release
    calendar).
  - **NFP** and **CPI** separately: about 20 months, around May 2028
    (INFERRED).
  - **FOMC:** about 8 meetings a year, so about 2.5 years, around early
    2029 (INFERRED).
- **A cell's window that does not hold** is reported as such. The USED
  window is then not carried into any rule without a new spec.
- **No second look.** The result is final for that cell.

### 10.4 What a forward result means
- **Window holds:** the window may be used to write the later stand-aside
  spec (a gold RELEASE window). That spec is reviewed separately. This is
  description confirmed on unseen data, not a VALIDATED trading claim.
- **Window does not hold:** recorded as a negative result in the
  validation_log. Any stand-aside spec must then use a window drawn from
  all the data, stated as unconfirmed.
- **Forward bars are research only,** labelled FORWARD. The live path never
  reads them.

### 10.5 Tests (written with the full step)
1. The forward loader refuses any bar before 2026-09-10 22:00 UTC,
   including the boundary session.
2. The "window holds" rule, on hand-built profiles:
   - holds;
   - fails as no longer elevated;
   - fails as too short;
   - USED had no window, and forward finds none (holds) or finds one
     (fails).
3. The one-look rule: a second forward run for the same cell refuses.
4. The progress report reads no price (a planted price read is caught).
5. Named mutants for each rule, each caught.


## 11. Implementation decisions (recorded 9 Dec 2026, before the sha pin)

The owner approved rev 2 on 8 Dec 2026 ("yes approve both specs, go with
your 2006–2013 choice"). The §2.3 rule therefore stands: on 2006–2013, Q1
range ratios only. These decisions were made while writing the full step.
They fill gaps the text left open, and they are pinned with it. No price
around a release had been computed when they were made.

**Rules**
- **Window when bar 0 itself is not elevated:** if one run ends at −1 or
  one starts at +1, the window is their union, reported "with a gap at
  bar 0".
- **A pooled 8:30 AM ET cell on 2021–2026** (NFP and CPI together), Q1
  only. It is the forward reference for §10.3's first look, which needs a
  USED window.
- **Pseudo-releases (noise ceiling):**
  - Each release gets a pool of days at its own ET clock and weekday.
  - Pool days are not table dates, early closes or Good Fridays, and each
    has at least 5 baseline days.
  - Each pool day's ratio profile is computed once.
  - Within a draw, days are drawn without replacement from each pool, or
    with replacement if the pool is smaller than needed.
- **Q2:** the dollar median uses every release with a spread at that
  offset. The ratio needs at least 5 baseline spreads.
- **Q3:** each interval comes from 10,000 bootstrap resamples of the
  median.
- **Q4 report:**
  - The segmented match against the L-shuffle mean and its 5th–95th
    percentiles.
  - The overlapping count against its own null's mean and its 5th–95th
    percentiles.
  - That null uses only releases with a session ATR.
- **Loaders:**
  - 2006–2013 bars must fall between 2005-01-01 and 2013-12-31.
  - 2021–2026 bars must fall after 2021-04-26 and by 2026-09-10.
  - Both refuse the sealed block.
- **Forward:**
  - Exactly the first 20 usable releases of the cell.
  - Release times at or after 2026-09-10 22:00 UTC.
  - "Pooled over a … b" means the median across releases of each
    release's mean ratio over offsets a … b, skipping blank offsets.
  - The USED result prints one `FORWARD WINDOW` line per cell, and the
    forward mode reads it.

**Tests, old → new (§7)**
- **§7.3 (null control):**
  - Old: "the pseudo-release profile, averaged across draws, lies within
    0.95–1.05 at every offset".
  - New: that band is checked on synthetic data with low-dispersion
    ranges. The synthetic null must also find a window or an elevated
    offset in at most 2 of 20 seeds.
  - On real data the report prints the averaged profile's minimum and
    maximum, but this is not a pass/fail line.
  - Reason: a finite pool of comparison days has sampling noise of its
    own. A synthetic smoke run with a pool of about 70 days gave 0.81–1.24,
    and with high-dispersion ranges even 1,300 days gave 0.94–1.07.
- **Synthetic test data** carry a 4:55 PM ET bar on every day. Without it
  the early-close rule removes every baseline day, which is that rule
  working as designed.
- **§7.5 (Q4 positive control):**
  - 500 releases.
  - The segmented match must land within 0.07 of 50%, and the L shuffle
    within 0.05 of 50%.
  - The overlapping count must land within 0.07 of 0.5 + arcsin(ρ)/π
    (about 0.73), and its own null within 0.05 of it.
- **Added tests:**
  - the window rule's cases;
  - the sealed block refused by both loaders;
  - the forward release table starting after the boundary session;
  - the progress mode reading no price.
  - the 1.5 line and the noise ceiling, each at its exact edge;
  - the ratio using the baseline median, not the mean;
  - the Q4 shuffle breaking a planted continuation;
  - zero moves never matching;
  - the pool holding only the same weekday, with no table days or early
    closes;
  - "window holds" needing 1.5, not 1.25;
  - the forward start, pinned as a literal date.
- **Full-step mutants (9 Dec 2026):** 28 named mutants were run on
  scratch copies, with `PYTHONDONTWRITEBYTECODE=1`.
  - 19 were caught at first. Nine survived:
    - the 1.5 line made strict;
    - the noise ceiling removed;
    - the baseline mean used for its median;
    - the shuffle permuting E with L;
    - zero moves counted as matches;
    - the pool ignoring the weekday;
    - the pool admitting table days;
    - the "holds" bar lowered to 1.25;
    - the forward start moved an hour earlier.
  - All nine now have tests, and all 28 are caught. The unmutated copy
    passes 44 of 44.
