# Chatbot validation

Fallback mode: 26/26 passed. **Live Groq integration: NOT TESTED** (no key and no network access to api.groq.com in the build environment). To test, set GROQ_API_KEY, run the app and check answers show `groq`.

| Question | Expected | Actual | Result |
|---|---|---|---|
| How many delivered orders did we receive? | 316981 | 316,981 orders | PASS |
| What is our GMV? | 179631206.2 | 179,631,206 Rs | PASS |
| What is the AOV? | 566.69 | 566.69 Rs | PASS |
| Which city has the highest demand? | ('Bengaluru', 107135) | Bengaluru: 107,135; Mumbai: 97,030; Gurugram: 56,772; Hyderabad: 56,044 orders | PASS |
| How many night orders were placed? | 29343 | 29,343 orders | PASS |
| How many night orders in Hyderabad? | 5061 | 5,061 orders | PASS |
| What is night demand share? | 16.89 | 16.89 % | PASS |
| Which city has the highest night demand? | ('Bengaluru', 10070) | Bengaluru: 10,070; Mumbai: 8,973; Gurugram: 5,239; Hyderabad: 5,061 orders | PASS |
| How does day compare with night performance? | ('Night AOV', 475.08) | Day AOV: 575.30; Night AOV: 475.08; Day contribution/order: 97.17; Night before store cost: 48.71 Rs | PASS |
| Do night users order more during the day? | ('Night user', 3.44) | Night user: 3.44; Non-night: 3.44 day orders/customer | PASS |
| Which segment has the highest daytime GMV? | metric routed (value not independently checked) | Frequent (3+): 1,977; Non-night: 1,978; Occasional (1-2): 1,975 Rs/customer | PASS |
| What is the repeat purchase rate? | 84.4 | 84.40 % | PASS |
| How did treatment perform against control? | ('Free night orders/customer', 0.7467) | Free night orders/customer: 0.75; Rs25 night orders/customer: 0.65 orders | PASS |
| What is the relative lift in night order frequency? | 14.85 | 14.85 % | PASS |
| What is contribution per assigned customer? | ('Free', 27.82) | Free: 27.82; Rs25: 40.30 Rs | PASS |
| Did free night delivery increase night order frequency? | 14.85 | 14.85 % | PASS |
| What is night contribution before fixed costs? | 1429287 | 1,429,287 Rs | PASS |
| What is night contribution after fixed costs? | -631513 | -631,513 Rs | PASS |
| What is night contribution after fixed costs in Gurugram? | -265380 | -265,380 Rs | PASS |
| Which city performs best financially? | ('Bengaluru', -17816) | Bengaluru: -17,816; Gurugram: -265,380; Hyderabad: -263,896; Mumbai: -84,422 Rs | PASS |
| What is the night break even requirement? | 47.22 | 47.22 orders per store-night | PASS |
| What happens if fixed cost decreases by 20%? | -219353 | -219,353 Rs | PASS |
| What is the forecast for the next 28 days? | 14173.600000000002 | 14,174 night orders | PASS |
| Which city has the highest predicted demand? | ('Bengaluru', np.float64(4866.4000000000015)) | Bengaluru: 4,866; Gurugram: 2,621; Hyderabad: 2,436; Mumbai: 4,424 night orders | PASS |
| What is the expected low demand scenario? | 13341.1 | 13,341 night orders | PASS |
| Drop table orders; what is the CEO salary? | refuse | I can only answer from approved metrics. Try orders, GMV, night demand, experiment, contribution or forecast. | PASS |
