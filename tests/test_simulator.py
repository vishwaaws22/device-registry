import random
from datetime import UTC, datetime

from simulator.scanner_sim import build_scan, object_key

WHEN = datetime(2026, 11, 24, 9, 5, 7, tzinfo=UTC)


def test_object_key_starts_with_city_and_device():
    assert object_key("pune", "scanner-007", WHEN, "scan", 2) == (
        "pune/scanner-007/2026-11-24/scan-090507-02.json"
    )
    assert object_key("pune", "scanner-007", WHEN, "log").endswith("/log-090507.log")


def test_scan_names_its_device_and_city():
    scan = build_scan("scanner-007", "pune", WHEN, random.Random(1))
    assert scan["device_id"] == "scanner-007"
    assert scan["city"] == "pune"
    assert scan["items_flagged"] <= scan["items_scanned"]


def _args(tmp_path, **extra):
    import argparse

    values = dict(
        server="http://registry",
        device_id="scanner-007",
        city="pune",
        owner="site-team-a",
        scans=2,
        interval=0,
        outbox=str(tmp_path),
        seed=1,
        bucket=None,
    )
    values.update(extra)
    return argparse.Namespace(**values)


def test_run_uploads_every_file_under_its_key(tmp_path, monkeypatch):
    from simulator import scanner_sim

    monkeypatch.setattr(scanner_sim, "post", lambda url, body=None: (201, {}))
    sent = {}
    code = scanner_sim.run(_args(tmp_path), put=lambda key, body, ctype: sent.update({key: ctype}))
    assert code == 0
    assert len(sent) == 3  # two scans and the log
    assert all(k.startswith("pune/scanner-007/") for k in sent)
    assert sorted(set(sent.values())) == ["application/json", "text/plain"]
    log = next(p for p in tmp_path.rglob("log-*.log")).read_text()
    assert "uploaded" in log


def test_refused_upload_is_logged_and_sets_exit_code(tmp_path, monkeypatch):
    from simulator import scanner_sim

    class Refused(Exception):
        response = {"Error": {"Code": "AccessDenied"}}

    def put(key, body, ctype):
        raise Refused()

    monkeypatch.setattr(scanner_sim, "post", lambda url, body=None: (201, {}))
    assert scanner_sim.run(_args(tmp_path), put=put) == 2
    log = next(p for p in tmp_path.rglob("log-*.log")).read_text()
    assert "ERROR" in log and "upload refused: AccessDenied" in log


def test_server_none_uploads_without_registering(tmp_path, monkeypatch):
    from simulator import scanner_sim

    def no_post(url, body=None):
        raise AssertionError("no central server call expected")

    monkeypatch.setattr(scanner_sim, "post", no_post)
    sent = []
    args = _args(tmp_path, server="none")
    assert scanner_sim.run(args, put=lambda key, body, ctype: sent.append(key)) == 0
    assert len(sent) == 3
