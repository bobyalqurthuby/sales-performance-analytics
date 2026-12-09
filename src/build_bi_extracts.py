"""
Create flat (denormalised) extracts for tools that prefer a single table,
such as Looker Studio (Google Sheets) and Tableau Public.

Output (data/processed/):
    bi_orders_flat.csv  - one row per order, with customer location and date parts
    bi_items_flat.csv   - one row per order item, with category and seller location
    bi_monthly_kpis.csv - small monthly summary (handy for Google Sheets)

Run after build_star_schema.py:
    python src/build_bi_extracts.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"


def main() -> None:
    fo = pd.read_csv(PROC / "fact_orders.csv", parse_dates=["purchase_date"])
    fi = pd.read_csv(PROC / "fact_order_items.csv", parse_dates=["purchase_date"])
    dc = pd.read_csv(PROC / "dim_customer.csv")
    dp = pd.read_csv(PROC / "dim_product.csv")
    ds = pd.read_csv(PROC / "dim_seller.csv")

    for df in (fo, fi):
        for col in ("is_late", "review_score"):
            df[col] = df[col].astype("Int64")
    fo["installments"] = fo["installments"].astype("Int64")

    orders = fo.merge(dc, on="customer_unique_id", how="left")
    orders["year_month"] = orders.purchase_date.dt.strftime("%Y-%m")
    orders["weekday"] = orders.purchase_date.dt.day_name()
    orders["delivery_status"] = orders.is_late.map({1: "Late", 0: "On time"}).fillna("Not delivered")
    orders = orders.drop(columns=["order_purchase_timestamp"])
    orders.to_csv(PROC / "bi_orders_flat.csv", index=False, float_format="%.2f", date_format="%Y-%m-%d")

    items = (fi.merge(dp[["product_id", "product_category"]], on="product_id", how="left")
               .merge(ds, on="seller_id", how="left")
               .merge(dc[["customer_unique_id", "customer_state", "customer_region"]], on="customer_unique_id", how="left"))
    items["year_month"] = items.purchase_date.dt.strftime("%Y-%m")
    items.to_csv(PROC / "bi_items_flat.csv", index=False, float_format="%.2f", date_format="%Y-%m-%d")

    rev = orders[orders.is_revenue_order]
    monthly = rev.groupby("year_month").agg(
        revenue=("gmv", "sum"), orders=("order_id", "count"),
        customers=("customer_unique_id", "nunique"), late_rate=("is_late", "mean"),
        avg_review=("review_score", "mean"),
    ).reset_index()
    monthly["aov"] = monthly.revenue / monthly.orders
    monthly.to_csv(PROC / "bi_monthly_kpis.csv", index=False, float_format="%.4f")

    for n, d in [("bi_orders_flat", orders), ("bi_items_flat", items), ("bi_monthly_kpis", monthly)]:
        print(f"{n:16s} {len(d):>8,d} rows x {d.shape[1]} cols")


if __name__ == "__main__":
    main()
