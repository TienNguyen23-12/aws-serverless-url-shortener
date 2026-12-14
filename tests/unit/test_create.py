import base64
import json
import re
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from backend import create

DOMAIN = "abc123.execute-api.us-east-1.amazonaws.com"
NOW = 1797235200  # 2026-12-14T08:00:00Z


def _make_event(body) -> dict:
    return {
        "body": body if isinstance(body, str) or body is None else json.dumps(body),
        "requestContext": {"requestId": "req-123", "domainName": DOMAIN, "stage": "Prod"},
    }


def _client_error(code: str) -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": "Simulated error"}}, "PutItem")


def _invoke(event, table):
    with patch("backend.create._get_table", return_value=table), patch("backend.create.time.time", return_value=NOW):
        res = create.lambda_handler(event, None)
    return res, json.loads(res["body"])


def test_create_201_writes_the_agreed_item_format():
    table = MagicMock()

    res, body = _invoke(_make_event({"long_url": "https://aws.amazon.com/dynamodb/", "ttl_seconds": 3600}), table)

    assert res["statusCode"] == 201
    assert res["headers"]["Access-Control-Allow-Origin"] == "*"
    assert re.fullmatch(r"[A-Za-z0-9]{7}", body["short_id"])
    assert body["short_url"] == f"https://{DOMAIN}/Prod/{body['short_id']}"
    assert body["ttl_seconds"] == 3600

    kwargs = table.put_item.call_args.kwargs
    assert kwargs["ConditionExpression"] == "attribute_not_exists(short_id)"
    assert kwargs["Item"] == {
        "short_id": body["short_id"],
        "long_url": "https://aws.amazon.com/dynamodb/",
        "status": "ACTIVE",
        "clicks": 0,
        "created_at": "2026-12-14T08:00:00Z",
        "ttl_expire": NOW + 3600,
    }


def test_create_uses_default_ttl_from_environment(monkeypatch):
    monkeypatch.setenv("DEFAULT_TTL_SECONDS", "120")

    _, body = _invoke(_make_event({"long_url": "https://example.com"}), MagicMock())

    assert body["ttl_seconds"] == 120
    assert body["ttl_expire"] == NOW + 120


def test_create_accepts_base64_body():
    event = _make_event(base64.b64encode(b'{"long_url": "https://example.com"}').decode())
    event["isBase64Encoded"] = True

    res, _ = _invoke(event, MagicMock())

    assert res["statusCode"] == 201


@pytest.mark.parametrize(
    "payload, code",
    [
        (None, "INVALID_JSON"),
        ("{not json", "INVALID_JSON"),
        ("[1, 2]", "INVALID_JSON"),
        ("[" * 100000, "INVALID_JSON"),
        ({}, "MISSING_URL"),
        ({"long_url": "javascript:alert(1)"}, "UNSUPPORTED_SCHEME"),
        ({"long_url": f"https://{DOMAIN}/Prod/abcd"}, "BLOCKED_HOST"),
        ({"long_url": "https://example.com", "ttl_seconds": 5}, "INVALID_TTL"),
    ],
)
def test_create_400_does_not_touch_dynamodb(payload, code):
    table = MagicMock()

    res, body = _invoke(_make_event(payload), table)

    assert res["statusCode"] == 400
    assert body["error"] == code
    assert body["request_id"] == "req-123"
    table.put_item.assert_not_called()


def test_create_retries_on_id_collision():
    table = MagicMock()
    table.put_item.side_effect = [_client_error("ConditionalCheckFailedException"), None]

    res, body = _invoke(_make_event({"long_url": "https://example.com"}), table)

    assert res["statusCode"] == 201
    assert table.put_item.call_count == 2
    assert body["short_id"] == table.put_item.call_args.kwargs["Item"]["short_id"]


def test_create_500_after_three_collisions():
    table = MagicMock()
    table.put_item.side_effect = _client_error("ConditionalCheckFailedException")

    res, body = _invoke(_make_event({"long_url": "https://example.com"}), table)

    assert res["statusCode"] == 500
    assert body["error"] == "ID_GENERATION_FAILED"
    assert table.put_item.call_count == 3


def test_create_500_on_other_dynamodb_error_without_retry():
    table = MagicMock()
    table.put_item.side_effect = _client_error("ProvisionedThroughputExceededException")

    res, body = _invoke(_make_event({"long_url": "https://example.com"}), table)

    assert res["statusCode"] == 500
    assert body["error"] == "INTERNAL_SERVER_ERROR"
    assert table.put_item.call_count == 1
