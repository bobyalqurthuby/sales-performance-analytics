# Tableau Public build guide: Olist Sales Performance

Estimated time: 2 hours. Requires **Tableau Public** (free desktop app, Windows/Mac) and a free Tableau Public account.

## 1. Connect
Tableau Public accepts text files, so use the flat extracts:
1. **Connect → Text file** → `data/processed/bi_orders_flat.csv`.
2. Drag `bi_items_flat.csv` onto the canvas and create a **relationship** on `order_id` = `order_id`.
3. Check types: `purchase_date` = Date; `gmv`, `price`, `freight` = Number (decimal); `is_revenue_order` = Boolean.
4. Add a **data source filter**: `is_revenue_order` = True (for revenue views; duplicate the data source without the filter for delivery/review views if needed).

## 2. Calculated fields
```
Revenue            = SUM([gmv])
Orders             = COUNTD([order_id])
AOV                = [Revenue] / [Orders]
Late Rate          = AVG(IF [delivery_status] = "Late" THEN 1 ELSEIF [delivery_status] = "On time" THEN 0 END)
Avg Review         = AVG([review_score])
Bad Review %       = SUM(IF [review_score] <= 2 THEN 1 ELSE 0 END) / COUNT([review_score])
Item Revenue       = SUM([price])                       // from bi_items_flat
Category Share %   = [Item Revenue] / TOTAL([Item Revenue])
Revenue MoM %      = (ZN([Revenue]) - LOOKUP(ZN([Revenue]), -1)) / ABS(LOOKUP(ZN([Revenue]), -1))
Repeat Customer    = {FIXED [customer_unique_id] : COUNTD([order_id])} > 1
```

## 3. Sheets
| Sheet | Build |
|---|---|
| KPI tiles | One sheet per KPI: `Revenue`, `Orders`, `AOV`, `Late Rate`, `Avg Review` as big text |
| Revenue trend | Columns: MONTH(`purchase_date`) (continuous); Rows: `Revenue`; add a reference line for the average |
| Top categories | Rows: `product_category`; Columns: `Item Revenue`; Top 10 filter; label = `Category Share %` |
| State map | Double-click `customer_state` (set geographic role **State/Province**, country Brazil); Color: `Revenue`; Tooltip: `Late Rate`, `Avg Review` |
| Late vs review | Columns: `review_score`; Rows: `Orders`; Color: `delivery_status` (On time vs Late), % of total per status |
| Weekday × hour | Rows: `weekday`; Columns: HOUR of the timestamp (use `bi_orders_flat` or the star schema); Color: `Orders` (square marks) |

Use blue `#257de0` as the main color and orange `#f47230` only to highlight the problem (late deliveries, states above 10% late).

## 4. Dashboard
- Size: **Fixed 1280 × 800**.
- Top row: title + KPI tiles. Middle: revenue trend (left) + top categories (right). Bottom: state map + late-vs-review chart.
- Add **filters** (Year-Month range, Region, Payment type) as a single row under the title, **Apply to all worksheets using this data source**.
- Turn on **"Use as filter"** on the map so clicking a state filters the other charts.

## 5. Publish
**File → Save to Tableau Public**. Copy the public URL into the project README and your LinkedIn.
