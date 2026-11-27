"""Lambda sorter: moves each new upload from the landing bucket to the secure bucket, by city.

The landing bucket is treated as exposed: anything a device writes there is checked before it is
trusted. An upload is accepted when:
- its key has the shape <city>/<device-id>/<date>/<kind>-<time>.<ext>,
- the city is allowed, and
- for a scan, the JSON inside names the same city and device.
Accepted objects go to the same key in the secure bucket. Anything else goes to
quarantine/<reason>/<key> in the landing bucket, where nobody but the trainer reads it.

Two ways to run the same rules:
- AWS (Day 7): `handler(event, context)` is the Lambda entry point for an S3 ObjectCreated event.
  Settings come from the environment: SECURE_BUCKET, ALLOWED_CITIES.
- Laptop (prototype): `python -m sorter.sorter --landing <dir> --secure <dir>` sorts the files
  in a landing folder into a secure folder.
"""

import argparse
import json
import os
import re
import urllib.parse
from dataclasses import dataclass
from pathlib import Path

QUARANTINE = "quarantine/"
_KEY = re.compile(
    r"^(?P<city>[a-z]+)/(?P<device>[a-z0-9][a-z0-9-]{2,39})/(?P<date>\d{4}-\d{2}-\d{2})/"
    r"(?P<kind>scan|log)-\d{6}(-\d{2})?\.(?P<ext>json|log)$"
)
MAX_BYTES = 1_000_000  # a scan is a few hundred bytes; anything large is not from a scanner


@dataclass(frozen=True)
class Decision:
    accepted: bool
    destination: str  # key in the secure bucket, or the quarantine key in the landing bucket
    reason: str


def allowed_cities() -> tuple[str, ...]:
    cities = os.environ.get("ALLOWED_CITIES", "pune,mumbai,delhi")
    return tuple(c.strip().lower() for c in cities.split(",") if c.strip())


def _reject(key: str, reason: str) -> Decision:
    return Decision(False, f"{QUARANTINE}{reason}/{key}", reason)


def decide(key: str, body: bytes, cities: tuple[str, ...]) -> Decision:
    """Where one upload goes. Pure function: no AWS, easy to test."""
    match = _KEY.match(key)
    if not match:
        return _reject(key, "bad-key")
    if (match["kind"] == "scan") != (match["ext"] == "json"):
        return _reject(key, "bad-key")
    if match["city"] not in cities:
        return _reject(key, "unknown-city")
    if len(body) > MAX_BYTES:
        return _reject(key, "too-large")
    if match["kind"] == "scan":
        try:
            scan = json.loads(body)
        except ValueError:
            return _reject(key, "bad-json")
        if not isinstance(scan, dict):
            return _reject(key, "bad-json")
        if scan.get("city") != match["city"] or scan.get("device_id") != match["device"]:
            return _reject(key, "city-or-device-mismatch")
    return Decision(True, key, "ok")


# ---- AWS Lambda ---------------------------------------------------------------------------------


def handler(event: dict, context: object) -> dict:
    """Entry point for an S3 ObjectCreated event (Day 7). boto3 is part of the Lambda runtime."""
    import boto3  # imported here so the laptop prototype and the tests do not need it

    s3 = boto3.client("s3")
    secure_bucket = os.environ["SECURE_BUCKET"]
    cities = allowed_cities()
    results = []
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        if key.startswith(QUARANTINE):
            continue  # never sort our own quarantine copies again
        body = s3.get_object(Bucket=bucket, Key=key)["Body"].read(MAX_BYTES + 1)
        decision = decide(key, body, cities)
        target = secure_bucket if decision.accepted else bucket
        # both buckets have default encryption, so the copy is encrypted without extra settings
        s3.copy_object(
            Bucket=target, Key=decision.destination, CopySource={"Bucket": bucket, "Key": key}
        )
        s3.delete_object(Bucket=bucket, Key=key)
        line = {"key": key, "accepted": decision.accepted, "reason": decision.reason}
        print(json.dumps(line))  # one JSON line per object: easy to search in CloudWatch Logs
        results.append(line)
    return {"sorted": results}


# ---- Laptop prototype ---------------------------------------------------------------------------


def sort_folder(landing: Path, secure: Path, cities: tuple[str, ...]) -> list[Decision]:
    """Same rules on two folders: each file under landing/ is moved to secure/ or quarantine."""
    decisions = []
    files = sorted(p for p in landing.rglob("*") if p.is_file())
    for path in files:
        key = path.relative_to(landing).as_posix()
        if key.startswith(QUARANTINE):
            continue
        decision = decide(key, path.read_bytes(), cities)
        root = secure if decision.accepted else landing
        target = root / decision.destination
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(path, target)
        decisions.append(decision)
        print(f"{'ACCEPT' if decision.accepted else 'REJECT'} {decision.reason:<24} {key}")
    return decisions


def main() -> int:
    parser = argparse.ArgumentParser(description="Sort a landing folder into a secure folder")
    parser.add_argument("--landing", required=True)
    parser.add_argument("--secure", required=True)
    args = parser.parse_args()
    decisions = sort_folder(Path(args.landing), Path(args.secure), allowed_cities())
    accepted = sum(d.accepted for d in decisions)
    print(f"sorted {len(decisions)}: {accepted} accepted, {len(decisions) - accepted} quarantined")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
