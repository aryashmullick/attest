"""Every result explains itself: evidence (what was seen) and reason (why that status)."""
import json

import pytest

from attest.registry import REGISTRY, run_all
from attest.snapshot import load_snapshot

SNAPSHOTS = {
    "weak": load_snapshot("samples/weak.json"),
    "hardened": load_snapshot("samples/hardened.json"),
    "empty": {},
}


@pytest.mark.parametrize("name", SNAPSHOTS)
def test_every_result_has_evidence_and_a_reason(name):
    for r in run_all(SNAPSHOTS[name]):
        assert isinstance(r.get("evidence"), dict) and r["evidence"], (name, r["id"])
        assert isinstance(r.get("reason"), str) and r["reason"].strip(), (name, r["id"])


@pytest.mark.parametrize("name", SNAPSHOTS)
def test_results_are_json_serialisable(name):
    # the web page and the LLM receive results as JSON
    json.dumps(run_all(SNAPSHOTS[name]))


def test_reasons_differ_between_pass_and_fail():
    weak = {r["id"]: r["reason"] for r in run_all(SNAPSHOTS["weak"])}
    hardened = {r["id"]: r["reason"] for r in run_all(SNAPSHOTS["hardened"])}
    for e in REGISTRY:
        assert weak[e["id"]] != hardened[e["id"]], e["id"]


def test_evidence_shows_what_was_seen_on_weak():
    r = {x["id"]: x for x in run_all(SNAPSHOTS["weak"])}
    assert r["SSH-01"]["evidence"] == {"permitrootlogin": "yes"}
    assert r["ACC-01"]["evidence"]["uid_0_accounts"] == ["root", "toor"]
    assert r["ACC-02"]["evidence"]["empty_password_accounts"] == ["bob"]
    assert sorted(r["NET-02"]["evidence"]["unexpected_listeners"]) == ["0.0.0.0:23 (inetd)", "0.0.0.0:3306 (mysqld)"]


def test_missing_evidence_is_recorded_as_none():
    r = {x["id"]: x for x in run_all({})}
    assert r["SSH-01"]["evidence"] == {"permitrootlogin": None}


def test_evidence_never_contains_password_hashes():
    # the collector redacts hashes; make sure nothing hash-like leaks into results
    for name, snap in SNAPSHOTS.items():
        text = json.dumps(run_all(snap))
        assert "$6$" not in text and "$y$" not in text, name
