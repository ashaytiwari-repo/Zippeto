# M6 memo: source reconciliation and open items

**Checked:** every figure in the memo is read from the M2/M3/M4 outputs by `build_memo.py` and listed in `source_trace.csv` (45 rows: value, source file, as shown). The M2, M3 and M4 numbers agree with each other on every figure the memo uses.

**Differences between reports, and which figure the memo uses**
1. **Value of reverting the waiver.** M2 states "about ₹263,248 to ₹393,850". The two ends are different things: ₹263,248 is the experiment-based net gain (volume responds, M4); ₹393,850 is the gross fee waived, which equals the gain only if order volume had held. The memo uses **₹263,248**.
2. **Two different "lift needed" figures.** M2: about 44% more orders per store-night to cover the Rs 2,300 store cost (47.2 vs 32.7). M4: +67% orders per customer to recover the fee subsidy. Different questions; the memo labels each.
3. **On-time delivery.** Night 80.3% vs day 66.6% (M2/M3) looks better at night only because night promises 15 minutes and day 10. M1 quotes day on-time 66.55% over 16 weeks, M2/M3 66.58% since launch: same data, different period. The memo uses the within-10-minute comparison (night 28.4%).
4. **"Free delivery increased orders" (M2, M3) vs M4.** Numerically consistent (0.7467 vs 0.6501). M4 adds that conversion did not change and that the lift faded to zero by week 8; the memo follows M4's fuller analysis.

**Not in the data / needs CFO input**
- **M5 (dashboard) was not supplied.** The memo does not rely on it; if M5 contains figures not in M1 to M4, they are not reflected.
- **Two expansion targets are proposals, not data-derived:** at least 50% of store-nights at break-even for four weeks (today 15.7%; Bengaluru 43.8%), and night on-time of at least 80% on the 15-minute promise (today 80.3%). Both are marked "proposed target" in the memo. The break-even orders per store-night and the contribution-above-zero condition come from M2.
- **Pilot cities** (Bengaluru, Mumbai) are the two nearest break-even but are still contribution-negative after fixed cost; the memo calls this a restricted pilot, not a profitable operation.
- **Consolidation vs exit** for Gurugram and Hyderabad rests on arithmetic scenarios (no store location or service-area data).
- The brief spells the company "ZIPPO"; every report uses "Zippto", so the memo uses **ZIPPTO**.
