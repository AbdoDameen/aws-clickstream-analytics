"""
AWS Firehose Lambda Transform Function
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This function is triggered by Kinesis Firehose for each buffered batch
of clickstream events. It:

1. Decodes base64-encoded input records
2. Parses and validates the JSON event payload
3. Enriches events with derived fields (event_date, event_hour, category)
4. Dynamically assigns partition values (year/month/day/hour)
5. Drops malformed or invalid records
6. Returns transformed records back to Firehose for S3 delivery

Firehose expects a response with:
- recordId: same as input, or updated
- result: "Ok", "Dropped", or "ProcessingFailed"
- data: base64-encoded transformed JSON

Author: Abdo Dameen
"""

import base64
import json
import logging
from datetime import datetime

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# ─── Event Category Mapping ────────────────────────────────────────────────

EVENT_CATEGORIES = {
    "page_view":     "engagement",
    "add_to_cart":   "conversion",
    "purchase":      "revenue",
    "search":        "engagement",
    "remove_cart":   "conversion",
    "wishlist":      "engagement",
    "review":        "engagement",
}

# ─── Required Fields ────────────────────────────────────────────────────────

REQUIRED_FIELDS = [
    "event_id",
    "user_id",
    "session_id",
    "event_type",
    "timestamp",
]


def transform_event(event: dict) -> dict | None:
    """
    Transform and enrich a single clickstream event.

    Args:
        event: Raw JSON event as a dictionary

    Returns:
        Enriched event dict, or None if the event is invalid and should be dropped
    """
    # ── Validate Required Fields ───────────────────────────────────────────
    for field in REQUIRED_FIELDS:
        if field not in event or event[field] is None or event[field] == "":
            logger.warning(f"Dropping event: missing required field '{field}' — {event.get('event_id', 'unknown')}")
            return None

    # ── Parse Timestamp ────────────────────────────────────────────────────
    try:
        ts = datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))
    except (ValueError, TypeError):
        logger.warning(f"Dropping event: invalid timestamp '{event.get('timestamp')}' — {event.get('event_id')}")
        return None

    # ── Enrich with Partition Fields ───────────────────────────────────────
    event["year"]  = str(ts.year)
    event["month"] = str(ts.month).zfill(2)
    event["day"]   = str(ts.day).zfill(2)
    event["hour"]  = str(ts.hour).zfill(2)

    # ── Enrich with Date/Derived Fields ────────────────────────────────────
    event["event_date"] = ts.strftime("%Y-%m-%d")
    event["event_hour"] = ts.strftime("%H:00")
    event["event_category"] = EVENT_CATEGORIES.get(event["event_type"], "other")
    event["processed_at"] = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

    # ── Normalise Values ──────────────────────────────────────────────────
    # Ensure amount is a float if present
    if "amount" in event and event["amount"] is not None:
        try:
            event["amount"] = float(event["amount"])
        except (ValueError, TypeError):
            event["amount"] = 0.0

    # Ensure strings are stripped
    for key in ("device_type", "city", "referrer", "category"):
        if key in event and isinstance(event[key], str):
            event[key] = event[key].strip()

    return event


def lambda_handler(event, context):
    """
    Main Lambda handler invoked by Kinesis Firehose.

    Input event structure:
    {
        "invocationId": "...",
        "deliveryStreamArn": "...",
        "region": "...",
        "records": [
            {
                "recordId": "...",
                "approximateArrivalTimestamp": ...,
                "data": "base64_encoded_json"
            },
            ...
        ]
    }

    Returns:
        {
            "records": [
                {
                    "recordId": "...",
                    "result": "Ok" | "Dropped" | "ProcessingFailed",
                    "data": "base64_encoded_json"
                },
                ...
            ]
        }
    """
    logger.info(f"Received {len(event['records'])} records from Firehose")

    output_records = []
    success_count = 0
    dropped_count = 0
    failed_count = 0

    for record in event["records"]:
        record_id = record["recordId"]
        try:
            # ── Decode ─────────────────────────────────────────────────────
            payload = base64.b64decode(record["data"]).decode("utf-8")
            event_data = json.loads(payload)

            # ── Transform ──────────────────────────────────────────────────
            transformed = transform_event(event_data)

            if transformed is None:
                # Event is invalid — drop it
                output_records.append({
                    "recordId": record_id,
                    "result": "Dropped",
                    "data": record["data"],
                })
                dropped_count += 1
                continue

            # ── Encode and Return ──────────────────────────────────────────
            encoded_data = base64.b64encode(
                json.dumps(transformed).encode("utf-8")
            ).decode("utf-8")

            output_records.append({
                "recordId": record_id,
                "result": "Ok",
                "data": encoded_data,
            })
            success_count += 1

        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error for record {record_id}: {e}")
            output_records.append({
                "recordId": record_id,
                "result": "ProcessingFailed",
                "data": record["data"],
            })
            failed_count += 1

        except Exception as e:
            logger.error(f"Unexpected error for record {record_id}: {e}")
            output_records.append({
                "recordId": record_id,
                "result": "ProcessingFailed",
                "data": record["data"],
            })
            failed_count += 1

    # ── Log Summary ───────────────────────────────────────────────────────
    logger.info(
        f"Transformation complete: "
        f"{success_count} success, {dropped_count} dropped, {failed_count} failed"
    )

    return {"records": output_records}


# ─── Local Testing Support ──────────────────────────────────────────────────

if __name__ == "__main__":
    # Sample test event for local development
    sample_event = {
        "invocationId": "test-invocation",
        "deliveryStreamArn": "arn:aws:firehose:ap-southeast-2:123456789012:deliverystream/test-stream",
        "region": "ap-southeast-2",
        "records": [
            {
                "recordId": "rec1",
                "approximateArrivalTimestamp": 1748500000000,
                "data": base64.b64encode(json.dumps({
                    "event_id": "evt_001",
                    "user_id": "user_001",
                    "session_id": "sess_001",
                    "event_type": "page_view",
                    "product_id": "prod_001",
                    "category": "Electronics",
                    "amount": None,
                    "timestamp": "2025-05-29T14:30:00Z",
                    "device_type": "mobile",
                    "city": "Sydney",
                    "referrer": "google",
                }).encode("utf-8")).decode("utf-8")
            },
            {
                "recordId": "rec2",
                "approximateArrivalTimestamp": 1748500000001,
                "data": base64.b64encode(json.dumps({
                    "event_id": "evt_002",
                    "user_id": "user_001",
                    "session_id": "sess_001",
                    "event_type": "purchase",
                    "product_id": "prod_002",
                    "category": "Clothing",
                    "amount": "49.99",
                    "timestamp": "2025-05-29T14:31:00Z",
                    "device_type": "desktop",
                    "city": "Melbourne",
                    "referrer": "direct",
                }).encode("utf-8")).decode("utf-8")
            },
        ]
    }

    result = lambda_handler(sample_event, None)
    print(json.dumps(result, indent=2))
