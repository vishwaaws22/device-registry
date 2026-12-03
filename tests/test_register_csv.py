"""CSV registration script (tools/register_csv.py), with the HTTP call replaced."""

from tools import register_csv


def test_every_row_is_sent_and_a_rejection_fails_the_run(tmp_path, monkeypatch, capsys):
    csv_file = tmp_path / "devices.csv"
    csv_file.write_text(
        "device_id,city,owner\nscanner-101,pune,a\nscanner-401,chennai,d\n", encoding="utf-8"
    )
    sent = []

    def fake_register(server, row):
        sent.append(row["device_id"])
        if row["city"] == "chennai":
            return "rejected", "422 city not allowed"
        return "registered", "landing/pune/scanner-101/"

    monkeypatch.setattr(register_csv, "register", fake_register)
    assert register_csv.main([str(csv_file)]) == 1
    assert sent == ["scanner-101", "scanner-401"]
    assert "summary: 1 registered, 1 rejected" in capsys.readouterr().out


def test_missing_column_stops_before_any_call(tmp_path, monkeypatch):
    csv_file = tmp_path / "bad.csv"
    csv_file.write_text("device_id,city\nscanner-101,pune\n", encoding="utf-8")
    monkeypatch.setattr(register_csv, "register", lambda *a: (_ for _ in ()).throw(AssertionError))
    assert register_csv.main([str(csv_file)]) == 2
