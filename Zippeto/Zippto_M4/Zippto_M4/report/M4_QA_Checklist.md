# M4 Quality Assurance Checklist

Each line says what was checked and where the evidence is. Status reflects checks that were executed.

| # | Check | Status | Evidence |
|---|---|---|---|
| 1 | All figures reconcile with source data | PASS | 24/24 validation checks (`tables/validation_checks.csv`): customer-level orders, GMV and contribution tie to the order file; weekly totals tie to overall totals |
| 2 | Python and SQL agree | PASS | 246 values, 0 mismatches (`tables/sql_python_comparison.csv`, MySQL 8.0.46 executed) |
| 3 | Denominators correct and reported | PASS | every table states its denominator; all outcome rates use all 42,000 assigned customers |
| 4 | Intention-to-treat followed | PASS | zero-order customers retained (33,032 customers with no night order); no redemption-based comparison |
| 5 | Order rows never treated as independent | PASS | customer-level means; AOV, per-order and refund metrics use customer-clustered bootstrap; weekly models use customer-clustered errors |
| 6 | Statistical tests appropriate | PASS | two-proportion z, Welch t, bootstrap, clustered OLS; Holm for the primary family; Bonferroni threshold stated for subgroup tests |
| 7 | Randomisation audited | PASS | SRM p = 0.339; max |SMD| = 0.031; assignment unique; fee policy 100% followed |
| 8 | Charts use calculated values | PASS | `code/m4_charts.py` reads only `tables/*.csv` and `results.json`; no typed-in values |
| 9 | Conclusions match the evidence | PASS | the report build asserts the direction and significance of every headline claim (the build fails otherwise) |
| 10 | M1/M2/M3 definitions consistent | PASS | night = hour < 4 IST; net revenue, rider and packaging costs per M2; refunds on the original order; M3 headline numbers (0.7467 vs 0.6501; Rs 27.82 vs Rs 40.30) reproduced |
| 11 | Observed results separated from simulations | PASS | fee scenarios, network simulation, refund scenario and allocation sensitivity are labelled as simulations or scenarios |
| 12 | Assumptions and limitations documented | PASS | report sections 7.3 and 20 |
| 13 | Missing analyses disclosed | PASS | historical night behaviour and device/channel covariates unavailable; fees other than Rs 0 and Rs 25 untested; no data beyond 8 weeks |
| 14 | Fixed costs kept separate from the randomised comparison | PASS | section 13 (network simulation and allocation sensitivity only) |
| 15 | Weekly analysis uses a fixed cohort and complete weeks | PASS | 42,000 customers x 8 complete weeks (336,000-row panel, reconciled) |

Limit of this check: the M1, M2 and M3 reports were not re-audited beyond the figures M4 reproduces (customer-level orders, GMV and contribution match M2 and M3 exactly).
