"""Locust load test for the URL shortener (T4.1): 100 users for 10 minutes.

Traffic mix: redirect 85 %, create 10 %, stats 5 %. Redirects are not followed, so
only API Gateway + Lambda + DynamoDB are measured and the target site gets no load.

Run from the repository root (PowerShell), with <ApiEndpoint> from the stack outputs:

    pip install -r tests/load/requirements.txt

    # 1-minute check first
    locust -f tests/load/locustfile.py --headless -u 10 -r 5 -t 1m --host <ApiEndpoint>

    # the real run
    locust -f tests/load/locustfile.py --headless -u 100 -r 10 -t 10m --host <ApiEndpoint> --csv docs/evidence/week4/locust --html docs/evidence/week4/locust-report.html

Locust exits with code 1 when any request failed; the reports are still written.
"""

import random
from collections import Counter

from locust import HttpUser, between, events, task

TARGET_URL = "https://aws.amazon.com/dynamodb/"
# Long enough to outlive the run; DynamoDB TTL removes the test links afterwards.
TTL_SECONDS = 3600
POOL_SIZE = 30
TIMEOUT = 15

# Short ids shared by all users of this process.
pool: list[str] = []
# Unexpected answers by status code; 0 means no answer (timeout or connection error).
unexpected: Counter = Counter()


class ShortenerUser(HttpUser):
    # About 50 requests per second with 100 users.
    wait_time = between(1, 3)

    def on_start(self):
        # The first users fill the pool that redirects and stats read from.
        if len(pool) < POOL_SIZE:
            self.create_link("POST /links (seed)")

    def create_link(self, name: str):
        with self.client.post(
            "/links",
            json={"long_url": TARGET_URL, "ttl_seconds": TTL_SECONDS},
            name=name,
            timeout=TIMEOUT,
            catch_response=True,
        ) as response:
            if not self.expect(response, 201):
                return
            try:
                short_id = response.json()["short_id"]
            except (ValueError, KeyError):
                response.failure("201 without short_id")
                return
            if len(pool) < POOL_SIZE:
                pool.append(short_id)

    def get(self, path: str, name: str, expected: int):
        with self.client.get(
            path, name=name, allow_redirects=False, timeout=TIMEOUT, catch_response=True
        ) as response:
            self.expect(response, expected)

    @staticmethod
    def expect(response, status: int) -> bool:
        """Only the expected status is a success; failures are grouped by status code."""
        if response.status_code == status:
            response.success()
            return True
        unexpected[response.status_code] += 1
        response.failure(f"HTTP {response.status_code}")
        return False

    @task(85)
    def redirect(self):
        if not pool:
            self.create_link("POST /links (seed)")
            return
        self.get(f"/{random.choice(pool)}", "GET /{short_id}", 301)

    @task(10)
    def create(self):
        self.create_link("POST /links")

    @task(5)
    def stats(self):
        if pool:
            self.get(f"/{random.choice(pool)}/stats", "GET /{short_id}/stats", 200)


@events.test_stop.add_listener
def print_unexpected(environment, **kwargs):
    # 429 and 5xx usually mean throttling or overload. The exact number of Lambda
    # throttles is the CloudWatch metric AWS/Lambda Throttles, not this count.
    total = environment.stats.total.num_requests
    print(f"\nRequests: {total} | unexpected answers: {sum(unexpected.values())}")
    for status, count in sorted(unexpected.items()):
        print(f"  HTTP {status}: {count}")
