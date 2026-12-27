# Zippto Night Owl bonus
**Run:** `pip install -r requirements.txt`, then `streamlit run app.py`. Rebuild outputs with `python core.py` (PDFs need pandoc and wkhtmltopdf). Test with `python tests/test_all.py`.
**Groq (optional):** `export GROQ_API_KEY=...` (PowerShell: `$env:GROQ_API_KEY="..."`). `.env.example` names the variable; a `.env` file is not loaded automatically. Model `openai/gpt-oss-20b`. Without a key, keyword fallback is used.

**Architecture:** question -> Groq picks one approved metric -> Python calculates -> Groq explains (discarded if it adds a number) -> UI. The model never writes SQL or code.

**Lineage:** fact_orders (all modules); dim_customers and dim_experiment_assignment (Bonus 1, experiment answers); cancelled_orders (Bonus 2); cost_rider_by_hour (contribution). Source: M1 cleaned files as used by M3.

**Data dictionary:** customer_id; created_at_ist (IST time); gmv, discount, delivery_fee (Rs); city; store_id; experiment_group (free_delivery/control); signup_date.

**Definitions:** night 00:00-03:59 IST; contribution = 22% x (GMV-discount) + fee - rider (Rs 58/42/34/42 by hour) - Rs 7; night store cost Rs 2,300 per store per night. Contribution is not net profit; refunds are not deducted.
