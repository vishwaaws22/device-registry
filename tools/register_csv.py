"""Register devices from a CSV file with the central server (Day 7, built with Claude in VS Code).

    python tools/register_csv.py data/devices.csv [--server http://localhost:8000]

The CSV needs the columns device_id, city, owner. Each row becomes one POST /devices. The script
prints one line per row (registered, already registered, rejected) and a summary, and ends with
exit code 1 if any row was rejected, so that a pipeline step fails on bad data.
Standard library only: it runs on any laptop with Python, no virtual environment needed.
"""

import argparse
import csv
import json
import sys
import urllib.error
import urllib.request

COLUMNS = ("device_id", "city", "owner")


def register(server: str, row: dict[str, str]) -> tuple[str, str]:
    body = json.dumps({c: row[c].strip() for c in COLUMNS}).encode()
    req = urllib.request.Request(
        f"{server}/devices", data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return "registered", json.load(resp)["upload_prefix"]
    except urllib.error.HTTPError as err:
        detail = json.load(err).get("detail", "")
        if err.code == 409:
            return "already registered", str(detail)
        return "rejected", f"{err.code} {detail}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv_file")
    ap.add_argument("--server", default="http://localhost:8000")
    a = ap.parse_args(argv)

    with open(a.csv_file, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            print(f"missing columns: {', '.join(missing)}", file=sys.stderr)
            return 2
        rows = list(reader)

    counts: dict[str, int] = {}
    for row in rows:
        try:
            result, info = register(a.server.rstrip("/"), row)
        except urllib.error.URLError as err:
            print(f"cannot reach {a.server}: {err.reason}", file=sys.stderr)
            return 3
        counts[result] = counts.get(result, 0) + 1
        print(f"{row['device_id']:<14} {result:<19} {info}")
    print("summary: " + ", ".join(f"{n} {r}" for r, n in counts.items()))
    return 1 if counts.get("rejected") else 0


if __name__ == "__main__":
    sys.exit(main())
