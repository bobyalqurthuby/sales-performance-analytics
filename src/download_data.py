"""
Download the raw Olist CSV files into data/raw/.

The raw files (~125 MB) are not stored in this repository.
Original source: Kaggle - "Brazilian E-Commerce Public Dataset by Olist"
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce  (license: CC BY-NC-SA 4.0)

Option A (recommended): download the zip from Kaggle and extract the 9 CSV files into data/raw/.
Option B: run this script, which fetches the same files from a public Hugging Face mirror.

Run from the project root:
    python src/download_data.py
"""
from pathlib import Path
from urllib.request import urlretrieve

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

MIRROR = "https://huggingface.co/datasets/Keths/Said/resolve/main/"
FILES = [
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]


def main() -> None:
    for name in FILES:
        target = RAW / name
        if target.exists() and target.stat().st_size > 0:
            print(f"skip  {name} (already downloaded)")
            continue
        print(f"get   {name}")
        urlretrieve(MIRROR + name, target)
    print(f"Done. Files are in {RAW}")


if __name__ == "__main__":
    main()
