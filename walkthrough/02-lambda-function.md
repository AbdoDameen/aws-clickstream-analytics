# 02 — Lambda Function

## What is AWS Lambda?

**Lambda** is a serverless compute service. That's a fancy way of saying: **code that runs when something happens.**

Instead of running a server 24/7 and waiting for work to come in, you just upload your code and tell Lambda what triggers it. When the trigger fires, Lambda spins up, runs your code, and shuts down. You only pay for the milliseconds your code actually runs.

For this project, Lambda transforms and enriches each batch of clickstream events before they land in S3. Kinesis Firehose calls our Lambda function automatically whenever it has a batch ready to deliver.

Lambda is like a **security guard at a factory gate**: every box of data (batch of events) passes by, and the guard inspects it, stamps it with the date and time, fixes any issues, and puts it on the right conveyor belt for storage.

---

## Step 1: Navigate to Lambda Console

1. Go to the **Lambda Console**: https://console.aws.amazon.com/lambda/

2. Make sure your region is set correctly (top-right). I'm using **ap-southeast-2 (Sydney)**.

3. Click **Create function**

---

## Step 2: Create the Function

1. **Choose creation method:** Select **Author from scratch**

2. **Function name:** `clickstream-firehose-transform`

3. **Runtime:** Select **Python 3.12**

4. **Architecture:** **x86_64** (default is fine)

5. **Permissions:** Click **Change default execution role**

   - **Execution role:** Select **Create a new role with basic Lambda permissions**
   - This creates a role called `clickstream-firehose-transform-role-xxxxx`

6. **Advanced settings:** Leave defaults. Don't tick anything.

7. Click **Create function**

Wait about 30 seconds while AWS creates your function. You'll land on the function configuration page.

---

## Step 3: Add Permissions to the IAM Role

The basic Lambda permissions let it write logs to CloudWatch, but we also need it to read from Firehose and interact with other services. Let's add those permissions.

1. On your function page, go to the **Configuration** tab

2. Click **Permissions** in the left sidebar

3. Under **Execution role**, click the role name link (it'll look like `clickstream-firehose-transform-role-xxxxx`). This opens the IAM console in a new tab.

4. In the IAM console, click **Add permissions** → **Attach policies**

5. Search for and tick these managed policies:
   - `AmazonS3FullAccess` — allows writing to S3 (via Firehose)
   - `AmazonKinesisFirehoseFullAccess` — allows reading/writing to Firehose
   - `CloudWatchLogsFullAccess` — already present but confirms logging

   Alternatively (and better security practice), click **Add permissions** → **Create inline policy** and use this JSON:

   ```json
   {
       "Version": "2012-10-17",
       "Statement": [
           {
               "Effect": "Allow",
               "Action": [
                   "logs:CreateLogGroup",
                   "logs:CreateLogStream",
                   "logs:PutLogEvents"
               ],
               "Resource": "*"
           },
           {
               "Effect": "Allow",
               "Action": [
                   "firehose:PutRecord",
                   "firehose:PutRecordBatch"
               ],
               "Resource": "*"
           },
           {
               "Effect": "Allow",
               "Action": [
                   "s3:PutObject",
                   "s3:GetObject"
               ],
               "Resource": "arn:aws:s3:::aws-clickstream-analytics-*/*"
           }
       ]
   }
   ```

6. **Policy name:** `clickstream-transform-policy`

7. Click **Create policy**

---

## Step 4: Paste the Transform Code

Now let's add the actual code that processes clickstream events.

1. Go back to your Lambda function tab

2. Under the **Code** tab, you'll see the inline code editor

3. Delete all the default boilerplate code

4. Open the file `src/lambda/transform_function.py` from this repo and copy its entire contents

5. Paste it into the Lambda code editor

The code does three main things:

| Step | What Happens |
|---|---|
| **1. Decode** | Firehose sends data as base64 (a format for binary-to-text). The function decodes it back to readable JSON. |
| **2. Transform** | It adds `event_date` (YYYY-MM-DD), `event_hour` (HH:00), `event_category` (engagement/conversion/revenue), and partition fields (`year`, `month`, `day`, `hour`). It also validates every event — if it's missing required fields, it gets dropped. |
| **3. Return** | It sends the enriched events back to Firehose, which writes them to S3 using the partition values. |

---

## Step 5: Deploy the Function

1. Click the **Deploy** button at the top of the code editor (not just Save — you need to deploy for the code to go live)

2. Wait for the "Successfully updated the function" message

3. Your function is now deployed!

---

## Step 6: Test with a Sample Event

Let's test the function to make sure it works.

1. Click the **Test** tab next to the Code tab (top of the page)

2. Under **Test event**, select **Create new event**

3. **Event name:** `test-clickstream-batch`

4. **Event sharing settings:** Leave default

5. **Template:** Select **S3 Put** (we'll override it anyway)

6. Replace the template JSON with this test payload:

```json
{
  "invocationId": "test-invocation-id",
  "deliveryStreamArn": "arn:aws:firehose:ap-southeast-2:123456789012:deliverystream/test-stream",
  "region": "ap-southeast-2",
  "records": [
    {
      "recordId": "rec1",
      "approximateArrivalTimestamp": 1748500000000,
      "data": "eyJldmVudF9pZCI6ICJldnRfMDAxIiwgInVzZXJfaWQiOiAidXNlcl8wMDEiLCAic2Vzc2lvbl9pZCI6ICJzZXNzXzAwMSIsICJldmVudF90eXBlIjogInBhZ2VfdmlldyIsICJwcm9kdWN0X2lkIjogInByb2RfMDAxIiwgImNhdGVnb3J5IjogIkVsZWN0cm9uaWNzIiwgImFtb3VudCI6IG51bGwsICJ0aW1lc3RhbXAiOiAiMjAyNS0wNS0yOVQxNDozMDowMFoiLCAiZGV2aWNlX3R5cGUiOiAibW9iaWxlIiwgImNpdHkiOiAiU3lkbmV5IiwgInJlZmVycmVyIjogImdvb2dsZSJ9"
    },
    {
      "recordId": "rec2",
      "approximateArrivalTimestamp": 1748500000001,
      "data": "eyJldmVudF9pZCI6ICJldnRfMDAyIiwgInVzZXJfaWQiOiAidXNlcl8wMDEiLCAic2Vzc2lvbl9pZCI6ICJzZXNzXzAwMSIsICJldmVudF90eXBlIjogInB1cmNoYXNlIiwgInByb2R1Y3RfaWQiOiAicHJvZF8wMDIiLCAiY2F0ZWdvcnkiOiAiQ2xvdGhpbmciLCAiYW1vdW50IjogIjQ5Ljk5IiwgInRpbWVzdGFtcCI6ICIyMDI1LTA1LTI5VDE0OjMxOjAwWiIsICJkZXZpY2VfdHlwZSI6ICJkZXNrdG9wIiwgImNpdHkiOiAiTWVsYm91cm5lIiwgInJlZmVycmVyIjogImRpcmVjdCJ9"
    }
  ]
}
```

(Those base64 strings decode to two simple clickstream events — a page_view and a purchase.)

7. Click **Save**

8. Click **Test** (the orange button)

After a few seconds, you should see:

```
Execution result: succeeded
Log output:
  ...
  Transformation complete: 2 success, 0 dropped, 0 failed
```

If you click **Details**, you'll see the returned records with the transformed data — note the new fields like `event_date`, `event_hour`, `event_category`, `year`, `month`, `day`, `hour`.

---

## Step 7: Check CloudWatch Logs

Lambda automatically sends logs to CloudWatch. Let's check them.

1. In your function page, click the **Monitor** tab

2. Click **View CloudWatch logs** (or **View logs in CloudWatch**)

3. You'll see a log stream named something like `/aws/lambda/clickstream-firehose-transform`

4. Click the most recent log stream

5. You should see:
   - `INFO: Received 2 records from Firehose`
   - `INFO: Transformation complete: 2 success, 0 dropped, 0 failed`
   - Any errors or warnings

Logs are invaluable for debugging. Always check CloudWatch if something isn't working.

---

## Common Errors & Fixes

| Error | Cause | Fix |
|---|---|---|
| `ResourceNotFoundException` or `AccessDenied` | IAM role doesn't have permissions | Go back to Step 3 and check the role policies |
| `Function timeout` | Function took longer than 3 seconds | Increase timeout in Configuration → General configuration → Timeout (set to 1 minute) |
| `MemoryError` | Not enough RAM | Increase memory in Configuration → General configuration (set to 256 MB) |
| `JSONDecodeError` | Malformed input data | Check your test event data is valid JSON |
| `Function not found` | Firehose can't find the Lambda | Wait a few minutes for Lambda to propagate, then refresh |
| `Result: Dropped` | Events missing required fields | Check event payloads have `event_id`, `user_id`, `session_id`, `event_type`, `timestamp` |

---

## Step 8: What to Remember

Write down these values — you'll need them:

- **Function name:** `clickstream-firehose-transform`
- **Function ARN:** (find on your function page — looks like `arn:aws:lambda:ap-southeast-2:123456789012:function:clickstream-firehose-transform`)
- **Execution role:** `clickstream-firehose-transform-role-xxxxx`

---

## What's Next?

Now that our Lambda function is ready to transform events, we need to create the Kinesis Firehose delivery stream that triggers it.

➡️ Proceed to **03-kinesis-firehose.md**
