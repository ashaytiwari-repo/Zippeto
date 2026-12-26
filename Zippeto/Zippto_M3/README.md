# Zippto Night Owl: M3 Business Questions and SQL

Answers to all 12 business questions, each computed in Python and in MySQL 8.0 (executed), with the report in `report/`.

## Layout
- `report/M3_Business_Questions_Report.md` / `.pdf`: full report (answers, methods, SQL, insights, validation, limitations)
- `sql/00_setup.sql` (tables, loads, shared views) and `sql/q01 ... q12`: one MySQL 8.0 query file per question
- `code/m3_answers.py` (Python answers + charts), `code/m3_extras.py` (supporting numbers), `code/run_sql_compare.py` (runs the SQL and compares), `code/build_m3_report.py`
- `tables/`: result tables, `answers.json`, `sql_results/` (raw SQL outputs), `sql_python_comparison.csv`, `crosscheck_m1_m2.csv`
- `inputs/`: M1 cleaned files (unmodified), raw orders.csv, cost files

## Run
    pip install pandas numpy matplotlib
    python code/m3_answers.py && python code/m3_extras.py
    python code/run_sql_compare.py     # needs MySQL 8.0 (mysqld) installed; loads data, runs every SQL file, compares
    python code/build_m3_report.py
To run the SQL by hand: `mysql --local-infile=1 -u root < sql/00_setup.sql`, then each `sql/qNN_*.sql` against database `zippto_m3`.
