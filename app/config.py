"""Settings read from environment variables (never hard-code secrets)."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_env: str
    heartbeat_timeout_seconds: int
    allowed_cities: tuple[str, ...]
    data_dir: str  # empty: the device list is kept in memory only
    database_url: str = ""  # set: the device list is kept in PostgreSQL (wins over data_dir)


def get_settings() -> Settings:
    cities = os.environ.get("ALLOWED_CITIES", "pune,mumbai,delhi")
    return Settings(
        app_env=os.environ.get("APP_ENV", "local"),
        heartbeat_timeout_seconds=int(os.environ.get("HEARTBEAT_TIMEOUT_SECONDS", "120")),
        allowed_cities=tuple(c.strip().lower() for c in cities.split(",") if c.strip()),
        data_dir=os.environ.get("DATA_DIR", "").strip(),
        database_url=os.environ.get("DATABASE_URL", "").strip(),
    )
