-- ════════════════════════════════════════════════════════════════════════════
-- AWS Glue / Athena Schema for Clickstream Events
-- ────────────────────────────────────────────────────────────────────────────
-- Run this in the Athena query editor (or Glue Console > Databases > Create
-- Table via SQL) to define the schema for the S3 data lake.
--
-- The data is stored as line-delimited JSON in S3, partitioned by
-- year/month/day/hour for efficient query pruning.
--
-- Author: Abdo Dameen
-- ════════════════════════════════════════════════════════════════════════════

-- ── Step 1: Create the Database ───────────────────────────────────────────

CREATE DATABASE IF NOT EXISTS clickstream_db
COMMENT 'Clickstream analytics data lake';


-- ── Step 2: Create the External Table ─────────────────────────────────────

CREATE EXTERNAL TABLE IF NOT EXISTS clickstream_db.clickstream_events (
    event_id         STRING  COMMENT 'Unique event identifier',
    user_id          STRING  COMMENT 'User identifier',
    session_id       STRING  COMMENT 'Session identifier',
    event_type       STRING  COMMENT 'Event type: page_view, add_to_cart, purchase, search, etc.',
    product_id       STRING  COMMENT 'Product identifier',
    category         STRING  COMMENT 'Product category (e.g. Electronics, Clothing)',
    amount           DOUBLE  COMMENT 'Transaction amount (for purchases)',
    timestamp        STRING  COMMENT 'ISO 8601 event timestamp',
    device_type      STRING  COMMENT 'User device: mobile, desktop, tablet',
    city             STRING  COMMENT 'User city',
    referrer         STRING  COMMENT 'Traffic source: google, facebook, direct, etc.',
    event_date       STRING  COMMENT 'Derived event date (YYYY-MM-DD)',
    event_hour       STRING  COMMENT 'Derived event hour (HH:00)',
    event_category   STRING  COMMENT 'Derived category: engagement, conversion, revenue, other',
    processed_at     STRING  COMMENT 'Lambda processing timestamp (UTC)'
)
PARTITIONED BY (
    year  STRING  COMMENT 'Partition: event year (YYYY)',
    month STRING  COMMENT 'Partition: event month (MM)',
    day   STRING  COMMENT 'Partition: event day (DD)',
    hour  STRING  COMMENT 'Partition: event hour (HH)'
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
WITH SERDEPROPERTIES (
    'ignore.malformed.json' = 'true',
    'mapping.timestamp'     = 'timestamp'
)
STORED AS INPUTFORMAT 'org.apache.hadoop.mapred.TextInputFormat'
OUTPUTFORMAT 'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat'
LOCATION 's3://aws-clickstream-analytics-YOURNAME/streaming-raw/'
TBLPROPERTIES (
    'classification'              = 'json',
    'projection.enabled'          = 'false',
    'skip.header.line.count'      = '1',
    'storage.location.template'   = 's3://aws-clickstream-analytics-YOURNAME/streaming-raw/year=${year}/month=${month}/day=${day}/hour=${hour}/'
);


-- ════════════════════════════════════════════════════════════════════════════
-- USAGE NOTES
-- ════════════════════════════════════════════════════════════════════════════
--
-- 1. Replace YOURNAME with your bucket name suffix (e.g., 'abdodameen')
--
-- 2. After data is loaded, add partitions:
--      MSCK REPAIR TABLE clickstream_db.clickstream_events;
--    OR manually:
--      ALTER TABLE clickstream_db.clickstream_events
--      ADD PARTITION (year='2025', month='05', day='29', hour='14')
--      LOCATION 's3://aws-clickstream-analytics-YOURNAME/streaming-raw/year=2025/month=05/day=29/hour=14/';
--
-- 3. Verify the schema:
--      DESCRIBE clickstream_db.clickstream_events;
--      SHOW PARTITIONS clickstream_db.clickstream_events;
--      SELECT COUNT(*) FROM clickstream_db.clickstream_events;
