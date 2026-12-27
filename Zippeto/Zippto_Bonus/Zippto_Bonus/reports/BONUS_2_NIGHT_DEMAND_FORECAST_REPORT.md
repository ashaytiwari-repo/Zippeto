% Bonus 2: Four-week night demand forecast

## Executive summary
**14,174 delivered night orders** are expected from 23 Nov to 20 Dec 2026 (daily-bound range 13,341-15,008). Selected model: **Simple exp. smoothing**, backtest WAPE 2.7%.

## Data and exploration
56 complete days, no missing dates; zero-order days kept: 0. Daily mean 524, standard deviation 30, range 447-635. Days beyond 3 SD: 1. Stores average 22.1-46.2 orders a night. Store operating logs do not exist.

Weekly totals: 3,946, 3,766, 3,791, 3,560, 3,538, 3,637, 3,567, 3,538. Day-of-week means: Fri 526, Mon 517, Sat 521, Sun 526, Thu 510, Tue 530, Wed 538.

## Method and validation
Rolling chronological origins at days 28, 35 and 42, 14 days each. The baseline is a 7-day moving average. Intervals are approximate 80%, from backtest error widening with horizon.

| model | MAE | RMSE | WAPE | bias |
|---|---|---|---|---|
| Simple exp. smoothing | 13.795 | 19.099 | 0.027 | -2.444 |
| MA7 (baseline) | 15.279 | 19.844 | 0.030 | 0.333 |
| Holt-Winters weekly | 17.750 | 20.827 | 0.035 | 0.593 |
| Holt damped | 20.940 | 25.111 | 0.041 | 12.847 |
| Seasonal naive | 21.048 | 27.163 | 0.041 | 0.333 |

![](b2c.png)
![](b2b.png)
![](b2d.png)

## 28-day forecast
![](b2a.png)
![](b2e.png)

| date | forecast | low_80 | high_80 |
|---|---|---|---|
| 2026-11-23 | 506.000 | 482.000 | 531.000 |
| 2026-11-24 | 506.000 | 481.000 | 531.000 |
| 2026-11-25 | 506.000 | 481.000 | 532.000 |
| 2026-11-26 | 506.000 | 480.000 | 532.000 |
| 2026-11-27 | 506.000 | 480.000 | 532.000 |
| 2026-11-28 | 506.000 | 480.000 | 533.000 |
| 2026-11-29 | 506.000 | 479.000 | 533.000 |
| 2026-11-30 | 506.000 | 479.000 | 534.000 |
| 2026-12-01 | 506.000 | 478.000 | 534.000 |
| 2026-12-02 | 506.000 | 478.000 | 534.000 |
| 2026-12-03 | 506.000 | 478.000 | 535.000 |
| 2026-12-04 | 506.000 | 477.000 | 535.000 |
| 2026-12-05 | 506.000 | 477.000 | 536.000 |
| 2026-12-06 | 506.000 | 476.000 | 536.000 |
| 2026-12-07 | 506.000 | 476.000 | 536.000 |
| 2026-12-08 | 506.000 | 476.000 | 537.000 |
| 2026-12-09 | 506.000 | 475.000 | 537.000 |
| 2026-12-10 | 506.000 | 475.000 | 537.000 |
| 2026-12-11 | 506.000 | 475.000 | 538.000 |
| 2026-12-12 | 506.000 | 474.000 | 538.000 |
| 2026-12-13 | 506.000 | 474.000 | 538.000 |
| 2026-12-14 | 506.000 | 474.000 | 539.000 |
| 2026-12-15 | 506.000 | 473.000 | 539.000 |
| 2026-12-16 | 506.000 | 473.000 | 539.000 |
| 2026-12-17 | 506.000 | 473.000 | 540.000 |
| 2026-12-18 | 506.000 | 472.000 | 540.000 |
| 2026-12-19 | 506.000 | 472.000 | 540.000 |
| 2026-12-20 | 506.000 | 472.000 | 541.000 |

## Operational and financial implications
| scenario | orders | per_store_night | contribution_after_fixed |
|---|---|---|---|
| Low | 13,341.000 | 29.800 | -380,566.500 |
| Expected | 14,174.500 | 31.600 | -339,967.800 |
| High | 15,007.900 | 33.500 | -299,369.100 |

Demand per store-night is below the 47-order break-even in every scenario, assuming unchanged per-order economics (Rs 48.71 before store cost). Plan rider rosters and night inventory around the city shares above; no rider-capacity data exists, so no headcount is proposed.

## Limitations
Only eight weeks, including the launch and a live experiment: seasonality, holidays and a change of fee policy (such as restoring Rs 25) are not modelled. Longer horizons are less tested than 14 days. Summed daily bounds are wider than a true interval for the total.

## Recommendations and conclusion
Re-fit weekly, especially after the fee change, and compare actuals with the low bound.
