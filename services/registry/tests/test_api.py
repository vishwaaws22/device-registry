import importlib

import pytest
from fastapi.testclient import TestClient

CSV = """device_number,device_name,ip_address,health_status
D-001,scanner-test-01,10.20.1.11,healthy
D-002,scanner-test-02,10.20.1.12,offline
"""


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = tmp_path / "devices.csv"
    path.write_text(CSV, encoding="utf-8")
    monkeypatch.setenv("DEVICES_CSV", str(path))
    import app.main

    importlib.reload(app.main)
    return TestClient(app.main.app)


def test_health_counts_devices(client):
    assert client.get("/health").json() == {"status": "ok", "source": "csv", "devices": 2}


def test_list_devices(client):
    devices = client.get("/api/devices").json()
    assert [d["device_number"] for d in devices] == ["D-001", "D-002"]


def test_get_device_and_404(client):
    assert client.get("/api/devices/D-002").json()["health_status"] == "offline"
    assert client.get("/api/devices/D-999").status_code == 404


def test_ui_is_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "Device registry" in r.text
