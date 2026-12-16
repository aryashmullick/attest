"""The benchmark's case file stays consistent: every case points at a real log, a real incident and a
real host, and its answer key only uses checks that actually FAIL on that host."""
import os

import pytest
import yaml

from attest.logs.incidents import group_incidents
from attest.logs.parse import parse_file
from attest.logs.rules import classify_all
from attest.registry import run_all
from attest.snapshot import load_snapshot

with open("data/agent_cases/cases.yaml", encoding="utf-8") as f:
    CASES = yaml.safe_load(f)["cases"]


def test_ids_are_unique():
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case_is_consistent(case):
    assert os.path.exists(case["log"]) and os.path.exists(case["host"])
    incidents = {i["id"]: i for i in classify_all(group_incidents(parse_file(case["log"])))}
    assert case["incident"] in incidents
    failed = {r["id"] for r in run_all(load_snapshot(case["host"])) if r["status"] == "fail"}
    assert set(case["expect_findings"]) <= failed, "expected a check that passes on this host"


def test_every_incident_type_except_background_is_covered():
    types = set()
    for c in CASES:
        incidents = {i["id"]: i for i in classify_all(group_incidents(parse_file(c["log"])))}
        types.add(incidents[c["incident"]]["type"])
    assert {"brute_force", "password_spraying", "suspected_compromise", "user_enumeration"} <= types
