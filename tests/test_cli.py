import json

from attest.__main__ import main


def test_scan_weak_prints_table_and_exits_1(capsys):
    assert main(["scan", "samples/weak.json"]) == 1
    out = capsys.readouterr().out
    assert "[FAIL]  SSH-01" in out
    assert "0/16 passed" in out


def test_scan_hardened_exits_0(capsys):
    assert main(["scan", "samples/hardened.json"]) == 0
    assert "16/16 passed" in capsys.readouterr().out


def test_scan_json_is_valid_and_complete(capsys):
    main(["scan", "samples/weak.json", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert data["summary"] == {"fail": 16}
    assert len(data["findings"]) == 16
    assert all("title" in f for f in data["findings"])


def test_missing_file_exits_2_with_a_message(capsys):
    assert main(["scan", "samples/does_not_exist.json"]) == 2
    assert "can't read" in capsys.readouterr().err


def test_scan_prints_both_framework_scorecards_with_coverage(capsys):
    main(["scan", "samples/hardened.json"])
    out = capsys.readouterr().out
    assert "NIST Cybersecurity Framework 2.0: 7/7 met" in out
    assert "covers 7 of 106 requirements" in out
    assert "CSA Cyber Essentials (2025): 7/7 met" in out
    assert "covers 7 of 75 requirements" in out
    assert "[PASS]  CC-06" in out


def test_json_includes_controls_and_frameworks(capsys):
    main(["scan", "samples/weak.json", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert set(data["controls"].values()) == {"fail"}
    assert {fw["id"] for fw in data["frameworks"]} == {"nist_csf_2", "csa_ce_2025"}
