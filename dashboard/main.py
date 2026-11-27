"""Dashboard: device status from the central server and scan data per city from the secure bucket.

Read-only by design: it calls GET /devices on the registry and only lists and reads the secure
bucket. It never sees the landing bucket. Settings come from the environment:

    REGISTRY_URL   address of the central server (default http://127.0.0.1:8000)
    SECURE_DIR     laptop prototype: folder that stands in for the secure bucket
    SECURE_BUCKET  AWS (Day 7): name of the secure bucket; the VM role gives read-only access

    uvicorn dashboard.main:app --port 8080
"""

import html
import json
import os
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(title="Scanner Dashboard")


class LocalSecure:
    """A folder with the same layout as the secure bucket: <city>/<device>/<date>/<file>."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.name = f"folder {root.name}"

    def keys(self) -> list[str]:
        if not self.root.exists():
            return []
        return sorted(
            p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()
        )

    def read(self, key: str) -> bytes:
        return (self.root / key).read_bytes()


class S3Secure:
    def __init__(self, bucket: str) -> None:
        import boto3

        self.s3 = boto3.client("s3")
        self.bucket = bucket
        self.name = f"s3://{bucket}"

    def keys(self) -> list[str]:
        pages = self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.bucket)
        return sorted(o["Key"] for page in pages for o in page.get("Contents", []))

    def read(self, key: str) -> bytes:
        return self.s3.get_object(Bucket=self.bucket, Key=key)["Body"].read()


def secure_store() -> LocalSecure | S3Secure:
    if os.environ.get("SECURE_BUCKET"):
        return S3Secure(os.environ["SECURE_BUCKET"])
    return LocalSecure(Path(os.environ.get("SECURE_DIR", "secure")))


@dataclass
class City:
    name: str
    devices: list[dict] = field(default_factory=list)
    scans: list[dict] = field(default_factory=list)
    logs: int = 0

    @property
    def online(self) -> int:
        return sum(d["status"] == "online" for d in self.devices)

    @property
    def items_scanned(self) -> int:
        return sum(s.get("items_scanned", 0) for s in self.scans)

    @property
    def items_flagged(self) -> int:
        return sum(s.get("items_flagged", 0) for s in self.scans)


def fetch_devices(registry_url: str) -> tuple[list[dict], str | None]:
    try:
        with urllib.request.urlopen(f"{registry_url}/devices", timeout=5) as response:
            return json.loads(response.read()), None
    except OSError as err:  # registry down: show the scan data anyway, with a warning
        return [], f"central server not reachable: {err}"


def summary() -> dict:
    registry_url = os.environ.get("REGISTRY_URL", "http://127.0.0.1:8000")
    devices, error = fetch_devices(registry_url)
    store = secure_store()
    cities: dict[str, City] = {}
    for device in devices:
        cities.setdefault(device["city"], City(device["city"])).devices.append(device)
    for key in store.keys():
        city = cities.setdefault(key.split("/")[0], City(key.split("/")[0]))
        if key.endswith(".json"):
            scan = json.loads(store.read(key))
            scan["key"] = key
            city.scans.append(scan)
        else:
            city.logs += 1
    return {
        "registry": registry_url,
        "registry_error": error,
        "secure": store.name,
        "devices": devices,
        "cities": [
            {
                "city": c.name,
                "devices": len(c.devices),
                "online": c.online,
                "scans": len(c.scans),
                "logs": c.logs,
                "items_scanned": c.items_scanned,
                "items_flagged": c.items_flagged,
                "latest": sorted(c.scans, key=lambda s: s["scanned_at"], reverse=True)[:3],
            }
            for c in sorted(cities.values(), key=lambda c: c.name)
        ],
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/summary")
def api_summary() -> dict:
    return summary()


def _e(value: object) -> str:
    return html.escape(str(value)) if value is not None else "&ndash;"


def render(data: dict) -> str:
    rows = (
        "".join(
            f"<tr><td><code>{_e(d['device_id'])}</code></td><td>{_e(d['city'])}</td>"
            f"<td>{_e(d['owner'])}</td>"
            f"<td><span class='badge {_e(d['status'])}'>{_e(d['status'])}</span></td>"
            f"<td>{_e((d.get('last_seen') or '')[:19].replace('T', ' ')) or '&ndash;'}</td>"
            f"<td><code>{_e(d['upload_prefix'])}</code></td></tr>"
            for d in data["devices"]
        )
        or "<tr><td colspan='6' class='muted'>No devices registered.</td></tr>"
    )
    cards = (
        "".join(
            f"<section class='card'><h3>{_e(c['city']).title()}</h3>"
            f"<div class='stats'><div><b>{c['online']}/{c['devices']}</b><span>online</span></div>"
            f"<div><b>{c['scans']}</b><span>scans</span></div>"
            f"<div><b>{c['items_scanned']}</b><span>items scanned</span></div>"
            f"<div><b class='{'warn' if c['items_flagged'] else ''}'>{c['items_flagged']}</b>"
            f"<span>items flagged</span></div></div>"
            + "".join(
                f"<p class='scan'><code>{_e(s['key'])}</code> {_e(s['items_scanned'])} items, "
                f"{_e(s['items_flagged'])} flagged</p>"
                for s in c["latest"]
            )
            + "</section>"
            for c in data["cities"]
        )
        or "<p class='muted'>No scan data in the secure bucket yet.</p>"
    )
    warning = f"<p class='alert'>{_e(data['registry_error'])}</p>" if data["registry_error"] else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="10"><title>Scanner Dashboard</title><style>
body{{font-family:system-ui,Segoe UI,sans-serif;margin:0;background:#f4f6f8;color:#1d2733}}
header{{background:#16324f;color:#fff;padding:18px 32px}} header h1{{margin:0;font-size:22px}}
header p{{margin:4px 0 0;opacity:.8;font-size:13px}} main{{padding:24px 32px}}
h2{{font-size:16px;margin:24px 0 10px}} table{{border-collapse:collapse;width:100%;background:#fff}}
th,td{{text-align:left;padding:8px 12px;border-bottom:1px solid #e3e7eb;font-size:14px}}
th{{background:#eef1f4;font-weight:600}} code{{font-size:12px}}
.badge{{padding:2px 10px;border-radius:10px;font-size:12px;font-weight:600}}
.online{{background:#d8f3e3;color:#11683a}} .offline{{background:#fde0de;color:#a3241b}}
.registered{{background:#e6e9ee;color:#4a5563}}
.cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px}}
.card{{background:#fff;padding:16px;border-radius:8px;border:1px solid #e3e7eb}}
.card h3{{margin:0 0 12px}} .stats{{display:flex;gap:18px;margin-bottom:10px}}
.stats b{{display:block;font-size:22px}} .stats span{{font-size:12px;color:#5b6775}}
.warn{{color:#b5530b}} .scan{{margin:4px 0;font-size:13px;color:#3a4654}}
.muted{{color:#6b7684}} .alert{{background:#fff3cd;padding:10px;border-radius:6px}}
</style></head><body><header><h1>Scanner Device Platform</h1>
<p>Devices from {_e(data["registry"])} &middot; scan data from {_e(data["secure"])} (read-only)</p>
</header><main>{warning}<h2>Devices</h2><table><tr><th>Device</th><th>City</th><th>Owner</th>
<th>Status</th><th>Last heartbeat (UTC)</th><th>Upload prefix</th></tr>{rows}</table>
<h2>Scan data per city</h2><div class="cards">{cards}</div></main></body></html>"""


@app.get("/", response_class=HTMLResponse)
def page() -> str:
    return render(summary())
