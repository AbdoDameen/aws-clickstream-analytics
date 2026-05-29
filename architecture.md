# Architecture

## High-Level Architecture

This project implements a **serverless, real-time clickstream analytics pipeline** on AWS. Every component is fully managed — no servers to provision, no clusters to maintain.

## ASCII Diagram

```
                                  AWS Cloud
                              ┌─────────────────────────────────────────────────────────┐
                              │                                                         │
                              │   ┌─────────────┐       ┌───────────────────────┐       │
                              │   │             │       │                       │       │
   ┌──────────────┐          │   │  Kinesis    │       │     S3 Data Lake      │       │
   │              │   HTTP   │   │  Firehose   │──────▶│                       │       │
   │  Data        │───PUT───▶│   │  Delivery   │       │  s3://...analytics/   │       │
   │  Generator   │          │   │  Stream     │       │    streaming-raw/     │       │
   │  (Python)    │          │   │             │       │    └── year=YYYY/     │       │
   └──────────────┘          │   │  Buffer:    │       │        └── month=MM/  │       │
                              │   │  60s / 5MB │       │            └── day=DD/│       │
   ┌──────────────┐          │   │             │       │                hour=HH│       │
   │              │          │   └──────┬──────┘       │             /data.json │       │
   │  AWS Console │          │          │              │                       │       │
   │  (Manual)    │──────────┘         │              └───────────┬───────────┘       │
   └──────────────┘                    │ transforms               │                   │
                                      ▼                          │                   │
                              ┌──────────────┐                   │                   │
                              │              │                   │                   │
                              │   Lambda     │                   │                   │
                              │   Transform  │                   │                   │
                              │   Function   │                   │                   │
                              │              │                   │                   │
                              └──────────────┘                   │                   │
                                                                  ▼                   │
                              ┌───────────────────────────────────────────┐           │
                              │           AWS Glue Data Catalog          │           │
                              │                                           │           │
                              │  Database: clickstream_db                │           │
                              │  Table: clickstream_events               │           │
                              │  (Partitioned by year/month/day/hour)    │           │
                              └───────────────────┬───────────────────────┘           │
                                                   │                                   │
                                                   ▼                                   │
                              ┌───────────────────────────────────────────┐           │
                              │           Amazon Athena                   │           │
                              │                                           │           │
                              │  Serverless SQL queries                  │           │
                              │  Pay-per-query ($5/TB scanned)           │           │
                              └───────────────────┬───────────────────────┘           │
                                                   │                                   │
                                                   ▼                                   │
                              ┌───────────────────────────────────────────┐           │
                              │        Amazon QuickSight                  │           │
                              │                                           │           │
                              │  Interactive dashboards                  │           │
                              │  Bar charts, line charts, funnel vis     │           │
                              └───────────────────────────────────────────┘           │
                              │                                                         │
                              └─────────────────────────────────────────────────────────┘
```

## Component Breakdown

### 1. Data Sources

Events come from two sources:
- **Data Generator Script** (`data_generator.py`) — sends HTTP POST requests with JSON payloads directly to the Firehose endpoint
- **AWS Console Test** — manual upload of sample events via the Firehose console for testing

Each event contains:
| Field | Description | Example |
|---|---|---|
| `event_id` | Unique UUID | `a1b2c3d4-...` |
| `user_id` | User identifier | `user_0042` |
| `session_id` | Session identifier | `sess_8910` |
| `event_type` | Type of event | `page_view`, `add_to_cart`, `purchase`, `search` |
| `product_id` | Product identifier | `prod_005` |
| `category` | Product category | `Electronics` |
| `amount` | Transaction amount | `29.99` |
| `timestamp` | ISO 8601 timestamp | `2025-05-29T14:30:00Z` |
| `device_type` | User device | `mobile`, `desktop`, `tablet` |
| `city` | User city | `Sydney` |
| `referrer` | Traffic source | `google`, `facebook`, `direct` |

### 2. Kinesis Firehose Delivery Stream

- **Type:** Direct PUT (no Kinesis Data Streams needed)
- **Source:** Direct HTTP PUT from producer or AWS Console
- **Destination:** Amazon S3
- **Buffer:** 60 seconds or 5 MB (whichever comes first)
- **Transformation:** Lambda function enabled for data enrichment
- **Dynamic Partitioning:** Enabled to route data into `year=YYYY/month=MM/day=DD/hour=HH/` prefixes
- **Error Output:** Separate prefix for failed transformations

### 3. AWS Lambda (Transform Function)

- **Runtime:** Python 3.12
- **Trigger:** Kinesis Firehose (invoked for each buffered batch)
- **Permissions:** Reads from Firehose, writes to S3 via Firehose, logs to CloudWatch

**What the transform does:**
1. Decodes the base64-encoded input records from Firehose
2. Parses the JSON event payload
3. Enriches events with derived fields (`event_date`, `event_hour`, `event_category`)
4. Validates required fields, drops malformed records
5. Dynamically assigns partition values for Firehose routing
6. Returns the transformed records back to Firehose

### 4. Amazon S3 Data Lake

- **Bucket:** `aws-clickstream-analytics-{yourname}`
- **Raw data prefix:** `streaming-raw/`
- **Analytics prefix:** `streaming-analytics/`
- **Partitioning:** `year=YYYY/month=MM/day=DD/hour=HH/`
- **Storage class:** S3 Standard (with lifecycle transitions to Glacier after 90 days)
- **Data format:** Line-delimited JSON (one event per line)

### 5. AWS Glue Data Catalog

- **Database:** `clickstream_db`
- **Table:** `clickstream_events`
- **Classification:** `json`
- **Partitions:** `year` (string), `month` (string), `day` (string), `hour` (string)
- **SerDe:** `org.openx.data.jsonserde.JsonSerDe` (Hive-compatible JSON)
- **Table creation:** SQL DDL in `src/glue/schema.sql`, or via Glue Crawler

### 6. Amazon Athena

- **Engine:** Trino/Athena (Presto-based)
- **Workgroup:** `clickstream-workgroup` (with query result location configured)
- **Pricing:** $5.00 per TB of data scanned
- **Optimisation:** Partition pruning by `year`, `month`, `day`, `hour`

### 7. Amazon QuickSight

- **Edition:** Standard
- **SPICE capacity:** 1 GB (included with Standard)
- **Datasets:** Via Athena direct query or SPICE import
- **Visualisations:**
  - Event count by type (donut/bar chart)
  - Conversion funnel (waterfall chart)
  - Revenue by category (horizontal bar chart)
  - Events over time (line chart)
  - User city map (geo chart)
  - Top referrers (horizontal bar)

---

## Data Flow (Detailed)

```
  Step 1                          Step 2                          Step 3
  ┌──────────────┐               ┌────────────────┐              ┌──────────────┐
  │  Producer     │   JSON PUT   │ Firehose       │  base64 JSON │  Lambda      │
  │  sends event  │─────────────▶│ buffers batch  │─────────────▶│  transforms  │
  │  {user_id:..} │              │ + triggers     │              │  & enriches  │
  └──────────────┘              │ Lambda         │              └──────┬───────┘
                                  └────────────────┘                     │
                                                                         │ transformed JSON
                                                                         ▼
                                ┌────────────────────────────────────────────┐
                                │   Firehose writes to S3 with partitioning  │
                                │   s3://bucket/streaming-raw/year=2025/     │
                                │   month=05/day=29/hour=14/data-xxx.json    │
                                └────────────────────────────────────────────┘
                                                                         │
                                                                         ▼
                                ┌────────────────────────────────────────────┐
                                │   Glue Catalog has metadata + partitions   │
                                │   Athena queries the data lake            │
                                │   QuickSight renders the dashboard        │
                                └────────────────────────────────────────────┘
```

---

## Security Considerations

- **IAM roles** follow least-privilege principle — Lambda only gets S3 PutObject and Firehose access
- **S3 bucket policies** block public access
- **Firehose** encrypts data in transit (HTTPS) and at rest (SSE-S3)
- **CloudWatch Logs** store transformation logs with 30-day retention
- **Athena workgroup** enforces per-query cost limits

---

## Cost Optimisation

| Component | Estimated Monthly Cost |
|---|---|
| Kinesis Firehose (100 MB/day) | ~$0.05 |
| Lambda (10,000 invocations) | ~$0.00 (free tier) |
| S3 (1 GB storage) | ~$0.02 |
| Athena (500 GB scanned) | ~$2.50 |
| Glue Catalog | ~$1.00 |
| QuickSight (Standard, 1 user) | ~$12.00 |
| **Total** | **~$15.57/month** |

---

## Related Projects

- [aws-clickstream-analytics](https://github.com/AbdoDameen/aws-clickstream-analytics) — this project
- See my GitHub for more AWS data engineering projects
