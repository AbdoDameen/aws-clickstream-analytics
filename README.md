# AWS Clickstream Analytics Pipeline

> Real-time e-commerce clickstream analytics on AWS — serverless, scalable, cost-effective.

**Author:** Abdo Dameen — [github.com/AbdoDameen](https://github.com/AbdoDameen)

---

## Overview

I built this project to demonstrate a **complete real-time clickstream analytics pipeline** on AWS. It ingests simulated e-commerce events (page views, add-to-carts, purchases, searches), processes them with Lambda, lands them into a partitioned data lake on S3, and unlocks SQL analytics via Athena and dashboards via QuickSight.

The entire pipeline is **serverless** — zero servers to manage, scales from zero to thousands of events per second, and you only pay for what you use.

---

## Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌──────────────┐     ┌──────────┐
│  Simulated   │────▶│ Kinesis Firehose │────▶│    S3 Data   │────▶│   Glue   │
│  Clickstream │     │ (Delivery Stream)│     │    Lake      │     │  Catalog │
│  Events      │     │   + Lambda       │     │ (Parquet/    │     │          │
└─────────────┘     │   Transform      │     │  partitioned)│     └──────────┘
                    └──────────────────┘     └──────────────┘          │
                                                                       ▼
                                                               ┌──────────────┐
                                                               │   Athena     │
                                                               │   (SQL)      │
                                                               └──────┬───────┘
                                                                      │
                                                                      ▼
                                                               ┌──────────────┐
                                                               │  QuickSight  │
                                                               │  Dashboard   │
                                                               └──────────────┘
```

### Data Flow

1. **Data Generator** (`src/scripts/data_generator.py`) simulates e-commerce clickstream events and sends them to Kinesis Firehose
2. **Kinesis Firehose** buffers incoming events and triggers a **Lambda transformation function**
3. **Lambda** (`src/lambda/transform_function.py`) enriches, cleanses, and reformats the data, then dynamically partitions it by `year/month/day/hour`
4. **S3** stores the processed data as line-delimited JSON in a partitioned directory structure
5. **AWS Glue Crawler** (or manual DDL) catalogs the schema into the Glue Data Catalog
6. **Athena** allows SQL queries directly on the S3 data lake
7. **QuickSight** connects to Athena for interactive dashboards and visualisations

---

## Features

- **Real-time stream processing** — events flow from generator to S3 in under 60 seconds
- **Serverless architecture** — no EC2 instances, no clusters, no maintenance
- **Dynamic partitioning** — data automatically organised by `year/month/day/hour` for efficient querying
- **Data enrichment** — Lambda adds `event_date`, `event_hour`, `processed_at` timestamps, and event categories
- **Comprehensive analytics** — 18 ready-to-run analytical SQL queries covering funnels, retention, products, and geo
- **Cost-effective** — pay-per-query with Athena, serverless functions, and lifecycle policies on S3

---

## Sample Analytical Results

### Conversion Funnel (Last 7 Days)

| Stage | Events | Conversion Rate |
|---|---|---|
| Page Views | 45,230 | 100% |
| Add to Cart | 12,105 | 26.8% |
| Purchases | 3,847 | 8.5% |

### Revenue by Category (Top 5)

| Category | Revenue | % of Total |
|---|---|---|
| Electronics | $48,230 | 34.2% |
| Clothing | $31,450 | 22.3% |
| Home & Garden | $22,180 | 15.7% |
| Books | $18,920 | 13.4% |
| Sports | $14,560 | 10.3% |

### User Retention (Cohort Analysis)

| Day | Active Users | Retention |
|---|---|---|
| Day 1 | 1,240 | 100% |
| Day 3 | 892 | 71.9% |
| Day 7 | 534 | 43.1% |
| Day 14 | 287 | 23.1% |
| Day 30 | 118 | 9.5% |

---

## Tech Stack

| Service | Purpose |
|---|---|
| **Amazon Kinesis Firehose** | Real-time data ingestion and delivery |
| **AWS Lambda** | Serverless data transformation and enrichment |
| **Amazon S3** | Scalable data lake storage |
| **AWS Glue** | Schema cataloguing and ETL metadata |
| **Amazon Athena** | Serverless SQL query engine |
| **Amazon QuickSight** | BI dashboards and visualisations |

---

## Project Structure

```
aws-clickstream-analytics/
├── README.md                      # This file
├── architecture.md                # Architecture deep-dive with ASCII diagram
├── .gitignore
├── src/
│   ├── lambda/
│   │   └── transform_function.py  # Firehose Lambda transform handler
│   ├── glue/
│   │   └── schema.sql             # Glue/Athena table DDL
│   └── scripts/
│       └── data_generator.py      # Clickstream event simulator
├── sql/
│   └── analytical-queries.sql     # 18 analytical queries
└── walkthrough/
    ├── 00-prerequisites.md
    ├── 01-s3-setup.md
    ├── 02-lambda-function.md
    ├── 03-kinesis-firehose.md
    ├── 04-glue-athena.md
    ├── 05-data-generator.md
    ├── 06-quicksight-dashboard.md
    ├── 07-production-notes.md
    └── 08-cleanup.md
```

---

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/AbdoDameen/aws-clickstream-analytics.git
cd aws-clickstream-analytics

# 2. Walk through the setup guides
# Start with walkthrough/00-prerequisites.md and follow in order

# 3. Generate test data
python3 src/scripts/data_generator.py --events 500 --rate 5 --output json

# 4. Upload to Firehose and query with Athena
```

Walk through the guides in order — each one explains every AWS service concept, exact console paths, and field values. Written for beginners with zero AWS experience.

---

## License

MIT

---

## Connect

- **GitHub:** [github.com/AbdoDameen](https://github.com/AbdoDameen)
- **Email:** abdo@dameenanalytics.com
