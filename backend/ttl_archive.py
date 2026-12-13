import logging
import os
import time
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_dynamodb = None


def _get_table():
    global _dynamodb
    table_name = os.environ["TABLE_NAME"]
    if _dynamodb is None:
        _dynamodb = boto3.resource("dynamodb")
    return _dynamodb.Table(table_name)


def _epoch_to_iso(epoch_seconds: int) -> str:
    return datetime.fromtimestamp(int(epoch_seconds), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_ttl_remove_of_active_link(record: dict) -> bool:
    # 3 mandatory anti-loop guards:
    # 1. Only process REMOVE events.
    if record.get("eventName") != "REMOVE":
        return False

    # 2. Only process deletions triggered by DynamoDB TTL background sweeper.
    user_identity = record.get("userIdentity") or {}
    if user_identity.get("principalId") != "dynamodb.amazonaws.com":
        return False

    # 3. Only archive items that were ACTIVE (never re-archive an EXPIRED tombstone).
    old_image = (record.get("dynamodb") or {}).get("OldImage") or {}
    if old_image.get("status", {}).get("S") != "ACTIVE":
        return False

    return True


def lambda_handler(event, context):
    records = (event or {}).get("Records") or []
    archived = 0
    skipped = 0

    table = None

    for record in records:
        if not _is_ttl_remove_of_active_link(record):
            skipped += 1
            continue

        old_image = record["dynamodb"]["OldImage"]
        short_id = old_image.get("short_id", {}).get("S")
        if not short_id:
            skipped += 1
            continue

        clicks_raw = old_image.get("clicks", {}).get("N", "0")
        created_at = old_image.get("created_at", {}).get("S", "")
        ttl_raw = old_image.get("ttl_expire", {}).get("N")
        expired_at = _epoch_to_iso(int(ttl_raw)) if ttl_raw is not None else _epoch_to_iso(int(time.time()))

        # Tombstone intentionally omits long_url and ttl_expire so DynamoDB TTL will not delete it again.
        tombstone = {
            "short_id": short_id,
            "status": "EXPIRED",
            "clicks": int(clicks_raw),
            "created_at": created_at,
            "expired_at": expired_at,
        }

        if table is None:
            table = _get_table()

        try:
            table.put_item(
                Item=tombstone,
                ConditionExpression="attribute_not_exists(short_id)",
            )
            archived += 1
            logger.info("Archived TTL-expired link as tombstone: short_id=%s", short_id)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                # Idempotent: tombstone or recreated item already exists.
                skipped += 1
                logger.info("Skipping already-existing item for short_id=%s", short_id)
                continue
            logger.exception("Failed to write tombstone for short_id=%s", short_id)
            raise

    return {"archived": archived, "skipped": skipped}
