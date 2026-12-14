"""CreateLink: POST /links."""

import base64
import json
import logging
import os
import secrets
import string
import time
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

from common.responses import error_response, get_request_id, json_response
from common.validators import ValidationError, validate_long_url, validate_ttl

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

ALPHABET = string.ascii_letters + string.digits  # Base62
SHORT_ID_LENGTH = 7
MAX_ID_ATTEMPTS = 3

_dynamodb = None


def _get_table():
    global _dynamodb
    table_name = os.environ["TABLE_NAME"]
    if _dynamodb is None:
        _dynamodb = boto3.resource("dynamodb")
    return _dynamodb.Table(table_name)


def _generate_short_id() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(SHORT_ID_LENGTH))


def _parse_body(event: dict) -> dict:
    try:
        body = event.get("body") or ""
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode("utf-8")
        data = json.loads(body)
    except (ValueError, TypeError, RecursionError):
        data = None
    if not isinstance(data, dict):
        raise ValidationError("INVALID_JSON", "Body phải là một đối tượng JSON hợp lệ.")
    return data


def lambda_handler(event, context):
    event = event or {}
    request_id = get_request_id(event, context)
    request_context = event.get("requestContext") or {}
    # Built from the request instead of !Ref ShortenerApi to avoid a circular dependency.
    domain = request_context.get("domainName") or ""
    stage = request_context.get("stage") or ""

    try:
        data = _parse_body(event)
        long_url = validate_long_url(data.get("long_url"), own_hosts=[domain])
        ttl_seconds = validate_ttl(
            data.get("ttl_seconds"), default=int(os.environ.get("DEFAULT_TTL_SECONDS", "86400"))
        )
    except ValidationError as exc:
        return error_response(400, exc.code, exc.message, request_id)

    now = int(time.time())
    created_at = datetime.fromtimestamp(now, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ttl_expire = now + ttl_seconds

    try:
        table = _get_table()
        for _ in range(MAX_ID_ATTEMPTS):
            short_id = _generate_short_id()
            try:
                table.put_item(
                    Item={
                        "short_id": short_id,
                        "long_url": long_url,
                        "status": "ACTIVE",
                        "clicks": 0,
                        "created_at": created_at,
                        "ttl_expire": ttl_expire,
                    },
                    # Also protects the EXPIRED tombstones from being overwritten.
                    ConditionExpression="attribute_not_exists(short_id)",
                )
                break
            except ClientError as exc:
                if exc.response.get("Error", {}).get("Code") != "ConditionalCheckFailedException":
                    raise
                logger.warning("short_id collision: %s", short_id)
        else:
            return error_response(500, "ID_GENERATION_FAILED", "Không sinh được mã rút gọn, hãy thử lại.", request_id)
    except Exception:
        logger.exception("Failed to store new link, request_id=%s", request_id)
        return error_response(500, "INTERNAL_SERVER_ERROR", "Đã xảy ra lỗi hệ thống khi tạo liên kết.", request_id)

    logger.info("Created short_id=%s ttl_seconds=%s", short_id, ttl_seconds)
    return json_response(
        201,
        {
            "short_id": short_id,
            "short_url": f"https://{domain}/{stage}/{short_id}",
            "long_url": long_url,
            "created_at": created_at,
            "ttl_expire": ttl_expire,
            "ttl_seconds": ttl_seconds,
        },
    )
