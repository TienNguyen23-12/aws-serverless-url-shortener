from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from backend import ttl_archive


def _make_stream_record(
    event_name: str = "REMOVE",
    principal_id: str | None = "dynamodb.amazonaws.com",
    status: str = "ACTIVE",
    short_id: str = "aB3x9Z",
    clicks: str = "42",
    created_at: str = "2026-12-07T08:00:00Z",
    ttl_expire: str = "1796634000",
) -> dict:
    record = {
        "eventName": event_name,
        "dynamodb": {
            "OldImage": {
                "short_id": {"S": short_id},
                "status": {"S": status},
                "long_url": {"S": "https://aws.amazon.com/dynamodb/"},
                "clicks": {"N": clicks},
                "created_at": {"S": created_at},
                "ttl_expire": {"N": ttl_expire},
            }
        },
    }
    if principal_id is not None:
        record["userIdentity"] = {"type": "Service", "principalId": principal_id}
    return record


def test_archive_ttl_removed_active_link_writes_tombstone_without_ttl():
    mock_table = MagicMock()
    event = {"Records": [_make_stream_record()]}

    with patch("backend.ttl_archive._get_table", return_value=mock_table):
        result = ttl_archive.lambda_handler(event, None)

    assert result == {"archived": 1, "skipped": 0}
    mock_table.put_item.assert_called_once()
    call_kwargs = mock_table.put_item.call_args.kwargs
    assert call_kwargs["ConditionExpression"] == "attribute_not_exists(short_id)"

    item = call_kwargs["Item"]
    assert item == {
        "short_id": "aB3x9Z",
        "status": "EXPIRED",
        "clicks": 42,
        "created_at": "2026-12-07T08:00:00Z",
        "expired_at": "2026-12-07T09:00:00Z",
    }
    assert "ttl_expire" not in item
    assert "long_url" not in item


def test_skip_non_remove_events():
    mock_table = MagicMock()
    event = {
        "Records": [
            _make_stream_record(event_name="INSERT"),
            _make_stream_record(event_name="MODIFY"),
        ]
    }

    with patch("backend.ttl_archive._get_table", return_value=mock_table):
        result = ttl_archive.lambda_handler(event, None)

    assert result == {"archived": 0, "skipped": 2}
    mock_table.put_item.assert_not_called()


def test_skip_manual_delete_not_triggered_by_ttl():
    mock_table = MagicMock()
    event = {"Records": [_make_stream_record(principal_id=None)]}

    with patch("backend.ttl_archive._get_table", return_value=mock_table):
        result = ttl_archive.lambda_handler(event, None)

    assert result == {"archived": 0, "skipped": 1}
    mock_table.put_item.assert_not_called()


def test_skip_already_expired_tombstone_to_prevent_loop():
    mock_table = MagicMock()
    event = {"Records": [_make_stream_record(status="EXPIRED")]}

    with patch("backend.ttl_archive._get_table", return_value=mock_table):
        result = ttl_archive.lambda_handler(event, None)

    assert result == {"archived": 0, "skipped": 1}
    mock_table.put_item.assert_not_called()


def test_idempotent_skip_when_tombstone_already_exists():
    mock_table = MagicMock()
    mock_table.put_item.side_effect = ClientError(
        {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Exists"}},
        "PutItem",
    )
    event = {"Records": [_make_stream_record()]}

    with patch("backend.ttl_archive._get_table", return_value=mock_table):
        result = ttl_archive.lambda_handler(event, None)

    assert result == {"archived": 0, "skipped": 1}


def test_reraise_unexpected_dynamodb_error_for_stream_retry():
    mock_table = MagicMock()
    mock_table.put_item.side_effect = ClientError(
        {"Error": {"Code": "InternalServerError", "Message": "Transient"}},
        "PutItem",
    )
    event = {"Records": [_make_stream_record()]}

    with patch("backend.ttl_archive._get_table", return_value=mock_table):
        with pytest.raises(ClientError):
            ttl_archive.lambda_handler(event, None)
