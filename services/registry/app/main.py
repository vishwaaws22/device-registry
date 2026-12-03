"""Device registry, Phase 2: devices in PostgreSQL, registered through the API or the UI form.

DATABASE_URL set   -> PostgreSQL (the Compose stack)
DATABASE_URL unset -> a memory store (the tests)
On start the table is created; when it is empty, the CSV in SEED_CSV is imported once.
"""

import csv
import ipaddress
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.store import COLUMNS, DuplicateDevice, make_store

STATIC = Path(__file__).parent / "static"
log = logging.getLogger("uvicorn.error")


class Device(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    device_number: str = Field(min_length=1, max_length=20)
    device_name: str = Field(min_length=1, max_length=60)
    ip_address: str
    health_status: Literal["healthy", "degraded", "offline"]

    @field_validator("ip_address")
    @classmethod
    def valid_ipv4(cls, value: str) -> str:
        return str(ipaddress.IPv4Address(value))


def import_csv_once(store, csv_path: Path) -> None:
    if store.count() > 0:
        log.info("devices table has %d rows; CSV not imported", store.count())
        return
    if not csv_path.is_file():
        log.info("no seed file at %s; starting empty", csv_path)
        return
    with csv_path.open(newline="", encoding="utf-8") as f:
        rows = [Device(**{c: row.get(c, "") for c in COLUMNS}).model_dump() for row in csv.DictReader(f)]
    for row in rows:
        store.add(row)
    log.info("imported %d devices from %s", len(rows), csv_path)


@asynccontextmanager
async def lifespan(app: FastAPI):
    store = make_store(os.environ.get("DATABASE_URL"))
    store.setup()
    import_csv_once(store, Path(os.environ.get("SEED_CSV", "/data/devices.csv")))
    app.state.store = store
    yield


app = FastAPI(title="Device registry", version="2.0.0", lifespan=lifespan)


@app.get("/health")
def health(request: Request) -> dict:
    store = request.app.state.store
    return {"status": "ok", "storage": store.kind, "devices": store.count()}


@app.get("/api/devices")
def list_devices(request: Request) -> list[dict]:
    return request.app.state.store.list()


@app.get("/api/devices/{device_number}")
def get_device(device_number: str, request: Request) -> dict:
    device = request.app.state.store.get(device_number)
    if device is None:
        raise HTTPException(status_code=404, detail=f"device {device_number} not found")
    return device


@app.post("/api/devices", status_code=201)
def register_device(device: Device, request: Request) -> dict:
    try:
        request.app.state.store.add(device.model_dump())
    except DuplicateDevice:
        raise HTTPException(status_code=409, detail=f"device {device.device_number} already exists") from None
    log.info("registered %s (%s)", device.device_number, device.device_name)
    return device.model_dump()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")
