"""GetStats: GET /{short_id}/stats. Read-only, never increments clicks."""

import logging
import os
import time
from datetime import datetime, timezone

import boto3

from common.responses import error_response, get_request_id, json_response
from common.validators import is_valid_short_id

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

NO_STORE = {"Cache-Control": "no-store"}

_dynamodb = None


def _get_table():
    global _dynamodb
    table_name = os.environ["TABLE_NAME"]
    if _dynamodb is None:
        _dynamodb = boto3.resource("dynamodb")
    return _dynamodb.Table(table_name)


def _epoch_to_iso(epoch_seconds: int) -> str:
    return datetime.fromtimestamp(epoch_seconds, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def lambda_handler(event, context):
    event = event or {}
    request_id = get_request_id(event, context)
    short_id = ((event.get("pathParameters") or {}).get("short_id") or "").strip()

    if not is_valid_short_id(short_id):
        return error_response(
            400,
            "INVALID_SHORT_ID",
            "Mã short_id phải gồm 4-16 ký tự chữ, số, dấu gạch ngang (-) hoặc gạch dưới (_).",
            request_id,
        )

    try:
        # Strongly consistent so that a link shows up right after creation and clicks are current.
        item = _get_table().get_item(Key={"short_id": short_id}, ConsistentRead=True).get("Item")
    except Exception:
        logger.exception("Failed to read stats for short_id=%s", short_id)
        return error_response(500, "INTERNAL_SERVER_ERROR", "Đã xảy ra lỗi hệ thống khi đọc thống kê.", request_id)

    if not item:
        return error_response(404, "LINK_NOT_FOUND", "Không tìm thấy liên kết rút gọn tương ứng.", request_id)

    now = int(time.time())
    clicks = int(item.get("clicks", 0))
    ttl_expire = int(item["ttl_expire"]) if item.get("ttl_expire") is not None else None

    # Same rule as redirect.py: a tombstone, or an ACTIVE item past its TTL that is not swept yet.
    if item.get("status") != "ACTIVE" or (ttl_expire is not None and ttl_expire <= now):
        return json_response(
            410,
            {
                "error": "LINK_EXPIRED",
                "message": "Liên kết này đã hết hạn và không còn khả dụng.",
                "short_id": short_id,
                "clicks": clicks,
                "expired_at": item.get("expired_at") or _epoch_to_iso(ttl_expire if ttl_expire is not None else now),
                "status": "EXPIRED",
                "request_id": request_id,
            },
            extra_headers=NO_STORE,
        )

    return json_response(
        200,
        {
            "short_id": short_id,
            "long_url": item.get("long_url"),
            "clicks": clicks,
            "created_at": item.get("created_at"),
            "ttl_expire": ttl_expire,
            "remaining_seconds": ttl_expire - now if ttl_expire is not None else None,
            "status": "ACTIVE",
        },
        extra_headers=NO_STORE,
    )
