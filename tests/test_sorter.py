import json

from sorter.sorter import decide, sort_folder

CITIES = ("pune", "mumbai", "delhi")
KEY = "pune/scanner-007/2026-11-27/scan-090507-01.json"


def scan(city="pune", device="scanner-007") -> bytes:
    return json.dumps({"device_id": device, "city": city, "items_scanned": 10}).encode()


def test_good_scan_is_accepted_under_the_same_key():
    decision = decide(KEY, scan(), CITIES)
    assert decision.accepted and decision.destination == KEY


def test_log_is_accepted():
    assert decide("delhi/scanner-010/2026-11-27/log-090507.log", b"x\n", CITIES).accepted


def test_unknown_city_goes_to_quarantine():
    key = "paris/scanner-007/2026-11-27/scan-090507.json"
    decision = decide(key, scan(city="paris"), CITIES)
    assert not decision.accepted
    assert decision.destination == f"quarantine/unknown-city/{key}"


def test_content_must_match_the_key():
    assert decide(KEY, scan(city="mumbai"), CITIES).reason == "city-or-device-mismatch"
    assert decide(KEY, scan(device="scanner-999"), CITIES).reason == "city-or-device-mismatch"


def test_bad_keys_and_bad_json_are_rejected():
    assert decide("pune/../etc/passwd", b"", CITIES).reason == "bad-key"
    assert decide("pune/scanner-007/2026-11-27/scan-090507.log", b"", CITIES).reason == "bad-key"
    assert decide(KEY, b"not json", CITIES).reason == "bad-json"
    assert decide(KEY, b"[1]", CITIES).reason == "bad-json"


def test_sort_folder_moves_files(tmp_path):
    landing, secure = tmp_path / "landing", tmp_path / "secure"
    good = landing / KEY
    good.parent.mkdir(parents=True)
    good.write_bytes(scan())
    bad = landing / "paris/scanner-007/2026-11-27/scan-090507.json"
    bad.parent.mkdir(parents=True)
    bad.write_bytes(scan(city="paris"))

    decisions = sort_folder(landing, secure, CITIES)

    assert [d.accepted for d in decisions] == [False, True]
    assert (secure / KEY).exists() and not good.exists()
    assert (
        landing / "quarantine/unknown-city/paris/scanner-007/2026-11-27/scan-090507.json"
    ).exists()
    assert sort_folder(landing, secure, CITIES) == []  # quarantine is never sorted again
