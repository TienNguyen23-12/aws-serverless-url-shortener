"""Print DynamoDB data events from downloaded CloudTrail log files (*.json.gz).

    py scripts/show_audit_log.py <folder> [short_id]
"""

import gzip
import json
import sys
from pathlib import Path


def main(folder: str, short_id: str = "") -> int:
    records = []
    for path in Path(folder).rglob("*.json.gz"):
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            records += json.load(handle).get("Records", [])  # digest files have no Records

    shown = 0
    for record in sorted(records, key=lambda r: r.get("eventTime", "")):
        parameters = json.dumps(record.get("requestParameters") or {})
        if record.get("eventName") not in ("PutItem", "UpdateItem") or short_id not in parameters:
            continue
        # A Lambda's role session is named after the function.
        caller = (record.get("userIdentity") or {}).get("arn", "").rsplit("/", 1)[-1]
        print(record.get("eventTime"), record.get("eventName"), caller, record.get("errorCode", "OK"))
        print("   ", parameters)
        shown += 1

    print(f"{shown} event(s)")
    return 0 if shown else 1


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:3]))
