"""End-to-end checks against a deployed API (T3.3).

Run with API_ENDPOINT set to the stack's ApiEndpoint output; skipped otherwise.
CodeBuild runs this after sam deploy (cicd/buildspec.yaml).
"""

import os
import time
import uuid

import pytest

API_ENDPOINT = os.environ.get("API_ENDPOINT", "").rstrip("/")
if not API_ENDPOINT:
    pytest.skip("API_ENDPOINT is not set", allow_module_level=True)

requests = pytest.importorskip("requests")

TARGET_URL = "https://aws.amazon.com/dynamodb/"
TIMEOUT = 15


def call(method: str, path: str, **kwargs):
    """One request without following redirects; retries only API Gateway's transient answers."""
    for attempt in range(1, 4):
        response = requests.request(
            method, f"{API_ENDPOINT}{path}", timeout=TIMEOUT, allow_redirects=False, **kwargs
        )
        if response.status_code not in (429, 502, 503) or attempt == 3:
            return response
        time.sleep(attempt)


def create_link(ttl_seconds: int = 300) -> dict:
    response = call("POST", "/links", json={"long_url": TARGET_URL, "ttl_seconds": ttl_seconds})
    assert response.status_code == 201, response.text
    return response.json()


def unknown_short_id() -> str:
    return "zz" + uuid.uuid4().hex[:10]


def test_create_returns_201_with_short_url():
    body = create_link()

    assert body["long_url"] == TARGET_URL
    assert body["short_url"].endswith("/" + body["short_id"])
    assert body["ttl_seconds"] == 300


@pytest.mark.parametrize(
    "long_url, error",
    [
        ("javascript:alert(1)", "UNSUPPORTED_SCHEME"),
        ("http://192.168.1.1/admin", "BLOCKED_HOST"),
        ("https://example.com/" + "a" * 2048, "URL_TOO_LONG"),
    ],
    ids=["bad-scheme", "private-ip", "over-2048-chars"],
)
def test_create_rejects_bad_url(long_url, error):
    response = call("POST", "/links", json={"long_url": long_url})

    assert response.status_code == 400, response.text
    assert response.json()["error"] == error


def test_redirect_returns_301_to_long_url():
    short_id = create_link()["short_id"]

    response = call("GET", f"/{short_id}")

    assert response.status_code == 301, response.text
    assert response.headers["Location"] == TARGET_URL


def test_redirect_unknown_id_returns_404():
    response = call("GET", f"/{unknown_short_id()}")

    assert response.status_code == 404, response.text
    assert response.json()["error"] == "LINK_NOT_FOUND"


def test_stats_counts_each_redirect():
    short_id = create_link()["short_id"]
    before = call("GET", f"/{short_id}/stats")
    assert before.status_code == 200, before.text
    assert before.json()["clicks"] == 0

    for _ in range(2):
        assert call("GET", f"/{short_id}").status_code == 301
    after = call("GET", f"/{short_id}/stats")

    assert after.status_code == 200, after.text
    assert after.json()["clicks"] == 2


def test_stats_unknown_id_returns_404():
    response = call("GET", f"/{unknown_short_id()}/stats")

    assert response.status_code == 404, response.text


def test_expired_link_returns_410():
    link = create_link(ttl_seconds=30)
    # Wait on the server's own expiry time; 3 extra seconds absorb clock drift.
    time.sleep(max(0.0, link["ttl_expire"] - time.time()) + 3)

    response = call("GET", f"/{link['short_id']}")

    assert response.status_code == 410, response.text
    assert response.json()["error"] == "LINK_EXPIRED"
