# 03 — Kinesis Firehose Delivery Stream

## What is Kinesis Firehose?

**Kinesis Firehose** is a managed service that ingests streaming data and delivers it to destinations like S3, Redshift, or Elasticsearch.

Think of it like a **conveyor belt on a warehouse dock**:

1. Data arrives (packages get placed on the belt)
2. It's buffered (packages queue up at the end of the belt)
3. It's optionally transformed (a robot inspects each box — that's our Lambda function)
4. It's delivered to a destination (packages are loaded onto the truck for S3)

The key settings you control:
- **Buffer size** — how much data to collect before delivering (e.g., 5 MB)
- **Buffer interval** — how long to wait before delivering (e.g., 60 seconds)
- **Transformation** — whether to call a Lambda function on each batch

Whichever comes first — buffer size or buffer interval — triggers delivery.

---

## Step 1: Navigate to Firehose Console

1. Go to the **Kinesis Firehose Console**: https://console.aws.amazon.com/firehose/

2. Make sure your region is set to **ap-southeast-2** (or whichever you chose)

3. Click **Create delivery stream**

---

## Step 2: Configure Stream Details

### Source & Destination

1. **Source:** Select **Direct PUT** (we'll send events directly, not from a Kinesis Data Stream)

2. **Destination:** Select **Amazon S3**

3. **Delivery stream name:** `clickstream-delivery-stream`

### Destination Settings

4. **S3 bucket:** Click **Browse** and select your bucket (`aws-clickstream-analytics-abdodameen`)

   Or type the full path: `s3://aws-clickstream-analytics-abdodameen/`

### S3 Prefix — Dynamic Partitioning

This is where the magic happens. We want Firehose to write data into folders like:
```
streaming-raw/year=2025/month=05/day=29/hour=14/data-file.json
```

5. Enable **Dynamic partitioning** by ticking the box

6. Under **New line delimiter**, select **\n** (newline — each JSON event is on its own line)

7. Under **Dynamic partitioning keys**, click **Add key** four times and set:

   | Key | Value (JQ Expression) | Default |
   |---|---|---|
   | `year` | `.year` | `unknown` |
   | `month` | `.month` | `unknown` |
   | `day` | `.day` | `unknown` |
   | `hour` | `.hour` | `unknown` |

   **IMPORTANT:** Dynamic partitioning reads partition values from the TRANSFORMED data. Our Lambda function adds `year`, `month`, `day`, and `hour` to each event. Firehose extracts these values and uses them to build the S3 path.

8. **S3 bucket prefix (for dynamic partitioning):**

   ```
   streaming-raw/year=!{partitionKeyFromLambda:year}/month=!{partitionKeyFromLambda:month}/day=!{partitionKeyFromLambda:day}/hour=!{partitionKeyFromLambda:hour}/
   ```

   Copy this exactly. The `!{...}` placeholders get replaced with actual values from your data.

9. **S3 bucket error prefix:** (where failed records go)

   ```
   streaming-raw/errors/year=!{partitionKeyFromLambda:year}/month=!{partitionKeyFromLambda:month}/day=!{partitionKeyFromLambda:day}/
   ```

### Buffer Conditions

10. **Buffer conditions:**
    - **Buffer size:** `5` MB (minimum allowed)
    - **Buffer interval:** `60` seconds (minimum allowed)

    These settings mean: deliver data to S3 when either 5 MB has accumulated OR 60 seconds have passed — whichever happens first.

### Compression & Encryption

11. **Compression:** Leave as **No compression** (JSON is fine as-is)

12. **Encryption:** Leave as **No additional encryption** (S3's default SSE-S3 is fine)

### Transformation

13. **Transform source records with AWS Lambda:** Click **Enabled**

14. **Lambda function:** Select `clickstream-firehose-transform`

15. **Lambda function version:** Select `$LATEST` (always use the latest deployed version)

16. **Buffer size (for Lambda):** Leave as `3` MB
    - This controls how much data is passed to Lambda per invocation
    - 3 MB is the maximum for synchronous Lambda

17. **Buffer size (in MB):** Leave as `3`
18. **Buffer interval (in seconds):** Leave as `60`

### IAM Role

19. **Permissions:** Leave **Create or update IAM role** selected
    - Firehose will auto-create a role that lets it:
      - Read/write to your S3 bucket
      - Invoke your Lambda function
      - Write to CloudWatch Logs

---

## Step 3: Review and Create

1. Scroll down and click **Next** (or go straight to **Create delivery stream** if AWS rearranged the wizard)

2. Review your settings on the summary page

3. Click **Create delivery stream**

4. Wait about 30 seconds while AWS provisions everything

5. You'll see your stream listed with **Status: Active**

---

## Step 4: Testing (Manual Insert)

Let's test the stream works by manually sending a test event.

### Via AWS Console

1. Click on your delivery stream name: `clickstream-delivery-stream`

2. Go to the **Test** tab (top of the page, near Monitor and Configuration)

3. Under **Sample data**, click **Start test with demo data**

4. Wait 5–10 minutes — Firehose will generate test events and send them through the pipeline

5. Check your S3 bucket:
   - Go to **S3 Console** → your bucket
   - Look under `streaming-raw/`
   - You should see folders like `year=2025/month=05/...`
   - Inside the final folder, there should be a `.json` file with test data

### Via AWS CLI (Alternative)

If you have the AWS CLI installed, you can send a test record directly:

```bash
aws firehose put-record \
  --delivery-stream-name clickstream-delivery-stream \
  --record '{"Data": "eyJldmVudF9pZCI6ICJ0ZXN0XzAwMSIsICJ1c2VyX2lkIjogInRlc3RfdXNlciIsICJzZXNzaW9uX2lkIjogInRlc3Rfc2Vzc2lvbiIsICJldmVudF90eXBlIjogInBhZ2VfdmlldyIsICJwcm9kdWN0X2lkIjogInByb2RfMDAxIiwgImNhdGVnb3J5IjogIlRlc3QiLCAiYW1vdW50IjogbnVsbCwgInRpbWVzdGFtcCI6ICIyMDI1LTA1LTI5VDE0OjMwOjAwWiIsICJkZXZpY2VfdHlwZSI6ICJkZXNrdG9wIiwgImNpdHkiOiAiQ2FuYmVycmEiLCAicmVmZXJyZXIiOiAiZGlyZWN0In0="}'
```

---

## Step 5: Monitoring

Firehose provides built-in monitoring dashboards.

1. In your delivery stream page, go to the **Monitoring** tab

2. You'll see graphs for:
   - **Incoming bytes** — how much data is coming in
   - **Incoming records** — how many records per second
   - **Delivery to S3 success** — are we successfully writing to S3
   - **Lambda success** — are transformations working
   - **Age of oldest record** — how long data is waiting in the buffer

3. Click **View in CloudWatch** to see detailed metrics

**What to watch for:**

| Metric | Good | Bad |
|---|---|---|
| `DeliveryToS3.Success` | Rising as data flows | Flat → nothing is being sent |
| `IncomingRecords` | Rising with test/generator | Zero → Firehose isn't receiving data |
| `Transform.Success` | Matching incoming records | Lower than incoming → Lambda is failing |
| `BackpressureRecords` | 0 | Rising → Lambda can't keep up |
| `AgeOfOldestRecord` | Under 60s | Rising → buffer isn't flushing |

---

## Step 6: Common Errors & Fixes

| Error | Cause | Fix |
|---|---|---|
| **Data arrives in `errors/` prefix** | Lambda transformation failed | Check CloudWatch logs on your Lambda function |
| **No data in S3 after 5 minutes** | Buffer interval hasn't elapsed | Wait longer, or send more data to trigger the 5 MB buffer |
| **Firehose status is "Creating" for too long** | Provisioning still happening | Wait up to 2 minutes, then refresh |
| **Dynamic partitioning keys not found** | Lambda didn't add `year/month/day/hour` fields | Check your transform code — those fields must be in the output |
| **AccessDenied on S3** | IAM role missing permissions | Let Firehose auto-create the role, or check the policy |
| **Lambda function not found** | Firehose can't see the Lambda | Make sure both are in the same region! |

---

## What You've Got Now

Your data pipeline looks like this:

```
Data In ──▶ Kinesis Firehose ──▶ Lambda Transform ──▶ S3 Partitioned
(PUT)        (buffers 60s/5MB)    (enriches events)    (year/month/day/hour)
```

Data goes in one end, and enriched, partitioned JSON files come out the other end into S3.

---

## What's Next?

We have data flowing into S3. Now we need to set up the schema so we can query it with SQL.

➡️ Proceed to **04-glue-athena.md**
