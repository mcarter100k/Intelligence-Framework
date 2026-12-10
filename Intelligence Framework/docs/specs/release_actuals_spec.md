# Release actuals: fetch the real numbers right after each US release, retrying until they arrive (RAF-1)

**Status:** DRAFT rev 0. Nothing is built. This needs owner decisions (§8)
and team review before any build, because it adds a scheduled job that runs
alongside the live jobs and can notify the owner (AGENTS.md: "protected-path
specs become repo artifacts before building"; rule 12).

**Owner request (Thu 10 Dec 2026, after the 5:30 AM PT CPI):** "this system
should be designed to check the actual news numbers immediately after, until
its get the numbers. in this case the actual CPI numbers".

## 1. The gap (observed Thu 10 Dec 2026)

- **The `actual` column of `calendar.csv` has always been blank.**
  `calendar_fetch.py` says so in its docstring: the ForexFactory feed has no
  actual field. That file is the only source of event data.
- **So the system knew a release was due and what was forecast, but never
  learned what came out.** After CPI the owner asked for the analysis. The
  answer had to say "the actual CPI figures were not checked", and fetching
  them took a manual step.
- **Forecasts are lost too.** The feed only covers the current week. Once
  the week rolls over, the forecast a release was measured against is gone.
  The repo has no saved history of forecast against actual, so a later study
  of whether surprises move gold cannot be run on our own data.

## 2. What was fetched by hand, to prove the sources (Thu 10 Dec 2026, about 8:00 AM PT)

| Source | How | Result |
|---|---|---|
| BLS public API v2, no key | POST `api.bls.gov/publicAPI/v2/timeseries/data/` with CUSR0000SA0, CUUR0000SA0, CUSR0000SA0L1E, CUUR0000SA0L1E | REQUEST_SUCCEEDED; November marked `latest`. Computed CPI m/m −0.1%, y/y 3.7%, core m/m 0.2%, y/y 2.9%: all equal to forecast. The same arithmetic reproduced the calendar's "previous" (0.4%, 0.3%). |
| Federal Reserve monetary press feed | GET `federalreserve.gov/feeds/press_monetary.xml`, then the statement page | Item "Federal Reserve issues FOMC statement", 9 Dec 2026 19:00 GMT; "raise the target range ... to 4 to 4-1/4 percent", 12–0 |
| FRED CSV (DFEDTARU) | GET `fred.stlouisfed.org/graph/fredgraph.csv` | **Timed out twice** (HTTP 000). Not proposed as a primary source |

## 3. What it does (plain English)

- Every scheduled minute, a small job asks one question: **is there a
  covered US release in the last 6 hours whose actual figures we don't have
  yet?** If not, it exits at once.
- If yes, it asks the official source.
  - It **accepts the numbers only if they are for the new period.** For
    CPI released in December, that means November.
  - Last month's numbers sitting in the source are "not out yet", never
    "the actual" (rule 9: a stale value is not data).
- It **keeps retrying until the numbers arrive.** The schedule is set out
  in §5. Each attempt's outcome is logged:
  - WAITING: the source answered, but the new period isn't there yet;
  - SOURCE ERROR: no answer, or an unreadable one;
  - GOT IT.
- When it gets them:
  - it appends one row per figure to a new ledger, through `ledger_io`;
  - it sends **one** notification, in plain words, for example: "US CPI
    (November): in line. Core 0.2% a month, forecast 0.2%. Headline −0.1%,
    forecast −0.1%."
- **If 6 hours pass with nothing,** it logs and sends one loud "ACTUALS NOT
  FOUND". It never stays silent.

## 4. Covered releases, v1 (the R57 set: the US releases this framework has measured on gold)

| Release | Source | Figures (rounded to the published 0.1) |
|---|---|---|
| CPI | BLS API: CUSR0000SA0, CUUR0000SA0, CUSR0000SA0L1E, CUUR0000SA0L1E | headline and core, month-on-month (seasonally adjusted) and year-on-year (not adjusted), from the published indexes |
| Jobs report (NFP) | BLS API: CES0000000001 (payrolls), LNS14000000 (unemployment rate), CES0500000003 (average hourly earnings) | payroll change in thousands; unemployment rate; earnings month-on-month |
| FOMC rate decision | Fed monetary press feed, then the statement page | target range, the vote, and whether it was a hike, hold or cut |

- **Any other high-impact event** (GDP, retail sales, PCE, jobless claims,
  ISM, and GBP/AUD/JPY events) is logged as **"actual: not covered"**,
  never left blank. Adding one is a later spec.
- **Matching events to figures:** calendar rows match by event name to a
  fixed table: "CPI m/m", "Core CPI m/m", "CPI y/y", "Core CPI y/y",
  "Non-Farm Employment Change", "Unemployment Rate", "Average Hourly
  Earnings m/m" and "Federal Funds Rate". A calendar name outside the table
  is "not covered".
- **NFP wording to check:** NFP is not in this week's calendar.csv. The exact
  names are to be confirmed on the next NFP week before freeze.

## 5. Retry schedule and request budget

- **When the job runs:** launchd every 60 seconds (`StartInterval` 60). When
  nothing is due, it reads one CSV and exits.
- **Attempts after the release time T:** T + 0:30, 1:00, 2:00, 3:00, 5:00,
  10:00, 15:00, 30:00 and 60:00, then hourly to T + 6 h. That is 14
  attempts at most per release.
- **BLS budget:** the published limit for unregistered use is a small
  number of requests per day; the exact figure is to be confirmed before
  freeze. One request carries all of a release's series, so 14 attempts is
  14 requests. A free registered key (in `.env`) raises the limit. That is
  decision **D2**.
- **The Mac must be awake.** launchd does not run while the machine sleeps.
  An attempt missed during sleep runs at the next wake, if it is still
  within T + 6 h. This is a known limit, not a failure.

## 6. Where results go

- **A new append-only ledger, `release_actuals_log.csv`,** written only
  through `ledger_io`. Columns:
  - `fetched_at_utc`, `release_time_utc`, `event`, `period`;
  - `actual`, `forecast`, `previous` (the forecast and previous are copied
    from calendar.csv at fetch time, so they survive the week rolling over);
  - `surprise` (actual − forecast, when both are numbers), `source`,
    `raw_values`, `attempt`, `latency_s`.
  - It goes into `backup_ledgers.py` and the ledger header test.
- **calendar.csv is not touched.** `calendar_fetch.py` stays its only
  writer, and the brief's news gate reads it unchanged.
- **The gold forward-call log** (`markups/gold_forward_calls.md`) cites
  the ledger row instead of a hand fetch.

## 7. Tests (Two-Gate standard)

**Gate 1 (controlled inputs):**
- **Stale data is refused.** Last month's period is logged WAITING, never
  accepted.
- **Rounding** reproduces the published 0.1 from the index values. The
  Thu 10 Dec 2026 values are a pinned case: −0.083 → −0.1, 3.677 → 3.7,
  0.245 → 0.2, 2.888 → 2.9.
- **Error handling:** a source error, an HTTP 200 with an error body, and an
  unparseable page are each logged and retried. None is ever written as an
  actual.
- **The schedule** follows §5, and the job stops at T + 6 h with ACTUALS NOT
  FOUND.
- **Duplicates:** a second GOT IT for the same release writes nothing.
- **Notifications (rule 12):** exactly one per release; none when nothing
  is due; none while waiting; the not-found message fires once. Tested for
  whether each one *should* reach the owner, not only for its wording.
- **Display:** no banned tokens in the notification text.
- **Mutation tests:** remove the stale-period check, the dedupe and the 6-hour
  stop, one at a time; each must turn a test red.

**Gate 2 (reality):**
- `reality_run.py script` against the live BLS API and Fed feed, on this
  week's CPI and FOMC.
- The output must show the §2 figures, and the project must be unchanged by
  hash.

**Gate 3 (PENDING):**
- The first real release after the merge fills its row and sends one
  notification within the schedule. Logged in validation_log's PENDING
  section.

## 8. Decisions for the owner

| # | Question | Draft's default |
|---|---|---|
| D1 | Which releases in v1 | CPI, NFP and FOMC (§4) |
| D2 | Register a free BLS API key and keep it in `.env` | Yes. Owner's to-do: the key is personal, and Claude does not register accounts |
| D3 | Notify when the numbers arrive, or only log them | Notify once per release, under a new category RELEASE that is exempt from the mute like the gold alerts. Needs the rule-12 tests |
| D4 | Also add the new module and job to AGENTS.md's protected list | Yes. It runs on a schedule and notifies, and the review boundary should match the execution boundary (the `calendar_fetch.py` precedent) |

## 9. Out of scope

- Any trading decision from the numbers. The surprise is recorded, not
  acted on. R57 found no carry-on in the first move's direction.
- Editing calendar.csv.
- Historical back-fill of forecasts. The feed has none; the history starts
  with this ledger.

---

## 10. Rev 1: owner rulings and build notes (Thu 10 Dec 2026)

**Owner, after reading rev 0:** "yes to all four, build it".
- **D1** CPI, NFP and FOMC.
- **D2** A BLS key in `.env` as `BLS_API_KEY`. Registering it is the owner's
  to-do; the build works without one.
- **D3** Notify once per release, exempt from the mute.
- **D4** Protected.

**Built as above, with these choices made during the build** (none changes
§3–§6):
- **The notification category is `NUMBERS`.** `RELEASE` already belongs to
  the 30-minute release warning (configuration_detector_spec.md §14).
  `NUMBERS` is added to `notify.sh`'s mute exemptions.
- **The ledger has one more column than §6 listed: `status`.** The values
  are:
  - GOT IT, WAITING, SOURCE ERROR and NOT FOUND, as described above;
  - SOURCE GAP: the new period is out, but a figure's base month is
    missing at the source, like BLS's absent October 2025;
  - NOT COVERED.

  Attempts are counted from the ledger itself, so there is no separate
  state file.
- **At most one attempt per slot of §5.** A Mac that slept through several
  slots tries once on waking, not once per missed slot.
- **A release is never touched more than 24 hours after its time.** A first
  attempt more than 1 hour late is marked "LATE ·" in the notification.
- **A failed run** (the module crashes, or calendar.csv can't be read) is
  logged on every run and notified at most once a day. The once-a-minute
  schedule must never become a once-a-minute alarm.
- **The BLS request covers the two years before the release year,** so a
  January release still has its year-ago month.
- **Mute exemption list:** `notify.sh` now exempts BRIEFING, ARRIVAL,
  RELEASE, BREAK, LEVEL, HEARTBEAT, LIVE and NUMBERS.

**Verification, Thu 10 Dec 2026:**
- **Gate 1:** `tests/test_release_actuals.py` (25 tests) and
  `tests/test_release_actuals_wrapper.py` (7 tests, the real wrapper under
  /bin/bash). **12 of 12 mutants caught.** One (an uncovered event sending a
  notification) survived the first test version; the test was fixed and
  the mutant re-run.
- **Gate 2:** `reality_run.py --code <worktree>` against the live BLS API and
  Fed feed, about 8:42 AM PT.
  - CPI: −0.1 / 3.7 / 0.2 / 2.9%, all as forecast. FOMC: 4.25%, raised
    12–0.
  - Both were marked LATE (3 h and 22 h after their releases).
  - FOMC Statement, Projections and Press Conference were recorded NOT
    COVERED.
  - A second run found nothing due.
  - Project unchanged by hash.
- **Gate 3 (PENDING):** the first release after the job is installed is
  fetched on schedule and sent once.
