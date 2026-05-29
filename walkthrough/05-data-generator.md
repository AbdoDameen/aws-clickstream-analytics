# 05 — Data Generator

Now we bring our pipeline to life with simulated clickstream data.

---

## What the Generator Does

The `data_generator.py` script creates realistic e-commerce clickstream events. It simulates:

- **200 unique users** browsing, searching, adding items to cart, and making purchases
- **20 products** across 5 categories (Electronics, Clothing, Home & Garden, Books, Sports)
- **Realistic behaviour** — more page views than purchases, sessions that span multiple events
- **15 Australian cities** as event locations
- **Various device types** and **traffic sources**

The events follow a realistic distribution:
| Event Type | Probability | Description |
|---|---|---|
| `page_view` | 45% | User viewed a product page |
| `add_to_cart` | 25% | User added item to cart |
| `search` | 15% | User performed a search |
| `purchase` | 10% | User completed a purchase |
| `remove_cart` | 3% | User removed item from cart |
| `wishlist` | 2% | User added item to wishlist |

---

## Step 1: Download the Script

The script is at `src/scripts/data_generator.py` in this project. If you cloned the repo:

```bash
cd aws-clickstream-analytics
ls src/scripts/data_generator.py
```

If you copied the files manually, make sure the script is in your working directory.

---

## Step 2: Generate Events

Let's generate some data!

### Basic Usage — Save to JSON File

```bash
python3 src/scripts/data_generator.py --events 1000 --rate 10 --output json
```

This generates **1,000 events** at **10 events per second** and saves them to `clickstream_events.json`.

**Output:**
```
Generating 1000 events at 10/sec...
Base timestamp: 2025-05-29T14:00:00.000000
Wrote 1000 events to clickstream_events.json

Summary (1000 events):
  page_view: 457 (45%)
  add_to_cart: 249 (24%)
  search: 152 (15%)
  purchase: 101 (10%)
  remove_cart: 27 (2%)
  wishlist: 14 (1%)
```

### Preview the Data

```bash
head -n 3 clickstream_events.json | python3 -m json.tool --compact
```

You'll see events like:

```json
{
  "event_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "user_id": "user_0042",
  "session_id": "sess_12345",
  "event_type": "page_view",
  "product_id": "prod_005",
  "category": "Clothing",
  "amount": null,
  "timestamp": "2025-05-29T14:00:00Z",
  "device_type": "mobile",
  "city": "Sydney",
  "referrer": "google"
}
```

### Generate to CSV

```bash
python3 src/scripts/data_generator.py --events 500 --rate 0 --output csv --file events.csv
```

The `--rate 0` flag means "generate instantly" (no delay between events).

### Generate to Stdout (for Piping)

```bash
python3 src/scripts/data_generator.py --events 50 --output stdout > my_events.json
```

### Generate with a Custom Seed

Reproducible results — useful for testing:

```bash
python3 src/scripts/data_generator.py --events 100 --seed 123 --output json --file test_events.json
```

---

## Step 3: Send Events to Firehose (Option 1 — AWS CLI)

If you have the AWS CLI installed, you can send events directly to Firehose:

```bash
python3 src/scripts/data_generator.py --events 500 --rate 5 --firehose clickstream-delivery-stream --region ap-southeast-2
```

This requires `boto3`:

```bash
pip3 install boto3
```

**Output:**
```
Generating 500 events at 5/sec...
Base timestamp: 2025-05-29T14:00:00.000000
  Sent 50/500 events...
  Sent 100/500 events...
  ...
Sent 500/500 events to Firehose stream 'clickstream-delivery-stream'
```

---

## Step 4: Send Events to Firehose (Option 2 — AWS Console)

If you don't have the CLI, you can upload events manually:

### Method A: Upload File to S3 (Indirect)

Firehose delivers to S3, but if you already have data in S3, you can use it directly with Athena without going through Firehose.

1. Generate the data to a JSON file
2. Go to **S3 Console** → your bucket → `streaming-raw/`
3. Create the partition folders manually:
   - Click **Create folder** → `year=2025/`
   - Inside that: `month=05/`, then `day=29/`, then `hour=14/`
4. Upload `clickstream_events.json` into the `hour=14/` folder
5. In Athena, run `MSCK REPAIR TABLE clickstream_db.clickstream_events;`
6. Query your data

### Method B: Use the Firehose Test Tab

1. Go to **Firehose Console** → `clickstream-delivery-stream`
2. Click **Test** tab
3. Paste individual JSON events (not recommended for bulk — max 1 at a time)

---

## Step 5: Verify the Data Reached S3

1. Go to **S3 Console** → your bucket
2. Navigate into `streaming-raw/`
3. You should see folders like:
   ```
   streaming-raw/
   └── year=2025/
       └── month=05/
           └── day=29/
               └── hour=14/
                   └── clickstream-delivery-stream-1-2025-05-29-14-xx-xx-xxx.json
   ```
4. Click the JSON file and download it (or use **Open** to preview)
5. You should see one event per line, each enriched with `event_date`, `event_hour`, `event_category`, and partition fields

---

## Step 6: Query the New Data

Go back to **Athena Console** and run:

```sql
-- First, load new partitions (if you uploaded manually)
MSCK REPAIR TABLE clickstream_db.clickstream_events;

-- Check data arrived
SELECT year, month, day, hour, COUNT(*) AS count
FROM clickstream_db.clickstream_events
GROUP BY year, month, day, hour
ORDER BY year DESC, month DESC, day DESC, hour DESC;

-- See recent events
SELECT event_type, user_id, city, amount, event_date
FROM clickstream_db.clickstream_events
WHERE year = '2025' AND month = '05'
ORDER BY timestamp DESC
LIMIT 20;
```

---

## Step 7: Customise the Generator

You can easily customise the script to fit your needs:

### Change Product Categories

Edit the `PRODUCTS` list in the script:

```python
PRODUCTS = [
    ("prod_001", "Electronics", 1299.99),
    ("prod_002", "Clothing", 89.99),
    # Add your own products here
]
```

### Add Event Types

Add new event types to the `EVENT_TYPES` list:

```python
EVENT_TYPES = [
    ("page_view",    0.40),  # Reduced from 0.45
    ("review",       0.05),  # New event type
    # ...
]
```

### Change Cities

Modify the `CITIES` list for any geographic region:

```python
CITIES = [
    "London", "Manchester", "Birmingham", "Liverpool", "Edinburgh",
    # UK cities
]
```

### Change the Number of Users

Edit `NUM_USERS` at the top of the script:

```python
NUM_USERS = 500  # Default is 200
```

---

## Understanding the Event Fields

| Field | Always Present? | Description |
|---|---|---|
| `event_id` | ✅ | UUID v4 — unique per event |
| `user_id` | ✅ | One of 200 users (e.g., `user_0042`) |
| `session_id` | ✅ | Reused for 30 minutes per user |
| `event_type` | ✅ | One of 6 types with weighted probabilities |
| `product_id` | ✅ | One of 20 products |
| `category` | ✅ | Product category (5 options) |
| `amount` | ❌ | Only set for `purchase` and `add_to_cart` |
| `timestamp` | ✅ | ISO 8601, spaced by the rate setting |
| `device_type` | ✅ | mobile, desktop, or tablet |
| `city` | ✅ | One of 15 Australian cities |
| `referrer` | ✅ | One of 10 traffic sources |

---

## What's Next?

We have data flowing and we can query it. Now let's build a beautiful dashboard with QuickSight!

➡️ Proceed to **06-quicksight-dashboard.md**
