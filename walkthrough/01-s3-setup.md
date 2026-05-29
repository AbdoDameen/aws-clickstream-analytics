# 01 — S3 Setup

## What is Amazon S3?

**S3 (Simple Storage Service)** is AWS's object storage service. Think of it as a giant hard drive in the cloud where you can store any type of file — documents, images, videos, JSON data — and access it from anywhere.

Key concepts:

- **Bucket** — like a top-level folder. Bucket names must be globally unique (no two buckets in the world can have the same name).
- **Object** — a file stored in a bucket. Each object has data (the file contents) and metadata (name, size, type).
- **Prefix/Folder** — a way to organise objects within a bucket. S3 doesn't have real folders, but treats prefixes like `streaming-raw/` as folders in the console.
- **Key** — the full path to an object: `bucket-name/prefix/object-name.json`.

For this project, S3 is our **data lake** — the central storage for all raw and processed clickstream data.

---

## Step 1: Choose a Bucket Name

You need a globally unique bucket name. I'll use `aws-clickstream-analytics-abdodameen` for this walkthrough. Replace `abdodameen` with your own name or identifier.

Good bucket names:
- `aws-clickstream-analytics-abdodameen`
- `clickstream-pipeline-john-smith`
- `data-lake-clickstream-2025`

Bad bucket names:
- `clickstream` (too common, already taken)
- `test` (also taken and unprofessional)
- `my-bucket` (also taken)

Write down your bucket name — you'll need it in every subsequent step.

---

## Step 2: Create the Bucket

1. Go to the **S3 Console**: https://s3.console.aws.amazon.com/s3/

2. Click **Create bucket**

3. **Bucket name:** Enter your chosen name (e.g., `aws-clickstream-analytics-abdodameen`)

4. **AWS Region:** Select the region closest to you. I use **ap-southeast-2 (Sydney)**. Use the same region for ALL services in this project.

5. **Object Ownership:** Leave as **ACLs disabled** (recommended)

6. **Block Public Access settings:** Leave all boxes ticked (default). We want this bucket **private**.

7. **Bucket Versioning:** Leave **Disable** (we don't need versioning for streaming data)

8. **Default encryption:** Leave **SSE-S3** (Amazon S3-managed keys)

9. **Advanced settings:** Leave as default

10. Click **Create bucket**

You should see a green success banner: *"Successfully created bucket"*

---

## Step 3: Create Folder Structure

Now we need to create the folder structure for our data lake. Remember, these aren't real folders — they're S3 prefixes — but the console shows them as folders.

1. Click on your new bucket name

2. Click **Create folder**

3. **Folder name:** Enter `streaming-raw/`
   - The trailing slash is important — it tells S3 this is a prefix/folder

4. Click **Create folder**

5. Click **Create folder** again

6. **Folder name:** Enter `streaming-analytics/`

7. Click **Create folder**

Your bucket should now show two folders:

```
aws-clickstream-analytics-abdodameen/
├── streaming-raw/         ← Raw clickstream data arrives here
└── streaming-analytics/   ← For processed/aggregated output (future use)
```

---

## Step 4: Set Up Lifecycle Policy (Optional)

Lifecycle policies automatically move files to cheaper storage or delete them after a certain time. This saves money if you're running this long-term.

1. Go to your bucket → **Management** tab

2. Click **Create lifecycle rule**

3. **Rule name:** `streaming-data-retention`

4. **Scope:** Tick **Limit to prefix** and enter `streaming-raw/`

5. Click **Next**

6. **Lifecycle rule actions:**
   - Tick **Move current versions of objects between storage classes**
   - Tick **Expire current versions of objects**

7. Click **Next**

8. **Configure transitions:**
   - Transition to **Infrequent Access (IA)** after 30 days
   - Transition to **Glacier** after 90 days
   - Transition to **Deep Archive** after 365 days

9. Click **Next**

10. Configure expiration:
    - Tick **Delete marker**
    - Enter **5475** (15 years) — or whatever retention period you need

11. Click **Next**, then **Save**

---

## Step 4 (Abbreviated) — If You Want to Skip the Policy

You don't need a lifecycle policy for testing. The bucket will cost pennies per month with small amounts of data. Feel free to skip Step 4 entirely.

---

## Step 5: Verify

Let's confirm everything is set up:

1. Go back to the **S3 Console** → **Buckets**
2. Click your bucket name
3. You should see the `streaming-raw/` and `streaming-analytics/` folders
4. The bucket should be empty inside those folders

---

## What's Next?

Your data lake is ready. In the next walkthrough, we'll create the Lambda function that transforms the clickstream data before it's stored.

➡️ Proceed to **02-lambda-function.md**
