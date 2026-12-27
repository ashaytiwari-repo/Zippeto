**ZIPPTO NIGHT OWL — M7: AI JUDGMENT**

*Where AI helped, how it was checked, and one place it was wrong. Based on the project work for M1 to M6.*

### 1. Where AI helped
- **Scale and speed.** Claude built the cleaning pipeline (340,249 raw rows to 316,981 delivered orders), the M2 contribution model, the SQL, the experiment analysis and the CFO memo, with reproducible code for each.
- **Catching traps in the data.** It found that refund rows are stamped exactly 6 hours after the order, so a refund's own time must not be used for night or day. Doing so shows a night refund rate of 3.63% instead of the correct 2.72%. It also noticed that no orders exist between 04:00 and 05:59, which broke an assumption in its own checks.
- **The most valuable finding.** The overall result "free delivery raised orders 14.9%" looked like a win. A week-by-week test showed the lift had faded to about zero by week 8 while the contribution loss stayed, which changed the recommendation to stop the subsidy.

### 2. How it was checked
- **Two implementations.** Every answer table was rebuilt in MySQL 8.0 and compared with Python: 342 values for M3 and 246 for M4, with no mismatches.
- **Against earlier reports.** 32 figures already stated in the M1 and M2 reports were recomputed from the data; all 32 matched.
- **Built-in tests.** Reconciliation (340,249 = 3,702 + 900 + 316,981 + 10,005 + 8,661), 27 validation checks in M2, 24 in M4, and report scripts that stop if a claim contradicts the numbers.
- **Traceability.** Every figure in the CFO memo is listed with its source file (45 rows).
- **Limit of these checks.** Python and SQL share the same definitions, so they catch coding errors, not wrong definitions. The mapping "legacy POS = UTC" is inferred from the data, and the M5 dashboard was never supplied. The memo says so.

### 3. One place it was wrong
In the first M1 summary, Claude stated that reading UTC as IST shows a night share of **13.76%** and that night refunds, if labelled by refund time, would show **3.71%**. Both used a different group of orders from the one the metric was defined on (the first filtered the cohort by raw clock time; the second filtered refunds by refund date). The numbers looked plausible and were produced by working code, so nothing flagged them. They surfaced when the independent M1 audit report gave **13.74%** and **3.63%**. Recomputing on one fixed cohort (post-launch delivered orders, with refunds assigned to the original order) reproduced those figures exactly, so the audit report was right and the AI's summary was wrong. The AI also first read 1,461 pre-launch "night orders" as a data problem; they were refund rows.
**Lesson:** a result can be reproducible and still answer a slightly different question. Fix the denominator in writing, then recompute.

### 4. What stayed a human decision
The thresholds in the memo (50% of store-nights at break-even; 80% on-time) are labelled "proposed target" because the data does not set them; the recommendation to run a pilot rather than exit is a business call for the CFO.
