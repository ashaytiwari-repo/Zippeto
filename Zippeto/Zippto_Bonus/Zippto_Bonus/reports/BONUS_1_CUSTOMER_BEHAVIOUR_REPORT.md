% Bonus 1: Do night users order more during the day?

## Executive summary
Night users placed 3.44 day orders in 8 weeks against 3.44 for others (difference +0.00). Before launch the same gap was +0.05; the change-over-time gap is -0.05 (95% CI -0.11 to +0.01). Randomised free delivery changed day orders by +0.033 (p=0.28). Night delivery therefore shows **no basis for claiming it causes extra daytime business**; group differences are associations among self-selected customers.

## Objective and method
Customer-level analysis of all 42,000 customers over one common window (28 Sep-22 Nov). Day = 04:00-23:59 IST, night = 00:00-03:59. Customers with no orders stay in as zeros. Pre-launch = 3 Aug-27 Sep, also 8 weeks. Refunds are not deducted.

**Segments:** Non-night (0 night orders), Occasional (1-2), Frequent (3+). High-value: night users in the top quarter of night GMV. **Metrics:** per-customer means; AOV = GMV/orders; repeat = 2+ day orders among day buyers; retention = day order in weeks 7-8 given one in weeks 1-2; contribution = 22% x (GMV-discount) + fee - rider - Rs 7, before store cost.

## Segments
| index | Frequent (3+) | Non-night | Occasional (1-2) |
|---|---|---|---|
| customers | 5631 | 33032 | 3337 |
| day_orders | 3.440 | 3.437 | 3.437 |
| day_gmv | 1,977.285 | 1,978.021 | 1,975.295 |
| day_contribution | 333.914 | 334.102 | 333.828 |
| pre_day_orders | 3.478 | 3.399 | 3.413 |
| change | -0.038 | 0.038 | 0.024 |
| active_days | 7.154 | 3.283 | 4.800 |
| night_orders | 4.253 | 0.000 | 1.616 |
| total_contribution | 539.502 | 334.102 | 415.225 |
| retention | 0.607 | 0.604 | 0.615 |
| after_first_night_per_week | 0.432 | nan | 0.427 |
| day_aov | 574.752 | 575.457 | 574.678 |
| day_repeat | 0.805 | 0.801 | 0.803 |
| both_windows | 0.861 | 0.000 | 0.866 |

### High-value night users
| index | False | True |
|---|---|---|
| customers | 39758 | 2242 |
| day_orders | 3.437 | 3.442 |
| day_gmv | 1,977.951 | 1,973.364 |
| day_contribution | 334.107 | 333.141 |
| pre_day_orders | 3.409 | 3.450 |
| change | 0.029 | -0.008 |
| active_days | 3.688 | 8.085 |
| night_orders | 0.438 | 5.319 |
| total_contribution | 352.532 | 643.911 |
| retention | 0.605 | 0.601 |
| after_first_night_per_week | 0.431 | 0.430 |
| day_aov | 575.417 | 573.242 |
| day_repeat | 0.802 | 0.810 |
| both_windows | 0.146 | 0.858 |

## Treatment and control
| index | control | free_delivery |
|---|---|---|
| customers | 20902 | 21098 |
| day_orders | 3.421 | 3.454 |
| day_gmv | 1,963.944 | 1,991.340 |
| day_contribution | 331.537 | 336.550 |
| pre_day_orders | 3.414 | 3.408 |
| change | 0.007 | 0.046 |
| active_days | 3.865 | 3.979 |
| night_orders | 0.650 | 0.747 |
| total_contribution | 371.836 | 364.371 |
| retention | 0.611 | 0.599 |
| after_first_night_per_week | 0.424 | 0.437 |
| day_aov | 574.035 | 576.543 |
| day_repeat | 0.802 | 0.802 |
| both_windows | 0.183 | 0.186 |

## City and tenure
| city | user_type | customers | day_orders | pre_day_orders | day_contribution |
|---|---|---|---|---|---|
| Bengaluru | Night user | 3089 | 3.410 | 3.380 | 333.740 |
| Bengaluru | Non-night | 11285 | 3.380 | 3.360 | 327.000 |
| Gurugram | Night user | 1583 | 3.310 | 3.400 | 319.410 |
| Gurugram | Non-night | 5944 | 3.450 | 3.430 | 338.190 |
| Hyderabad | Night user | 1560 | 3.370 | 3.400 | 323.560 |
| Hyderabad | Non-night | 5898 | 3.450 | 3.410 | 335.720 |
| Mumbai | Night user | 2736 | 3.590 | 3.600 | 348.310 |
| Mumbai | Non-night | 9905 | 3.490 | 3.420 | 338.780 |

| tenure | user_type | customers | day_orders | pre_day_orders |
|---|---|---|---|---|
| Newest third | Night user | 2932 | 3.450 | 3.470 |
| Newest third | Non-night | 11152 | 3.430 | 3.410 |
| Middle third | Night user | 3049 | 3.530 | 3.460 |
| Middle third | Non-night | 10935 | 3.480 | 3.380 |
| Oldest third | Night user | 2987 | 3.340 | 3.430 |
| Oldest third | Non-night | 10945 | 3.410 | 3.400 |

## Statistical testing
Welch and Mann-Whitney tests on one value per customer, with 95% CI and Cohen's d.

| index | diff | lo | hi | welch_p | mannwhitney_p | cohen_d |
|---|---|---|---|---|---|---|
| Night vs non-night: day orders | 0.002 | -0.069 | 0.073 | 0.960 | 0.830 | 0.001 |
| Same, pre-launch (selection check) | 0.055 | -0.016 | 0.126 | 0.130 | 0.049 | 0.018 |
| Difference-in-change (post minus pre) | -0.053 | -0.114 | 0.008 | 0.089 | 0.067 | -0.020 |
| Free vs Rs25: day orders (randomised) | 0.033 | -0.026 | 0.091 | 0.275 | 0.919 | 0.011 |
| Free vs Rs25: day contribution (randomised) | 5.012 | -1.069 | 11.093 | 0.106 | 0.516 | 0.016 |

## Charts
![](b1a.png)
![](b1b.png)
![](b1c.png)
![](b1d.png)
![](b1e.png)
![](b1f.png)
![](b1g.png)
![](b1h.png)

## Limitations
Night use is self-chosen; difference-in-change assumes both groups would have moved alike, which cannot be verified. Day orders after a first night order are descriptive (exposure length differs). Eight weeks only.

## Recommendations and conclusion
Do not justify the night loss with assumed daytime halo. Test it directly by randomising access to night delivery, with day contribution as the outcome.
