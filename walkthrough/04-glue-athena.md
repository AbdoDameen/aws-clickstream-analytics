# 04 — Glue & Athena

## What is AWS Glue?

**Glue** is a managed ETL (Extract, Transform, Load) service. But the part we care about is the **Glue Data Catalog** — a metadata store that knows where your data lives and what it looks like.

Think of it like a **library catalogue**:
- The S3 bucket is the library itself (all the books are on the shelves)
- Glue is the catalogue (it tells you which shelf each book is on, what genre it is, who wrote it)
- Athena is the librarian (it reads the catalogue, goes to the right shelf, and finds your books)

When Athena queries your data, it first asks Glue: "Where's the data and what columns does it have?" Glue responds with the schema and partition locations. Athena then reads only the relevant files from S3.

## What is Amazon Athena?

**Athena** is a serverless SQL query engine. You give it SQL queries, and it reads data directly from S3 — no database to set up, no servers to manage.

Key points:
- **Pay-per-query:** $5.00 per TB of data scanned
- **Standard SQL:** Works with existing SQL skills
- **Fast:** Returns results in seconds on most datasets
- **Works with Glue:** Uses the Glue Data Catalog for schema info

---

## Step 1: Create a Glue Database

1. Go to the **AWS Glue Console**: https://console.aws.amazon.com/glue/

2. In the left menu, click **Databases** under **Data Catalog**

3. Click **Add database**

4. **Database name:** `clickstream_db`

5. **Description:** `Clickstream analytics data lake`

6. **Location:** Leave blank (the location is in the table definition)

7. Click **Create database**

You should see `clickstream_db` appear in the databases list.

---

## Step 2: Create the Table (Option A — SQL via Athena)

This is the easiest way. We'll run the DDL (Data Definition Language) from `src/glue/schema.sql` directly in Athena.

1. Go to the **Athena Console**: https://console.aws.amazon.com/athena/

2. If this is your first time using Athena, you'll see a prompt to set up a query result location. Click **Settings** (top-right) and set:

   **Query result location:** `s3://aws-clickstream-analytics-abdodameen/athena-results/`

   (Create the folder `athena-results/` in your S3 bucket first if it doesn't exist)

3. In the query editor, paste the CREATE EXTERNAL TABLE statement from `src/glue/schema.sql` — but **remember to replace `YOURNAME`** with your actual bucket name suffix!

   For example, if your bucket is `aws-clickstream-analytics-abdodameen`, replace all three instances of `YOURNAME` with `abdodameen`.

4. Click **Run** (or press Ctrl+Enter)

5. You should see: `Query successful.` and `Database: clickstream_db`

6. To verify, run:
   ```sql
   SHOW TABLES IN clickstream_db;
   ```
   You should see: `clickstream_events`

7. Check the schema:
   ```sql
   DESCRIBE clickstream_db.clickstream_events;
   ```
   You should see 18 columns plus 4 partition columns.

---

## Step 2: Create the Table (Option B — Glue Console)

If you prefer the Glue Console's visual interface:

1. In the **Glue Console**, click **Tables** under **Data Catalog**

2. Click **Add table**

3. **Table name:** `clickstream_events`
4. **Database:** Select `clickstream_db`
5. **Location:** `s3://aws-clickstream-analytics-abdodameen/streaming-raw/`
6. **Classification:** `json`
7. **Serde:** `org.openx.data.jsonserde.JsonSerde`

8. Add columns matching the schema in `src/glue/schema.sql`

9. Add partition columns: `year (string)`, `month (string)`, `day (string)`, `hour (string)`

10. Click **Finish**

---

## Step 3: Add Partitions

Athena needs to know which partition folders exist in S3. There are two ways to add them.

### Option A — MSCK REPAIR TABLE (Simple but Slow)

Run this once:

```sql
MSCK REPAIR TABLE clickstream_db.clickstream_events;
```

This scans your S3 bucket and adds ALL partitions it finds.

**Downside:** For large datasets, this can take a long time because it has to scan every folder.

### Option B — ALTER TABLE ADD PARTITION (Fast but Manual)

If you know exactly which folders exist, add them manually:

```sql
ALTER TABLE clickstream_db.clickstream_events
ADD PARTITION (year='2025', month='05', day='29', hour='14')
LOCATION 's3://aws-clickstream-analytics-abdodameen/streaming-raw/year=2025/month=05/day=29/hour=14/';
```

Repeat for each unique `year/month/day/hour` combination you want to query.

**For testing,** MSCK REPAIR TABLE is fine. Run it once and forget it.

---

## Step 3.5: Optional — Set Up a Glue Crawler

A **Glue Crawler** automatically discovers new partitions and updates the catalog. This is great for production but optional for testing.

1. In the **Glue Console**, go to **Crawlers** → **Create crawler**

2. **Crawler name:** `clickstream-crawler`

3. **Data source:** Click **Add a data source** → Select **S3** → Path: `s3://aws-clickstream-analytics-abdodameen/streaming-raw/`

4. **IAM role:** Select **Create an IAM role** → `AWSGlueServiceRole-clickstream`

5. **Output database:** Select `clickstream_db`

6. **Frequency:** `Run on demand`

7. Click **Create crawler**

8. Select the crawler and click **Run**

After it completes (usually 1–2 minutes), check your table — new partitions should be added automatically.

---

## Step 4: Run Sample Queries

Now the fun part — let's actually query our data!

### Query 1: Count Total Events

```sql
SELECT COUNT(*) AS total_events
FROM clickstream_db.clickstream_events;
```

### Query 2: Event Type Breakdown

```sql
SELECT
    event_type,
    COUNT(*) AS event_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage
FROM clickstream_db.clickstream_events
GROUP BY event_type
ORDER BY event_count DESC;
```

### Query 3: Recent Events

```sql
SELECT event_type, user_id, city, amount, event_date, event_hour
FROM clickstream_db.clickstream_events
ORDER BY timestamp DESC
LIMIT 20;
```

### Query 4: Check Partition Pruning

```sql
SELECT event_date, COUNT(*) AS count
FROM clickstream_db.clickstream_events
WHERE year = '2025' AND month = '05'
GROUP BY event_date
ORDER BY event_date;
```

Notice how the `WHERE year = '2025' AND month = '05'` clause means Athena only reads files in those folders — it doesn't scan the entire bucket. This is **partition pruning** and it's what makes Athena fast and cheap.

---

## Step 5: Common Athena Errors

| Error | Cause | Fix |
|---|---|---|
| `HIVE_PATH_ALREADY_EXISTS` | MSCK REPAIR TABLE ran more than once | It's harmless — just a warning |
| `No output location provided` | Query result location not set | Go to Settings and set the S3 path |
| `Column not found: event_date` | Table was created before partitions existed | Run MSCK REPAIR TABLE |
| `Zero records returned` (when you know there's data) | Partitions not loaded | ALTER TABLE ADD PARTITION or run MSCK REPAIR TABLE |
| `Insufficient permissions` | Athena can't read S3 | Check that the Athena workgroup has S3 read access |
| `Query timeout` | Large dataset without partition filter | Add WHERE year/... to limit scan range |
| `JSON parsing error` | Malformed JSON in S3 files | Check your Lambda transform output |
| `GENERIC_INTERNAL_ERROR` | Temporary Athena issue | Wait a moment and retry |
| `Table not found` | Wrong database selected | Check the database dropdown in the Athena query editor |

---

## Step 6: Best Practices for Athena

1. **Always filter by partitions first** — `WHERE year = '2025' AND month = '05'` limits data scanned
2. **Use `SELECT column1, column2`** instead of `SELECT *` — fewer columns = less data scanned = cheaper
3. **Convert to columnar formats** for production — Parquet or ORC compresses better than JSON
4. **Compress files** — gzip or snappy compression reduces scan costs
5. **Use CTAS (CREATE TABLE AS SELECT)** to create optimised copies of your data
6. **Set a cost limit** on your Athena workgroup — prevents runaway queries

---

## What's Next?

We have data in S3, a schema in Glue, and SQL queries in Athena. Now let's generate some real clickstream events!

➡️ Proceed to **05-data-generator.md**
