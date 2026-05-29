#!/usr/bin/env python3
"""
Clickstream Data Generator
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Simulates e-commerce clickstream events and writes them to:
- A JSON file (for manual upload to S3 or Firehose)
- Directly to Kinesis Firehose via PutRecord (if --firehose is set)

Usage:
    # Generate 1000 events at 10/sec to a JSON file
    python3 data_generator.py --events 1000 --rate 10 --output json

    # Generate 500 events and send directly to Firehose
    python3 data_generator.py --events 500 --rate 5 --firehose my-firehose-stream

    # Generate 50 events to stdout
    python3 data_generator.py --events 50 --output stdout

Author: Abdo Dameen
"""

import argparse
import csv
import io
import json
import random
import sys
import time
import uuid
from datetime import datetime, timedelta

# ─── Configuration ──────────────────────────────────────────────────────────

# Products: (product_id, category, base_price)
PRODUCTS = [
    ("prod_001", "Electronics",  1299.99),
    ("prod_002", "Electronics",   799.50),
    ("prod_003", "Electronics",   249.99),
    ("prod_004", "Clothing",       89.99),
    ("prod_005", "Clothing",      129.99),
    ("prod_006", "Clothing",      59.99),
    ("prod_007", "Home & Garden", 349.99),
    ("prod_008", "Home & Garden", 199.99),
    ("prod_009", "Home & Garden",  89.99),
    ("prod_010", "Books",          24.99),
    ("prod_011", "Books",          34.99),
    ("prod_012", "Books",          49.99),
    ("prod_013", "Sports",        199.99),
    ("prod_014", "Sports",         99.99),
    ("prod_015", "Sports",        149.99),
    ("prod_016", "Electronics",  1999.99),
    ("prod_017", "Clothing",      199.99),
    ("prod_018", "Home & Garden", 499.99),
    ("prod_019", "Books",          14.99),
    ("prod_020", "Sports",         79.99),
]

# Event types with weighted probabilities
EVENT_TYPES = [
    ("page_view",     0.45),
    ("add_to_cart",   0.25),
    ("purchase",      0.10),
    ("search",        0.15),
    ("remove_cart",   0.03),
    ("wishlist",      0.02),
]

# Cities (Australian)
CITIES = [
    "Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide",
    "Gold Coast", "Canberra", "Newcastle", "Hobart", "Darwin",
    "Cairns", "Geelong", "Townsville", "Ballarat", "Bendigo",
]

# Device types
DEVICE_TYPES = ["mobile", "desktop", "tablet"]

# Referrers
REFERRERS = ["google", "facebook", "direct", "instagram", "twitter",
             "linkedin", "email", "tiktok", "pinterest", "bing"]

# Users
NUM_USERS = 200


# ─── Event Generation ──────────────────────────────────────────────────────

class ClickstreamGenerator:
    """Generates realistic e-commerce clickstream events."""

    def __init__(self, seed: int = 42):
        random.seed(seed)
        self.users = [f"user_{i:04d}" for i in range(1, NUM_USERS + 1)]
        self.sessions = {}
        self.event_count = 0

    def _pick_event_type(self) -> str:
        """Pick a weighted random event type."""
        r = random.random()
        cumulative = 0
        for event_type, weight in EVENT_TYPES:
            cumulative += weight
            if r <= cumulative:
                return event_type
        return "page_view"

    def _pick_product(self):
        """Pick a random product."""
        return random.choice(PRODUCTS)

    def _get_or_create_session(self, user_id: str, timestamp: datetime) -> str:
        """Reuse a session for the last 30 minutes, or create a new one."""
        if user_id in self.sessions:
            sess_id, sess_start = self.sessions[user_id]
            if (timestamp - sess_start).total_seconds() < 1800:
                return sess_id

        sess_id = f"sess_{random.randint(10000, 99999)}"
        self.sessions[user_id] = (sess_id, timestamp)
        return sess_id

    def generate_event(self, timestamp: datetime | None = None) -> dict:
        """Generate a single clickstream event."""
        if timestamp is None:
            timestamp = datetime.utcnow()

        user_id = random.choice(self.users)
        session_id = self._get_or_create_session(user_id, timestamp)
        product_id, category, base_price = self._pick_product()
        event_type = self._pick_event_type()

        # Amount is only relevant for purchases
        amount = None
        if event_type == "purchase":
            # Add some variation to the price
            multiplier = round(random.uniform(0.8, 1.2), 2)
            amount = round(base_price * multiplier, 2)
        elif event_type == "add_to_cart":
            amount = round(base_price, 2)

        self.event_count += 1

        return {
            "event_id":   str(uuid.uuid4()),
            "user_id":    user_id,
            "session_id": session_id,
            "event_type": event_type,
            "product_id": product_id,
            "category":   category,
            "amount":     amount,
            "timestamp":  timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "device_type": random.choice(DEVICE_TYPES),
            "city":       random.choice(CITIES),
            "referrer":   random.choice(REFERRERS),
        }


# ─── Output Writers ────────────────────────────────────────────────────────

def write_json(events, filepath: str):
    """Write events as line-delimited JSON."""
    with open(filepath, "w") as f:
        for event in events:
            f.write(json.dumps(event) + "\n")
    print(f"Wrote {len(events)} events to {filepath}")


def write_csv(events, filepath: str):
    """Write events as CSV."""
    if not events:
        return
    fieldnames = list(events[0].keys())
    with open(filepath, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(events)
    print(f"Wrote {len(events)} events to {filepath}")


def write_stdout(events):
    """Write events as line-delimited JSON to stdout."""
    for event in events:
        print(json.dumps(event))


def write_chunks(events, base_path: str, chunk_size: int = 100):
    """Write events into multiple chunked JSON files."""
    for i in range(0, len(events), chunk_size):
        chunk = events[i:i + chunk_size]
        chunk_num = i // chunk_size + 1
        filepath = f"{base_path}_chunk_{chunk_num:03d}.json"
        with open(filepath, "w") as f:
            for event in chunk:
                f.write(json.dumps(event) + "\n")
    print(f"Wrote {len(events)} events across {len(events) // chunk_size + min(1, len(events) % chunk_size)} chunk files")


# ─── Firehose Direct Upload ────────────────────────────────────────────────

def send_to_firehose(events, stream_name: str, region: str = "ap-southeast-2"):
    """Send events directly to Kinesis Firehose (requires boto3)."""
    try:
        import boto3
    except ImportError:
        print("ERROR: boto3 is required for Firehose upload. Install with: pip install boto3")
        sys.exit(1)

    client = boto3.client("firehose", region_name=region)
    sent = 0
    for event in events:
        payload = json.dumps(event) + "\n"
        try:
            client.put_record(
                DeliveryStreamName=stream_name,
                Record={"Data": payload.encode("utf-8")},
            )
            sent += 1
            if sent % 50 == 0:
                print(f"  Sent {sent}/{len(events)} events...")
        except Exception as e:
            print(f"  ERROR sending event {event['event_id']}: {e}")

    print(f"Sent {sent}/{len(events)} events to Firehose stream '{stream_name}'")


# ─── Main ──────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Generate simulated e-commerce clickstream events",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 data_generator.py --events 1000 --rate 10 --output json
  python3 data_generator.py --events 500 --rate 5 --firehose my-stream
  python3 data_generator.py --events 50 --output stdout --seed 123
        """,
    )
    parser.add_argument(
        "--events", "-n",
        type=int,
        default=500,
        help="Number of events to generate (default: 500)",
    )
    parser.add_argument(
        "--rate", "-r",
        type=int,
        default=10,
        help="Events per second (default: 10, set to 0 for instant)",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        choices=["json", "csv", "stdout", "chunks"],
        default="json",
        help="Output format (default: json)",
    )
    parser.add_argument(
        "--file", "-f",
        type=str,
        default="clickstream_events.json",
        help="Output file path (default: clickstream_events.json)",
    )
    parser.add_argument(
        "--seed", "-s",
        type=int,
        default=42,
        help="Random seed for reproducibility (default: 42)",
    )
    parser.add_argument(
        "--firehose",
        type=str,
        default=None,
        help="Kinesis Firehose stream name to send events to directly",
    )
    parser.add_argument(
        "--region",
        type=str,
        default="ap-southeast-2",
        help="AWS region for Firehose (default: ap-southeast-2)",
    )
    parser.add_argument(
        "--start-time",
        type=str,
        default=None,
        help="Base timestamp (ISO format) to start events from (default: now)",
    )

    args = parser.parse_args()

    # ── Initialise Generator ──────────────────────────────────────────────
    gen = ClickstreamGenerator(seed=args.seed)

    # ── Determine Base Timestamp ──────────────────────────────────────────
    if args.start_time:
        base_time = datetime.fromisoformat(args.start_time.replace("Z", "+00:00"))
    else:
        base_time = datetime.utcnow()

    print(f"Generating {args.events} events at {args.rate}/sec...")
    print(f"Base timestamp: {base_time.isoformat()}")

    # ── Generate Events ───────────────────────────────────────────────────
    events = []
    rate_delay = 1.0 / args.rate if args.rate > 0 else 0

    for i in range(args.events):
        # Spread timestamps over the generation period
        if args.rate > 0:
            ts = base_time + timedelta(seconds=i / args.rate)
        else:
            ts = base_time + timedelta(seconds=i)

        event = gen.generate_event(timestamp=ts)
        events.append(event)

        # Rate limiting
        if rate_delay > 0 and i < args.events - 1:
            time.sleep(rate_delay)

    # ── Check for empty output ────────────────────────────────────────────
    if not events:
        print("No events generated. Nothing to output.")
        sys.exit(0)

    # ── Output ────────────────────────────────────────────────────────────
    if args.firehose:
        send_to_firehose(events, args.firehose, args.region)
    elif args.output == "json":
        write_json(events, args.file)
    elif args.output == "csv":
        csv_path = args.file.replace(".json", ".csv") if args.file.endswith(".json") else args.file
        write_csv(events, csv_path)
    elif args.output == "stdout":
        write_stdout(events)
    elif args.output == "chunks":
        base = args.file.replace(".json", "") if args.file.endswith(".json") else args.file
        write_chunks(events, base, chunk_size=100)

    # ── Summary ───────────────────────────────────────────────────────────
    types_summary = {}
    for e in events:
        t = e["event_type"]
        types_summary[t] = types_summary.get(t, 0) + 1

    print(f"\nSummary ({len(events)} events):")
    for t, c in sorted(types_summary.items(), key=lambda x: -x[1]):
        print(f"  {t}: {c} ({c * 100 // len(events)}%)")


if __name__ == "__main__":
    main()
