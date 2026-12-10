# Spec: weekend-session candles in the OANDA STUDY data (APPROVED 2026-10-22 — the approved rule is §6)

**What this file is now (2026-12-10).** The approved weekend rule (§6) is
applied to gold's 2006–2013 STUDY bars by `studies/history_study_convert.py`
(gold_breakout_drivers_v2_spec.md, gold_fib_holds_v2_spec.md). Sections 1–5 of
the original proposal measured the weekend candles of the retired
currency-pair data and were removed on 2026-12-10 (owner ruling: the repo is
gold only); the full original (commit 340aef0, approved 2026-10-22) is in
git history at 9e97244. §6 is kept under its original number, unchanged
except for references to the removed sections and to the instruments
checked.

## 6. APPROVED rule (owner ruling 2026-10-22)

**Rulings:**
- **Saturday-session candles** (open Fri 17:00 New York): **DROP** (option B of the original §4).
- **Sunday-session candles: FOLD into the following Monday** (Proposal A of the original §3),
  approved on the condition that current OANDA data shows the Monday daily
  candle opens at Sunday 17:00 New York and contains the Sunday open.

**The condition was verified 2026-10-22 01:25 PDT** (read-only;
`studies/history_monday_open_check.py`; times and pip differences only).
It was checked on the Mondays of 2026-10-19, 10-12 and 10-05, on the two
currency instruments the framework then covered:
- The Monday D1 candle opens **Sunday 14:00 PDT (17:00 New York)**.
- There are **0** M1 candles from Friday 17:00 to Sunday 17:00 New York. The
  last M1 before the weekend is Friday 13:59 PDT; the first of the week is
  Sunday 14:04 PDT.
- The D1 open equals the week's first M1 open (**0.0 pips**). D1 high, low
  and close equal the session's M1 max, min and last close (**0.0 pips**).
- **Control:** the D1 open against the M1 open an hour later differs by
  2.1–30.3 pips, so the equality can fail.

So the live feed's Monday candle is the whole of the week's first session,
from its first quote. Folding the old Sunday-session candles into Monday
gives 2005–2013 the same structure.

**The rule, exactly as built** (`studies/history_study_convert.py`):
1. A candle's session is the New York date of (open + 7 h).
2. Saturday-session candles (D1 and H4) are dropped.
3. A Sunday session's **target** is the first later weekday session with
   both a D1 candle and at least one H4 candle. That is normally Monday; after
   a holiday Monday it is the next trading session. If no target exists,
   the conversion raises an error instead of guessing.
4. **D1:** the target's candle becomes (open of the earliest Sunday-session
   D1, max of highs, min of lows, target's close), keeping the target's
   timestamp. The Sunday-session D1 is removed.
5. **H4:** all Sunday-session H4 candles fold into the target session's
   earliest H4 candle. That candle becomes (earliest folded open, max of
   highs, min of lows, its own close), keeping its timestamp. The
   Sunday-session H4 candles are removed.
6. Weekday sessions not targeted are untouched.

**Monday re-check (owner ruling item 4; criterion declared here, before it runs):**
- Check 3 is run on **every** Monday session in the converted STUDY span,
  not a sample, plus every non-Monday fold target.
- **A session passes when** |D1 high − max H4 high| ≤ 0.5 pip and
  |D1 low − min H4 low| ≤ 0.5 pip.
- Sessions with fewer than six aligned H4 bars are listed by date, not tested.
- **PASS requires all of these, for each instrument converted:**
  - every tested session passes;
  - the converted series has 0 weekend-session candles;
  - items 1–2 still hold every year.
- Rows per year are reported before and after the rule.
- **No study starts until this passes.**
