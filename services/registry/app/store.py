"""Where the devices are kept: PostgreSQL in the stack, memory in the tests."""

import psycopg
from psycopg.rows import dict_row

COLUMNS = ("device_number", "device_name", "ip_address", "health_status")


class DuplicateDevice(Exception):
    """The device number is already registered."""


class MemoryStore:
    kind = "memory"

    def __init__(self) -> None:
        self._devices: dict[str, dict] = {}

    def setup(self) -> None:
        pass

    def count(self) -> int:
        return len(self._devices)

    def list(self) -> list[dict]:
        return [self._devices[n] for n in sorted(self._devices)]

    def get(self, device_number: str) -> dict | None:
        return self._devices.get(device_number)

    def add(self, device: dict) -> None:
        if device["device_number"] in self._devices:
            raise DuplicateDevice(device["device_number"])
        self._devices[device["device_number"]] = dict(device)


class PostgresStore:
    kind = "postgresql"
    SCHEMA = """
        CREATE TABLE IF NOT EXISTS devices (
            device_number TEXT PRIMARY KEY,
            device_name   TEXT NOT NULL,
            ip_address    TEXT NOT NULL,
            health_status TEXT NOT NULL CHECK (health_status IN ('healthy', 'degraded', 'offline')),
            registered_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )"""
    SELECT = "SELECT device_number, device_name, ip_address, health_status FROM devices"

    def __init__(self, url: str) -> None:
        self.url = url

    def _connect(self) -> psycopg.Connection:
        return psycopg.connect(self.url, connect_timeout=5, row_factory=dict_row)

    def setup(self) -> None:
        with self._connect() as conn:
            conn.execute(self.SCHEMA)

    def count(self) -> int:
        with self._connect() as conn:
            return conn.execute("SELECT count(*) AS n FROM devices").fetchone()["n"]

    def list(self) -> list[dict]:
        with self._connect() as conn:
            return conn.execute(self.SELECT + " ORDER BY device_number").fetchall()

    def get(self, device_number: str) -> dict | None:
        with self._connect() as conn:
            return conn.execute(self.SELECT + " WHERE device_number = %s", (device_number,)).fetchone()

    def add(self, device: dict) -> None:
        try:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO devices (device_number, device_name, ip_address, health_status) "
                    "VALUES (%s, %s, %s, %s)",
                    tuple(device[c] for c in COLUMNS),
                )
        except psycopg.errors.UniqueViolation as err:
            raise DuplicateDevice(device["device_number"]) from err


def make_store(database_url: str | None):
    return PostgresStore(database_url) if database_url else MemoryStore()
