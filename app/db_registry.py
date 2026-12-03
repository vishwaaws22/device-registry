"""The device list in PostgreSQL (Day 7 locally with Docker Compose; RDS later).

Used when DATABASE_URL is set, for example
    postgresql://registry:<password>@db:5432/registry
Same methods as Registry, so the API does not change. The table is created when the server starts.
"""

from collections.abc import Callable
from datetime import UTC, datetime

import psycopg

from app.registry import Device, DeviceExists, DeviceUnknown

SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
    device_id     TEXT PRIMARY KEY,
    city          TEXT NOT NULL,
    owner         TEXT NOT NULL,
    registered_at TIMESTAMPTZ NOT NULL,
    last_seen     TIMESTAMPTZ
)
"""
COLUMNS = "device_id, city, owner, registered_at, last_seen"


class PgRegistry:
    def __init__(
        self,
        database_url: str,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.database_url = database_url
        self.clock = clock
        with self._connect() as conn:
            conn.execute(SCHEMA)

    def _connect(self) -> psycopg.Connection:
        # One short connection per request: simple and safe for a lab; a pool comes later.
        return psycopg.connect(self.database_url, connect_timeout=5)

    def register(self, device_id: str, city: str, owner: str) -> Device:
        device = Device(device_id, city, owner, registered_at=self.clock())
        try:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO devices (device_id, city, owner, registered_at)"
                    " VALUES (%s, %s, %s, %s)",
                    (device_id, city, owner, device.registered_at),
                )
        except psycopg.errors.UniqueViolation as err:
            raise DeviceExists(device_id) from err
        return device

    def heartbeat(self, device_id: str) -> Device:
        with self._connect() as conn:
            row = conn.execute(
                f"UPDATE devices SET last_seen = %s WHERE device_id = %s RETURNING {COLUMNS}",
                (self.clock(), device_id),
            ).fetchone()
        if row is None:
            raise DeviceUnknown(device_id)
        return Device(*row)

    def all(self) -> list[Device]:
        with self._connect() as conn:
            rows = conn.execute(f"SELECT {COLUMNS} FROM devices ORDER BY device_id").fetchall()
        return [Device(*row) for row in rows]

    def clear(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM devices")
