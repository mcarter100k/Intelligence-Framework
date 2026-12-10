# BRK-1b result (run Thu 10 Dec 2026 10:54 AM PT)

Spec sha256 521433fa315be672703dbbbbae679ba1ff5ef10fd801c65a2b2af3196b1335ca; runner sha256 56d010ed2291b8e56131ca876e7889eba40a747e1825c8e9b9cf18a43310f22f. STUDY 2006-03-19 -> 2013-12-31 (primary); USED 2021-04-27 -> 2026-09-09 (replication, learning only). Descriptive: no trading rule.

- **STUDY data:** XAU_USD D: 2025 bars after the weekend rule (skipped before 0, after 0); identical to research_archive_legs: True; XAU_USD H4: 12111 bars after the weekend rule (skipped before 0, after 0); identical to research_archive_legs: True; XAU_USD H1: 47989 bars after the weekend rule (skipped before 0, after 0); identical to research_archive_legs: True; USD_JPY: D 2028, H4 12135 bars after the weekend rule; EUR_USD: D 2028, H4 12133 bars after the weekend rule; AUD_USD: D 2028, H4 12137 bars after the weekend rule; releases 230 (CPI 108, FOMC 14, NFP 108); yield days 2347 (94 holidays)
- **USED data:** XAU_USD D: 1388 bars after the weekend rule (skipped before 0, after 41); identical to research_archive_legs: True; XAU_USD H4: 8321 bars after the weekend rule (skipped before 0, after 248); identical to research_archive_legs: True; XAU_USD H1: 31816 bars after the weekend rule (skipped before 0, after 951); identical to research_archive_legs: True; USD_JPY: D 1395, H4 8370 bars after the weekend rule; EUR_USD: D 1395, H4 8370 bars after the weekend rule; AUD_USD: D 1395, H4 8370 bars after the weekend rule; releases 177 (CPI 66, FOMC 45, NFP 66); yield days 1402 (59 holidays)

## Primary: do breaks with the tag hold more or less often than breaks of the same direction and size without it? (STUDY 4-hour, 2 cells)

Held = no close back inside within 18 four-hour bars. Stratified difference = held share with the tag minus without, within direction x size band, weighted by each stratum's share of breaks; 90% week-block interval (blocks of 4 weeks). Holm m = 2 at 10%. Placebo: the tag shifted 200 times by 780+ bars; the real size must beat the 95% point of the placebo sizes.

| tag | STUDY stratified [90%] (n with/without) | Holm | placebo (beats / usable; 95th pct) | raw pooled | within up / within down (raw) | bands | USED stratified | SUPPORTED |
|---|---|---|---|---|---|---|---|---|
| T2 dollar moved with it (0.5) | -1.3 [-6.9, +4.3] p 0.7132 (n 271/469) | - | no (44 / 200; +10.5) | +4.8 | +10.3 / -2.1 | up 4 bands, down 4 bands | +5.4 [-1.1, +11.7] p 0.1794 (n 250/269) | no |
| T3 with the big trend | +1.1 [-5.0, +7.3] p 0.7964 (n 438/284) | - | no (38 / 200; +7.7) | +3.3 | +0.4 / +4.4 | up 4 bands, down 4 bands | +0.4 [-7.6, +8.3] p 0.9444 (n 288/210) | no |

**Reading (spec §7):** no tag is SUPPORTED. DESCRIPTIVE: on gold's 4-hour swing breaks, the dollar and the big trend do not change how often the break holds, once direction and size are allowed for. Scheduled releases are described against their clock-matched baseline, not tested.

- T2 placebo: median -0.2, 5th-95th -8.5 to +8.2; SD 5.3 points; a stratum left out in 0 shifts; resamples with a stratum left out 0; T2 not computable on 0 breaks
- T3 placebo: median -0.7, 5th-95th -7.2 to +5.7; SD 3.9 points; a stratum left out in 0 shifts; resamples with a stratum left out 0; T3 not computable on 18 breaks

## STUDY H4 (descriptive except the 2 cells above)

Graded breaks 740 (up 412, down 328); held share 33.5%.

| tag | stratified [90%] (n with/without) | raw pooled | within up / down (raw) | bands | not computable | resamples with a stratum left out |
|---|---|---|---|---|---|---|
| T1 scheduled release | +15.5 [+1.6, +29.6] p 0.0634 (n 54/686) | +21.8 | +22.9 / +20.4 | up 3 bands, down 3 bands | 0 | 43 |
| T1_in release inside the bar | +17.1 [+1.9, +31.9] p 0.0684 (n 32/708) | +17.2 | +12.1 / +23.3 | up 1 band, down 1 band | 0 | 0 |
| T1_before release in the hour before | +25.5 [+8.3, +43.2] p 0.0182 (n 22/718) | +26.4 | +34.9 / +13.7 | up 1 band, down 1 band | 0 | 0 |
| T1_NFP NFP | +26.6 [+8.1, +44.6] p 0.0214 (n 22/718) | +26.4 | +32.2 / +19.5 | up 1 band, down 1 band | 0 | 0 |
| T1_CPI CPI | +12.3 [-4.7, +30.2] p 0.2380 (n 26/714) | +13.1 | +18.6 / +5.4 | up 2 bands, down 1 band | 0 | 16 |
| T1_FOMC FOMC | no estimate (n 6/734) INSUFF | +33.4 | -2.1 / +69.5 | up dropped, down dropped | 0 | 0 |
| T2 dollar moved with it (0.5) | -1.3 [-6.9, +4.3] p 0.7132 (n 271/469) | +4.8 | +10.3 / -2.1 | up 4 bands, down 4 bands | 0 | 0 |
| T2_025 dollar (0.25) | -2.2 [-7.5, +3.2] p 0.4964 (n 386/354) | +3.6 | +8.1 / -1.7 | up 4 bands, down 4 bands | 0 | 0 |
| T2_1 dollar (1.0) | +17.8 [+7.7, +27.3] p 0.0032 (n 106/634) | +25.8 | +31.0 / +19.7 | up 4 bands, down 4 bands | 0 | 21 |
| T2_EUR EUR/USD alone (0.5) | -0.1 [-5.6, +5.4] p 0.9580 (n 324/416) | +4.6 | +9.2 / -0.9 | up 4 bands, down 4 bands | 0 | 0 |
| T3 with the big trend | +1.1 [-5.0, +7.3] p 0.7964 (n 438/284) | +3.3 | +0.4 / +4.4 | up 4 bands, down 4 bands | 18 | 0 |
| T4 quiet before | +6.0 [+1.0, +10.9] p 0.0482 (n 381/359) | +5.6 | +6.0 / +5.9 | up 4 bands, down 4 bands | 0 | 0 |
| T5_Asia session Asia | +2.6 [-5.0, +10.4] p 0.5762 (n 131/604) | -1.7 | -3.4 / -0.2 | up 4 bands, down 4 bands | 5 | 4 |
| T5_London session London | +4.4 [-2.6, +11.4] p 0.3132 (n 178/557) | +4.0 | +13.4 / -9.0 | up 4 bands, down 4 bands | 5 | 0 |
| T5_NY session New York | -5.3 [-11.3, +0.7] p 0.1394 (n 426/309) | -2.0 | -8.0 / +6.9 | up 4 bands, down 4 bands | 5 | 0 |
| T6 big move, no scheduled news | +3.8 [-3.0, +10.4] p 0.3710 (n 288/452) | +19.6 | +22.7 / +17.6 | up 4 bands, down 4 bands | 0 | 0 |
| T2 up breaks only | +3.4 [-4.6, +11.4] p 0.4772 (n 150/262) | +10.3 | | up 4 bands, down dropped | 0 | 0 |
| T2 down breaks only | -7.2 [-14.7, +0.5] p 0.1212 (n 121/207) | -2.1 | | up dropped, down 4 bands | 0 | 0 |
| T3 up breaks only | -0.2 [-8.7, +8.3] p 0.9574 (n 282/118) | +0.4 | | up 4 bands, down dropped | 12 | 0 |
| T3 down breaks only | +2.8 [-5.6, +11.4] p 0.6000 (n 156/166) | +4.4 | | up dropped, down 4 bands | 6 | 0 |
| T2 year 2006 | -10.2 [-28.4, +4.4] p 0.2062 (n 33/41) | -0.2 | +0.0 / -5.5 | up 2 bands, down 2 bands | 0 | 500 |
| T2 year 2007 | +18.5 [+1.7, +37.5] p 0.0690 (n 43/55) | +20.8 | +30.2 / +0.0 | up 3 bands, down 1 band | 0 | 28 |
| T2 year 2008 | -23.7 [-40.9, -8.4] p 0.0162 (n 43/52) | -24.4 | -18.3 / -30.4 | up 2 bands, down 2 bands | 0 | 46 |
| T2 year 2009 | +2.8 [-12.6, +20.2] p 0.7260 (n 30/65) | +3.6 | +8.3 / -0.5 | up 2 bands, down 2 bands | 0 | 261 |
| T2 year 2010 | -11.3 [-31.3, +6.4] p 0.2756 (n 37/64) | -8.5 | -7.4 / -10.7 | up 3 bands, down 2 bands | 0 | 389 |
| T2 year 2011 | +9.6 [-6.5, +25.3] p 0.3176 (n 28/67) | +10.0 | +5.6 / +17.9 | up 2 bands, down 1 band | 0 | 86 |
| T2 year 2012 | +5.0 [-5.9, +16.3] p 0.4532 (n 31/64) | +10.4 | +8.6 / +11.2 | up 2 bands, down 2 bands | 0 | 106 |
| T2 year 2013 | +29.5 [+9.6, +47.4] p 0.0198 (n 26/61) | +24.3 | +45.0 / +18.5 | up 1 band, down 1 band | 0 | 2 |
| T3 year 2006 | -7.9 [-23.3, +12.7] (n 31/25) INSUFF | -10.2 | -6.2 / -12.5 | up 2 bands, down 1 band | 18 | 986 |
| T3 year 2007 | +1.8 [-12.0, +14.1] p 0.9329 (n 64/34) | +14.5 | -0.9 / +11.4 | up 2 bands, down 1 band | 0 | 1305 |
| T3 year 2008 | -2.9 [-19.1, +16.9] p 0.7580 (n 54/41) | -4.4 | +3.2 / -12.3 | up 4 bands, down 3 bands | 0 | 1405 |
| T3 year 2009 | -5.4 [-24.0, +14.5] p 0.5879 (n 52/43) | -2.5 | -0.6 / -11.4 | up 1 band, down 1 band | 0 | 310 |
| T3 year 2010 | -16.8 [-53.7, +22.0] p 0.3038 (n 67/34) | +0.4 | -26.1 / +0.0 | up 1 band, down 1 band | 0 | 457 |
| T3 year 2011 | -0.9 [-53.3, +27.9] p 0.8880 (n 66/29) | +6.8 | -12.7 / +13.9 | up 1 band, down 2 bands | 0 | 508 |
| T3 year 2012 | +6.8 [-11.3, +22.7] p 0.5083 (n 53/42) | +6.9 | -0.5 / +14.6 | up 1 band, down 2 bands | 0 | 95 |
| T3 year 2013 | -16.1 [-32.5, +27.4] p 0.2197 (n 51/36) | +5.9 | +4.4 / -30.5 | up 1 band, down 1 band | 0 | 1302 |

**Q1: how often each tag is at a break, against its baseline.** Raw ratio = tagged breaks / the count expected from each tag's share of all bars (by direction). Null = the same ratio on 200 joint shuffles of gold's and the dollar legs' bar moves (median, 5th-95th).

| tag | tagged / breaks | raw ratio [90%] | shuffled-return null |
|---|---|---|---|
| T1 scheduled release | 54 / 740 | 2.27 [1.88, 2.66] | clock-matched below |
| T2 dollar moved with it (0.5) | 271 / 740 | 3.15 [2.87, 3.43] | 3.04 (2.84-3.33) |
| T3 with the big trend | 438 / 722 | 1.18 [1.13, 1.24] | n/a |
| T4 quiet before | 381 / 740 | 1.54 [1.46, 1.63] | 1.50 (1.44-1.58) |
| T6 big move, no scheduled news | 288 / 740 | 5.76 [5.39, 6.15] | 4.52 (4.19-4.79) |

- **T1 clock-matched (R57's method):** release bars 389 with 54 breaks; same-weekday, same-clock bars in weeks with no release that weekday 3574 with 371 breaks; break-rate ratio 1.34 [1.09, 1.60].
- **Held share with no structure** (the same shuffles): median 28.6% (5th-95th 25.9-31.8%), against the real 33.5%.

**Q3 split** (first bucket that fits; a tag that cannot be computed counts as not set): scheduled release 7.3% (held 54%); the dollar moved with it 31.6% (held 32%); big move, no scheduled news 22.6% (held 46%); with the big trend after a quiet range 13.0% (held 27%); none of these 25.5% (held 21%).
- Overlap T1 x T2: both 37, T1 only 17, T2 only 234, neither 452.
- Overlap T2 x T6: both 121, T2 only 150, T6 only 167, neither 302.
- T2 by leg (share of T2 breaks where that pair alone moved 0.5 ATR against the break): USD_JPY 68%, EUR_USD 86%, AUD_USD 77%; T2 not computable on 0 breaks.
- T1 week-shift placebo (98 shifts of 4-52 weeks): the real size beats 95 of 98.

## STUDY D (descriptive except the 2 cells above)

Graded breaks 151 (up 82, down 69); held share 57.0%.

| tag | stratified [90%] (n with/without) | raw pooled | within up / down (raw) | bands | not computable | resamples with a stratum left out |
|---|---|---|---|---|---|---|
| T1 scheduled release | +11.9 [-10.1, +30.6] (n 17/134) INSUFF | +15.4 | +13.3 / +15.2 | up 2 bands, down 1 band | 0 | 105 |
| T2 dollar moved with it (0.5) | +3.9 [-9.0, +17.6] p 0.5852 (n 55/96) | +7.7 | +14.7 / -2.8 | up 2 bands, down 2 bands | 0 | 1 |
| T2_025 dollar (0.25) | -1.2 [-13.7, +11.5] p 0.8812 (n 90/61) | +2.0 | +7.8 / -5.0 | up 2 bands, down 2 bands | 0 | 0 |
| T2_1 dollar (1.0) | no estimate (n 7/144) INSUFF | +0.2 | -1.7 / +6.9 | up dropped, down dropped | 0 | 0 |
| T2_EUR EUR/USD alone (0.5) | -9.6 [-23.8, +4.0] p 0.2604 (n 67/84) | -8.5 | +2.1 / -20.4 | up 2 bands, down 2 bands | 0 | 0 |
| T3 with the big trend | +3.0 [-8.9, +15.8] p 0.6780 (n 97/51) | +11.8 | -15.0 / +24.3 | up 2 bands, down 2 bands | 3 | 35 |
| T4 quiet before | +19.4 [+9.5, +30.0] p 0.0022 (n 70/81) | +13.7 | +19.9 / +17.9 | up 2 bands, down 2 bands | 0 | 0 |
| T5_Asia session Asia | +26.4 [+11.4, +41.0] p 0.0056 (n 30/121) | +32.9 | +25.2 / +41.2 | up 2 bands, down 2 bands | 0 | 55 |
| T5_London session London | -28.4 [-46.1, -9.1] p 0.0182 (n 28/123) | -26.1 | -26.8 / -30.1 | up 1 band, down 2 bands | 0 | 132 |
| T5_NY session New York | -1.7 [-13.0, +9.3] p 0.7656 (n 93/58) | -5.5 | +1.1 / -10.0 | up 2 bands, down 2 bands | 0 | 0 |
| T6 big move, no scheduled news | +21.7 [+1.5, +38.8] p 0.0796 (n 21/130) | +16.8 | +21.3 / +22.3 | up 1 band, down 1 band | 0 | 6 |
| T7 real yields against the break | +5.2 [-11.5, +21.9] p 0.6192 (n 32/119) | +7.0 | +5.0 / +8.2 | up 2 bands, down 1 band | 0 | 5 |
| T2 up breaks only | +10.9 [-6.1, +29.2] p 0.2876 (n 31/51) | +14.7 | | up 2 bands, down dropped | 0 | 0 |
| T2 down breaks only | -4.4 [-21.9, +13.6] p 0.7260 (n 24/45) | -2.8 | | up dropped, down 2 bands | 0 | 1 |
| T3 up breaks only | -13.6 [-30.6, +3.8] (n 61/19) INSUFF | -15.0 | | up 2 bands, down dropped | 2 | 35 |
| T3 down breaks only | +22.7 [+5.9, +38.9] p 0.0290 (n 36/32) | +24.3 | | up dropped, down 2 bands | 1 | 0 |

**Q1: how often each tag is at a break, against its baseline.** Raw ratio = tagged breaks / the count expected from each tag's share of all bars (by direction). Null = the same ratio on 200 joint shuffles of gold's and the dollar legs' bar moves (median, 5th-95th).

| tag | tagged / breaks | raw ratio [90%] | shuffled-return null |
|---|---|---|---|
| T1 scheduled release | 17 / 151 | 1.14 [0.76, 1.53] | clock-matched below |
| T2 dollar moved with it (0.5) | 55 / 151 | 2.79 [2.21, 3.37] | 2.65 (2.14-3.14) |
| T3 with the big trend | 97 / 148 | 1.29 [1.19, 1.40] | n/a |
| T4 quiet before | 70 / 151 | 1.39 [1.20, 1.57] | 1.43 (1.29-1.61) |
| T6 big move, no scheduled news | 21 / 151 | 3.78 [2.79, 4.86] | 3.88 (3.12-4.80) |

- **T1 clock-matched (R57's method):** release bars 199 with 17 breaks; same-weekday, same-clock bars in weeks with no release that weekday 1421 with 113 breaks; break-rate ratio 1.07 [0.71, 1.48].
- **Held share with no structure** (the same shuffles): median 54.4% (5th-95th 47.6-61.2%), against the real 57.0%.

**Q3 split** (first bucket that fits; a tag that cannot be computed counts as not set): scheduled release 11.3% (held 71%); the dollar moved with it 31.1% (held 60%); big move, no scheduled news 9.3% (held 79%); with the big trend after a quiet range 11.3% (held 59%); none of these 37.1% (held 45%).
- Overlap T1 x T2: both 8, T1 only 9, T2 only 47, neither 87.
- Overlap T2 x T6: both 7, T2 only 48, T6 only 14, neither 82.
- T2 by leg (share of T2 breaks where that pair alone moved 0.5 ATR against the break): USD_JPY 56%, EUR_USD 85%, AUD_USD 76%; T2 not computable on 0 breaks.
- Real yields: 75 sessions with no value (bond holidays and the like); 75 changes span more than one gold session.

## USED H4 (descriptive except the 2 cells above)

Graded breaks 519 (up 289, down 230); held share 29.5%.

| tag | stratified [90%] (n with/without) | raw pooled | within up / down (raw) | bands | not computable | resamples with a stratum left out |
|---|---|---|---|---|---|---|
| T1 scheduled release | +5.5 [-7.3, +18.6] p 0.5022 (n 51/468) | +8.6 | +9.8 / +5.7 | up 4 bands, down 3 bands | 0 | 196 |
| T1_in release inside the bar | +11.2 [-4.3, +27.5] p 0.2576 (n 32/487) | +15.2 | +7.3 / +26.6 | up 2 bands, down 2 bands | 0 | 52 |
| T1_before release in the hour before | -4.3 [-18.0, +9.4] (n 19/500) INSUFF | -3.3 | +12.7 / -25.7 | up 1 band, down 1 band | 0 | 7 |
| T1_NFP NFP | +15.6 [-4.6, +35.7] p 0.2102 (n 20/499) | +16.1 | +17.5 / +13.2 | up 2 bands, down 1 band | 0 | 35 |
| T1_CPI CPI | -0.7 [-16.1, +15.7] p 0.9072 (n 23/496) | +1.0 | +10.1 / -14.2 | up 1 band, down 1 band | 0 | 1 |
| T1_FOMC FOMC | -13.5 [-36.8, +21.6] (n 8/511) INSUFF | +8.1 | -13.5 / +42.4 | up 1 band, down dropped | 0 | 51 |
| T2 dollar moved with it (0.5) | +5.4 [-1.1, +11.7] p 0.1794 (n 250/269) | +7.9 | +6.2 / +10.9 | up 4 bands, down 4 bands | 0 | 0 |
| T2_025 dollar (0.25) | +3.0 [-4.1, +9.5] p 0.4850 (n 322/197) | +5.0 | +6.5 / +4.5 | up 4 bands, down 4 bands | 0 | 0 |
| T2_1 dollar (1.0) | +3.2 [-5.1, +11.6] p 0.5464 (n 118/401) | +6.8 | +1.5 / +13.6 | up 4 bands, down 4 bands | 0 | 0 |
| T2_EUR EUR/USD alone (0.5) | +8.2 [+1.7, +14.6] p 0.0406 (n 234/285) | +10.9 | +5.4 / +18.7 | up 4 bands, down 4 bands | 0 | 0 |
| T3 with the big trend | +0.4 [-7.6, +8.3] p 0.9444 (n 288/210) | +3.3 | +1.2 / -0.1 | up 4 bands, down 4 bands | 21 | 1 |
| T4 quiet before | +4.9 [-0.9, +10.8] p 0.1728 (n 263/256) | +4.2 | +9.0 / +0.1 | up 4 bands, down 4 bands | 0 | 0 |
| T5_Asia session Asia | +1.4 [-7.1, +10.2] p 0.8004 (n 126/393) | +3.0 | +5.2 / -4.1 | up 4 bands, down 2 bands | 0 | 3 |
| T5_London session London | -1.9 [-10.2, +6.5] p 0.6900 (n 96/423) | -2.9 | -5.6 / +0.9 | up 4 bands, down 4 bands | 0 | 7 |
| T5_NY session New York | -1.4 [-8.2, +5.1] p 0.7224 (n 297/222) | -0.4 | -1.1 / +1.9 | up 4 bands, down 4 bands | 0 | 0 |
| T6 big move, no scheduled news | -1.7 [-10.7, +8.2] p 0.7818 (n 138/381) | +9.2 | +12.3 / +8.7 | up 3 bands, down 4 bands | 0 | 0 |
| T2 up breaks only | +1.5 [-7.1, +10.1] p 0.7850 (n 134/155) | +6.2 | | up 4 bands, down dropped | 0 | 0 |
| T2 down breaks only | +10.3 [+0.0, +19.9] p 0.0998 (n 116/114) | +10.9 | | up dropped, down 4 bands | 0 | 0 |
| T3 up breaks only | -0.1 [-12.4, +11.8] p 0.9898 (n 199/77) | +1.2 | | up 4 bands, down dropped | 13 | 1 |
| T3 down breaks only | +0.9 [-9.7, +12.2] p 0.9334 (n 89/133) | -0.1 | | up dropped, down 4 bands | 8 | 0 |
| T2 year 2021 | -4.7 [-16.8, +3.4] p 0.3179 (n 35/31) | -5.8 | +5.3 / -20.8 | up 2 bands, down 2 bands | 0 | 621 |
| T2 year 2022 | +2.9 [-10.1, +16.4] p 0.6492 (n 54/54) | +7.4 | -2.6 / +17.8 | up 2 bands, down 2 bands | 0 | 210 |
| T2 year 2023 | +9.5 [-3.4, +22.2] p 0.2128 (n 60/45) | +8.9 | +6.7 / +16.7 | up 3 bands, down 2 bands | 0 | 332 |
| T2 year 2024 | +1.9 [-15.7, +17.2] p 0.9528 (n 33/61) | +7.1 | +9.2 / +5.8 | up 3 bands, down 2 bands | 0 | 688 |
| T2 year 2025 | +8.3 [-11.6, +25.1] p 0.4682 (n 34/57) | +11.4 | +9.4 / +9.0 | up 2 bands, down 2 bands | 0 | 509 |
| T2 year 2026 | +24.6 [+2.3, +44.9] (n 34/21) INSUFF | +23.2 | +19.6 / +30.1 | up 1 band, down 1 band | 0 | 37 |
| T3 year 2021 | +3.5 [-32.9, +48.9] (n 25/20) INSUFF | -9.0 | +3.5 / -37.5 | up 1 band, down dropped | 21 | 199 |
| T3 year 2022 | -3.6 [-19.6, +12.9] p 0.6645 (n 61/47) | -3.1 | -8.4 / +0.8 | up 2 bands, down 2 bands | 0 | 198 |
| T3 year 2023 | -10.6 [-26.0, +8.4] p 0.3314 (n 62/43) | -5.1 | -7.9 / -8.0 | up 2 bands, down 2 bands | 0 | 421 |
| T3 year 2024 | no estimate (n 55/39) INSUFF | +9.7 | +33.3 / -23.7 | up dropped, down dropped | 0 | 0 |
| T3 year 2025 | no estimate (n 54/37) INSUFF | +21.0 | -5.8 / -20.0 | up dropped, down dropped | 0 | 0 |
| T3 year 2026 | +3.3 [-19.3, +31.9] (n 31/24) INSUFF | +1.2 | -10.0 / +17.5 | up 2 bands, down 1 band | 0 | 662 |

**Q1: how often each tag is at a break, against its baseline.** Raw ratio = tagged breaks / the count expected from each tag's share of all bars (by direction). Null = the same ratio on 200 joint shuffles of gold's and the dollar legs' bar moves (median, 5th-95th).

| tag | tagged / breaks | raw ratio [90%] | shuffled-return null |
|---|---|---|---|
| T1 scheduled release | 51 / 519 | 2.80 [2.30, 3.29] | clock-matched below |
| T2 dollar moved with it (0.5) | 250 / 519 | 3.35 [3.04, 3.67] | 2.83 (2.58-3.09) |
| T3 with the big trend | 288 / 498 | 1.11 [1.04, 1.18] | n/a |
| T4 quiet before | 263 / 519 | 1.52 [1.42, 1.62] | 1.54 (1.45-1.61) |
| T6 big move, no scheduled news | 138 / 519 | 5.25 [4.64, 5.87] | 4.50 (4.16-4.90) |

- **T1 clock-matched (R57's method):** release bars 293 with 51 breaks; same-weekday, same-clock bars in weeks with no release that weekday 2360 with 209 breaks; break-rate ratio 1.97 [1.58, 2.38].
- **Held share with no structure** (the same shuffles): median 28.5% (5th-95th 25.3-32.0%), against the real 29.5%.

**Q3 split** (first bucket that fits; a tag that cannot be computed counts as not set): scheduled release 9.8% (held 37%); the dollar moved with it 39.3% (held 32%); big move, no scheduled news 10.0% (held 33%); with the big trend after a quiet range 12.9% (held 34%); none of these 27.9% (held 20%).
- Overlap T1 x T2: both 46, T1 only 5, T2 only 204, neither 264.
- Overlap T2 x T6: both 86, T2 only 164, T6 only 52, neither 217.
- T2 by leg (share of T2 breaks where that pair alone moved 0.5 ATR against the break): USD_JPY 76%, EUR_USD 82%, AUD_USD 80%; T2 not computable on 0 breaks.

## USED D (descriptive except the 2 cells above)

Graded breaks 96 (up 59, down 37); held share 55.2%.

| tag | stratified [90%] (n with/without) | raw pooled | within up / down (raw) | bands | not computable | resamples with a stratum left out |
|---|---|---|---|---|---|---|
| T1 scheduled release | +3.3 [-13.1, +23.4] (n 19/77) INSUFF | +3.3 | +0.9 / +7.1 | up 1 band, down 1 band | 0 | 1 |
| T2 dollar moved with it (0.5) | -9.6 [-24.0, +4.9] p 0.2596 (n 36/60) | -3.9 | -3.0 / -2.6 | up 2 bands, down 1 band | 0 | 13 |
| T2_025 dollar (0.25) | +1.3 [-16.5, +18.5] p 0.9552 (n 59/37) | +1.9 | +5.8 / -3.8 | up 2 bands, down 1 band | 0 | 4 |
| T2_1 dollar (1.0) | +9.0 [-8.4, +29.3] (n 15/81) INSUFF | +5.7 | +15.7 / -1.7 | up 1 band, down 1 band | 0 | 9 |
| T2_EUR EUR/USD alone (0.5) | -1.5 [-15.5, +12.0] p 0.8516 (n 40/56) | -0.4 | +1.2 / -2.4 | up 2 bands, down 1 band | 0 | 2 |
| T3 with the big trend | +15.3 [-8.7, +36.5] p 0.2796 (n 61/32) | +16.9 | +5.2 / +27.9 | up 2 bands, down 2 bands | 3 | 250 |
| T4 quiet before | +22.6 [+11.9, +34.5] p 0.0010 (n 45/51) | +21.6 | +26.7 / +19.1 | up 2 bands, down 1 band | 0 | 2 |
| T5_Asia session Asia | +17.8 [-4.9, +38.6] p 0.2190 (n 27/69) | +26.2 | +15.9 / +46.1 | up 2 bands, down 1 band | 0 | 13 |
| T5_London session London | -1.6 [-57.1, +43.3] (n 9/87) INSUFF | -11.9 | -25.6 / -1.6 | up dropped, down 1 band | 0 | 28 |
| T5_NY session New York | -9.7 [-31.3, +12.5] p 0.4884 (n 60/36) | -18.3 | -9.6 / -32.3 | up 2 bands, down 2 bands | 0 | 159 |
| T6 big move, no scheduled news | no estimate (n 6/90) INSUFF | +12.2 | +9.5 / +16.7 | up dropped, down dropped | 0 | 0 |
| T7 real yields against the break | -11.4 [-25.5, +4.5] p 0.2350 (n 37/59) | -10.7 | -4.0 / -18.8 | up 2 bands, down 1 band | 0 | 10 |
| T2 up breaks only | -13.9 [-37.0, +7.9] (n 18/41) INSUFF | -3.0 | | up 2 bands, down dropped | 0 | 13 |
| T2 down breaks only | -2.6 [-26.7, +19.6] (n 18/19) INSUFF | -2.6 | | up dropped, down 1 band | 0 | 0 |
| T3 up breaks only | +7.6 [-28.1, +39.6] (n 44/13) INSUFF | +5.2 | | up 2 bands, down dropped | 2 | 66 |
| T3 down breaks only | +27.4 [-3.3, +57.6] (n 17/19) INSUFF | +27.9 | | up dropped, down 2 bands | 1 | 190 |

**Q1: how often each tag is at a break, against its baseline.** Raw ratio = tagged breaks / the count expected from each tag's share of all bars (by direction). Null = the same ratio on 200 joint shuffles of gold's and the dollar legs' bar moves (median, 5th-95th).

| tag | tagged / breaks | raw ratio [90%] | shuffled-return null |
|---|---|---|---|
| T1 scheduled release | 19 / 96 | 1.66 [1.08, 2.24] | clock-matched below |
| T2 dollar moved with it (0.5) | 36 / 96 | 2.37 [1.82, 2.92] | 2.61 (2.02-3.05) |
| T3 with the big trend | 61 / 93 | 1.21 [1.08, 1.35] | n/a |
| T4 quiet before | 45 / 96 | 1.41 [1.19, 1.62] | 1.47 (1.28-1.66) |
| T6 big move, no scheduled news | 6 / 96 | 2.04 [0.63, 3.89] | 4.05 (3.01-5.19) |

- **T1 clock-matched (R57's method):** release bars 167 with 19 breaks; same-weekday, same-clock bars in weeks with no release that weekday 945 with 58 breaks; break-rate ratio 1.85 [1.10, 2.83].
- **Held share with no structure** (the same shuffles): median 55.4% (5th-95th 46.8-61.9%), against the real 55.2%.

**Q3 split** (first bucket that fits; a tag that cannot be computed counts as not set): scheduled release 19.8% (held 58%); the dollar moved with it 22.9% (held 50%); big move, no scheduled news 2.1% (held 50%); with the big trend after a quiet range 14.6% (held 79%); none of these 40.6% (held 49%).
- Overlap T1 x T2: both 14, T1 only 5, T2 only 22, neither 55.
- Overlap T2 x T6: both 4, T2 only 32, T6 only 2, neither 58.
- T2 by leg (share of T2 breaks where that pair alone moved 0.5 ATR against the break): USD_JPY 81%, EUR_USD 89%, AUD_USD 86%; T2 not computable on 0 breaks.
- Real yields: 47 sessions with no value (bond holidays and the like); 47 changes span more than one gold session.

## Chance check

Descriptive cells with an interval: 78. Intervals excluding zero: 17; expected by chance about 8 (cells x 0.10). Descriptive cells are not evidence.

**Limits:** a coincidence is not a cause. Unscheduled news is not in any data on disk; T6 only flags a big move with no scheduled release. 2021-2026 (USED) has been looked at many times; a STUDY/USED mismatch for the dollar or real yields may reflect a change in how gold relates to them after 2022, not noise. Positioning data (COT, ETF flows) is not on disk.
