-- ════════════════════════════════════════════════════════════════════════════
-- Clickstream Analytics — 18 Ready-to-Run SQL Queries
-- ────────────────────────────────────────────────────────────────────────────
-- All queries target the 'clickstream_db.clickstream_events' table.
-- Replace YOURNAME with your S3 bucket suffix before running DDL.
--
-- Author: Abdo Dameen
-- ════════════════════════════════════════════════════════════════════════════

-- ════════════════════════════════════════════════════════════════════════════
-- SECTION 1: DATA EXPLORATION & VALIDATION
-- ════════════════════════════════════════════════════════════════════════════

-- 1.1. Total event count
SELECT COUNT(*) AS total_events
FROM clickstream_db.clickstream_events;

-- 1.2. Count by partition (year/month) to verify data distribution
SELECT year, month, COUNT(*) AS event_count
FROM clickstream_db.clickstream_events
GROUP BY year, month
ORDER BY year DESC, month DESC;

-- 1.3. Unique users
SELECT COUNT(DISTINCT user_id) AS unique_users
FROM clickstream_db.clickstream_events;

-- 1.4. Data date range
SELECT MIN(event_date) AS earliest_event, MAX(event_date) AS latest_event
FROM clickstream_db.clickstream_events;

-- 1.5. Sample of recent events (peek at the data)
SELECT event_id, event_type, user_id, amount, city, event_date, event_hour
FROM clickstream_db.clickstream_events
WHERE year = '2025'
ORDER BY timestamp DESC
LIMIT 20;

-- 1.6. Check for null or missing values in key fields
SELECT
    COUNT(*) AS total,
    SUM(CASE WHEN user_id IS NULL OR user_id = '' THEN 1 ELSE 0 END) AS null_user_id,
    SUM(CASE WHEN event_type IS NULL OR event_type = '' THEN 1 ELSE 0 END) AS null_event_type,
    SUM(CASE WHEN session_id IS NULL OR session_id = '' THEN 1 ELSE 0 END) AS null_session_id,
    SUM(CASE WHEN timestamp IS NULL THEN 1 ELSE 0 END) AS null_timestamp
FROM clickstream_db.clickstream_events;


-- ════════════════════════════════════════════════════════════════════════════
-- SECTION 2: EVENT DISTRIBUTION & TRENDS
-- ════════════════════════════════════════════════════════════════════════════

-- 2.1. Event type breakdown
SELECT
    event_type,
    event_category,
    COUNT(*) AS event_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage
FROM clickstream_db.clickstream_events
GROUP BY event_type, event_category
ORDER BY event_count DESC;

-- 2.2. Events over time (daily)
SELECT
    event_date,
    COUNT(*) AS event_count
FROM clickstream_db.clickstream_events
GROUP BY event_date
ORDER BY event_date;

-- 2.3. Events over time (hourly, for a specific day)
SELECT
    event_hour,
    COUNT(*) AS event_count
FROM clickstream_db.clickstream_events
WHERE event_date = '2025-05-29'
GROUP BY event_hour
ORDER BY event_hour;

-- 2.4. Events by device type
SELECT
    device_type,
    COUNT(*) AS event_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage
FROM clickstream_db.clickstream_events
GROUP BY device_type
ORDER BY event_count DESC;

-- 2.5. Events by city (top 20)
SELECT
    city,
    COUNT(*) AS event_count
FROM clickstream_db.clickstream_events
GROUP BY city
ORDER BY event_count DESC
LIMIT 20;

-- 2.6. Top referrer sources
SELECT
    referrer,
    COUNT(*) AS event_count,
    COUNT(DISTINCT user_id) AS unique_users,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS traffic_share_pct
FROM clickstream_db.clickstream_events
GROUP BY referrer
ORDER BY event_count DESC;


-- ════════════════════════════════════════════════════════════════════════════
-- SECTION 3: CONVERSION FUNNEL ANALYSIS
-- ════════════════════════════════════════════════════════════════════════════

-- 3.1. Overall conversion funnel (all time)
SELECT
    'Page View'        AS stage,
    COUNT(DISTINCT CASE WHEN event_type = 'page_view'   THEN session_id END) AS sessions,
    100.0              AS pct_of_top
UNION ALL
SELECT
    'Add to Cart',
    COUNT(DISTINCT CASE WHEN event_type = 'add_to_cart' THEN session_id END),
    ROUND(
        COUNT(DISTINCT CASE WHEN event_type = 'add_to_cart' THEN session_id END) * 100.0 /
        NULLIF(COUNT(DISTINCT CASE WHEN event_type = 'page_view'   THEN session_id END), 0), 2
    )
FROM clickstream_db.clickstream_events
UNION ALL
SELECT
    'Purchase',
    COUNT(DISTINCT CASE WHEN event_type = 'purchase'    THEN session_id END),
    ROUND(
        COUNT(DISTINCT CASE WHEN event_type = 'purchase'    THEN session_id END) * 100.0 /
        NULLIF(COUNT(DISTINCT CASE WHEN event_type = 'page_view'   THEN session_id END), 0), 2
    )
FROM clickstream_db.clickstream_events;

-- 3.2. Conversion funnel by device type
SELECT
    device_type,
    COUNT(DISTINCT CASE WHEN event_type = 'page_view'   THEN session_id END) AS page_views,
    COUNT(DISTINCT CASE WHEN event_type = 'add_to_cart' THEN session_id END) AS add_to_cart,
    COUNT(DISTINCT CASE WHEN event_type = 'purchase'    THEN session_id END) AS purchases,
    ROUND(
        COUNT(DISTINCT CASE WHEN event_type = 'purchase' THEN session_id END) * 100.0 /
        NULLIF(COUNT(DISTINCT CASE WHEN event_type = 'page_view' THEN session_id END), 0), 2
    ) AS conversion_rate_pct
FROM clickstream_db.clickstream_events
GROUP BY device_type
ORDER BY conversion_rate_pct DESC;

-- 3.3. Sessions with purchases (complete funnels)
SELECT
    session_id,
    user_id,
    COUNT(*) AS events_in_session,
    MAX(amount) AS purchase_amount,
    MIN(event_date) AS session_date
FROM clickstream_db.clickstream_events
WHERE session_id IN (
    SELECT DISTINCT session_id
    FROM clickstream_db.clickstream_events
    WHERE event_type = 'purchase'
)
GROUP BY session_id, user_id
ORDER BY session_date DESC
LIMIT 20;


-- ════════════════════════════════════════════════════════════════════════════
-- SECTION 4: REVENUE & PRODUCT ANALYSIS
-- ════════════════════════════════════════════════════════════════════════════

-- 4.1. Total revenue
SELECT
    COUNT(*) AS purchase_count,
    ROUND(SUM(amount), 2) AS total_revenue,
    ROUND(AVG(amount), 2) AS avg_order_value
FROM clickstream_db.clickstream_events
WHERE event_type = 'purchase';

-- 4.2. Revenue by category
SELECT
    category,
    COUNT(*) AS purchase_count,
    ROUND(SUM(amount), 2) AS total_revenue,
    ROUND(AVG(amount), 2) AS avg_order_value,
    ROUND(SUM(amount) * 100.0 / SUM(SUM(amount)) OVER (), 2) AS revenue_share_pct
FROM clickstream_db.clickstream_events
WHERE event_type = 'purchase'
GROUP BY category
ORDER BY total_revenue DESC;

-- 4.3. Revenue over time (daily)
SELECT
    event_date,
    COUNT(*) AS purchase_count,
    ROUND(SUM(amount), 2) AS daily_revenue,
    ROUND(AVG(amount), 2) AS avg_order_value
FROM clickstream_db.clickstream_events
WHERE event_type = 'purchase'
GROUP BY event_date
ORDER BY event_date;

-- 4.4. Top products by revenue
SELECT
    product_id,
    category,
    COUNT(*) AS purchase_count,
    ROUND(SUM(amount), 2) AS total_revenue
FROM clickstream_db.clickstream_events
WHERE event_type = 'purchase'
GROUP BY product_id, category
ORDER BY total_revenue DESC
LIMIT 20;

-- 4.5. Products most viewed but least purchased (high drop-off)
WITH product_stats AS (
    SELECT
        product_id,
        category,
        SUM(CASE WHEN event_type = 'page_view'   THEN 1 ELSE 0 END) AS views,
        SUM(CASE WHEN event_type = 'add_to_cart' THEN 1 ELSE 0 END) AS cart_adds,
        SUM(CASE WHEN event_type = 'purchase'    THEN 1 ELSE 0 END) AS purchases
    FROM clickstream_db.clickstream_events
    WHERE product_id IS NOT NULL
    GROUP BY product_id, category
)
SELECT
    product_id,
    category,
    views,
    cart_adds,
    purchases,
    ROUND(purchases * 100.0 / NULLIF(views, 0), 2) AS view_to_purchase_pct
FROM product_stats
WHERE views > 0
ORDER BY views DESC, view_to_purchase_pct ASC
LIMIT 20;


-- ════════════════════════════════════════════════════════════════════════════
-- SECTION 5: USER BEHAVIOUR & RETENTION
-- ════════════════════════════════════════════════════════════════════════════

-- 5.1. User activity ranking (top 10 most active users)
SELECT
    user_id,
    COUNT(*) AS total_events,
    COUNT(DISTINCT session_id) AS session_count,
    MIN(event_date) AS first_seen,
    MAX(event_date) AS last_seen,
    COUNT(DISTINCT event_date) AS active_days
FROM clickstream_db.clickstream_events
GROUP BY user_id
ORDER BY total_events DESC
LIMIT 10;

-- 5.2. Simple day-over-day retention
WITH user_first_seen AS (
    SELECT
        user_id,
        MIN(event_date) AS first_event_date
    FROM clickstream_db.clickstream_events
    GROUP BY user_id
)
SELECT
    ufs.first_event_date AS cohort_date,
    COUNT(DISTINCT ufs.user_id) AS cohort_size,
    COUNT(DISTINCT CASE WHEN e.event_date = ufs.first_event_date THEN e.user_id END) AS day_0,
    COUNT(DISTINCT CASE WHEN e.event_date = DATE_ADD('day', 1, ufs.first_event_date) THEN e.user_id END) AS day_1,
    COUNT(DISTINCT CASE WHEN e.event_date = DATE_ADD('day', 3, ufs.first_event_date) THEN e.user_id END) AS day_3,
    COUNT(DISTINCT CASE WHEN e.event_date = DATE_ADD('day', 7, ufs.first_event_date) THEN e.user_id END) AS day_7,
    COUNT(DISTINCT CASE WHEN e.event_date = DATE_ADD('day', 14, ufs.first_event_date) THEN e.user_id END) AS day_14
FROM user_first_seen ufs
LEFT JOIN clickstream_db.clickstream_events e
    ON ufs.user_id = e.user_id
GROUP BY ufs.first_event_date
ORDER BY ufs.first_event_date DESC;

-- 5.3. Average session duration (estimated via events per session)
SELECT
    event_type,
    AVG(session_event_count) AS avg_events_per_session,
    MAX(session_event_count) AS max_events_in_session,
    MIN(session_event_count) AS min_events_in_session
FROM (
    SELECT
        event_type,
        session_id,
        COUNT(*) AS session_event_count
    FROM clickstream_db.clickstream_events
    GROUP BY event_type, session_id
) AS session_stats
GROUP BY event_type
ORDER BY avg_events_per_session DESC;

-- 5.4. Users who viewed but never purchased (abandonment)
SELECT
    COUNT(DISTINCT user_id) AS viewers,
    COUNT(DISTINCT CASE WHEN user_id IN (
        SELECT DISTINCT user_id FROM clickstream_db.clickstream_events WHERE event_type = 'page_view'
    ) THEN user_id END) AS unique_viewers,
    COUNT(DISTINCT CASE WHEN user_id IN (
        SELECT DISTINCT user_id FROM clickstream_db.clickstream_events WHERE event_type = 'purchase'
    ) THEN user_id END) AS purchasers,
    ROUND(
        COUNT(DISTINCT CASE WHEN user_id IN (
            SELECT DISTINCT user_id FROM clickstream_db.clickstream_events WHERE event_type = 'purchase'
        ) THEN user_id END) * 100.0 /
        NULLIF(COUNT(DISTINCT CASE WHEN user_id IN (
            SELECT DISTINCT user_id FROM clickstream_db.clickstream_events WHERE event_type = 'page_view'
        ) THEN user_id END), 0), 2
    ) AS viewer_to_buyer_pct
FROM clickstream_db.clickstream_events;


-- ════════════════════════════════════════════════════════════════════════════
-- SECTION 6: GEO & TRAFFIC ANALYSIS
-- ════════════════════════════════════════════════════════════════════════════

-- 6.1. Revenue by city (top 15)
SELECT
    city,
    COUNT(*) AS purchase_count,
    ROUND(SUM(amount), 2) AS total_revenue,
    ROUND(AVG(amount), 2) AS avg_order_value
FROM clickstream_db.clickstream_events
WHERE event_type = 'purchase'
GROUP BY city
ORDER BY total_revenue DESC
LIMIT 15;

-- 6.2. Conversion rate by referrer source
SELECT
    referrer,
    COUNT(DISTINCT CASE WHEN event_type = 'page_view'   THEN session_id END) AS sessions,
    COUNT(DISTINCT CASE WHEN event_type = 'purchase'    THEN session_id END) AS purchase_sessions,
    ROUND(
        COUNT(DISTINCT CASE WHEN event_type = 'purchase' THEN session_id END) * 100.0 /
        NULLIF(COUNT(DISTINCT CASE WHEN event_type = 'page_view' THEN session_id END), 0), 2
    ) AS conversion_rate_pct
FROM clickstream_db.clickstream_events
GROUP BY referrer
ORDER BY conversion_rate_pct DESC;
