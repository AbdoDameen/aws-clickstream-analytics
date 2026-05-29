# 00 — Prerequisites

Before you start building this pipeline, you'll need a few things ready.

---

## What You Need

### 1. An AWS Account

If you don't have one already, head to [aws.amazon.com](https://aws.amazon.com) and click **Create an AWS Account**. You'll need:

- An email address
- A credit card (you'll mostly stay within free tier, but AWS requires one)
- A phone number for verification

**Cost warning:** Most of this project runs within the AWS Free Tier for the first 12 months, or has a free tier of its own (Lambda: 1 million requests/month, S3: 5 GB storage, Athena: 1 TB scanned/month). QuickSight Standard costs ~$12/month per user. You shouldn't spend more than a few dollars if you're careful.

### 2. An IAM User with Admin Access

You don't want to use your root account (the one you signed up with) for daily work. Create an admin user:

1. Go to **IAM Console** → **Users** → **Create user**
2. Username: `clickstream-admin`
3. Tick **Provide user access to the management console** — set a password
4. Attach policy: **AdministratorAccess**
5. Download the CSV with the sign-in URL, username, and password

Sign out of root and sign in as `clickstream-admin` for all subsequent steps.

### 3. AWS CLI (optional but handy)

You can do everything through the AWS Console (web UI), but the CLI is faster for some tasks.

```bash
# Install AWS CLI (Linux/Mac)
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Configure
aws configure
# Enter your Access Key ID, Secret Access Key, region (ap-southeast-2), output (json)
```

### 4. Python 3.9 or Later

```bash
# Check your Python version
python3 --version

# If you don't have Python 3:
# Linux (Ubuntu/Debian):
sudo apt update && sudo apt install python3 python3-pip -y

# macOS:
# brew install python3

# Windows:
# Download from https://www.python.org/downloads/
```

### 5. Python Packages (for the data generator)

```bash
pip3 install boto3    # Only needed if sending directly to Firehose
```

### 6. A Text Editor

You'll be copying and pasting code. Any editor works — VS Code, Notepad++, Sublime Text, vim — whatever you're comfortable with.

### 7. A GitHub Account (optional)

If you want to push this project to GitHub:

```bash
git init
git add .
git commit -m "Initial commit — clickstream analytics pipeline"
git remote add origin https://github.com/YOUR_USERNAME/aws-clickstream-analytics.git
git push -u origin main
```

---

## What We're Building

Here's a quick overview of the AWS services we'll use and what they do:

| Service | What It Does | Simple Explanation |
|---|---|---|
| **S3** | Object storage | Like a giant hard drive in the cloud |
| **Lambda** | Serverless compute | Code that runs when something happens |
| **Kinesis Firehose** | Data ingestion | A conveyor belt for streaming data |
| **Glue** | Schema management | A phonebook that tells query engines where your data lives |
| **Athena** | SQL query engine | Run SQL directly on files in S3 — no database needed |
| **QuickSight** | BI dashboards | Charts and graphs from your data |

---

## Order of Operations

Follow these walkthroughs in order:

```
00. Prerequisites       ← You are here
01. S3 Setup            → Create the bucket
02. Lambda Function     → Create the transform function
03. Kinesis Firehose    → Create the delivery stream
04. Glue & Athena       → Set up the schema and run queries
05. Data Generator      → Generate and ingest events
06. QuickSight          → Build the dashboard
07. Production Notes    → Production considerations
08. Cleanup             → Delete everything
```

---

## Choose Your Region

I recommend **ap-southeast-2 (Sydney)** because it's close to the Australian cities in the sample data, but any region works.

All AWS Console links in these walkthroughs assume `ap-southeast-2`. If you choose a different region, just select it in the top-right dropdown.

---

**Ready? Move on to 01-s3-setup.md.**
