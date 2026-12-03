import importlib

import pytest
from fastapi.testclient import TestClient

CSV = """device_number,device_name,ip_address,health_status
D-001,scanner-test-01,10.20.1.11,healthy
D-002,scanner-test-02,10.20.1.12,offline
"""
NEW = {"device_number": "D-100", "device_name": "scanner-test-100", "ip_address": "10.20.9.100", "health_status": "healthy"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = tmp_path / "devices.csv"
    path.write_text(CSV, encoding="utf-8")
    monkeypatch.setenv("SEED_CSV", str(path))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    import app.main

    importlib.reload(app.main)
    with TestClient(app.main.app) as c:
        yield c


def test_health_uses_memory_store_and_imports_csv(client):
    assert client.get("/health").json() == {"status": "ok", "storage": "memory", "devices": 2}


def test_list_and_get(client):
    assert [d["device_number"] for d in client.get("/api/devices").json()] == ["D-001", "D-002"]
    assert client.get("/api/devices/D-002").json()["health_status"] == "offline"
    assert client.get("/api/devices/D-999").status_code == 404


def test_register_device(client):
    r = client.post("/api/devices", json=NEW)
    assert r.status_code == 201 and r.json() == NEW
    assert client.get("/health").json()["devices"] == 3


def test_duplicate_is_409(client):
    assert client.post("/api/devices", json=NEW).status_code == 201
    assert client.post("/api/devices", json=NEW).status_code == 409


@pytest.mark.parametrize("field,value", [("ip_address", "10.20.300.1"), ("health_status", "broken"), ("device_name", "")])
def test_invalid_is_422(client, field, value):
    assert client.post("/api/devices", json={**NEW, field: value}).status_code == 422


def test_ui_has_the_form(client):
    r = client.get("/")
    assert r.status_code == 200 and "Register a device" in r.text
