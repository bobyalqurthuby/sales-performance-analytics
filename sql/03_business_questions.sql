-- =====================================================================
-- 03_business_questions.sql
-- Business questions answered with SQL (DuckDB / PostgreSQL).
-- Revenue = GMV = sum of item prices, excluding canceled/unavailable orders.
-- Each query starts with a "-- @name:" tag used by src/run_sql.py.
-- =====================================================================


-- @name: q01_monthly_kpis
-- Q1. How do revenue, orders, AOV and MoM growth develop month by month?
WITH m AS (
    SELECT d.year_month,
           SUM(o.gmv)                          AS revenue,
           COUNT(*)                            AS orders,
           COUNT(DISTINCT o.customer_unique_id) AS customers
    FROM fact_orders o
    JOIN dim_date d ON d.date = o.purchase_date
    WHERE o.is_revenue_order
    GROUP BY d.year_month
)
SELECT year_month,
       ROUND(revenue, 0)                                   AS revenue,
       orders,
       customers,
       ROUND(revenue / orders, 2)                          AS aov,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY year_month))
             / LAG(revenue) OVER (ORDER BY year_month), 1) AS revenue_mom_pct
FROM m
ORDER BY year_month;


-- @name: q02_yoy_jan_aug
-- Q2. Year-over-year growth, comparing the same period (Jan-Aug) of 2017 vs 2018.
SELECT d.year,
       ROUND(SUM(o.gmv), 0)                AS revenue,
       COUNT(*)                            AS orders,
       ROUND(SUM(o.gmv) / COUNT(*), 2)     AS aov
FROM fact_orders o
JOIN dim_date d ON d.date = o.purchase_date
WHERE o.is_revenue_order AND d.month BETWEEN 1 AND 8
GROUP BY d.year
ORDER BY d.year;


-- @name: q03_category_pareto
-- Q3. Which categories drive revenue? (Pareto / cumulative share)
WITH c AS (
    SELECT p.product_category,
           SUM(i.price)               AS revenue,
           COUNT(*)                   AS units,
           COUNT(DISTINCT i.order_id) AS orders
    FROM fact_order_items i
    JOIN dim_product p ON p.product_id = i.product_id
    WHERE i.is_revenue_order
    GROUP BY p.product_category
)
SELECT product_category,
       ROUND(revenue, 0)                                              AS revenue,
       units,
       ROUND(revenue / units, 2)                                      AS avg_price,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 2)               AS share_pct,
       ROUND(100.0 * SUM(revenue) OVER (ORDER BY revenue DESC)
             / SUM(revenue) OVER (), 2)                               AS cumulative_share_pct,
       RANK() OVER (ORDER BY revenue DESC)                            AS revenue_rank
FROM c
ORDER BY revenue DESC;


-- @name: q04_category_growth
-- Q4. Fastest-growing categories: Jan-Aug 2018 vs Jan-Aug 2017 (min. 100k BRL in 2018).
WITH y AS (
    SELECT p.product_category,
           SUM(CASE WHEN d.year = 2017 THEN i.price ELSE 0 END) AS rev_2017,
           SUM(CASE WHEN d.year = 2018 THEN i.price ELSE 0 END) AS rev_2018
    FROM fact_order_items i
    JOIN dim_product p ON p.product_id = i.product_id
    JOIN dim_date d    ON d.date = i.purchase_date
    WHERE i.is_revenue_order AND d.month BETWEEN 1 AND 8
    GROUP BY p.product_category
)
SELECT product_category,
       ROUND(rev_2017, 0) AS rev_2017,
       ROUND(rev_2018, 0) AS rev_2018,
       ROUND(100.0 * (rev_2018 - rev_2017) / NULLIF(rev_2017, 0), 1) AS growth_pct
FROM y
WHERE rev_2018 >= 100000
ORDER BY growth_pct DESC;


-- @name: q05_region_state
-- Q5. Revenue, delivery speed and lateness by customer state.
SELECT c.customer_region,
       c.customer_state,
       COUNT(*)                                   AS orders,
       ROUND(SUM(o.gmv), 0)                       AS revenue,
       ROUND(100.0 * SUM(o.gmv) / SUM(SUM(o.gmv)) OVER (), 2) AS revenue_share_pct,
       ROUND(AVG(o.freight / NULLIF(o.gmv, 0)) * 100, 1)       AS freight_to_price_pct,
       ROUND(AVG(o.delivery_days), 1)             AS avg_delivery_days,
       ROUND(100.0 * AVG(o.is_late), 1)           AS late_rate_pct,
       ROUND(AVG(o.review_score), 2)              AS avg_review
FROM fact_orders o
JOIN dim_customer c ON c.customer_unique_id = o.customer_unique_id
WHERE o.is_revenue_order
GROUP BY c.customer_region, c.customer_state
ORDER BY revenue DESC;


-- @name: q06_late_delivery_vs_review
-- Q6. How much does late delivery hurt customer satisfaction?
SELECT CASE WHEN is_late = 1 THEN 'Late' ELSE 'On time' END AS delivery_status,
       COUNT(*)                                    AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct,
       ROUND(AVG(review_score), 2)                 AS avg_review,
       ROUND(100.0 * AVG(CASE WHEN review_score <= 2 THEN 1 ELSE 0 END), 1) AS bad_review_pct
FROM fact_orders
WHERE is_delivered AND review_score IS NOT NULL
GROUP BY 1
ORDER BY 1;


-- @name: q07_seller_concentration
-- Q7. Seller concentration: what share of revenue comes from the top 10% of sellers?
WITH s AS (
    SELECT seller_id, SUM(price) AS revenue
    FROM fact_order_items
    WHERE is_revenue_order
    GROUP BY seller_id
), r AS (
    SELECT seller_id, revenue,
           NTILE(10) OVER (ORDER BY revenue DESC) AS decile
    FROM s
)
SELECT decile,
       COUNT(*)                                          AS sellers,
       ROUND(SUM(revenue), 0)                            AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 1) AS revenue_share_pct
FROM r
GROUP BY decile
ORDER BY decile;


-- @name: q08_payment_mix
-- Q8. Payment mix and use of installments.
SELECT payment_type,
       COUNT(*)                                          AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS order_share_pct,
       ROUND(AVG(payment_value), 2)                      AS avg_payment,
       ROUND(AVG(installments), 1)                       AS avg_installments,
       ROUND(100.0 * AVG(CASE WHEN installments > 1 THEN 1 ELSE 0 END), 1) AS pct_with_installments
FROM fact_orders
WHERE is_revenue_order AND payment_type <> 'Unknown'
GROUP BY payment_type
ORDER BY orders DESC;


-- @name: q09_repeat_customers
-- Q9. Customer loyalty: how many customers buy more than once?
WITH c AS (
    SELECT customer_unique_id, COUNT(*) AS n_orders, SUM(gmv) AS revenue
    FROM fact_orders
    WHERE is_revenue_order
    GROUP BY customer_unique_id
)
SELECT CASE WHEN n_orders = 1 THEN '1 order'
            WHEN n_orders = 2 THEN '2 orders'
            ELSE '3+ orders' END                         AS segment,
       COUNT(*)                                          AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS customer_share_pct,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2) AS revenue_share_pct
FROM c
GROUP BY 1
ORDER BY 1;


-- @name: q10_weekday_hour
-- Q10. When do customers buy? (weekday x hour heatmap source)
SELECT d.weekday,
       EXTRACT(HOUR FROM o.order_purchase_timestamp) AS hour,
       COUNT(*)                                      AS orders
FROM fact_orders o
JOIN dim_date d ON d.date = o.purchase_date
WHERE o.is_revenue_order
GROUP BY d.weekday, EXTRACT(HOUR FROM o.order_purchase_timestamp)
ORDER BY d.weekday, hour;
