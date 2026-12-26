# M4 Executive Decision Summary: free night delivery

**Decision requested:** keep, change, target or stop the free night delivery offer (night fee Rs 0 vs Rs 25).
**Recommendation: STOP the blanket subsidy and restore the Rs 25 night fee; test a narrower incentive before reinstating any discount.**

| Result (8 weeks, ITT, 42,000 customers) | Free delivery | Control | Effect (95% CI) | p |
|---|---:|---:|---|---|
| Night conversion | 21.53% | 21.18% | +0.35 pp (-0.43 to +1.14) | 0.377 |
| Night orders per customer | 0.7467 | 0.6501 | +14.9% (+0.0670 to +0.1262) | < 0.0001 |
| Night GMV per customer | Rs 355.09 | Rs 308.51 | +15.1% | < 0.0001 |
| **Contribution per customer** | **Rs 27.82** | **Rs 40.30** | **-Rs 12.48 (-14.16 to -10.80)** | **< 0.0001** |

**Why stop**

- Free delivery did not raise the share of customers ordering at night (+0.35 pp, not significant); it made existing night buyers order more, mostly in the first weeks.
- The order lift **faded to +0.0000 per customer by week 8** (interaction p < 0.0001); the contribution gap **persisted every week** and widened to -Rs 2.17 per customer-week.
- Waived fees: Rs 393,850; margin earned on the 2,038 extra orders: Rs 75,917; net shortfall Rs 263,248 for the treated half in 8 weeks (-Rs 129 per extra order).
- Break-even needs a 67% lift in order frequency; observed 14.9% (about zero at the end). No city or segment is close; none is positive.
- Weekly cost at steady state is about Rs 38,390; with all customers on the offer the avoided loss is about twice that. Fixed store cost is shared and unaffected.

**Main risk:** a short dip in night orders after the fee returns (the measured steady-state effect is small); **evidence limit:** only Rs 0 vs Rs 25 and 8 weeks were tested.
**Next steps:** (1) restore Rs 25; (2) monitor night orders, conversion, contribution per customer and day orders weekly; (3) run a pre-registered 3-arm test (reduced fee, basket-threshold free delivery, first-night-order offer) with contribution per customer as the primary metric.

*Validity: sample ratio check passed (p = 0.34); baseline balance max |SMD| 0.031; fee policy followed on 100% of night orders; all numbers re-computed in MySQL 8.0 (0 mismatches in 246 values).*
