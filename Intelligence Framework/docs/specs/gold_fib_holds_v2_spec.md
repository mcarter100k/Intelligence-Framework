# Spec GFH-2: GFH-1 re-run on STUDY bars converted by the approved weekend rule (descriptive; not blind)

**Status: FROZEN rev 0, Wed 9 Dec 2026.**
- **Owner ruling, Wed 9 Dec 2026:** "yes do the corrected fib re-run". The
  ruling came after the correction to GFH-1 was reported (validation_log
  2026-12-09 "CORRECTION to GFH-1 (R58)").
- The runner pins this file's sha256 and refuses to run without a match.
- **Not blind.** GFH-1's outcome (R58: no level SUPPORTED, with estimates
  mixed around zero) was known when this spec was written. The result
  cannot be read as a fresh test. It answers one question only: does R58's
  verdict survive the weekend rule?

## 1. What is unchanged

Every rule of GFH-1, frozen rev 2 (`docs/specs/gold_fib_holds_spec.md`,
sha256 `b8ff2338…1a6c95`), applies exactly as written:
- swings, legs and the pullback window (§3);
- the levels, controls, placebos, the 1:1 outcome and Q1–Q3 (§4);
- the sensitivities and splits (§4.4);
- the statistics: week blocks, seed 20261209, the 12 primary cells, Holm
  m = 12, INSUFFICIENT (§5);
- the reading rules (§6);
- the freeze notes (§8.3).

The runner imports the frozen GFH-1 runner and calls its `analyse` and
`report_lines` unchanged. It refuses to run unless that file's sha256 equals
R58's runner sha (`1d326196…5b8f79`).

## 2. The one change: the data

- **STUDY:** every timeframe goes through `history_study_convert.convert`
  together with the raw daily bars before the span cut. That is the
  approved weekend rule (`study_weekend_candle_spec.md` §6, owner ruling
  2026-10-22):
  - Saturday-session candles are dropped;
  - Sunday-session candles are folded into the next session that has both a
    daily and an intraday bar.
  - The daily bars come from the conversion with the 4-hour bars. Weekly bars
    are built from the converted daily bars.
  - 15-minute and 5-minute bars are converted with the same function. That
    is the treatment `research_archive_legs` gave 1-hour bars; the approved
    rule names daily and 4-hour bars only.
- **USED:** unchanged in practice. It holds no weekend candles, so the same
  code leaves it exactly as GFH-1 read it. USED's cells should therefore
  equal R58's exactly, and the report shows whether they do.
- **Checked before freezing** (`gold_fib_holds_v2_study.py check`, through
  `reality_run.py --no-env`, exit 0, project unchanged by hash; no leg, touch
  or outcome computed):
  - **STUDY bars:** W 407, D 2,025, H4 12,111, H1 47,989, M15 188,460,
    M5 558,535.
  - **Dropped (Saturday-session):** D 137; H4 328, H1 562, M15 581, M5 583.
  - **Folded (Sunday-session):** D 204; H4 434, H1 771, M15 902, M5 1,125.
  - **Converted D, H4 and H1 are identical to `research_archive_legs`:**
    True on STUDY and on USED.
  - **USED bar counts equal GFH-1's:** D 1,388, H4 8,321, H1 31,816,
    M15 127,112, M5 381,285.

## 3. Reading

- §6 of GFH-1 applies unchanged: SUPPORTED needs Holm, every usable placebo,
  and USED with the same sign.
- **If GFH-2 agrees with R58** (no level SUPPORTED): R58 stands, and the
  weekend-rule caveat is closed.
- **If GFH-2 finds a SUPPORTED level that R58 did not:** it is reported as
  SUPPORTED with the not-blind label. A level that appears only after a
  data correction made with the earlier outcome known earns an entry test
  only on data neither study used: the FORWARD span.
- **Either way, GFH-2 replaces R58's STUDY daily, 4-hour and 1-hour cells.**
  R58 stays in the record unchanged, with its correction.

## 4. Tests and process

- **Tests** (`tests/test_gold_fib_holds_v2.py`):
  - the loader drops a Saturday-session candle and folds a Sunday-session
    one, on daily and intraday bars;
  - USED-style data without weekend candles passes through unchanged;
  - a sealed bar is refused;
  - a bar before the span is refused, and forward bars are skipped;
  - weekly bars are built from the converted daily bars;
  - the run-once guards: the spec sha, the GFH-1 runner sha, and an existing
    report.
- **Mutation testing** before the pin is recorded in the validation_log
  entry for the run.
- **One run** through `scripts/reality_run.py --no-env`. The output goes
  verbatim to `studies/gold_fib_holds_v2_result.md` and the validation_log,
  whatever it says.
