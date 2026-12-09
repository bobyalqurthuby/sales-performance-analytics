# Sales Performance & Demand Analytics: Olist E-Commerce

End-to-end analytics project for a marketplace: **raw data → star schema → SQL business questions → Python analysis → demand forecast → BI dashboards (Power BI, Tableau, Looker Studio)**.

> **Business question:** *Where does revenue come from, what is holding growth back, and how much demand should we plan for in the next two months?*

![Monthly revenue](reports/figures/01_monthly_revenue.png)

---

## Key results

| KPI (Jan 2017 – Aug 2018) | Value |
|---|---|
| Revenue (GMV) | **R$13.45M** |
| Orders | **97,910** |
| Average order value | **R$137** |
| On-time delivery | **93.2%** |
| Average review | **4.09 / 5** |

**Top insights**
1. Revenue grew **+138% YoY** (Jan–Aug), almost entirely from order volume; AOV stayed flat.
2. **18 of 74 categories = 80% of revenue**; Health & Beauty and Watches & Gifts grew 3x+.
3. **Rio de Janeiro**, the #2 market, has a **12.2% late-delivery rate** (vs 4.5% in São Paulo).
4. Late orders score **2.27★ vs 4.29★**, and 62% of them receive a 1–2★ review.
5. The **top 10% of sellers generate 67% of revenue**; only **3%** of customers buy again.
6. Forecast: **~1.9K orders/week** for the next 8 weeks (80% interval ≈1.5K–2.2K).

Full write-up with recommendations: **[reports/INSIGHTS.md](reports/INSIGHTS.md)**

| Late delivery vs review | Seller concentration | 8-week demand forecast |
|---|---|---|
| ![](reports/figures/04_late_vs_review.png) | ![](reports/figures/05_seller_concentration.png) | ![](reports/figures/08_forecast_8_weeks.png) |

---

## Dashboards

| Tool | Link | Build guide |
|---|---|---|
| Power BI | Ready-to-open project: [`Olist Sales Performance.pbip`](dashboard/powerbi/pbip) (TMDL model + report, loads data from this repo) | [dashboard/powerbi](dashboard/powerbi/POWERBI_BUILD_GUIDE.md) (+ `measures.dax`, theme) |
| Tableau Public | *add your Tableau Public link* | [dashboard/tableau](dashboard/tableau/TABLEAU_BUILD_GUIDE.md) |
| Looker Studio | [**Open the live dashboard**](https://lookerstudio.google.com/reporting/50a49146-2e26-4bfd-995a-6c64d1baee24) | [dashboard/looker-studio](dashboard/looker-studio/LOOKER_STUDIO_BUILD_GUIDE.md) |

---

## Project structure

```
01-sales-performance-analytics/
├── data/
│   ├── raw/            # Olist CSVs (downloaded, not committed)
│   ├── processed/      # star schema + BI extracts (generated, not committed)
│   └── dashboard/      # small pre-aggregated cubes used by Power BI / Looker Studio / Tableau (committed)
├── sql/
│   ├── 01_create_tables.sql        # star schema DDL (DuckDB / PostgreSQL)
│   ├── 02_load_data_duckdb.sql     # load processed CSVs
│   └── 03_business_questions.sql   # 10 business questions (CTEs, window functions)
├── src/
│   ├── download_data.py      # fetch raw data
│   ├── build_star_schema.py  # clean + model the data
│   ├── run_sql.py            # run all SQL questions → reports/sql_results/
│   ├── build_bi_extracts.py  # flat tables for Tableau / Looker Studio
│   ├── build_dashboard_extracts.py  # pre-aggregated cubes → data/dashboard/
│   └── build_pbip.py         # generates the Power BI project (TMDL + report)
├── notebooks/
│   ├── 01_data_quality_and_star_schema.ipynb
│   ├── 02_sales_performance_analysis.ipynb
│   └── 03_demand_forecasting.ipynb
├── reports/
│   ├── INSIGHTS.md, figures/, sql_results/
│   └── forecast_weekly_orders.csv, forecast_category_plan.csv
└── dashboard/  (powerbi/ incl. pbip/, tableau/, looker-studio/)
```

## Data model (star schema)

```
            dim_date ─────┐
                          │
dim_customer ──── fact_orders            (1 row per order: GMV, freight, delivery days, late flag, review)
     │                                   
     └─────────── fact_order_items ─── dim_product   (1 row per item: price, freight, category)
                          │
                      dim_seller
```

- Analysis window: **Jan 2017 – Aug 2018** (complete months only).
- Revenue (GMV) excludes `canceled` and `unavailable` orders.
- Customers are identified by `customer_unique_id` (Olist creates a new `customer_id` for every order).

## SQL business questions
`sql/03_business_questions.sql` answers 10 questions, results saved in `reports/sql_results/`:

| # | Question |
|---|---|
| Q1 | Monthly revenue, orders, AOV and MoM growth |
| Q2 | Year-over-year growth (Jan–Aug 2017 vs 2018) |
| Q3 | Category Pareto: which categories make 80% of revenue? |
| Q4 | Fastest-growing categories |
| Q5 | Revenue, delivery time and late rate by state |
| Q6 | Impact of late delivery on review score |
| Q7 | Seller concentration (top 10% share) |
| Q8 | Payment mix and installment usage |
| Q9 | Repeat-customer rate |
| Q10 | Purchase heatmap: weekday × hour |

## Forecasting approach
Weekly orders are backtested on the last 8 weeks with four models: naive, 4-week mean, **Holt (damped trend)** and **SARIMAX(1,1,1) with a Black Friday dummy**. Holt wins narrowly (MAPE 21.1% vs 21.7% for naive), so it is used for the forecast. The hold-out contains the May 2018 truckers' strike and the World Cup, which explains the high error. The 8-week forecast is split by category share to produce a **category demand plan** (`reports/forecast_category_plan.csv`).

## How to run

```bash
pip install -r requirements.txt
python src/download_data.py      # or download from Kaggle into data/raw/
python src/build_star_schema.py
python src/run_sql.py
python src/build_bi_extracts.py
jupyter notebook notebooks/      # run the notebooks in order
```

## Skills demonstrated
`SQL (CTEs, window functions)` · `Data modelling (star schema)` · `Python (pandas, matplotlib, seaborn)` · `Time-series forecasting (statsmodels)` · `DuckDB` · `Power BI (DAX)` · `Tableau` · `Looker Studio` · `Business storytelling`

## Data source
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle, CC BY-NC-SA 4.0). ~100K real, anonymised orders from 2016–2018.

---

**Author:** Boby Al Qurthuby · [LinkedIn](https://linkedin.com/in/boby-al-qurthuby)
