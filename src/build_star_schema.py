"""
Build a star schema from the raw Olist CSV files.

Output (data/processed/):
    dim_date.csv, dim_customer.csv, dim_product.csv, dim_seller.csv,
    fact_order_items.csv  (grain: one row per order item)
    fact_orders.csv       (grain: one row per order)

Run from the project root:
    python src/build_star_schema.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

# Analysis window: complete months only (2016 and Sep-Oct 2018 are sparse)
START, END = "2017-01-01", "2018-08-31 23:59:59"

# Orders that never turned into a sale are excluded from revenue KPIs
NON_REVENUE_STATUS = {"canceled", "unavailable"}

STATE_REGION = {
    # Norte
    "AC": "North", "AP": "North", "AM": "North", "PA": "North", "RO": "North", "RR": "North", "TO": "North",
    # Nordeste
    "AL": "Northeast", "BA": "Northeast", "CE": "Northeast", "MA": "Northeast", "PB": "Northeast",
    "PE": "Northeast", "PI": "Northeast", "RN": "Northeast", "SE": "Northeast",
    # Centro-Oeste
    "DF": "Central-West", "GO": "Central-West", "MT": "Central-West", "MS": "Central-West",
    # Sudeste
    "ES": "Southeast", "MG": "Southeast", "RJ": "Southeast", "SP": "Southeast",
    # Sul
    "PR": "South", "RS": "South", "SC": "South",
}


def read(name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(RAW / f"{name}.csv", **kw)


def main() -> None:
    ts_cols = [
        "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date",
    ]
    orders = read("olist_orders_dataset", parse_dates=ts_cols)
    items = read("olist_order_items_dataset", parse_dates=["shipping_limit_date"])
    payments = read("olist_order_payments_dataset")
    reviews = read("olist_order_reviews_dataset", parse_dates=["review_creation_date"])
    customers = read("olist_customers_dataset", dtype={"customer_zip_code_prefix": str})
    products = read("olist_products_dataset")
    sellers = read("olist_sellers_dataset", dtype={"seller_zip_code_prefix": str})
    cat_tr = read("product_category_name_translation")

    # ---------- filter to analysis window ----------
    orders = orders[(orders.order_purchase_timestamp >= START) & (orders.order_purchase_timestamp <= END)].copy()

    # ---------- dim_customer (one row per real customer) ----------
    cust = customers.drop_duplicates("customer_unique_id")[
        ["customer_unique_id", "customer_city", "customer_state"]
    ].copy()
    cust["customer_region"] = cust.customer_state.map(STATE_REGION)
    cust["customer_city"] = cust.customer_city.str.title()

    # map order -> customer_unique_id
    orders = orders.merge(customers[["customer_id", "customer_unique_id"]], on="customer_id", how="left")

    # ---------- dim_product ----------
    prod = products.merge(cat_tr, on="product_category_name", how="left")
    prod["product_category"] = (
        prod.product_category_name_english.fillna(prod.product_category_name).fillna("unknown")
        .str.replace("_", " ").str.title()
    )
    prod = prod.rename(columns={
        "product_weight_g": "weight_g", "product_photos_qty": "photos_qty",
        "product_name_lenght": "name_length", "product_description_lenght": "description_length",
    })[["product_id", "product_category", "weight_g", "photos_qty", "name_length", "description_length"]]

    # ---------- dim_seller ----------
    sell = sellers[["seller_id", "seller_city", "seller_state"]].copy()
    sell["seller_region"] = sell.seller_state.map(STATE_REGION)
    sell["seller_city"] = sell.seller_city.str.title()

    # ---------- order-level attributes ----------
    o = orders.copy()
    o["purchase_date"] = o.order_purchase_timestamp.dt.normalize()
    o["is_revenue_order"] = ~o.order_status.isin(NON_REVENUE_STATUS)
    o["is_delivered"] = o.order_status.eq("delivered") & o.order_delivered_customer_date.notna()
    o["delivery_days"] = (o.order_delivered_customer_date - o.order_purchase_timestamp).dt.total_seconds() / 86400
    o["estimated_days"] = (o.order_estimated_delivery_date - o.order_purchase_timestamp).dt.total_seconds() / 86400
    o["approval_hours"] = (o.order_approved_at - o.order_purchase_timestamp).dt.total_seconds() / 3600
    o["is_late"] = np.where(
        o.is_delivered,
        (o.order_delivered_customer_date.dt.normalize() > o.order_estimated_delivery_date.dt.normalize()).astype(int),
        np.nan,
    )
    o.loc[~o.is_delivered, ["delivery_days"]] = np.nan

    # review: keep latest review per order
    rv = (reviews.sort_values("review_creation_date")
          .drop_duplicates("order_id", keep="last")[["order_id", "review_score"]])
    o = o.merge(rv, on="order_id", how="left")

    # payments: total value, main type, max installments
    pay = payments.groupby("order_id").agg(
        payment_value=("payment_value", "sum"),
        installments=("payment_installments", "max"),
    ).reset_index()
    main_type = (payments.sort_values("payment_value", ascending=False)
                 .drop_duplicates("order_id")[["order_id", "payment_type"]])
    o = o.merge(pay, on="order_id", how="left").merge(main_type, on="order_id", how="left")
    o["payment_type"] = o.payment_type.fillna("unknown").str.replace("_", " ").str.title()

    # ---------- fact_order_items ----------
    fi = items.merge(
        o[["order_id", "customer_unique_id", "purchase_date", "order_status", "is_revenue_order",
           "is_delivered", "delivery_days", "is_late", "review_score"]],
        on="order_id", how="inner",
    )
    fi = fi[["order_id", "order_item_id", "product_id", "seller_id", "customer_unique_id", "purchase_date",
             "order_status", "is_revenue_order", "price", "freight_value", "is_delivered", "delivery_days",
             "is_late", "review_score"]]

    # ---------- fact_orders ----------
    agg = fi.groupby("order_id").agg(
        item_count=("order_item_id", "count"),
        gmv=("price", "sum"),
        freight=("freight_value", "sum"),
        seller_count=("seller_id", "nunique"),
    ).reset_index()
    fo = o.merge(agg, on="order_id", how="left")
    fo[["item_count", "gmv", "freight", "seller_count"]] = fo[["item_count", "gmv", "freight", "seller_count"]].fillna(0)
    # customer order sequence (1 = first purchase in window)
    fo = fo.sort_values("order_purchase_timestamp")
    fo["customer_order_seq"] = fo.groupby("customer_unique_id").cumcount() + 1
    fo = fo[["order_id", "customer_unique_id", "order_purchase_timestamp", "purchase_date", "order_status",
             "is_revenue_order", "item_count", "seller_count", "gmv", "freight", "payment_value",
             "payment_type", "installments", "approval_hours", "is_delivered", "delivery_days",
             "estimated_days", "is_late", "review_score", "customer_order_seq"]]

    # ---------- dim_date ----------
    dates = pd.date_range(START[:10], END[:10], freq="D")
    dd = pd.DataFrame({"date": dates})
    dd["year"] = dd.date.dt.year
    dd["quarter"] = "Q" + dd.date.dt.quarter.astype(str)
    dd["month"] = dd.date.dt.month
    dd["month_name"] = dd.date.dt.strftime("%b")
    dd["year_month"] = dd.date.dt.strftime("%Y-%m")
    dd["week_start"] = (dd.date - pd.to_timedelta(dd.date.dt.weekday, unit="D"))
    dd["weekday"] = dd.date.dt.day_name()
    dd["is_weekend"] = dd.date.dt.weekday >= 5

    fo["order_purchase_timestamp"] = fo.order_purchase_timestamp.dt.strftime("%Y-%m-%d %H:%M:%S")
    fo[["item_count", "seller_count"]] = fo[["item_count", "seller_count"]].astype(int)
    for df in (fo, fi):
        df["is_late"] = df["is_late"].astype("Int64")
        df["review_score"] = df["review_score"].astype("Int64")
    fo["installments"] = fo["installments"].astype("Int64")

    # keep dims to what the facts reference
    cust = cust[cust.customer_unique_id.isin(fo.customer_unique_id)]
    prod = prod[prod.product_id.isin(fi.product_id)]
    sell = sell[sell.seller_id.isin(fi.seller_id)]

    outputs = {
        "dim_date": dd, "dim_customer": cust, "dim_product": prod, "dim_seller": sell,
        "fact_order_items": fi, "fact_orders": fo,
    }
    for name, df in outputs.items():
        df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f", date_format="%Y-%m-%d")
        print(f"{name:18s} {len(df):>8,d} rows")


if __name__ == "__main__":
    main()
