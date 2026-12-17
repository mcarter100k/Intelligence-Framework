# GPF-4 result: pullback entries on the 12-month trend's side

Spec sha256 `6234da8d3350bdb59af9aee2bcdef70660327aa8e284e115963f7cd743f1ecbd`; runner sha256 `f4388fbd821fafbed19ed8338672d8130dfb0ded86ec133ffd50edf6d28cc859`. 20,000 resamples, seed 7. Run 17 Dec 2026 10:12 AM PT.

STOP means the average a trade would need to be worth having is unlikely. GO ON means only that it is not ruled out: these prices were seen before, so nothing here can show that the setup works. Costs are placeholders.

Way 1 is too weak a test to prove anything (M41); the owner allowed it as a screen. From results already published, GO ON was its likely answer before the run, so a GO ON for Way 1 is little news (spec, Part 1).

## Way 1

**Way 1: GO ON** (line +0.20R). Average +0.408R over 316 trades, top of the range +0.575R; median -1.042R, spread of results 2.35R.

- All: 316 trades, average +0.408R, winners 29%, without the best +0.393R, worst drop 15.4R; 76% are buys
- 2006-2013: 194 trades, average +0.336R, winners 28%, without the best +0.312R, worst drop 14.2R
- 2022-2026: 122 trades, average +0.522R, winners 30%, without the best +0.487R, worst drop 13.9R
- Buys: 239 trades, average +0.515R, winners 31%, without the best +0.496R, worst drop 14.2R
- Sells: 77 trades, average +0.076R, winners 23%, without the best +0.014R, worst drop 18.6R
- Against the trend instead: 320 trades, average -0.251R, winners 15%, without the best -0.267R, worst drop 88.6R
- Spread $0.50 flat: average +0.370R
- Spread 0.013% of price: average +0.424R
- Average cost 0.088R; days held, median 0.6; ended by stop 221, stop_gap 2, target 76, target_gap 1, time 16
- Random entries on the same side in the next 480 hours of trading (200 a trade): average +0.100R; the pullback minus random +0.308R (90% range +0.093 to +0.525R, 316 trades)
- By year: 2006 +0.52R (10), 2007 +0.60R (23), 2008 +0.33R (24), 2009 +0.48R (31), 2010 -0.03R (31), 2011 +0.71R (27), 2012 -0.04R (20), 2013 +0.22R (28), 2022 -0.17R (23), 2023 +0.30R (26), 2024 +0.83R (36), 2025 +0.87R (22), 2026 +0.71R (15)
- Counts 2006-2013: against 309; below 1:3 1; busy 147; cancelled, side changed 2; entered 195; left without a pullback 11; no pullback in time 37; no range or swing yet 4; side unknown 31; still open when the data ends 1; with 393
- Counts 2022-2026: against 197; below 1:3 1; busy 68; cancelled, side changed 2; entered 122; left without a pullback 10; no pullback in time 19; no range or swing yet 4; side unknown 97; with 222

## Way 2

**Way 2: GO ON** (line +0.25R). Average +0.362R over 149 trades, top of the range +0.580R; median -0.690R, spread of results 2.04R.

- All: 149 trades, average +0.362R, winners 43%, without the best +0.291R, worst drop 11.2R; 78% are buys
- 2006-2013: 94 trades, average +0.289R, winners 41%, without the best +0.211R, worst drop 11.2R
- 2022-2026: 55 trades, average +0.486R, winners 45%, without the best +0.292R, worst drop 11.2R
- Buys: 116 trades, average +0.449R, winners 44%, without the best +0.358R, worst drop 12.9R
- Sells: 33 trades, average +0.054R, winners 39%, without the best -0.068R, worst drop 6.2R
- Against the trend instead: 155 trades, average -0.286R, winners 26%, without the best -0.332R, worst drop 46.5R
- Spread $0.50 flat: average +0.353R
- Spread 0.013% of price: average +0.366R
- Average cost 0.132R; days held, median 17.9; ended by side change 15, stop 73, stop_gap 1, time 60
- Random entries on the same side in the next 480 hours of trading (200 a trade): average +0.201R; the pullback minus random +0.161R (90% range -0.074 to +0.402R, 149 trades)
- By year: 2006 -0.09R (6), 2007 -0.04R (10), 2008 +0.17R (12), 2009 +0.43R (14), 2010 +0.48R (15), 2011 +0.78R (13), 2012 -0.47R (15), 2013 +1.10R (9), 2022 -0.03R (11), 2023 -0.37R (15), 2024 +0.87R (14), 2025 +2.52R (9), 2026 -0.39R (6)
- Counts 2006-2013: against 309; busy 276; cancelled, side changed 1; entered 95; left without a pullback 2; no pullback in time 19; no range or swing yet 4; side unknown 31; still open when the data ends 1; with 393
- Counts 2022-2026: against 197; busy 153; cancelled, side changed 1; entered 56; left without a pullback 6; no pullback in time 6; no range or swing yet 4; side unknown 97; still open when the data ends 1; with 222

---

# After the fact (added 17 Dec 2026, after the run)

These checks could have exposed a mistake. They cannot change the answer above, and they use the same prices.

| Check | Way 1 | Way 2 |
|---|---|---|
| The reviewer's separately written trade code, on the real prices | 316 of 316 trades the same, +0.336R and +0.522R by span | 149 of 149 the same, +0.289R and +0.486R |
| The monthly sides worked out again by hand | 145 of 145 months the same | |
| R53's own published trades, sorted by the side in force | with +0.34R (287), against −0.29R (269), unknown −0.37R (69) | |
| The side read one, two or three months late | +0.28R, +0.26R, +0.30R | +0.43R, +0.45R, +0.45R |
| The side's calendar slid to the wrong dates (405 versions, many alike) | none matched the real one; they average +0.16R | 3.7% did as well; they average +0.17R |
| 90% range when whole runs on one side are resampled together (24 runs) | +0.16R to +0.66R | −0.01R to +0.58R |
| Without its best 10 trades | +0.27R | −0.02R |
| Longest losing streak | 13 trades | 9 trades |
| Average winner / loser | +4.0R / −1.1R | +2.1R / −1.0R |
| Years that made money | 10 of 13 | 7 of 13 |

- **Way 1 is steadier than Way 2.** Way 2 leans on about ten trades, and waiting for the pullback did not clearly beat random entries on the same side.
- **Not proof.** The prices had been used in R52–R55, R58 and R63, and gold mostly rose. Buys made +0.52R and sells +0.08R (Way 1), so the sell side is not shown to work.
- **What was not chosen to fit:** the 12-month side came from 1976–2005 (R63), and the setup from the owner's chart. Both were fixed before they were put together, though R53's 13-week split had already hinted that the trend's side did better.
- Scripts and output: `~/intel_study_archives/gold_fib_with_trend/` (`after.py`, `after_the_fact_output.txt`, `streak.py`).
