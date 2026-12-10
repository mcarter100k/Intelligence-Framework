# Spec: fix the data at the source (Phase 4 of the 2026-09-29 audit plan)

Status: committed 2026-09-30 before any build commit on
`feat/phase4-data-at-source` (commit 586a582); built and merged.

> **2026-12-10:** trimmed to the parts gold code still runs (owner ruling:
> the repo is gold only). The original also fixed the live price, its
> ledger basis column and a weekly-data stand-down in the retired
> currency-pair framework; it is in git history at 9e97244. What remains:
> P2, the market-hours rule (`market_basics.is_trading_day` and
> `market_basics._market_status`), and review findings V6 to V8.

## Why

Reproduced on `main` (ce4cab6) on 2026-09-30 at 08:20 UTC, before any
change, with a control showing the measurement can report "correct".

| # | Defect | Observed on main | Control |
|---|---|---|---|
| P2 | Market hours hard-coded at 21:00 UTC; holidays ignored | After US DST ends (2026-11-01): Sun 21:30Z (NY 16:30, closed) reads OPEN; Fri 21:30Z (NY 16:30, open) reads CLOSED. Christmas and New Year's Day read OPEN | summer Sun/Fri and midweek cases read correctly |

## Change

**P2: market hours from New York time.**
   - The FX trading day D runs from 17:00 America/New_York on D−1 to 17:00
     on D, so trading date = (NY local time + 7h).date().
   - The market is **closed** when the trading date is a Saturday or Sunday,
     or is Dec 25 or Jan 1. Source: the OANDA D1 census for 2023–2026 found
     exactly those weekdays missing (foundation/market_data_facts.md).
   - `next_open_utc` is 17:00 New York on the day before the next open
     trading date, which is correct across both DST switches.

## Verification

- **Gate 1 (as planned):** the measurement script re-run on the branch must
  show the defect fixed with the controls unchanged; the new tests must fail
  on main's code; mutation tests; the full suite under the whole-project
  guard.
- **Gate 3 (PENDING):** the first real Sunday and Friday market-hour
  boundaries after 2026-11-01 are handled correctly.

## Review findings kept (2026-09-30 `/code-review`; each reproduced before fixing)

| # | Finding | Fix |
|---|---|---|
| V6 | `get_live_price` recorded no reason | Records `last_error` like the bar fetches |
| V7 | The stale-feed check ignored Dec 25 / Jan 1 (a false "feed stale" on Dec 28) | One `is_trading_day` calendar for both |
| V8 | A weekend quote was labelled live | `market_closed`, with no pricing request |
