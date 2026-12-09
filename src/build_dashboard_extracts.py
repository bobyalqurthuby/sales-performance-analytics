"""Build small, pre-aggregated extracts for web BI tools (Looker Studio, Tableau Public web).

Outputs (data/dashboard/):
  orders_cube.csv    month x state x payment type x delivery status, additive measures
  category_cube.csv  month x product category x customer region, additive measures
Ratios (AOV, late rate, avg review) are rebuilt in the BI tool from the additive columns,
so they stay correct under any filter.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC, OUT = ROOT / "data" / "processed", ROOT / "data" / "dashboard"
OUT.mkdir(parents=True, exist_ok=True)

o = pd.read_csv(PROC / "bi_orders_flat.csv")
o = o[o["is_revenue_order"]]
o["month"] = pd.to_datetime(o["year_month"] + "-01")
o["has_review"] = o["review_score"].notna().astype(int)
o["bad_review"] = (o["review_score"] <= 2).astype(int)
o["delivered"] = o["delivery_status"].isin(["On time", "Late"]).astype(int)
o["late"] = (o["delivery_status"] == "Late").astype(int)
o["repeat_order"] = (o["customer_order_seq"] > 1).astype(int)
orders = (o.groupby(["month", "customer_state", "customer_region", "payment_type", "delivery_status"])
           .agg(revenue=("gmv", "sum"), freight=("freight", "sum"), orders=("order_id", "count"),
                delivered_orders=("delivered", "sum"), late_orders=("late", "sum"),
                review_sum=("review_score", "sum"), review_count=("has_review", "sum"),
                bad_reviews=("bad_review", "sum"), repeat_orders=("repeat_order", "sum"))
           .reset_index())
orders["revenue"] = orders["revenue"].round(2); orders["freight"] = orders["freight"].round(2)
orders.to_csv(OUT / "orders_cube.csv", index=False, date_format="%Y-%m-%d")

i = pd.read_csv(PROC / "bi_items_flat.csv")
i = i[i["is_revenue_order"]]
i["month"] = pd.to_datetime(i["year_month"] + "-01")
cat = (i.groupby(["month", "product_category", "customer_region"])
         .agg(item_revenue=("price", "sum"), items=("order_item_id", "count"),
              orders=("order_id", "nunique"))
         .reset_index())
cat["item_revenue"] = cat["item_revenue"].round(2)
cat.to_csv(OUT / "category_cube.csv", index=False, date_format="%Y-%m-%d")

for f in OUT.glob("*.csv"):
    print(f.name, f.stat().st_size, "bytes")
print("total revenue", orders.revenue.sum(), "orders", orders.orders.sum())
