# Power BI build guide: Olist Sales Performance Dashboard

Estimated time: 2–3 hours. Requires **Power BI Desktop** (free, Windows).

## 1. Load the data
1. **Home → Get data → Text/CSV**, load these files from `data/processed/`:
   `dim_date.csv`, `dim_customer.csv`, `dim_product.csv`, `dim_seller.csv`, `fact_orders.csv`, `fact_order_items.csv`.
2. In **Power Query**, check the data types:
   - `dim_date[date]`, `fact_orders[purchase_date]`, `fact_order_items[purchase_date]` → **Date**
   - `fact_orders[order_purchase_timestamp]` → **Date/Time**
   - `is_revenue_order`, `is_delivered`, `is_weekend` → **True/False**
   - `gmv`, `freight`, `payment_value`, `price`, `freight_value` → **Decimal number**
3. **Close & Apply**.

## 2. Model (star schema)
In **Model view** create these relationships (all *one-to-many*, single direction):

| From (one side) | To (many side) |
|---|---|
| `dim_date[date]` | `fact_orders[purchase_date]` |
| `dim_date[date]` | `fact_order_items[purchase_date]` |
| `dim_customer[customer_unique_id]` | `fact_orders[customer_unique_id]` |
| `dim_customer[customer_unique_id]` | `fact_order_items[customer_unique_id]` |
| `dim_product[product_id]` | `fact_order_items[product_id]` |
| `dim_seller[seller_id]` | `fact_order_items[seller_id]` |

> Do **not** relate `fact_orders` to `fact_order_items` directly: both facts share the same dimensions, which avoids ambiguous filter paths.  
> Product/seller filters only affect item-level measures (`Item Revenue`, `Units Sold` …). That is expected.

Then:
- Select `dim_date` → **Table tools → Mark as date table** → column `date`.
- Sort `dim_date[month_name]` by `dim_date[month]` (Column tools → Sort by column).
- Hide the key columns on the many side (right-click → Hide in report view).

## 3. Measures
1. **Home → Enter data** → name the table `_Measures` → Load.
2. Add every measure from [`measures.dax`](measures.dax) (**Modeling → New measure**) and apply the formats written in the comments.
3. Delete the dummy column in `_Measures`; the table moves to the top of the field list.

## 4. Theme
**View → Themes → Browse for themes** → choose [`theme_portfolio.json`](theme_portfolio.json).

## 5. Report pages

Canvas 1280 × 720. Every page gets the same slicer row at the top: **Year-Month (between)**, **Customer Region**, **Payment Type**.

### Page 1 · Executive Overview
| Visual | Fields |
|---|---|
| 5 Cards (top row) | `Revenue`, `Orders`, `AOV`, `On-time Rate`, `Avg Review` |
| Line chart | X: `dim_date[year_month]`; Y: `Revenue`; secondary line: `Revenue 3M Rolling Avg` (same axis) |
| Clustered column | X: `dim_date[year]`; Y: `Revenue` (filter months 1–8 to compare Jan–Aug YoY) |
| Bar chart | Y: `dim_product[product_category]`; X: `Item Revenue`; Top N = 10 |
| Text box | 3 key insights (copy from `reports/INSIGHTS.md`) |

### Page 2 · Category Performance
| Visual | Fields |
|---|---|
| Table | `product_category`, `Item Revenue`, `Category Share %`, `Units Sold`, `Avg Item Price`, `Category Revenue Rank` (conditional data bars on revenue) |
| Line chart | X: `year_month`; Y: `Item Revenue`; Legend: `product_category` (filter Top 5 by `Item Revenue`) |
| Scatter | X: `Units Sold`; Y: `Avg Item Price`; Size: `Item Revenue`; Details: `product_category` |

### Page 3 · Region & Delivery
| Visual | Fields |
|---|---|
| Filled map *or* bar chart | Location: `dim_customer[customer_state]` (set Data category = State or Province, add "Brazil" via a calculated column if the map misplaces states); Color saturation: `Revenue` |
| Table | `customer_state`, `Revenue`, `Orders`, `Avg Delivery Days`, `Late Rate`, `Avg Review` (conditional formatting: Late Rate > 10% in orange) |
| Clustered column | X: `fact_orders[review_score]`; Y: `Orders`; Legend: `is_late` (rename 0/1 to On time / Late) |
| Card pair | `Late Rate`, `Bad Review %` |

### Page 4 · Sellers & Customers
| Visual | Fields |
|---|---|
| Cards | `Active Sellers`, `Revenue per Seller`, `Top 10% Seller Revenue Share`, `Repeat Customer %` |
| Bar chart | Y: `dim_seller[seller_state]`; X: `Item Revenue` |
| Donut *or* bar | `payment_type` × `Orders` |
| Matrix (heatmap) | Rows: `dim_date[weekday]`; Columns: hour (add calculated column `Hour = HOUR(fact_orders[order_purchase_timestamp])`); Values: `Orders` with background color scale |

## 6. Check your numbers
With no filters, the cards must show:

| Measure | Expected |
|---|---|
| Revenue | R$13,449,530 |
| Orders | 97,910 |
| Customers | 94,707 |
| AOV | R$137.37 |
| On-time Rate | 93.2% |
| Avg Review | 4.09 |
| Top 10% Seller Revenue Share | ≈67% |

## 7. Publish & share
- **File → Publish → Publish to Power BI** (needs a free work/school account), then **File → Embed report → Publish to web** to get a public link for your CV/LinkedIn.
- No account? Export screenshots of each page to `dashboard/powerbi/screenshots/` and save the `.pbix` file in this folder.
