import pytest

from attest.mapping import control_status


@pytest.mark.parametrize("statuses, expected", [
    (["pass", "pass", "pass"], "pass"),
    (["pass"], "pass"),
    (["pass", "fail", "pass"], "fail"),
    (["pass", "error", "pass"], "error"),
    (["fail", "error", "pass"], "fail"),
    (["error", "fail"], "fail"),
    (["error", "error"], "error"),
])
def test_rollup_priority(statuses, expected):
    assert control_status(statuses) == expected


def test_no_evidence_is_an_error_not_a_pass():
    assert control_status([]) == "error"


@pytest.mark.parametrize("statuses", [["weird"], ["pass", "Fail"], ["pass", "PASS"]])
def test_unknown_status_is_an_error_not_a_pass(statuses):
    assert control_status(statuses) == "error"


# ---------- control_results / requirement_results ----------

import yaml

from attest.mapping import control_results, requirement_results
from attest.registry import run_all
from attest.snapshot import load_snapshot

with open("data/taxonomy.yaml") as f:
    CONTROLS = yaml.safe_load(f)["controls"]
with open("data/frameworks/nist_csf_2.yaml") as f:
    NIST = yaml.safe_load(f)["requirements"]

TINY_CONTROLS = [
    {"id": "CC-A", "checks": ["X-1", "X-2"]},
    {"id": "CC-B", "checks": ["X-3"]},
]


def results(**statuses):
    return [{"id": k.replace("_", "-"), "status": v} for k, v in statuses.items()]


def test_control_takes_the_rollup_of_its_checks():
    out = control_results(results(X_1="pass", X_2="fail", X_3="pass"), TINY_CONTROLS)
    assert out == {"CC-A": "fail", "CC-B": "pass"}


def test_missing_check_result_counts_as_error_not_a_crash():
    out = control_results(results(X_1="pass", X_3="pass"), TINY_CONTROLS)  # X-2 never ran
    assert out == {"CC-A": "error", "CC-B": "pass"}


def test_malformed_check_result_is_ignored_and_counts_as_missing():
    out = control_results([{"id": "X-1"}, {"id": "X-2", "status": "pass"}, {"id": "X-3", "status": "pass"}], TINY_CONTROLS)
    assert out["CC-A"] == "error"


def test_requirement_takes_the_rollup_of_its_controls():
    reqs = [{"id": "R-1", "controls": ["CC-A", "CC-B"]}, {"id": "R-2", "controls": ["CC-B"]}]
    assert requirement_results({"CC-A": "fail", "CC-B": "pass"}, reqs) == {"R-1": "fail", "R-2": "pass"}


def test_missing_control_counts_as_error():
    reqs = [{"id": "R-1", "controls": ["CC-A", "CC-Z"]}]
    assert requirement_results({"CC-A": "pass"}, reqs) == {"R-1": "error"}


def test_weak_sample_fails_every_nist_requirement():
    controls = control_results(run_all(load_snapshot("samples/weak.json")), CONTROLS)
    assert set(requirement_results(controls, NIST).values()) == {"fail"}


def test_hardened_sample_passes_every_nist_requirement():
    controls = control_results(run_all(load_snapshot("samples/hardened.json")), CONTROLS)
    assert set(requirement_results(controls, NIST).values()) == {"pass"}


def test_one_failing_check_reaches_the_right_requirements_only():
    # weak SSH only: CC-01 fails, which should reach PR.AA-03 and nothing unrelated
    checks = run_all(load_snapshot("samples/hardened.json"))
    for r in checks:
        if r["id"] == "SSH-02":
            r["status"] = "fail"
    reqs = requirement_results(control_results(checks, CONTROLS), NIST)
    assert reqs["PR.AA-03"] == "fail"
    assert reqs["PR.IR-01"] == "pass"
    assert reqs["PR.PS-02"] == "pass"
