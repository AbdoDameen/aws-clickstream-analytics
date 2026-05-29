# 06 — QuickSight Dashboard

## What is Amazon QuickSight?

**QuickSight** is AWS's business intelligence (BI) service. It turns data from Athena into interactive charts, graphs, and dashboards that you can explore, filter, and share.

Think of it like:
- **Your data** is in S3 (the raw ingredients)
- **Athena** is the chef that prepares the data (SQL queries)
- **QuickSight** is the fine-dining plating (interactive dashboards)
- **SPICE** is QuickSight's in-memory engine (data is loaded once, queries are fast)

Key terms:
- **Dataset** — a data source connected to QuickSight (Athena table, CSV file, etc.)
- **Analysis** — a collection of visualisations (charts, tables, filters)
- **Dashboard** — a published read-only view of an analysis
- **SPICE** — Super-fast, Parallel, In-memory Calculation Engine — caches your data for fast loading

---

## Step 1: Sign Up for QuickSight

1. Go to the **QuickSight Console**: https://quicksight.aws.amazon.com/

2. If you're a first-time user, click **Sign up for QuickSight**

3. **Edition:** Select **Standard** ($12/month per user — there's a free trial for 30 days)

4. **Account name:** `clickstream-analytics` (or anything you like)

5. **Notification email:** Your email address

6. **AWS region:** Select the same region as everything else (ap-southeast-2)

7. **Permissions to AWS services:**
   - Tick **Amazon S3** → Select your bucket: `aws-clickstream-analytics-abdodameen`
   - Tick **Amazon Athena** → Allow Athena queries
   - Leave **Amazon Redshift** and **RDS** unchecked (not needed)

8. Click **Finish** (or **Sign up**)

Wait a couple of minutes while QuickSight provisions your account.

---

## Step 2: Create a Dataset from Athena

1. In QuickSight, click **Datasets** in the left menu

2. Click **New dataset**

3. Select **Athena** from the data source options

4. **Data source name:** `clickstream-athena`

5. Click **Create data source**

6. **Database:** Select `clickstream_db`

7. **Table:** Select `clickstream_events`

8. Click **Select**

9. **Import mode:**
   - **SPICE** (recommended) — data is imported into QuickSight's in-memory engine. Fast but you need to refresh it. Better for dashboards.
   - **Direct query** — queries Athena every time. Always up-to-date but slower.

   For this project, select **SPICE** → click **Visualize**

QuickSight will start loading data into SPICE. This may take 30–60 seconds.

---

## Step 3: Build Visualizations

Let's build a dashboard with 5 visualisations.

### Visual 1: Events by Type (Bar Chart)

1. Click **Add** → **Add visual**
2. In the visual type dropdown (top-left of the visual), select **Horizontal bar chart**
3. **X axis:** `event_type`
4. **Y axis:** Count of `event_id` (QuickSight auto-counts)
5. Drag `event_type` to **Color** for colour-coding
6. Drag `device_type` to **Group/Color** (or just use event_type for colour)
7. Give it a title by clicking the title text → "Events by Type"

### Visual 2: Conversion Funnel (Funnel Chart)

1. Click **Add** → **Add visual**
2. Select **Funnel chart** from visual types
3. **Value:** `event_type`
4. **Group/Color:** Leave blank
5. **Size:** Leave as-is (QuickSight auto-counts)
6. Title: "Conversion Funnel"

If funnel chart isn't available in Standard edition, use **Waterfall chart** or **Bar chart** instead.

### Visual 3: Revenue by Category (Bar Chart)

1. Click **Add** → **Add visual**
2. Select **Horizontal bar chart**
3. **X axis:** `category`
4. **Y axis:** `amount` (SUM aggregation)
5. **Filter:** Add a filter → `event_type` = `purchase`
   - Click **Filter** → **Add filter** → Select `event_type`
   - Set filter: `event_type` equals `purchase`
6. Title: "Revenue by Category"

### Visual 4: Events Over Time (Line Chart)

1. Click **Add** → **Add visual**
2. Select **Line chart**
3. **X axis:** `event_date`
4. **Y axis:** Count of `event_id`
5. **Color:** `event_type`
6. Title: "Events Over Time"

### Visual 5: Top Cities (Geo Chart)

1. Click **Add** → **Add visual**
2. Select **Points on map** (if available) or **Horizontal bar chart**
3. If map: **Latitude** = `(Auto)` or use city-level mapping
4. If bar chart: **X axis** = `city`, **Y axis** = Count of `event_id`
5. Title: "Events by City"

---

## Step 4: Add Filters

Filters let you slice the data interactively.

1. Click **Filter** on the toolbar
2. Click **Create filter**
3. Select a field to filter by:
   - `event_date` — filter by date range
   - `event_type` — show only purchases
   - `device_type` — show mobile vs desktop
   - `city` — focus on specific cities
4. Set default filter values if desired
5. Apply filters to **All visuals** or specific ones

---

## Step 5: Publish as a Dashboard

Once you're happy with the analysis:

1. Click **Share** → **Publish dashboard**

2. **Dashboard name:** `Clickstream Analytics Dashboard`

3. Click **Publish dashboard**

4. QuickSight will show you the published dashboard URL

---

## Step 6: Share the Dashboard

1. Open the published dashboard from the QuickSight home page

2. Click **Share** → **Share dashboard**

3. Enter email addresses of people you want to share with

4. **Permissions:**
   - **View only** — can see the dashboard, apply filters, but can't modify
   - **View and share** — can share with others

5. Click **Share**

You can also get a **shareable link**:
- Click **Share** → **Copy link**
- Anyone with the link and QuickSight access can view it

---

## Step 7: Schedule Data Refresh (SPICE)

If you used SPICE import, the data in QuickSight is a snapshot. To keep it current:

1. Go to **Datasets** → Click your dataset (`clickstream-events`)

2. Click **Schedule refresh**

3. Click **Add schedule**

4. **Frequency:** Daily

5. **Start:** Today's date

6. **Time:** Choose a time after you usually generate data

7. Click **Create**

You can also manually refresh: click **Refresh now** on the dataset page.

---

## Step 8: Cost Management

QuickSight Standard edition costs ~$12/month per user. Here's how to manage costs:

- **Free trial:** 30 days from sign-up
- **One user only:** You're charged for each active author (reader sessions are cheaper)
- **SPICE capacity:** Standard includes 1 GB of SPICE. If your dataset exceeds this, upgrade to Enterprise or reduce the data imported
- **Direct query mode:** If you use direct query instead of SPICE, you pay for Athena queries instead of SPICE capacity

---

## Troubleshooting

| Issue | Cause | Fix |
|---|---|---|
| **"No data" shown** | No events in the date range | Generate more data or widen the date filter |
| **Athena query fails** | Athena can't access S3 | Check Athena workgroup settings and S3 permissions |
| **SPICE refresh fails** | Data exceeds 1 GB limit | Reduce columns or filter to recent data |
| **Map visualisation blank** | City names not in QuickSight's geodata | Use bar chart instead |
| **"Access denied"** | QuickSight can't access Athena or S3 | Go to QuickSight settings and check permissions |
| **Slow loading** | Direct query mode on large dataset | Switch to SPICE import |
| **Funnel chart not visible** | Not available in Standard edition | Use waterfall chart instead |

---

## What's Next?

Your pipeline is complete — from data generation to interactive dashboards. But what about running this in production?

➡️ Proceed to **07-production-notes.md**
