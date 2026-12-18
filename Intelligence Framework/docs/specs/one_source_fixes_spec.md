# AF-1: one answer for each shared question (plan, 17 Dec 2026)

**Status: PLAN, approved by the owner, built on `feat/one-source-fixes`; owner review before merge (protected files).**
Owner, 17 Dec 2026: "yes, fix the four audit items too". The four items come from the read-only code audit of 17 Dec
(`~/intel_study_archives/foundation_rebuild/5_code_audit/report.md`, items C1, C2, C4, C9, D2, D5, D6, S6), listed in GW-1 §2.8.
Nothing here changes a tested rule, a ledger or a frozen candidate's output.

## 1. What gold's real hours and holidays are (observed 17 Dec 2026)

OANDA gold 5-minute candles, 20 Dec 2021 to 9 Sep 2026 (the USED span; no sealed year read), counted by New York time
(scripts `~/intel_study_archives/foundation_rebuild/6_gold_hours/hours.py` and `edges.py`):

- **Sunday open: 6:00 PM New York.** 239 of 241 Sundays' first candle opened at 6:00 PM, 2 at 6:05 PM. No Sunday opened at 5:00 PM.
- **Daily break: 5:00–6:00 PM New York.** Zero 5-minute candles start in that hour, on any day.
- **Weekdays with no candles at all:** every Good Friday 2022–2026 (15 Apr 2022, 7 Apr 2023, 29 Mar 2024, 18 Apr 2025, 3 Apr 2026),
  and Fri 24 Dec 2021 (Christmas on a Saturday).
- **Holidays that fall on a weekend:** Mon 26 Dec 2022 and Mon 2 Jan 2023 had candles only from 6:00 PM, the next day's session.
  Fri 31 Dec 2021, the day before a New Year's Day on a Saturday, was a normal day (204 candles, to 4:55 PM).
- **Short days, not closed:** the day after Thanksgiving, 24 Dec, 3 July, 19 June (156–177 candles). Not modelled here.
- **Older years differ.** In 2013 gold did have a Good Friday close (`tests/test_trend_record.py`). This calendar describes 2021 onward.

## 2. The four fixes

### 2.1 "Is gold open?": one answer (C2, D5)

- New in `market_basics`:
  - `gold_open(now) -> bool`: open when the trading date (New York time + 7 hours) is a trading day and the New York hour is not 17.
    This is exactly today's `gold_briefing.market_open`.
  - `GOLD_REOPEN_NY_HOUR = 18`.
- `_market_status`:
  - `open` becomes `gold_open(now)`.
  - The next open is 6:00 PM New York (was 5:00 PM). Inside the daily break, it names 6:00 PM that day.
- `gold_briefing.market_open(now)` becomes a one-line call to `market_basics.gold_open`. The name is kept for its callers.
- `desks/runner.open_for_the_desks` uses `gold_open`.
- `scripts/week_ahead.week_open` uses `GOLD_REOPEN_NY_HOUR`.
- **Changes you could see:** none from this part on the scheduled path.
  - `_market_status`'s note now says "Next open Sun 3:00 PM PT" (was 2:00 PM PT), but no live job shows it any more; only tests read it
    (found by the review).
  - A desks run started by hand between 2:00 and 3:00 PM PT now says "closed", because of gold's daily break.

### 2.2 Gold's holidays: one calendar (C1, C9, D6)

- `market_basics.is_trading_day(d)`: a weekday that is none of these:
  - Good Friday;
  - 25 December, or Fri 24 December when the 25th is a Saturday, or Mon 26 December when it is a Sunday;
  - 1 January, or Mon 2 January when the 1st is a Sunday. No Friday closure when the 1st is a Saturday.
- **Gold closes that the old calendar called open:**
  - Good Friday, every year;
  - Fri 24 Dec 2027 (Christmas on a Saturday);
  - Mon 26 Dec in a year when Christmas is on a Sunday (next in 2033);
  - Mon 2 Jan in a year when New Year's Day is a Sunday (next in 2034). The trend record already had it; the BRIEFING, desks and heartbeat did not.
  - The independent review's sweep of 2026–2035 found exactly 14 such days, all of them holidays.
- `trend_record.gold_trades(day)` becomes `market_basics.is_trading_day(day)`. A test shows this gives the trend record the same
  first and last trading day for every month from 2000 to 2060. No observed-Christmas day is ever a month's first or last
  trading day, so the record's lines cannot change.
- `scripts/briefing_catchup.py` counts trading days with `is_trading_day` (was "any weekday"). Gold's holidays drop out of the
  heartbeat's list of trading days. (25 Dec and 1 Jan already showed as "market closed" before, because exit 3 counts as done; corrected
  after review.)
- **Changes you could see:**
  - No BRIEFING and no desk rows on Good Friday or an observed Christmas or New Year's Day.
  - Before this, the calendar called Good Friday open, so the BRIEFING would have run on stale prices and sent its notification. INFERRED from the code; no Good Friday has passed since the BRIEFING went live.

### 2.3 The trend record goes on the protected list (S6)

- `AGENTS.md` PROTECTED adds `trend_record.py` and `scripts/run_trend_record.py`, with a history line. Their spec already proposed it
  (`trend_record_spec.md`).
- Not added: `scripts/briefing_catchup.py`. The audit raised it too, but it was not one of the four items; it is the owner's call.

### 2.4 One true range and one "ATR" by name (C4, D2)

- New in `market_basics`:
  - `true_ranges(H, L, C) -> list`, index 0 is `None`;
  - `simple_atr(trs, end, period=14) -> float`, the mean of `trs[end-period:end]`. This is the ATR the BRIEFING, the desks and the
    owner's tested setup use.
- `compute_atr_series` is renamed `wilder_atr_series` (Wilder smoothing, used only for range widths in `gold_levels`).
  The old name stays as an alias, because studies import it and studies are never edited away.
- The four true-range copies (`gold_levels._context`, `gold_briefing.volatility`, `desks/evidence.volatility_third`, `market_basics`)
  and the three simple-mean copies call these.
- **Parity:** on the saved desk fixtures and on 2022–2026 gold daily candles, the new calls give the same numbers as the old code
  (exact for `gold_levels` and `gold_briefing`; equal after the desks' 3-decimal rounding for `desks/evidence`).

### 2.5 The written facts

- `foundation/market_data_facts.md`: the holiday line and the FX-week line are corrected to §1, with the evidence.
  Corrected in place, with the date and the old wording quoted. The file is a reference, not an append-only log.
- `validation_log.md`: an entry with the claims table.

## 3. Tests (written first, each seen to fail before the code)

- `gold_open`:
  - Sunday 5:30 PM New York closed, 6:00 PM open;
  - the daily break closed;
  - Good Friday closed;
  - Fri 24 Dec 2027 closed;
  - Fri 31 Dec 2027 open;
  - Mon 26 Dec 2033 closed.
- `is_trading_day` against the observed list in §1, for every weekday 20 Dec 2021 – 9 Sep 2026.
  This uses the archive data when present, and is skipped with a reason when it isn't.
- `_market_status` next-open text in winter and summer.
- `gold_briefing.market_open` and `desks/runner.open_for_the_desks` give the same answer as `gold_open` on an hourly sweep of 2026.
- `trend_record` first and last days unchanged, 2000–2060.
- ATR parity as in §2.4.
- A planted fault in each new function is caught by at least one test (mutation run, recorded in the validation_log).
- **Test changes, old → new:**
  - `test_display_time.py` and `test_owner_clock.py`: "Next open Sun 2:00 PM PT" → "Sun 3:00 PM PT", and `…T21:00:00Z` → `…T22:00:00Z`.
    The old value was the FX open, an hour before gold's.
  - The banned-token floor is untouched.

## 4. Gates

- **Gate 1:** the full suite green.
- **Gate 2:** `scripts/reality_run.py --code <worktree>` for the BRIEFING and for the desks, on live prices.
  The project must be unchanged by hash, and the real output is shown.
- **Gate 3 (PENDING):** Good Friday, 26 Mar 2027, and Fri 24 Dec 2027: no BRIEFING notification, no desk rows, and no missed morning in
  the heartbeat. 25 Dec and 1 Jan were closed before this change, so they prove nothing (corrected after review).
