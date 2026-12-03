"""The device list in PostgreSQL. Runs only when TEST_DATABASE_URL points to a test database,
for example the database of the Compose stack:

    TEST_DATABASE_URL=postgresql://registry:<password>@<db-host>:5432/registry pytest -q
"""

import os
from datetime import UTC, datetime

import pytest

URL = os.environ.get("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL not set")


def fixed_clock() -> datetime:
    return datetime(2026, 11, 30, 14, 0, tzinfo=UTC)


@pytest.fixture
def registry():
    from app.db_registry import PgRegistry

    reg = PgRegistry(URL, clock=fixed_clock)
    reg.clear()
    yield reg
    reg.clear()


def test_register_heartbeat_and_list(registry):
    registry.register("scanner-007", "pune", "site-team-a")
    registry.heartbeat("scanner-007")
    [device] = registry.all()
    assert (device.device_id, device.city, device.last_seen) == (
        "scanner-007",
        "pune",
        fixed_clock(),
    )


def test_the_list_survives_a_new_connection(registry):
    from app.db_registry import PgRegistry

    registry.register("scanner-101", "mumbai", "site-team-b")
    assert [d.device_id for d in PgRegistry(URL).all()] == ["scanner-101"]


def test_duplicate_and_unknown_devices_are_refused(registry):
    from app.registry import DeviceExists, DeviceUnknown

    registry.register("scanner-007", "pune", "site-team-a")
    with pytest.raises(DeviceExists):
        registry.register("scanner-007", "pune", "site-team-a")
    with pytest.raises(DeviceUnknown):
        registry.heartbeat("scanner-999")
