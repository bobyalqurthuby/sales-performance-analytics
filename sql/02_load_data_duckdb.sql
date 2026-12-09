-- =====================================================================
-- 02_load_data_duckdb.sql
-- Load the processed CSVs into the star schema (DuckDB syntax).
-- Run from the project root:
--     duckdb olist.duckdb < sql/01_create_tables.sql
--     duckdb olist.duckdb < sql/02_load_data_duckdb.sql
-- PostgreSQL equivalent:  \copy dim_date FROM 'data/processed/dim_date.csv' CSV HEADER
-- =====================================================================

COPY dim_date         FROM 'data/processed/dim_date.csv'         (HEADER, DELIMITER ',');
COPY dim_customer     FROM 'data/processed/dim_customer.csv'     (HEADER, DELIMITER ',');
COPY dim_product      FROM 'data/processed/dim_product.csv'      (HEADER, DELIMITER ',');
COPY dim_seller       FROM 'data/processed/dim_seller.csv'       (HEADER, DELIMITER ',');
COPY fact_orders      FROM 'data/processed/fact_orders.csv'      (HEADER, DELIMITER ',');
COPY fact_order_items FROM 'data/processed/fact_order_items.csv' (HEADER, DELIMITER ',');

-- Row-count check
SELECT 'dim_date' AS tbl, COUNT(*) AS n FROM dim_date
UNION ALL SELECT 'dim_customer', COUNT(*) FROM dim_customer
UNION ALL SELECT 'dim_product', COUNT(*) FROM dim_product
UNION ALL SELECT 'dim_seller', COUNT(*) FROM dim_seller
UNION ALL SELECT 'fact_orders', COUNT(*) FROM fact_orders
UNION ALL SELECT 'fact_order_items', COUNT(*) FROM fact_order_items;
