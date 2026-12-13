import json
from unittest.mock import MagicMock, patch

from botocore.exceptions import ClientError

from backend import redirect


def _make_event(short_id: str | None, request_id: str = "req-123") -> dict:
    path_params = {"short_id": short_id} if short_id is not None else {}
    return {
        "pathParameters": path_params,
        "requestContext": {"requestId": request_id},
    }


def _client_error(code: str, item: dict | None = None) -> ClientError:
    error_response = {"Error": {"Code": code, "Message": "Simulated error"}}
    if item is not None:
        error_response["Item"] = item
    return ClientError(error_response, "UpdateItem")


def test_redirect_invalid_short_id_fail_fast():
    with patch("backend.redirect._get_table") as mock_get_table:
        res = redirect.lambda_handler(_make_event("bad$$id"), None)

    assert res["statusCode"] == 400
    body = json.loads(res["body"])
    assert body["error"] == "INVALID_SHORT_ID"
    assert body["request_id"] == "req-123"
    mock_get_table.assert_not_called()


def test_redirect_short_id_too_short_fail_fast():
    with patch("backend.redirect._get_table") as mock_get_table:
        res = redirect.lambda_handler(_make_event("ab1"), None)

    assert res["statusCode"] == 400
    mock_get_table.assert_not_called()


def test_redirect_success_301_with_no_store_headers():
    mock_table = MagicMock()
    mock_table.update_item.return_value = {
        "Attributes": {
            "short_id": "aB3x9Z",
            "status": "ACTIVE",
            "long_url": "https://aws.amazon.com/dynamodb/",
            "clicks": 5,
        }
    }

    with patch("backend.redirect._get_table", return_value=mock_table):
        res = redirect.lambda_handler(_make_event("aB3x9Z"), None)

    assert res["statusCode"] == 301
    assert res["body"] == ""
    assert res["headers"]["Location"] == "https://aws.amazon.com/dynamodb/"
    assert "no-store" in res["headers"]["Cache-Control"]
    assert res["headers"]["Pragma"] == "no-cache"
    assert res["headers"]["Access-Control-Allow-Origin"] == "*"

    call_kwargs = mock_table.update_item.call_args.kwargs
    assert call_kwargs["Key"] == {"short_id": "aB3x9Z"}
    assert call_kwargs["ReturnValues"] == "ALL_NEW"
    assert call_kwargs["ReturnValuesOnConditionCheckFailure"] == "ALL_OLD"


def test_redirect_not_found_404_when_all_old_empty():
    mock_table = MagicMock()
    mock_table.update_item.side_effect = _client_error("ConditionalCheckFailedException")

    with patch("backend.redirect._get_table", return_value=mock_table):
        res = redirect.lambda_handler(_make_event("nonexist1"), None)

    assert res["statusCode"] == 404
    body = json.loads(res["body"])
    assert body["error"] == "LINK_NOT_FOUND"
    assert body["short_id"] == "nonexist1"
    assert body["request_id"] == "req-123"


def test_redirect_410_gone_layer1_active_past_ttl():
    # Active record whose ttl_expire has passed, not yet swept by DynamoDB TTL.
    raw_old_item = {
        "short_id": {"S": "exp001"},
        "status": {"S": "ACTIVE"},
        "long_url": {"S": "https://example.com"},
        "clicks": {"N": "7"},
        "ttl_expire": {"N": "1796634000"},
    }
    mock_table = MagicMock()
    mock_table.update_item.side_effect = _client_error("ConditionalCheckFailedException", item=raw_old_item)

    with patch("backend.redirect._get_table", return_value=mock_table):
        res = redirect.lambda_handler(_make_event("exp001"), None)

    assert res["statusCode"] == 410
    assert res["headers"]["Cache-Control"] == "no-store"
    body = json.loads(res["body"])
    assert body["error"] == "LINK_EXPIRED"
    assert body["short_id"] == "exp001"
    assert body["expired_at"] == "2026-12-07T09:00:00Z"


def test_redirect_410_gone_layer2_tombstone_expired():
    # Tombstone record written by ArchiveExpiredLink after DynamoDB TTL removal.
    raw_tombstone = {
        "short_id": {"S": "tomb01"},
        "status": {"S": "EXPIRED"},
        "clicks": {"N": "42"},
        "created_at": {"S": "2026-12-07T08:00:00Z"},
        "expired_at": {"S": "2026-12-07T09:00:00Z"},
    }
    mock_table = MagicMock()
    mock_table.update_item.side_effect = _client_error("ConditionalCheckFailedException", item=raw_tombstone)

    with patch("backend.redirect._get_table", return_value=mock_table):
        res = redirect.lambda_handler(_make_event("tomb01"), None)

    assert res["statusCode"] == 410
    assert res["headers"]["Cache-Control"] == "no-store"
    body = json.loads(res["body"])
    assert body["error"] == "LINK_EXPIRED"
    assert body["expired_at"] == "2026-12-07T09:00:00Z"


def test_redirect_other_dynamodb_error_returns_500():
    mock_table = MagicMock()
    mock_table.update_item.side_effect = _client_error("ProvisionedThroughputExceededException")

    with patch("backend.redirect._get_table", return_value=mock_table):
        res = redirect.lambda_handler(_make_event("aB3x9Z"), None)

    assert res["statusCode"] == 500
    body = json.loads(res["body"])
    assert body["error"] == "INTERNAL_SERVER_ERROR"
