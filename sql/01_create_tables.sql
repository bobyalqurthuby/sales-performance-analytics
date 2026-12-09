-- =====================================================================
-- 01_create_tables.sql
-- Star schema for the Olist sales analytics project.
-- Written in ANSI SQL; runs as-is on DuckDB and PostgreSQL
-- (on MySQL replace BOOLEAN with TINYINT(1) and TIMESTAMP with DATETIME).
-- =====================================================================

DROP TABLE IF EXISTS fact_order_items;
DROP TABLE IF EXISTS fact_orders;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_seller;

CREATE TABLE dim_date (
    date            DATE PRIMARY KEY,
    year            INTEGER,
    quarter         VARCHAR(2),
    month           INTEGER,
    month_name      VARCHAR(3),
    year_month      VARCHAR(7),
    week_start      DATE,
    weekday         VARCHAR(10),
    is_weekend      BOOLEAN
);

CREATE TABLE dim_customer (
    customer_unique_id  VARCHAR(32) PRIMARY KEY,
    customer_city       VARCHAR(100),
    customer_state      VARCHAR(2),
    customer_region     VARCHAR(20)
);

CREATE TABLE dim_product (
    product_id          VARCHAR(32) PRIMARY KEY,
    product_category    VARCHAR(100),
    weight_g            DOUBLE PRECISION,
    photos_qty          DOUBLE PRECISION,
    name_length         DOUBLE PRECISION,
    description_length  DOUBLE PRECISION
);

CREATE TABLE dim_seller (
    seller_id       VARCHAR(32) PRIMARY KEY,
    seller_city     VARCHAR(100),
    seller_state    VARCHAR(2),
    seller_region   VARCHAR(20)
);

-- Grain: one row per order
CREATE TABLE fact_orders (
    order_id                 VARCHAR(32) PRIMARY KEY,
    customer_unique_id       VARCHAR(32) REFERENCES dim_customer (customer_unique_id),
    order_purchase_timestamp TIMESTAMP,
    purchase_date            DATE REFERENCES dim_date (date),
    order_status             VARCHAR(20),
    is_revenue_order         BOOLEAN,        -- FALSE for canceled / unavailable
    item_count               INTEGER,
    seller_count             INTEGER,
    gmv                      DOUBLE PRECISION, -- sum of item prices (BRL)
    freight                  DOUBLE PRECISION,
    payment_value            DOUBLE PRECISION,
    payment_type             VARCHAR(20),
    installments             INTEGER,
    approval_hours           DOUBLE PRECISION,
    is_delivered             BOOLEAN,
    delivery_days            DOUBLE PRECISION, -- purchase -> delivered to customer
    estimated_days           DOUBLE PRECISION, -- purchase -> promised date
    is_late                  INTEGER,          -- 1 = delivered after promised date
    review_score             INTEGER,          -- 1..5
    customer_order_seq       INTEGER           -- 1 = customer's first order
);

-- Grain: one row per order item
CREATE TABLE fact_order_items (
    order_id            VARCHAR(32) REFERENCES fact_orders (order_id),
    order_item_id       INTEGER,
    product_id          VARCHAR(32) REFERENCES dim_product (product_id),
    seller_id           VARCHAR(32) REFERENCES dim_seller (seller_id),
    customer_unique_id  VARCHAR(32) REFERENCES dim_customer (customer_unique_id),
    purchase_date       DATE REFERENCES dim_date (date),
    order_status        VARCHAR(20),
    is_revenue_order    BOOLEAN,
    price               DOUBLE PRECISION,
    freight_value       DOUBLE PRECISION,
    is_delivered        BOOLEAN,
    delivery_days       DOUBLE PRECISION,
    is_late             INTEGER,
    review_score        INTEGER,
    PRIMARY KEY (order_id, order_item_id)
);
