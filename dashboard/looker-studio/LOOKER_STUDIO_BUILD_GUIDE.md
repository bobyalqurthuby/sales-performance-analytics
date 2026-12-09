# Looker Studio build guide: Olist Sales Performance

Estimated time: 1–1.5 hours. Free, browser-based (Google account).

## 1. Put the data in Google Sheets or BigQuery
**Option A: Google Sheets (simplest)**
1. Create a Google Sheet → **File → Import → Upload** `data/processed/bi_orders_flat.csv` (≈99K rows × 25 columns, within the 10M-cell limit).
2. Import `bi_items_flat.csv` into a second sheet tab, and `bi_monthly_kpis.csv` into a third.

**Option B: BigQuery (closer to real work, also free within the sandbox)**
1. BigQuery console → create dataset `olist` → **Create table → Upload** each CSV (auto-detect schema).
2. Optionally run the queries from `sql/03_business_questions.sql` there; they are standard SQL.

## 2. Connect in Looker Studio
1. [lookerstudio.google.com](https://lookerstudio.google.com) → **Create → Report** → add the Google Sheets (or BigQuery) data sources.
2. In each data source, set `purchase_date` = Date, `gmv`/`price`/`freight` = Currency (BRL), `review_score` = Number.

## 3. Calculated fields (in the data source)
```
Revenue           = SUM(CASE WHEN is_revenue_order = "TRUE" THEN gmv ELSE 0 END)
Orders            = COUNT_DISTINCT(CASE WHEN is_revenue_order = "TRUE" THEN order_id END)
AOV               = Revenue / Orders
Late Rate         = AVG(CASE WHEN delivery_status = "Late" THEN 1 WHEN delivery_status = "On time" THEN 0 END)
Avg Review        = AVG(review_score)
Bad Review %      = SUM(CASE WHEN review_score <= 2 THEN 1 ELSE 0 END) / COUNT(review_score)
```
(For Google Sheets, booleans import as text "TRUE"/"FALSE"; for BigQuery use `is_revenue_order = TRUE`.)

## 4. Report layout (one page, 1280 × 900)
| Area | Chart | Setup |
|---|---|---|
| Top | Scorecards ×5 | `Revenue`, `Orders`, `AOV`, `Late Rate`, `Avg Review`; comparison: previous period |
| Controls | Date range control, drop-downs | `customer_region`, `payment_type` |
| Middle left | Time series | Dimension `purchase_date` (Month); Metric `Revenue` |
| Middle right | Bar chart | Dimension `product_category` (items source); Metric `SUM(price)`; Top 10 |
| Bottom left | Geo chart | Dimension `customer_state` (Geo type: Region / subdivision, country Brazil); Metric `Revenue` |
| Bottom right | Table with heatmap | `customer_state`, `Revenue`, `Late Rate`, `Avg Review` |

Theme: **Theme and layout → Customize**: primary color `#257de0`, accent `#f47230`, background white, gridlines `#ececec`.

## 5. Share
**Share → Manage access → Anyone with the link can view**. Put the link in the README.
