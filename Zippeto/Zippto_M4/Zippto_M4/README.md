# Zippto Night Owl: M4 Experiment Readout

Randomised free-night-delivery experiment (42,000 customers, 8 weeks from 2026-09-28), analysed by intention to treat.
**Result:** free delivery did not change night conversion; it raised night orders per customer +14.9% over 8 weeks but the lift faded to about zero by week 8, and contribution per customer fell Rs 12.48 (-31.0%), every week. Recommendation: stop the blanket subsidy.

## Deliverables (`report/`)
- `M4_Experiment_Readout_Report.pdf` / `.md`: full 25-section readout (20 charts, 2 diagrams)
- `M4_Executive_Decision_Summary.pdf` / `.md`: one page for management
- `M4_Statistical_Results_Appendix.csv`: every major metric with effect, 95% CI, p-value, conclusion
- `M4_QA_Checklist.md`: quality assurance checklist
- `charts/`: all figures; `tables/`: every result table, `results.json`, customer-level ITT dataset, customer-week panel, `sql_results/`

## Reproduce
    pip install pandas numpy scipy statsmodels matplotlib
    python code/m4_analysis.py        # validation, ITT metrics, tests, bootstrap, weekly models, heterogeneity, economics
    python code/m4_charts.py          # charts
    python code/run_sql_compare_m4.py # needs MySQL 8.0 (mysqld): loads data, runs sql/m4_*.sql, compares with Python
    python code/build_m4_report.py    # report, summary, QA checklist, appendix
SQL by hand: `mysql --local-infile=1 -u root < sql/m4_00_setup.sql`, then each `sql/m4_0N_*.sql` against database `zippto_m4`.
PDFs: pandoc to HTML, then wkhtmltopdf. Inputs: M1 cleaned files (unmodified) in `inputs/m1_cleaned`, cost files in `inputs/cost`.
