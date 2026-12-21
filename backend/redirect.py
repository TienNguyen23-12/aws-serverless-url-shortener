import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from boto3.dynamodb.types import TypeDeserializer
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

SHORT_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{4,16}$")
EMF_NAMESPACE = "ServerlessURLShortener"

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key",
}

_deserializer = TypeDeserializer()
_dynamodb = None


def _get_table():
    global _dynamodb
    table_name = os.environ["TABLE_NAME"]
    if _dynamodb is None:
        _dynamodb = boto3.resource("dynamodb")
    return _dynamodb.Table(table_name)


def _epoch_to_iso(epoch_value) -> str:
    if isinstance(epoch_value, Decimal):
        epoch_seconds = int(epoch_value)
    else:
        epoch_seconds = int(epoch_value)
    return datetime.fromtimestamp(epoch_seconds, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _deserialize_item(raw_item: dict) -> dict:
    return {k: _deserializer.deserialize(v) for k, v in raw_item.items()}


def _json_response(status_code: int, payload: dict, extra_headers: dict | None = None) -> dict:
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        **CORS_HEADERS,
    }
    if extra_headers:
        headers.update(extra_headers)
    return {
        "statusCode": status_code,
        "headers": headers,
        "body": json.dumps(payload, ensure_ascii=False),
    }


def _get_request_id(event: dict, context) -> str:
    req_id = (event.get("requestContext") or {}).get("requestId")
    if req_id:
        return str(req_id)
    if context is not None and getattr(context, "aws_request_id", None):
        return str(context.aws_request_id)
    return ""


def _emit_click_metric(short_id: str, request_id: str) -> None:
    """Emit TotalLinkClicks via CloudWatch Embedded Metric Format (EMF, 0ms API overhead)."""
    env = os.environ.get("ENVIRONMENT", "prod")
    emf_payload = {
        "_aws": {
            "Timestamp": int(time.time() * 1000),
            "CloudWatchMetrics": [
                {
                    "Namespace": EMF_NAMESPACE,
                    "Dimensions": [["Environment"]],
                    "Metrics": [
                        {
                            "Name": "TotalLinkClicks",
                            "Unit": "Count",
                        }
                    ],
                }
            ],
        },
        "Environment": env,
        "TotalLinkClicks": 1,
        "short_id": short_id,
        "request_id": request_id,
    }
    print(json.dumps(emf_payload, separators=(",", ":")), flush=True)


def lambda_handler(event, context):
    event = event or {}
    request_id = _get_request_id(event, context)

    path_params = event.get("pathParameters") or {}
    short_id = (path_params.get("short_id") or "").strip()

    # Fail-fast validation: reject malformed short_id before touching DynamoDB.
    if not SHORT_ID_PATTERN.match(short_id):
        return _json_response(
            400,
            {
                "error": "INVALID_SHORT_ID",
                "message": "Mã short_id phải gồm 4-16 ký tự chữ, số, dấu gạch ngang (-) hoặc gạch dưới (_).",
                "short_id": short_id,
                "request_id": request_id,
            },
        )

    now = int(time.time())

    try:
        table = _get_table()
        response = table.update_item(
            Key={"short_id": short_id},
            UpdateExpression="ADD clicks :inc",
            ConditionExpression=(
                "attribute_exists(short_id) "
                "AND #st = :active "
                "AND (attribute_not_exists(ttl_expire) OR ttl_expire > :now)"
            ),
            ExpressionAttributeNames={"#st": "status"},
            ExpressionAttributeValues={
                ":inc": 1,
                ":active": "ACTIVE",
                ":now": now,
            },
            ReturnValues="ALL_NEW",
            ReturnValuesOnConditionCheckFailure="ALL_OLD",
        )
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")
        if error_code == "ConditionalCheckFailedException":
            raw_old_item = exc.response.get("Item")
            if not raw_old_item:
                return _json_response(
                    404,
                    {
                        "error": "LINK_NOT_FOUND",
                        "message": "Không tìm thấy liên kết rút gọn tương ứng.",
                        "short_id": short_id,
                        "request_id": request_id,
                    },
                )

            old_item = _deserialize_item(raw_old_item)
            if old_item.get("expired_at"):
                expired_at = str(old_item["expired_at"])
            elif old_item.get("ttl_expire") is not None:
                expired_at = _epoch_to_iso(old_item["ttl_expire"])
            else:
                expired_at = _epoch_to_iso(now)

            return _json_response(
                410,
                {
                    "error": "LINK_EXPIRED",
                    "message": "Liên kết này đã hết hạn và không còn khả dụng.",
                    "short_id": short_id,
                    "expired_at": expired_at,
                    "request_id": request_id,
                },
                extra_headers={"Cache-Control": "no-store"},
            )

        logger.exception("DynamoDB ClientError on RedirectLink for short_id=%s", short_id)
        return _json_response(
            500,
            {
                "error": "INTERNAL_SERVER_ERROR",
                "message": "Đã xảy ra lỗi hệ thống khi xử lý chuyển hướng.",
                "request_id": request_id,
            },
        )
    except Exception:
        logger.exception("Unexpected error on RedirectLink for short_id=%s", short_id)
        return _json_response(
            500,
            {
                "error": "INTERNAL_SERVER_ERROR",
                "message": "Đã xảy ra lỗi hệ thống khi xử lý chuyển hướng.",
                "request_id": request_id,
            },
        )

    attributes = response.get("Attributes") or {}
    long_url = attributes.get("long_url")
    if not long_url:
        logger.error("Active item missing long_url for short_id=%s", short_id)
        return _json_response(
            500,
            {
                "error": "INTERNAL_SERVER_ERROR",
                "message": "Dữ liệu liên kết không hợp lệ.",
                "request_id": request_id,
            },
        )

    _emit_click_metric(short_id=short_id, request_id=request_id)

    return {
        "statusCode": 301,
        "headers": {
            "Location": long_url,
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Access-Control-Allow-Origin": "*",
        },
        "body": "",
    }
