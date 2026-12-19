# GW-1: the gold watcher (plan, 17 Dec 2026)

**Status: BUILT on feat/gold-watcher (Tasks 1–7, final review C1/I1/M5 fixed), merged and installed by owner approval 18 Dec 2026 ("yes, merge, push and install the watcher tonight").** Status line corrected at merge; it said "PLAN, not yet built". Owner, 17 Dec 2026: "yes, approved, merge and push, build the watcher".
It builds on GPF-6 (`pullback_record_spec.md`): the forward record stays exactly as planned there. GW-1 adds the "where we are" page and
the messages the owner asked for, by iMessage to the owner's phone (§2.9 item 1). Part 1 is written to be read on its own; Part 2 is the detail for the builder.

---

# Part 1: the plain version

## What it is

A small job on the Mac checks gold every 15 minutes while gold is open, all day and all week. It looks for one thing: your setup (R64's
Way 1), only on the 12-month trend's side, buys when the trend is up and sells when it is down. It tells you; you place the order yourself.
Nothing trades automatically.

## Your question: "only kick off the watcher when we're nearing the setup?"

**For you, yes. For the computer, no.** (The owner, 17 Dec: "once it get towards our setup or nearing in on our setup, then that's when we
could like kick off the watcher".)
- **You** only hear from it when a setup is forming. While gold drifts or goes sideways, it sends nothing. You look at the page here and
  there if you want to.
- **The computer** has to keep looking, because "nearing the setup" is itself something only a watcher sees. The setup starts when a
  4-hour candle closes beyond the last swing, and that can happen at 1 AM PT. A watcher that was switched off would miss the start, and the
  order level would already be gone by the time anyone looked. A check every 15 minutes costs nothing.
- **But it only watches while the Mac is awake.** On battery the Mac sleeps after 1 minute; plugged in it stays awake. Anything that
  happens while it sleeps is caught up when it wakes and marked LATE in the record (your 30 Nov ruling: no always-on machine).

## The stages (what the page shows, and when you get a message)

Messages come by **iMessage to your phone** (your answer, 17 Dec), after a one-time setup on the Mac. If an iMessage can't be sent, the same text shows as a banner on the Mac and the failure is reported.

| Stage | What it means | Message? |
|---|---|---|
| **QUIET** | No setup on the trend's side. Price inside the last 4-hour swing high and low, or moving the wrong way for the trend | No |
| **SETUP FORMING** | A 4-hour candle closed beyond the last swing, on the trend's side. The order level (38.2%), stop and target are drawn. While gold keeps going, the top moves and the level moves with it | **Yes, once** |
| **NEARING** | Price is within a quarter of a day's usual range of the order level | **Yes, once** |
| **FILLED** | Price pulled back to the level: the order would have filled (if it passed the 3-to-1 check) | **Yes** |
| **SKIPPED** | It reached the level, but the trade paid less than 3 to 1, or price jumped straight through to the stop | **Yes** |
| **WON / STOPPED / TIME UP** | The target, the stop, or the 120-hour limit | **Yes** |
| **MOVED ON WITHOUT US** | Price reached the target before ever pulling back: a continuation, not a pullback | **Yes** |
| **NO PULLBACK IN TIME** | 30 four-hour candles passed with no touch | **Yes** |

- That answers "is this a pullback or a continuation?" as it happens, not in advance. Nothing we have tested tells you in advance (R50, R61).
- **About how often:** on past prices, about 24 trades a year reached FILLED on the trend's side, so about 2 a month. More setups start
  than fill.
- **Quiet hours:** no messages from 9:00 PM to 4:00 AM PT. Anything that happens overnight comes in one message at 4:00 AM PT.
- **The quarter-day "nearing" distance is a choice, not a tested number.** It only decides when you get a heads-up, never what the rule does.

## What a message looks like (made-up numbers)

```
GOLD SETUP FORMING — sell side (trend down)
Order level: sell at $3,642.10 (moves down while gold keeps falling)
Stop $3,661.40. Target $3,580.55. Pays 3.1 to 1 right now.
Not proven: a forward record, not a recommendation.
```

## When it starts

- **The trend's side is written by the trend record from Mon 4 Jan 2027, 4:00 AM PT.** The graded record starts then, as GPF-6 planned.
- **Before that, a practice run:** if the trend record's own frozen rule can name December's side without writing anything, the watcher runs
  from install with every message marked PRACTICE, and nothing is graded. If it can't, the page shows the stages and says "no side yet".

## What it does not do

- It places no trades.
- It does not change the morning briefing or any desk.
- It is not permission to trade real money. No real-money trade comes before risk limits are built into the code, and none exist yet.

## Then: the 30-minute news warning (second part, its own small plan)

- The warning built on 21 Nov (tag `archive/feat-release-warning`) is reworked onto today's code once the watcher is live.
- Until then, the watcher's page shows the next big US release and its time.

---

# Part 2: the detail for the builder

## 2.1 The record: GPF-6 unchanged

- Candidate `GOLD_PULLBACK_TREND_v1` is R64's Way 1. These all follow `pullback_record_spec.md` §2.1–2.8 exactly:
  - the rule, side, costs, prices and window;
  - the copy-proven-equal test (GPF-4's 316 trades in 5,000-candle windows);
  - LATE and MISSED, the code hash, the ledgers, grading, failure visibility, tests and Gate 3.
- The owner's answers to GPF-6:
  - **Decision 1, messages:** YES, as §2.4 below, by iMessage (§2.9 item 1).
  - **Decision 2, Way 1 only:** my pick in GPF-6, unchanged. The owner approved the watcher design built on it (17 Dec) and can still say otherwise.
  - **Both sides:** YES, each only on the month's side ("We want to now do buys and sells").
- **Module names:** `gold_watcher.py` (live; holds the copied setup) and `scripts/run_gold_watcher.py`, `scripts/scheduled_gold_watcher.sh`,
  launchd label `com.quis.intelligence.gold-watcher`.
  - They replace GPF-6's `pullback_record.py` names.
  - The ledgers keep GPF-6's names, `pullback_orders.csv` and `pullback_trades.csv`.

## 2.2 Reuse, and what must not be reused (code audit 17 Dec 2026, `~/intel_study_archives/foundation_rebuild/5_code_audit/report.md`)

- **Reuse:**
  - `oanda_feed` (`get_h4_bars`, `get_daily_bars`, `get_m15_bars`, `last_error`)
  - `ledger_io.append_row` / `locked`
  - `display_time.to_display`
  - `market_basics.is_trading_day`
  - `trend_record.read` / `entry_close`
  - `desks/news.read_calendar` and `news_gate.covered_through`, for the next release on the page
  - `scripts/notify.sh`
- **Do not reuse `gold_levels.pivots`.** It is a 3-bar swing with ties; the tested setup uses 4 bars, strictly. The watcher copies the
  tested setup, swing included, and the equality test proves it.
- **Daily ATR:** the simple 14-day mean of completed days, as the tested setup uses. Not `market_basics.compute_atr_series` (Wilder's).
- **Is gold open:** use `gold_briefing.market_open(now)`, which includes the 5–6 PM New York daily break. Do not write a fourth version.
  The three disagreeing versions are a separate clean-up (§2.8).

## 2.3 Stages

- Each run derives the stage from the frozen replay's state; nothing about a stage is stored except in the message log (§2.4).
- **NEARING:** the latest 15-minute close is within 0.25 × daily ATR of the order level Z, computed from the running top.
  - Display and messaging only. It never changes the rule.
  - It fires at most once per setup.
- **QUIET** also shows:
  - the last confirmed 4-hour swing high and low (4-bar rule);
  - the month's side;
  - the next calendar release.
- **The page:** `logs/watcher/latest.txt`, rewritten each run. It passes the plain-English floor (`tests/_plain_english.py`).

## 2.4 Messages (AGENTS rule 12)

- **Sent through `scripts/notify.sh`**, one message per stage change listed as "Yes" in Part 1.
- **Every message is logged:**
  - Each message gets a row in `notification_log.csv` through its existing writer, with a new kind `WATCHER`.
  - **Check first** that `gold_briefing`, which reads that log for ARRIVAL and LEVEL BREAK, ignores the new kind. Add a test.
  - If it doesn't ignore it, use a separate `watcher_messages.csv`.
- **Sent at most once:**
  - A message's key is the order key plus the stage. A key already logged is never sent again: run twice, one message.
- **Quiet hours, 9:00 PM to 4:00 AM PT:**
  - Messages due then are held.
  - The 4:00 AM PT run (or the first run after it) sends one combined message.
  - The combined message names the stages in order, with their times.
- **Never sent:**
  - while gold is closed;
  - for a stage already messaged;
  - in PRACTICE without the word PRACTICE first;
  - when the ledgers could not be written.
- **Labels:**
  - Every message ends "Not proven: a forward record, not a recommendation."
  - Times are given in 12-hour PT.
- **Rule 12 tests, each one able to fail:**
  - closed market: no message;
  - unchanged state on the next run: no message;
  - quiet hours: held, then combined;
  - a stage that skips ahead (fill and stop in one run): both stages named once;
  - PRACTICE label;
  - a failed ledger write: no message, an error on the page.

## 2.5 Practice before 4 Jan 2027

- **Allowed only if** `trend_record` exposes its frozen side rule as a function that can be called for a past month without writing.
  - Check by reading the code and with a test.
  - The function must not be modified to make this possible. If it would need changing, there is no practice and the page says "no side yet".
- **PRACTICE rows** go to `practice_orders.csv` and `practice_trades.csv`, never to the graded ledgers. They are never graded.

## 2.6 Tests and gates

- **Everything in GPF-6 §2.7,** plus the stage and message tests in §2.3–2.4.
- **A mutation run:** each rule 12 test is shown to fail on a planted fault.
- **Gate 2:** `scripts/reality_run.py --code <worktree> script scripts/run_gold_watcher.py run`, on live prices, with notify neutralized.
  - Project unchanged by hash.
  - The page's real output is shown in the run report.
- **Gate 3 (PENDING LIVE CONFIRMATION):**
  - the first scheduled run;
  - the first real message;
  - the first order, trade and random-entry rows.

## 2.7 Order of work

1. This plan, then an independent builder check, then the build plan, then the build on `feat/gold-watcher`, test first.
2. Independent code review.
3. The owner reviews, then approves the merge and the install. These are new live files; they join the protected list when merged.
4. It must be installed before Mon 4 Jan 2027, 2:00 PM PT, or the record's first days are not recorded.

## 2.8 Found by the code audit, not part of this build (each needs the owner's yes; protected files)

1. "Is gold open?" has three answers: `market_basics._market_status`, `gold_briefing.market_open` and `week_ahead`.
2. Gold holidays: `market_basics.is_trading_day` and `foundation/market_data_facts.md` say only 25 Dec and 1 Jan are closed. `trend_record`
   says Good Friday had no gold close in 2022–2026.
3. `trend_record.py` and `scripts/run_trend_record.py` are live but not on AGENTS.md's protected list.
4. "ATR" names two different numbers in live code.

## 2.9 Builder check (17 Dec 2026): answers and my calls

An independent builder read this plan and asked seven questions. Answers that the code gave are marked FOUND, my calls are marked MY CALL,
and the owner's are marked OWNER.

1. **Where messages arrive; the Mac asleep. OWNER, asked 17 Dec.**
   - `notify.sh` shows Mac banners, not phone pushes. Part 1 said "phone" and was wrong. This was corrected to the owner and logged on 17 Dec.
   - The Mac sleeps on battery after 1 minute and stays awake on power. The owner's 30 Nov ruling stands: no always-on machine, catch up on wake.
     While the Mac sleeps nothing is watched; rows written on wake are LATE (GPF-6 §2.3).
   - Choices put to the owner: an iMessage from the Mac's Messages app to the owner's own phone (no new service), Mac banners only, or a
     push service.
   - **OWNER, 17 Dec 2026: "imessage to my phone".** How:
     - A new `scripts/imessage.sh "<text>"` sends through Messages with `osascript`. The recipient is read from `IMESSAGE_TO` in `.env`;
       the owner puts it there. It is never printed, logged or committed.
     - **Time limit:** the send is cut off after 20 seconds, so a permission dialog can never hang a scheduled run (the reason
       `notify.sh` has the same guard).
     - **If the iMessage fails** (no `IMESSAGE_TO`, Messages not signed in, permission refused, the time limit): the same text goes to
       `notify.sh` as a Mac banner. The failure is written to the watcher's message log and to Sunday's heartbeat, so it can't fail
       silently.
     - **One-time setup with the owner:**
       1. The owner adds `IMESSAGE_TO` to `.env`.
       2. They run `scripts/imessage.sh --test` by hand.
       3. macOS asks once whether the script may control Messages. The owner clicks Allow.
       4. The owner confirms the test message arrived.
       5. The first scheduled send must also arrive (Gate 3). A permission given to one program may not carry to the scheduled job.
     - **Rule 12 tests:**
       - each message is sent once;
       - quiet hours are held;
       - the fallback banner appears on every failure kind;
       - a missing `IMESSAGE_TO` never sends to anyone else;
       - the recipient never appears in any log or page.
2. **The financing rate. MY CALL.**
   - The tested cost used the Fed's upper target from the pinned FRED file, which ends 31 Oct 2026.
   - Live, the rate is the newest `FOMC / Federal Funds Rate` row in `release_actuals_log.csv` dated before the moment it is needed. That job
     already fetches it from federalreserve.gov after each meeting (9 Dec 2026: 4.25%, "raised to 4.00-4.25%"). Before that row, the
     FRED file's last value is used.
   - A missing or unreadable row is never guessed. The last known rate is used, and the row stores "rate as of <date>".
3. **The hash freeze. MY CALL.**
   - The frozen rule lives in its own module, `gold_pullback_rule.py`: the setup, levels, fill, exits, weekend rule and costs. Only that
     file is hash-pinned.
   - `gold_watcher.py` (stages, page, messages) changes under normal review without touching the record.
4. **The order row while the top moves. MY CALL** (the builder's default).
   - The order row is written at the break, with A, the first B, ATR and the levels as they were then.
   - The end row holds the frozen B and the levels actually used.
   - The page and messages always show the current levels.
5. **The mute switch. MY CALL.**
   - Mute is respected. The owner's mute rulings stay as they are, and `notify.sh` is unchanged.
   - The watcher keeps its own record of handled message keys, `watcher_messages.csv`. A muted message is marked "muted, not sent" and is
     never sent later. Unmuting does not release a backlog.
6. **Events while gold is closed. MY CALL.**
   - A stage change is sent at the first run that sees it, even inside the daily break or after Friday's close. "Never while closed" meant
     never about a closed market's unchanged state.
   - The job runs once after each close, so that the last candle is graded on time.
   - Quiet hours still hold messages until 4:00 AM PT.
7. **The live spread. MY CALL.**
   - Dropped. `oanda_feed` gives mid prices only, it is protected, and the column was for information only. The cost stays as tested,
     0.02% of price.

FOUND in the code:
- `gold_briefing` ignores a new category: `alert_rows` keeps only ARRIVAL and LEVEL (gold_briefing.py:88-93).
- **Practice can run.** `trend_record.decide(closes, rates, month)` writes nothing (trend_record.py:169).
- **The live window is 4,999 finished candles,** not 5,000 (oanda_feed.py:207), so the equality test uses 4,999.
- **The weekend rule does nothing to live candles.**
- **`reality_run.py` does not neutralize notifications.** Only the shell wrapper may call `notify.sh`.
- **The equality-test data** is read from `~/intel_study_archives`, as other tests already do.
- **Hours and holidays:** use AF-1's `market_basics.gold_open` and `is_trading_day` (`one_source_fixes_spec.md`). The watcher is built after
  AF-1 merges.
