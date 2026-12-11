# ARRIVAL fire-rate calibration (verbatim output, gold only)

Spec §13/§15 (addendum 3f83bcc, before any count). Script: studies/ccd1_arrival_calibration.py. Run through scripts/reality_run.py --no-env; project unchanged by hash. Counts only, no outcome.

2026-12-10: the run also counted two other instruments; their lines and columns,
and the combined totals built from them, were removed with them. The gold column is
the run's own figures, unchanged; the script now prints that column only and was
re-run on the same files with an identical gold column. The calendar-weeks figure
below spans every instrument's bars as originally run (the gold-only run prints
280.1); the per-week rates divide by the 281 trading weeks in both.

```
# ARRIVAL fire-rate calibration (spec §13/§15, addendum 3f83bcc); counts only, no outcome

XAU_USD: hourly bars 31816 (2021-04-26 -> 2026-09-09); levels per bar median 25, max 35
span 2021-04-26 -> 2026-09-09: 280.3 calendar weeks, 281 trading weeks

| Level list | Tolerance (ATR) | Gold / week |
|---|---|---|
| all five | 0.05 | 6.1 |
| all five | 0.10 | 7.0 |
| all five | 0.15 | 7.9 |
| all five | 0.20 | 8.9 |
| no 4-hour swings | 0.05 | 4.4 |
| no 4-hour swings | 0.10 | 5.0 |
| no 4-hour swings | 0.15 | 5.7 |
| no 4-hour swings | 0.20 | 6.5 |
| no prior session | 0.05 | 5.6 |
| no prior session | 0.10 | 6.3 |
| no prior session | 0.15 | 7.2 |
| no prior session | 0.20 | 8.1 |
| daily swings + prior week | 0.05 | 2.1 |
| daily swings + prior week | 0.10 | 2.4 |
| daily swings + prior week | 0.15 | 2.7 |
| daily swings + prior week | 0.20 | 3.0 |
```
## Spot-check (gold, daily swings + prior week, tolerance 0.10; fires 100-102 against the raw bars)

```
2022-02-24 19:00:00+00:00 bar H/L 1920.39 1878.095 ATR 22.97 tol 2.297
   level D1 D121 1912.785 | last close >=0.5 ATR away: 2022-02-24 15:00:00+00:00 1928.866
   level D1 D125 1916.615 | last close >=0.5 ATR away: 2022-02-24 15:00:00+00:00 1928.866
   level PWEEK PWH(2022, 7) 1902.545 | last close >=0.5 ATR away: 2022-02-24 18:00:00+00:00 1920.24
2022-02-24 23:00:00+00:00 bar H/L 1913.746 1904.1 ATR 28.233 tol 2.823
   level D1 D121 1912.785 | last close >=0.5 ATR away: 2022-02-24 20:00:00+00:00 1898.186
   level PWEEK PWH(2022, 7) 1902.545 | last close >=0.5 ATR away: 2022-02-24 19:00:00+00:00 1888.19
2022-02-25 01:00:00+00:00 bar H/L 1921.91 1906.38 ATR 28.233 tol 2.823
   level D1 D121 1912.785 | last close >=0.5 ATR away: 2022-02-24 20:00:00+00:00 1898.186
   level D1 D125 1916.615 | last close >=0.5 ATR away: 2022-02-24 20:00:00+00:00 1898.186
```

## HEADS-UP estimate (no 2021-2026 calendar history exists; live calendar.csv, week of 2026-11-16, read-only)

- Gold only (US releases): 3 times; 1 inside the window; 2 separate + 5 morning = **7 a week**.
- One week only: an estimate, not a calibration.
