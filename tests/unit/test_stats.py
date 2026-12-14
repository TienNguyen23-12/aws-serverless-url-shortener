import json
from decimal import Decimal
from unittest.mock import MagicMock, patch

from backend import stats

NOW = 1797235200  # 2026-12-14T08:00:00Z


def _invoke(short_id, item=None, error=None):
    table = MagicMock()
    table.get_item.return_value = {"Item": item} if item else {}
    table.get_item.side_effect = error
    event = {"pathParameters": {"short_id": short_id}, "requestContext": {"requestId": "req-123"}}
    with patch("backend.stats._get_table", return_value=table), patch("backend.stats.time.time", return_value=NOW):
        res = stats.lambda_handler(event, None)
    return res, json.loads(res["body"]), table


def _active_item(ttl_expire: int) -> dict:
    # boto3 returns DynamoDB numbers as Decimal.
    return {
        "short_id": "aB3x9Kq",
        "long_url": "https://example.com",
        "status": "ACTIVE",
        "clicks": Decimal(42),
        "created_at": "2026-12-14T07:00:00Z",
        "ttl_expire": Decimal(ttl_expire),
    }


def test_stats_200_for_active_link():
    res, body, table = _invoke("aB3x9Kq", _active_item(NOW + 3120))

    assert res["statusCode"] == 200
    assert res["headers"]["Cache-Control"] == "no-store"
    assert body == {
        "short_id": "aB3x9Kq",
        "long_url": "https://example.com",
        "clicks": 42,
        "created_at": "2026-12-14T07:00:00Z",
        "ttl_expire": NOW + 3120,
        "remaining_seconds": 3120,
        "status": "ACTIVE",
    }
    table.update_item.assert_not_called()


def test_stats_400_fail_fast():
    res, body, table = _invoke("bad$$id")

    assert res["statusCode"] == 400
    assert body["error"] == "INVALID_SHORT_ID"
    table.get_item.assert_not_called()


def test_stats_404_when_missing():
    res, body, _ = _invoke("nonexist1")

    assert res["statusCode"] == 404
    assert body["error"] == "LINK_NOT_FOUND"


def test_stats_410_for_active_item_past_ttl():
    res, body, _ = _invoke("aB3x9Kq", _active_item(NOW))

    assert res["statusCode"] == 410
    assert body["error"] == "LINK_EXPIRED"
    assert body["status"] == "EXPIRED"
    assert body["clicks"] == 42
    assert body["expired_at"] == "2026-12-14T08:00:00Z"


def test_stats_410_for_tombstone():
    tombstone = {
        "short_id": "tomb01",
        "status": "EXPIRED",
        "clicks": Decimal(7),
        "created_at": "2026-12-14T06:00:00Z",
        "expired_at": "2026-12-14T07:00:00Z",
    }

    res, body, _ = _invoke("tomb01", tombstone)

    assert res["statusCode"] == 410
    assert body["clicks"] == 7
    assert body["expired_at"] == "2026-12-14T07:00:00Z"


def test_stats_500_on_dynamodb_error():
    res, body, _ = _invoke("aB3x9Kq", error=RuntimeError("boom"))

    assert res["statusCode"] == 500
    assert body["error"] == "INTERNAL_SERVER_ERROR"
