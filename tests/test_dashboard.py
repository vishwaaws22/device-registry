import json

from fastapi.testclient import TestClient

import dashboard.main as dash

DEVICES = [
    {
        "device_id": "scanner-007",
        "city": "pune",
        "owner": "site-team-a",
        "status": "online",
        "last_seen": "2026-11-27T09:05:07+00:00",
        "upload_prefix": "pune/scanner-007/",
    },
    {
        "device_id": "scanner-404",
        "city": "pune",
        "owner": "site-team-a",
        "status": "offline",
        "last_seen": None,
        "upload_prefix": "pune/scanner-404/",
    },
]


def make_secure(root):
    key = root / "pune/scanner-007/2026-11-27/scan-090507-01.json"
    key.parent.mkdir(parents=True)
    key.write_text(
        json.dumps(
            {
                "device_id": "scanner-007",
                "city": "pune",
                "scanned_at": "2026-11-27T09:05:07+00:00",
                "items_scanned": 40,
                "items_flagged": 2,
            }
        )
    )
    (key.parent / "log-090509.log").write_text("ok\n")


def test_summary_per_city(tmp_path, monkeypatch):
    make_secure(tmp_path)
    monkeypatch.setenv("SECURE_DIR", str(tmp_path))
    monkeypatch.setattr(dash, "fetch_devices", lambda url: (DEVICES, None))
    pune = dash.summary()["cities"][0]
    assert (pune["city"], pune["devices"], pune["online"]) == ("pune", 2, 1)
    assert (pune["scans"], pune["logs"], pune["items_scanned"], pune["items_flagged"]) == (
        1,
        1,
        40,
        2,
    )


def test_page_escapes_values_and_warns_when_registry_is_down(tmp_path, monkeypatch):
    monkeypatch.setenv("SECURE_DIR", str(tmp_path))
    evil = dict(DEVICES[0], owner="<script>x</script>")
    monkeypatch.setattr(dash, "fetch_devices", lambda url: ([evil], "central server not reachable"))
    body = TestClient(dash.app).get("/").text
    assert "<script>x" not in body and "&lt;script&gt;" in body
    assert "central server not reachable" in body
