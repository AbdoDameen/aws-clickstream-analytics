# 08 — Cleanup

## Why Clean Up?

AWS charges you for resources even when you're not using them. A forgotten S3 bucket with a few GB of data can silently cost you $5–10/month. A Lambda function sitting idle costs nothing, but the associated logs and IAM roles might. This guide walks you through deleting everything in the right order.

---

## Before You Start

- Make sure you're logged in as the same IAM user who created all the resources
- Have your bucket name handy: `aws-clickstream-analytics-abdodameen` (or whatever you chose)
- Deleting things is **permanent** — once you delete a bucket, its data is gone forever

---

## Step 1: Delete the Kinesis Firehose Stream

Do this first — Firehose holds references to Lambda and S3, so deleting it first prevents dangling references.

1. Go to the **Kinesis Firehose Console**: https://console.aws.amazon.com/firehose/

2. Select the delivery stream: `clickstream-delivery-stream`

3. Click **Actions** → **Delete delivery stream**

4. Type **delete** to confirm

5. Wait 10–20 seconds for the deletion to complete

---

## Step 2: Delete the Lambda Function

1. Go to the **Lambda Console**: https://console.aws.amazon.com/lambda/

2. Select the function: `clickstream-firehose-transform`

3. Click **Actions** → **Delete**

4. Type **delete** to confirm

---

## Step 3: Delete the CloudWatch Log Groups

Lambda and Firehose created log groups you might not need anymore.

1. Go to the **CloudWatch Console**: https://console.aws.amazon.com/cloudwatch/

2. In the left menu, click **Log groups**

3. Find and select these log groups:
   - `/aws/lambda/clickstream-firehose-transform`
   - `/aws/kinesisfirehose/clickstream-delivery-stream`

4. Click **Actions** → **Delete log group(s)**

5. Click **Delete** to confirm

---

## Step 4: Empty and Delete the S3 Bucket

**Important:** You cannot delete a bucket that contains objects. You must empty it first.

1. Go to the **S3 Console**: https://s3.console.aws.amazon.com/s3/

2. Click on your bucket name: `aws-clickstream-analytics-abdodameen`

3. **Empty the bucket:**
   - Click **Empty** button
   - Type `permanently delete` in the confirmation box
   - Click **Empty**
   - Wait while S3 deletes all objects (this may take a minute if you have a lot of data)

4. **Delete the bucket:**
   - Click **Exit** to go back to the bucket list
   - Select your bucket
   - Click **Delete**
   - Type your bucket name to confirm
   - Click **Delete bucket**

---

## Step 5: Delete the Glue Database and Table

1. Go to the **Glue Console**: https://console.aws.amazon.com/glue/

2. In the left menu, click **Tables**

3. Find `clickstream_events` in the `clickstream_db` database

4. Select it and click **Delete**

5. Confirm deletion

6. In the left menu, click **Databases**

7. Select `clickstream_db`

8. Click **Delete**

9. Confirm deletion

---

## Step 6: Delete the Glue Crawler (If Created)

1. In the **Glue Console**, go to **Crawlers**

2. Select `clickstream-crawler`

3. Click **Delete crawler**

4. Confirm

---

## Step 7: Delete the IAM Roles

1. Go to the **IAM Console**: https://console.aws.amazon.com/iam/

2. In the left menu, click **Roles**

3. Search for and select these roles:
   - `clickstream-firehose-transform-role-xxxxx` (Lambda execution role)
   - `AWSGlueServiceRole-clickstream` (Glue crawler role, if created)
   - The auto-created Firehose role (looks like `firehose-delivery-role`)

4. For each role, click **Delete role**

5. Confirm

---

## Step 8: Delete QuickSight Resources

1. Go to the **QuickSight Console**: https://quicksight.aws.amazon.com/

2. **Delete datasets:**
   - Go to **Datasets**
   - Select `clickstream-events` (or whatever you named it)
   - Click **Delete dataset**

3. **Delete analysis:**
   - Go to **Analyses**
   - Find your analysis
   - Click the three dots → **Delete**

4. **Delete dashboard:**
   - Go to **Dashboards**
   - Find your dashboard
   - Click the three dots → **Delete**

5. **Cancel QuickSight subscription:**
   - Click your profile icon (top-right) → **Manage QuickSight**
   - Click **Account & billing** → **Cancel account**
   - Follow the prompts

   **Note:** If you're still in the 30-day free trial, cancelling immediately prevents any charges.

---

## Step 9: Delete Athena Workgroup (If Created)

1. Go to the **Athena Console**: https://console.aws.amazon.com/athena/

2. Click **Workgroups** (left menu)

3. If you created a custom workgroup (`clickstream-workgroup`), select it

4. Click **Delete workgroup**

---

## Step 10: Clean Up Local Files (Optional)

If you want to remove everything from your local machine:

```bash
# Delete the project folder
rm -rf ~/projects/aws-clickstream-analytics

# Or just the generated data files
rm clickstream_events*.json events*.csv
```

---

## Verification Checklist

After you've deleted everything, run through this checklist to ensure nothing was missed:

| Resource | Check | Status |
|---|---|---|
| **Kinesis Firehose** | Go to Firehose console — no delivery streams | ☐ |
| **Lambda** | Go to Lambda console — no functions | ☐ |
| **CloudWatch Logs** | Go to CloudWatch → Log groups — no clickstream log groups | ☐ |
| **S3** | Go to S3 console — no `aws-clickstream-analytics-*` bucket | ☐ |
| **Glue** | Go to Glue → Databases — no `clickstream_db` | ☐ |
| **Glue Crawlers** | Go to Glue → Crawlers — no crawlers | ☐ |
| **IAM Roles** | Go to IAM → Roles — no clickstream roles | ☐ |
| **QuickSight** | No datasets, analyses, or dashboards | ☐ |
| **Athena Workgroup** | Only primary workgroup remaining | ☐ |

---

## What You Learned

Congratulations! You built a complete serverless streaming analytics pipeline on AWS. Here's what you accomplished:

1. ✅ **Created an S3 data lake** with partitioned storage
2. ✅ **Deployed a Lambda function** that transforms and enriches streaming data
3. ✅ **Configured Kinesis Firehose** to ingest, buffer, and deliver data
4. ✅ **Set up Glue Data Catalog** with a queryable schema
5. ✅ **Ran analytical SQL queries** in Athena
6. ✅ **Built an interactive dashboard** in QuickSight
7. ✅ **Generated realistic clickstream data** with a Python simulator
8. ✅ **Cleaned up** everything properly

### Skills You Can Now Apply

- Serverless data pipelines on AWS
- Streaming data ingestion and transformation
- Data lake architecture on S3
- SQL analytics on semi-structured data
- BI dashboard development
- Cloud cost management and resource lifecycle

---

## Where to Go From Here

- **Add real-time analytics** with Kinesis Data Analytics (SQL or Flink)
- **Build more complex ETL** with AWS Glue PySpark jobs
- **Automate deployment** with Terraform or AWS CDK
- **Connect a production data source** like a web application, mobile app, or IoT device
- **Explore other AWS services** like OpenSearch Service for full-text search, or SageMaker for ML predictions on streaming data

---

**Enjoyed this project?** Check out my other projects on GitHub: [github.com/AbdoDameen](https://github.com/AbdoDameen)

**Questions or feedback?** Email me at abdo@dameenanalytics.com

---

*— Abdo Dameen*
