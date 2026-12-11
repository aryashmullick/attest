from attest.scorecard import build, load_controls, load_frameworks

CONTROLS = [{"id": "CC-A", "name": "A", "checks": ["X-1"]}, {"id": "CC-B", "name": "B", "checks": ["X-2"]}]
FRAMEWORK = {
    "framework": {"id": "fw", "name": "Test FW", "source": "x", "total_requirements": 50},
    "requirements": [
        {"id": "R-1", "text": "one", "controls": ["CC-A"]},
        {"id": "R-2", "text": "two", "controls": ["CC-A", "CC-B"]},
        {"id": "R-3", "text": "three", "controls": ["CC-B"]},
    ],
}


def test_build_counts_requirements_and_reports_coverage():
    checks = [{"id": "X-1", "status": "pass"}, {"id": "X-2", "status": "error"}]
    card = build(checks, CONTROLS, [FRAMEWORK])
    assert card["controls"] == {"CC-A": "pass", "CC-B": "error"}
    fw = card["frameworks"][0]
    assert fw["requirements"] == {"R-1": "pass", "R-2": "error", "R-3": "error"}
    assert fw["counts"] == {"pass": 1, "error": 2}
    assert (fw["assessed"], fw["total_requirements"]) == (3, 50)


def test_real_data_files_load():
    assert len(load_controls()) == 9
    assert {f["framework"]["id"] for f in load_frameworks()} == {"nist_csf_2", "csa_ce_2025"}


def test_stray_port_does_not_fail_the_firewall_requirement():
    # Regression for the CC-06 split: firewall on, one unexpected port open.
    # The firewall requirement must pass; the exposure requirements must fail.
    from attest.registry import REGISTRY
    checks = [{"id": e["id"], "status": "pass"} for e in REGISTRY]
    for c in checks:
        if c["id"] == "NET-02":
            c["status"] = "fail"
    card = build(checks)
    assert card["controls"]["CC-06"] == "pass" and card["controls"]["CC-09"] == "fail"
    csa = next(f for f in card["frameworks"] if f["id"] == "csa_ce_2025")["requirements"]
    assert csa["A.4.4 (e)"] == "pass"
    assert csa["A.6.4 (c)"] == "fail"
