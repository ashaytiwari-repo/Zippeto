<div align="center">

# 🌙 Zippto Night Owl

### Does free night delivery pay for itself?

**End-to-end analytics: data quality → unit economics → SQL → A/B experiment → Power BI → CFO decision → forecasting and an AI data chatbot**

`Python` · `SQL (MySQL)` · `Power BI` · `DAX` · `Statistics` · `Forecasting` · `Streamlit` · `Groq LLM`

</div>

---

## ⭐ Start here

| I want to see… | Open |
|---|---|
| 📕 **The final project report** | **[Zippto_Night_Owl_Final_Report.pdf](Zippeto/Zippto_Night_Owl_Final_Report.pdf)** |
| 🎯 The decision on one page | [CFO Decision Memo](Zippeto/Zippto_M6/CFO_Decision_Memo_M6.pdf) |
| 📊 The dashboard | [Screenshots below](#-power-bi-dashboard) · [Zippto.pbix](Zippeto/Zippto_M5/Zippto.pbix) |
| 🎁 **The bonus work** | **[Bonus folder](Zippeto/Zippto_Bonus/Zippto_Bonus/)** · [Bonus report](Zippeto/BONUS_REPORT.pdf) |
| 🤖 **The app** | **[app.py](Zippeto/Zippto_Bonus/Zippto_Bonus/app.py)** · [How to run it](#-run-the-app) |
## Live dashboard
|---|---|
| [Open the dashboard](https://github.com/ashaytiwari-repo/Zippto-Dashboard) |
| [Live dashboard link](https://zippto-dashboard-6hmhazjp6jfotan9mc7uqf.streamlit.app/) |

## 🧩 The problem

Zippto, a quick-commerce service, launched night delivery (00:00–04:00 IST) in Bengaluru, Gurugram, Hyderabad and Mumbai. In a randomised test of 42,000 customers, half got free night delivery and half paid ₹25.

## 🔑 Key findings

| Finding | Result |
|---|---|
| Night contribution after store cost, 8 weeks | **−₹6,31,513** (−₹21.52 per order) |
| Free delivery: night orders per customer | **+14.9%**, fading to about zero by week 8 |
| Free delivery: night contribution per customer, before store cost | **−31.0%** |
| Night conversion | 21.53% vs 21.18% (not significant) |
| Night orders per store per night | 32.7, against 47.2 needed to break even |

**Recommendation:** end free night delivery, restore the ₹25 fee, pilot night service in Bengaluru and Mumbai, and consolidate or exit in Gurugram and Hyderabad. *Contribution is not net profit.*

## 📊 Power BI dashboard

Six pages. Open [Zippto.pbix](Zippeto/Zippto_M5/Zippto.pbix) in Power BI Desktop (Windows) to explore them. Click a picture to enlarge it.

### 1. Executive Overview
![Executive Overview](Zippeto/Zippto_M5/page1.png)

### 2. Sales & Demand
![Sales and Demand](Zippeto/Zippto_M5/page2.png)

### 3. Unit Economics
![Unit Economics](Zippeto/Zippto_M5/page3.png)

### 4. Customer Behaviour & Retention
![Customer Behaviour and Retention](Zippeto/Zippto_M5/page4.png)

### 5. Night Owl Experiment
![Night Owl Experiment](Zippeto/Zippto_M5/page5.png)

### 6. Operational Performance
![Operational Performance](Zippeto/Zippto_M5/page6.png)

## 🗺️ Project journey

| Phase | What was done | Report | Code and data |
|---|---|---|---|
| M1 Data quality | 340,249 raw rows reconciled to 316,981 delivered orders | [PDF](Zippeto/Zippto_M1/Zippto_M1_Final/report/Zippto_Night_Owl_M1_Audit.pdf) | [Python](Zippeto/Zippto_M1/Zippto_M1_Final/python/) · [SQL](Zippeto/Zippto_M1/Zippto_M1_Final/sql/) · [Data](Zippeto/Zippto_M1/Zippto_M1_Final/data/) |
| M2 Unit economics | Cost per order, store break-even, scenarios | [PDF](Zippeto/Zippto_M2/report/Zippto_Night_Owl_M2_Unit_Economics%20%281%29.pdf) | [Code](Zippeto/Zippto_M2/code/) · [Outputs](Zippeto/Zippto_M2/datasets/) |
| M3 Business questions | 12 questions answered in SQL and Python | [PDF](Zippeto/Zippto_M3/report/M3_Business_Questions_Report.pdf) | [SQL](Zippeto/Zippto_M3/sql/) · [Results](Zippeto/Zippto_M3/tables/) |
| M4 Experiment | Intention-to-treat analysis, confidence intervals, novelty test | [PDF](Zippeto/Zippto_M4/Zippto_M4/report/M4_Experiment_Readout_Report.pdf) | [SQL](Zippeto/Zippto_M4/Zippto_M4/sql/) · [Results](Zippeto/Zippto_M4/Zippto_M4/tables/) |
| M5 Dashboard | Star schema, DAX, six pages | [Screenshots](#-power-bi-dashboard) | [PBIX](Zippeto/Zippto_M5/Zippto.pbix) |
| M6 CFO memo | One-page decision | [PDF](Zippeto/Zippto_M6/CFO_Decision_Memo_M6.pdf) | [Source trace](Zippeto/Zippto_M6/source_trace.csv) |
| M7 AI judgment | Where AI helped, how it was checked, where it was wrong | [PDF](Zippeto/Zippto_M7/M7_AI_Judgment.pdf) | |

## 🎁 Bonus work

Folder: **`Zippeto/Zippto_Bonus/Zippto_Bonus/`**

| Challenge | Answer | Report |
|---|---|---|
| Do night users order more by day? | No meaningful difference: about 3.44 day orders each | [PDF](Zippeto/Zippto_Bonus/Zippto_Bonus/reports/BONUS_1_CUSTOMER_BEHAVIOUR_REPORT.pdf) |
| Four-week night demand forecast | About 14,174 orders, 23 Nov–20 Dec 2026 | [PDF](Zippeto/Zippto_Bonus/Zippto_Bonus/reports/BONUS_2_NIGHT_DEMAND_FORECAST_REPORT.pdf) |
| "Ask the Data" chatbot | ZIPPTO AI, inside the Streamlit app | [Test results](Zippeto/Zippto_Bonus/Zippto_Bonus/CHATBOT_VALIDATION_REPORT.md) |

| File | Purpose |
|---|---|
| [`app.py`](Zippeto/Zippto_Bonus/Zippto_Bonus/app.py) | **The application** (five pages) |
| [`core.py`](Zippeto/Zippto_Bonus/Zippto_Bonus/core.py) | Customer analysis, forecast, charts, reports |
| [`bot.py`](Zippeto/Zippto_Bonus/Zippto_Bonus/bot.py) | Chatbot: approved metrics and Groq integration |
| [`tests/test_all.py`](Zippeto/Zippto_Bonus/Zippto_Bonus/tests/test_all.py) | 26 chatbot questions and data checks |
| [`outputs/`](Zippeto/Zippto_Bonus/Zippto_Bonus/outputs/) | Forecast, model comparison and customer CSVs |

## 🚀 Run the app

The app runs on your own computer. You need **Python 3.10+** and **Git**.

```bash
git clone https://github.com/ashaytiwari-repo/Zippeto.git
cd Zippeto/Zippeto/Zippto_Bonus/Zippto_Bonus

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
streamlit run app.py
```

Then open **http://localhost:8501**.

| Page in the app | What you get |
|---|---|
| Executive Overview | Headline numbers and forecast |
| Customer Behaviour | Night-user segments and statistical tests |
| Night Demand Forecast | Models, accuracy, 28-day forecast |
| Ask the Data | Type a question, get a number, its source and a chart |
| Methodology and Data Sources | Definitions and data lineage |

**Try asking:** *How many night orders were placed?* · *What is night contribution after fixed costs?* · *Which city has the highest predicted demand?*

### Optional: AI explanations with Groq
The app works **without an API key**, using keyword matching. To use the `openai/gpt-oss-20b` model, set your own key before starting:

```bash
$env:GROQ_API_KEY="your_key"      # Windows PowerShell
export GROQ_API_KEY="your_key"    # macOS / Linux
```

Never commit a key. The live Groq connection has not been tested by the automated tests, which cover the no-key mode.

### Rebuild and test (optional)
```bash
python tests/test_all.py    # run the checks
python core.py              # rebuild outputs (PDFs also need pandoc and wkhtmltopdf)
```

## 📁 Repository map

```text
Zippeto/
├── Zippto_Night_Owl_Final_Report.pdf   ⭐ final report
├── BONUS_REPORT.pdf                    🎁 combined bonus report
├── Zippto_M1/   data quality audit (SQL + Python)
├── Zippto_M2/   unit economics (SQL + Python)
├── Zippto_M3/   business questions (SQL + Python)
├── Zippto_M4/   experiment readout
├── Zippto_M5/   Power BI file and screenshots
├── Zippto_M6/   CFO decision memo
├── Zippto_M7/   AI judgment note
└── Zippto_Bonus/Zippto_Bonus/          🤖 app.py and bonus code
```
