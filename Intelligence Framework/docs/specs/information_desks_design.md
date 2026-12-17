# The information desks: design

**Date:** 2026-12-12. **Status:** APPROVED by the owner 2026-12-14 ("yes, approved, go ahead"), all nine calls in §10 as written. Build plan: `docs/specs/information_desks_plan.md`.
**Branch:** `feat/information-desks` (worktree `/Users/quis/wt-information-desks`).
**Baseline:** `main` at `421f8e5`, full suite 1,045 passed (observed 2026-12-11, in the session that merged it).

This is the second of the owner's four projects: (1) clean up the files, done;
(2) the information desks, this document; (3) the decision record and its
grading; (4) the combined read in the briefing.

---

## 1. Why

The owner wants one place where every source of gold information does its own
job and reports back, so that a call can be backed up, and so that over time
the framework learns which information is right more often than chance.

**Today** four jobs run (calendar, release numbers, the morning briefing, the
heartbeat) and each reports alone. Most of what is widely said to move gold is
not collected: real interest rates, the dollar, futures positioning
(`docs/capability_inventory.md`, "What moves gold": MISSING or PARTIAL).
The briefing ends "No direction is recommended."

**Owner ruling, 2026-12-11 ("C, go ahead"):** each desk gives its own lean by
a rule written down in advance, and the owner writes the final call. Everything
is graded, so we learn which desks help and whether the owner's call adds to
theirs.

This project builds the desks and their daily report. It does **not** grade
anything and does not combine the leans; those are projects 3 and 4.

## 2. Goals, non-goals, anti-goals

**Goals**
1. Six desks, each with one job, each writing one row per run in one fixed
   format to one append-only ledger.
2. Four of the six give a **lean**: up, down or no view, from a frozen rule.
   Two give facts only.
3. Every row can be graded later without guessing: it carries the time, the
   rule's id, the data's date, and gold's price when the report was written.
4. A plain-English page of the day's reports the owner can read.
5. A failed or stale source is never shown as "no view" (AGENTS rule 9).
6. The desks run once every weekday morning gold is open, before the briefing
   when the Mac is awake, by a scheduled job.

**Non-goals** (later projects, or out of scope)
- Grading the leans, hit rates, any "which desk is right" table (project 3).
- A combined lean, or any change to the briefing (project 4; `gold_briefing.py`
  is protected and is not touched here).
- A notification. The desks send nothing to the owner's phone.
- The harder desks: headlines, Fed expectations from futures prices,
  central-bank and fund buying. Each is its own later step (§9).
- Testing the lean rules on history. That would be a pre-registered study of
  its own (§9).

**Anti-goals** (these would make the project a failure even if it runs)
- A lean rule chosen or tuned by looking at how gold moved. The rules in §5
  are written before any outcome is looked at, and are frozen.
- A report that reads as a trade recommendation. A lean is one desk's rule
  output, an INFORMED PRIOR that nothing has validated.
- A desk that fails quietly and logs "no view".
- Any read of gold's sealed 2014-01-01 → 2021-04-26 span. Desks request recent
  data only (§6).

## 3. Approaches considered

1. **Plain-code desks, a few at a time (chosen).** Each desk is a small tested
   module. Dependable free sources first; harder desks later. Slower to full
   coverage, but every desk is tested and gradeable from its first day.
2. **All desks in one build.** Full coverage sooner, but central-bank buying
   and Fed expectations have no clean free feed; the build would stall on
   them and the review would be too large to do well.
3. **Desks as Claude agents searching the web each morning.** Quick, but the
   output is not repeatable or testable, and a lean that cannot be reproduced
   cannot be graded fairly. Suits the headlines desk only, later.

The owner said "go ahead" on the how; approach 1 is the builder's pick.

## 4. The six desks

| Desk | Job | Source (checked 2026-12-12) | Lean? |
|---|---|---|---|
| Rates | The US 10-year real interest rate and its 5-day change; the 2-year rate as a fact | US Treasury daily rate tables (public CSV, no key; answered: 10-year real 2.79% on 11 Dec) | Yes |
| Dollar | The dollar's 5-day change against three currencies | OANDA daily candles for USD/JPY, EUR/USD, AUD/USD (the three pairs R61 used; the measure here is different, §5) | Yes |
| Positioning | Futures traders' net position in gold and its weekly change | CFTC Disaggregated report (weekly until 11 Dec 2026, twice a week from 16 Dec 2026), **futures only** (public dataset `72hh-3qpy`, contract code `088691`, COMEX gold; no key; answered: report of 8 Dec) | Yes |
| Chart | Gold's 13-week direction | OANDA daily gold candles | Yes |
| News | The latest US release figures and their surprise against forecast; releases due before the next briefing | `release_actuals_log.csv` and `calendar.csv`, read only | No: facts only |
| Evidence | Which tested facts apply right now | The fixed list in §4.1, the clock, `calendar.csv` and OANDA daily gold candles | No: facts only |

**Why News gives no lean:** R57 found no direction carry-on after releases,
and a month has only a handful of releases, so a rule could not be graded in
any useful time. **Why Evidence gives no lean:** it reports what was measured
(for example, stand aside around a release; gold's 4–8 AM PT hours carry most
of the range; the volatility third), none of which is a direction.

### 4.1 What the Evidence desk reports

Two facts that depend on the moment, then standing reminders. Each names its
finding number. The builder copies the measured figures from
`foundation/research_findings.md` and a test pins each line to its finding's
row, so the desk cannot say more than the record does.

| Fact | Shown when |
|---|---|
| A high-impact US release is due: the measured stand-aside window around it (R57) | `calendar.csv` has a covered release within the next 24 hours; otherwise "none due in the next 24 hours", or "calendar not readable" |
| Which volatility third gold is in, by R50's cut points | always (from daily candles; `NO DATA` if they cannot be read) |
| Standing reminders, one line each: the 4–8 AM PT hours carry most of the range and a trade on them was refuted (R49); pullbacks do not hold at Fibonacci levels more than beside them (R58); no entry signal beat a resting order (R53–R55); round numbers are no barrier (R56) | always |

**The dollar and "gold only".** The owner ruled the repo gold only
(2026-12-10) and then accepted a three-pair dollar measure for R61. This
design follows that precedent: the three pairs are read only as a measure of
the dollar, and nothing here treats a currency as something to trade.

**FRED is not used.** Its public file timed out on every attempt on
2026-12-12. The Treasury tables are the original source of the same figures.

## 5. The lean rules (frozen)

Each rule has an id. **A rule is never edited.** Any change is a new id
(`RATES_v2`) whose rows are graded separately (AGENTS "Frozen candidate
specs"). Thresholds are round numbers chosen before looking at any outcome;
they are INFORMED PRIORS, and may well be wrong. That is what grading is for.

| Id | Up | Down | No view |
|---|---|---|---|
| `RATES_v1` | 10-year real rate is 0.05 points or more **below** its value 5 published days earlier | 0.05 or more **above** | otherwise |
| `DOLLAR_v1` | The basket is 0.5% or more **lower** than 5 daily closes earlier | 0.5% or more **higher** | otherwise |
| `POSITIONING_v1` | Managed-money net long (long minus short), as a share of open interest, rose 1.0 point or more from the report about a week earlier | fell 1.0 point or more | otherwise |
| `CHART_v1` | Gold's last completed daily close is above its close 65 daily bars earlier | below | exactly equal |

Details the rules depend on:
- **Rounding (added 2026-12-16, before any row was written; from the build
  plan's detail 1, which the owner approved that day).** Each of the first
  three rules compares the figure as it is read: the change rounded to 2
  decimal places, then compared with the threshold. So a dollar basket of
  +0.4967% reads 0.50% and leans down, and a positioning change of 0.996
  points reads 1.00 and leans up. Pinned by test.
- **Basket:** the equal-weight average of three percentage changes, each
  signed so that a stronger dollar is positive: USD/JPY as is, EUR/USD and
  AUD/USD inverted.
- **Completed bars only.** A forming candle is never used (the existing rule
  in `oanda_feed`).
- **CHART_v1** is R61's "big trend" definition (close minus close 13 weeks,
  65 daily bars, earlier).
- **DOLLAR_v1** uses R61's three pairs and signs, but not its measure (R61
  used one bar's move in average-range units).
- **RATES_v1, missing values.** "Published days" are rows that carry a
  10-year real rate. A row without one ("N/A", empty) is skipped, at the
  newest end and at the look-back end alike. If the current-year table holds
  fewer than six such rows (early January), the previous year's table is
  fetched too. If there are still fewer than six, the status is `NO DATA`
  with a note saying history is short.
- **POSITIONING_v1** uses the newest report of the dataset named in §4 and
  the earlier report closest to seven days before it.
  **Amended 2026-12-16, before the first row was written** (owner: "yes, fix
  it tonight, go ahead"). The rule as approved compared "the newest two
  reports", which were always a week apart. On 16 Dec 2026 the CFTC began
  publishing twice a week (Monday's positions on Wednesday, Wednesday's on
  Friday; the table's row for Mon 14 Dec was added at 12:30 PM PT that day).
  The newest two reports would then be two or five days apart, and the rule
  would no longer measure a week. So: of the reports older than the newest,
  the one whose date is closest to seven days earlier is used; on a tie, the
  later one. It must be 5 to 9 days earlier. If none is, the status is
  `NO DATA`. The threshold, the direction and the rule id are unchanged,
  because no row had been logged under the old wording. The request asks for
  the last six reports, not two.
- **Direction of each rule** follows the widely reported relationships (real
  rates and the dollar move against gold; traders adding to longs go with
  it). None is tested here. R61 found the dollar and the trend did not change
  whether breakouts hold; that is a different question from next-day direction.

**What a lean claims (builder's call, see §10):** gold's direction from the
report's recorded price to the price at the next weekday's desk run. One
trading day, so the outcomes never overlap. Project 3 does the grading; this
design only makes sure each row carries what grading needs.

**Honest sample sizes.** About 250 leans a year per desk, fewer for desks that
often say "no view". Telling a 60% hit rate from a coin flip takes about 200
graded leans; 55% takes about 780. Twenty leans show nothing. The positioning
desk's data changes once a week, so its daily leans repeat; project 3 must
count it by week, not by day.

## 6. How it is built

**Where it lives.** A new top-level folder `desks/`, next to the live modules:

```
desks/
  __init__.py
  report.py          the row format, the statuses, the ledger writer, the page
  rates.py  dollar.py  positioning.py  chart.py  news.py  evidence.py
  sources.py         the three fetchers (Treasury, CFTC, OANDA through oanda_feed)
scripts/run_desks.py           runs every desk once, writes the rows and the page
scripts/scheduled_desks.sh     launchd wrapper (bash 3.2)
scripts/launchd/com.quis.intelligence.desks.plist
```

`desks/` is live-path code once scheduled. It never imports from `studies/`
(AGENTS free-zone rule), so the 13-week rule and the basket are written here,
small and tested, not borrowed from a study. It may import `oanda_feed`,
`market_basics`, `ledger_io` and `display_time`, and changes none of them.

**Each desk is a pure function.** `report(data, now) -> DeskReport`: given
already-fetched data and the time, it returns the row. Fetching is separate
(`sources.py`), so every rule is tested with hand-made data and no network.

**The row** (one per desk per run), written to `desk_reports.csv` through
`ledger_io.append_row`:

| Column | Meaning |
|---|---|
| `run_time_utc` | When the run started (the same for all six rows of a run) |
| `desk` | rates, dollar, positioning, chart, news, evidence |
| `rule_id` | `RATES_v1` …; `NEWS_FACTS_v1`, `EVIDENCE_FACTS_v1` for the two without a lean |
| `status` | `OK`, `STALE`, `NO DATA` |
| `lean` | `up`, `down`, `no view`; empty for the two fact desks and whenever status is not `OK` |
| `facts` | One plain-English sentence with the numbers |
| `reason` | One plain-English sentence: why the rule gave this lean |
| `data_as_of` | The date of the newest figure used |
| `source` | Where the figure came from |
| `gold_price` | Gold's last completed 15-minute close at run time (the same on all six rows); empty if it could not be read |
| `note` | The error text when status is `NO DATA` |

**Statuses.** `NO DATA`: the source failed or the reply could not be read.
`STALE`: the newest figure is older than the desk's limit (rates: 4 calendar
days; positioning: 10; dollar and chart: 4). `OK` otherwise. A lean is given
only on `OK`. "No view" therefore always means "the rule looked and found
nothing", never "the desk could not look".

**One desk failing never stops the others.** The runner catches each desk's
errors, writes that desk's `NO DATA` row, and goes on. The Treasury and CFTC
fetches have a 20-second timeout and no retry. OANDA reads go through
`oanda_feed` unchanged, with its own timeout, retries and breaker; it returns
nothing instead of raising, and the desk turns that into `NO DATA` with
`oanda_feed`'s last error as the note.

**Dates and staleness.** `data_as_of` for a daily candle is the PT date it
closed, not the date it opened. A figure is `STALE` when it is strictly more
than the limit old, so an ordinary Monday, and a Monday after a Friday
closure, are both `OK`.

**One run a day.** The ledger holds at most one set of six rows per PT
weekday. A second run the same day (by hand, or after a wake) prints the page
and writes nothing. On a weekday when gold is closed the job writes nothing,
as the briefing does.

**The page.** It shows plain names, never a rule id or an instrument code
(both would break the plain-English floor). `scripts/run_desks.py` also writes `logs/desks/latest.txt` and
prints it: one short block per desk (the facts, the lean, the reason), with
12-hour PT times, and a closing line that the leans were tested, did not predict
gold's next move (R62, 2026-12-16; it said "untested" until then) and are not a recommendation. It is held to the banned-token plain-English floor
(`tests/_plain_english.py`) by test. A `NO DATA` or `STALE` desk says so in
words.

**The ledger.** `desk_reports.csv` is evidence: gitignored, append-only
through `ledger_io`, never edited by hand, added to
`scripts/backup_ledgers.py` and to AGENTS.md's list of ledgers. It is written
by relative path, like `release_actuals_log.csv`, so the tests' existing
isolation covers it and `conftest.py` is not edited.

**Sealed data.** Every request asks only for recent data: Treasury's
current-year table, the CFTC's last six reports, and OANDA candles counted
back from now (at most 80 daily bars). No request can reach 2014–2021.

**Privacy.** Requests carry a generic client name and nothing about the owner.
OANDA credentials come from `.env` as for the other jobs.

**Schedule.** A fifth launchd job built the way the briefing's is
(`scripts/scheduled_briefing.sh`, `scripts/briefing_catchup.py`): it starts
every 5 minutes, decides in PT whether today's run is still owed, waits for
the network after a wake, and runs once. It is due from 3:35 AM PT, ten
minutes before the briefing, and catches up over the same hours the briefing
does. A late run is honest: the row records its own time and price.

The wrapper follows `scripts/scheduled_release_actuals.sh` for the branch
guard, so the desks never add a second LIVE BRANCH notification on a morning
the briefing already sent one. Off `main`, the desks do not run.

**Health.** `scripts/artifact_freshness.py` gets a cadence for
`desk_reports.csv` (rule 8: it now has a live writer). Because a file of
`NO DATA` rows is still a fresh file, the Sunday heartbeat also counts, for
the past week, the weekdays with no run and the rows that were `NO DATA` or
`STALE`, per desk, and reads NEEDS ATTENTION when any desk failed on two or
more days. AGENTS.md's "Live entry points" gains the job.

## 7. Testing

- **Each rule:** up, down, no view, and the exact boundary (0.05, 0.5%, 1.0
  point) with hand-made data. Mutation checks on each threshold and each sign.
- **Each status:** a failing fetch gives `NO DATA` with no lean; old data
  gives `STALE` with no lean; neither can produce "no view".
- **The runner:** one desk raising still yields six rows; the ledger is
  written only through `ledger_io`; nothing in the project changes in a test.
- **The page:** banned-token floor; times in 12-hour PT; a failed desk reads
  as failed.
- **Parsers:** each source's parser is pinned on a saved real reply (fetched
  2026-12-12, stored under `tests/fixtures/desks/`), including a reply with a
  missing value ("N/A", an empty cell).
- **No network in unit tests;** one integration test per source, marked.
- **Gate 2:** `scripts/reality_run.py script scripts/run_desks.py` from the
  branch against the real sources: six rows, real figures, project unchanged
  by hash. The report shows the page it produced.
- **Gate 3 (pending live confirmation):** the first scheduled run writes six
  rows before the briefing; logged in `validation_log.md` when it happens.

## 8. Rules of the house this touches

- Spec first: this document and its plan are committed before any code.
- `desks/` is new live-path code. It is not in the PROTECTED list today; the
  design proposes adding `desks/` and `scripts/run_desks.py` to it **after**
  merge, so later changes need review. Owner to confirm (§10).
- No protected file is edited. These are: `scripts/artifact_freshness.py`,
  `scripts/backup_ledgers.py`, `scripts/weekly_heartbeat.sh`,
  `scripts/launchd/install.sh` and `uninstall.sh`, `scripts/README.md`,
  `.gitignore`, AGENTS.md, README.md, `docs/capability_inventory.md`, and
  three tests that pin lists this adds to (`tests/test_safe_writes.py`'s
  backup list, `tests/test_ledger_headers.py`'s ledger list, and, if §10.6 is
  confirmed, `tests/test_live_path_connections.py`, which today reads the
  protected block as root-level files only and must learn the folder).
- A `validation_log.md` entry records the build, with a dated test count.

## 9. Later steps (not in this build)

- **Headlines desk:** a Claude agent searching the web; every line labelled
  "reported, not verified"; facts only.
- **Fed-expectations desk:** needs a source for the futures-implied path.
- **Buying desk:** central-bank and fund holdings; monthly, slow.
- **History check of the four rules** on 2006–2013: a pre-registered study,
  which could say in days what forward grading says in a year. The rules are
  frozen now, before any such look, so that study would be a fair test.

## 10. Calls the builder made that the owner may want to change

1. **Horizon: one trading day** (report to next report). It is the only
   horizon that can be graded in useful time; a one-week horizon gives about
   50 outcomes a year. The cost: rates and positioning are slow drivers and
   may show little in one day.
2. **The four thresholds** (0.05 points, 0.5%, 1.0 point, 65 bars) and the
   5-day look-back. Round priors, not tested.
3. **Positioning leans "with" the traders** (longs rising = up). The opposite
   reading (crowded longs = down) is as common. One had to be picked; the
   grading will show if it is backwards.
4. **News and Evidence give no lean.**
5. **Scheduled like the briefing, due from 3:35 AM PT**, one run a day, with
   no notification. A failing desk shows on the page and in Sunday's
   heartbeat, not on the phone.
6. **`desks/` becomes protected after merge.**
8. **What the Evidence desk shows** (§4.1): two facts tied to the moment and
   four standing reminders.
9. **Positioning uses the futures-only report.** The combined
   futures-and-options version gives different figures; one had to be frozen.
7. **The 2-year rate is reported as a fact** in the rates desk, standing in
   for Fed expectations until that desk exists.

## 11. Left to the builder

Function and file layout inside `desks/`; the exact wording of each facts and
reason sentence (within the plain-English floor); the fixture format; the
order of tasks in the plan.
