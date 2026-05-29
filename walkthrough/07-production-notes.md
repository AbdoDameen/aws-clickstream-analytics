# 07 — Production Notes

This walkthrough project is great for learning and proof-of-concept, but a production pipeline needs a few upgrades. This guide covers the key considerations.

---

## 1. Kinesis Firehose — Auto-Scaling

For this project, we created a single Firehose delivery stream with fixed buffer settings. In production:

**Buffer tuning:**
- Start with 60 seconds / 5 MB (minimum)
- For higher throughput, increase buffer size to 5–50 MB
- For lower latency, decrease buffer interval to 60 seconds (can't go lower)

**Auto-scaling:**
Firehose automatically scales to handle throughput up to 5,000 records/second per stream. Beyond that:
- Enable **Server-side encryption** for compliance
- Use **Source backup** to S3 for raw data before transformation
- Consider **Kinesis Data Streams** as a source (provides replay capability)

---

## 2. Lambda — Concurrency & Performance

Our Lambda function works fine for testing, but in production:

**Concurrency:**
- Default Lambda limit is 1,000 concurrent executions
- For Firehose, each shard can invoke Lambda independently
- If you need more, request a limit increase from AWS Support

**Memory & Timeout:**
- Our function runs with 128 MB and 3-second timeout
- For larger batches, increase to 512 MB and 60 seconds
- Rule of thumb: 1 MB of JSON data ≈ 128 MB memory needed

**Error Handling:**
- Our function drops malformed records and logs the error
- In production: send failed records to a DLQ (Dead Letter Queue) or a separate S3 prefix
- Monitor `Transform.Failure` and `BackpressureRecords` in CloudWatch

**Reserved Concurrency:**
- Set reserved concurrency on the Lambda to prevent Firehose from starving other functions
- A value of 10–50 is usually sufficient

---

## 3. Data Format — JSON vs Parquet

Currently we store line-delimited JSON. Fine for testing, but:

| Format | Pros | Cons |
|---|---|---|
| **JSON** | Human-readable, easy to debug, flexible schema | Larger files, slower Athena queries, more expensive |
| **Parquet** | Columnar — 70-90% smaller, faster queries, cheaper Athena scans | Not human-readable, fixed schema |

**Recommendation for production:** Use Parquet or ORC format.

You have two options:
1. **Glue ETL job** — read JSON from one S3 prefix, convert to Parquet, write to another prefix
2. **Kinesis Data Analytics for Apache Flink** — streaming ETL that writes Parquet directly to S3

Example Glue ETL (PySpark):
```python
import sys
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job

glueContext = GlueContext(SparkContext.getOrCreate())

# Read from JSON
datasource = glueContext.create_dynamic_frame.from_options(
    connection_type="s3",
    connection_options={"paths": ["s3://bucket/streaming-raw/"]},
    format="json"
)

# Write as Parquet
glueContext.write_dynamic_frame.from_options(
    frame=datasource,
    connection_type="s3",
    connection_options={"path": "s3://bucket/streaming-analytics/"},
    format="parquet"
)
```

---

## 4. Glue — Streaming ETL vs Batch Crawlers

**Batch Crawler** (what we set up):
- Scans S3 on a schedule (e.g., every hour, daily)
- Adds new partitions to the catalog
- Good enough for most use cases
- Cost: ~$1/hour while running

**Streaming ETL** (production):
- Glue Streaming ETL reads directly from Kinesis
- Processes and writes to S3 in near-real-time
- More complex but lower latency
- Cost: ~$0.44/hour per DPU

**Partition Projection** (recommended for large-scale):
Instead of crawling or manually adding partitions, use partition projection:

```sql
ALTER TABLE clickstream_db.clickstream_events SET TBLPROPERTIES (
    'projection.enabled' = 'true',
    'projection.year.type' = 'integer',
    'projection.year.range' = '2024,2026',
    'projection.month.type' = 'integer',
    'projection.month.range' = '1,12',
    'projection.day.type' = 'integer',
    'projection.day.range' = '1,31',
    'projection.hour.type' = 'integer',
    'projection.hour.range' = '0,23',
    'storage.location.template' = 's3://bucket/streaming-raw/year=${year}/month=${month}/day=${day}/hour=${hour}/'
);
```

This tells Athena the possible partition values without scanning S3.

---

## 5. Athena — Cost Optimisation

**Cost-saving strategies:**

1. **Convert to Parquet** — reduces data scanned by 70–90%
2. **Compress files** — gzip or snappy compression
3. **Partition by date** — always filter by `year`, `month`, `day`
4. **Use columnar queries** — `SELECT col1, col2` instead of `SELECT *`
5. **Set workgroup limits**:
   ```sql
   -- In Athena Console → Workgroup → Settings
   -- Set "Bytes scanned limit" to 10 GB per query
   ```
6. **Use CTAS for common aggregations**:
   ```sql
   CREATE TABLE clickstream_db.daily_summary
   WITH (
       format = 'PARQUET',
       external_location = 's3://bucket/streaming-analytics/daily_summary/'
   ) AS
   SELECT event_date, event_type, COUNT(*) AS count
   FROM clickstream_db.clickstream_events
   GROUP BY event_date, event_type;
   ```

---

## 6. Monitoring & Alerting

Set up CloudWatch alarms for:

| Alarm | Threshold | Action |
|---|---|---|
| Firehose Transform Failures | > 0 in 5 minutes | SNS email alert |
| Lambda Error Count | > 1 in 5 minutes | SNS email alert |
| Athena Bytes Scanned per Query | > 10 GB | SNS email alert |
| S3 Bucket Size | > 10 GB | Review lifecycle policies |

Example alarm (CloudWatch CLI):
```bash
aws cloudwatch put-metric-alarm \
  --alarm-name "Firehose-Transform-Failures" \
  --metric-name "Transform.Failure" \
  --namespace "AWS/Firehose" \
  --statistic Sum \
  --period 300 \
  --threshold 0 \
  --comparison-operator GreaterThanThreshold \
  --dimensions Name=DeliveryStreamName,Value=clickstream-delivery-stream \
  --evaluation-periods 1 \
  --alarm-actions "arn:aws:sns:ap-southeast-2:123456789012:clickstream-alerts"
```

---

## 7. Security

**IAM:**
- Use the principle of least privilege — never use AdministratorAccess
- Create separate roles for each service
- Use IAM conditions to restrict S3 access to specific prefixes

**Encryption:**
- At rest: SSE-S3 (free) or SSE-KMS (more control, costs $1/month per key)
- In transit: HTTPS (default for all AWS API calls)
- Firehose: Enable server-side encryption for sensitive data

**Network:**
- For sensitive data, use VPC endpoints for S3 and Firehose
- Lambda functions can run inside a VPC

**Logging:**
- Enable S3 server access logs (stored in a separate bucket)
- Use CloudTrail to audit all API calls

---

## 8. Cost Estimation (Production Scale)

| Component | Small (1 GB/day) | Medium (10 GB/day) | Large (100 GB/day) |
|---|---|---|---|
| Kinesis Firehose | $5/month | $25/month | $200/month |
| Lambda | $2/month | $15/month | $100/month |
| S3 Storage | $0.50/month | $5/month | $50/month |
| Glue ETL | $30/month | $150/month | $1,000/month |
| Athena Queries | $10/month | $80/month | $600/month |
| QuickSight | $12/month/user | $12/month/user | $24/month/user (Enterprise) |
| **Total** | **~$60/month** | **~$290/month** | **~$1,974/month** |

---

## 9. Alternative Architectures

Depending on your needs, consider:

| Use Case | Architecture | Services |
|---|---|---|
| **Real-time dashboards** | Kinesis Data Analytics + OpenSearch | KDA Flink → OpenSearch Service |
| **Machine learning** | Lambda + SageMaker | Firehose → Lambda (inference) → S3 |
| **Warehouse integration** | Firehose → Redshift | Direct stream to Redshift for BI |
| **Event-driven ETL** | Step Functions + Glue | Workflow orchestration for complex pipelines |
| **Cost-sensitive** | Firehose → S3 via batch uploads | Skip Firehose, upload hourly via Lambda |

---

## What's Next?

All good things must come to an end. Let's clean up everything.

➡️ Proceed to **08-cleanup.md**
