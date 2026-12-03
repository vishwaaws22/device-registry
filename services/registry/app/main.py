"""Device registry, Phase 1: the devices come from a CSV file. No database yet.

The CSV is read on every request, so a change to the mounted file shows at once.
"""

import csv
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

CSV_PATH = Path(os.environ.get("DEVICES_CSV", "/data/devices.csv"))
STATIC = Path(__file__).parent / "static"
FIELDS = ["device_number", "device_name", "ip_address", "health_status"]

app = FastAPI(title="Device registry", version="1.0.0")


def load_devices() -> list[dict]:
    with CSV_PATH.open(newline="", encoding="utf-8") as f:
        return [{k: (row.get(k) or "").strip() for k in FIELDS} for row in csv.DictReader(f)]


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "source": "csv", "devices": len(load_devices())}


@app.get("/api/devices")
def list_devices() -> list[dict]:
    return load_devices()


@app.get("/api/devices/{device_number}")
def get_device(device_number: str) -> dict:
    for device in load_devices():
        if device["device_number"] == device_number:
            return device
    raise HTTPException(status_code=404, detail=f"device {device_number} not found")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")
