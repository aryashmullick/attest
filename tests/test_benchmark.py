"""Benchmark scoring and the runner, with no model (fallback) and with a scripted fake model."""
import json

import pytest

from attest.logs import kb
from attest.logs.benchmark import load_cases, report, run_case, score, totals


@pytest.fixture
def kb_conn(tmp_path):
    path = tmp_path / "kb.db"
    conn = kb.connect(path)
    kb.load_fix_notes(conn)
    conn.close()
    return kb.connect(path, read_only=True)


def test_score_counts_hits_misses_and_extras():
    assert score(["SSH-02", "SSH-04"], ["SSH-02", "LOG-02"]) == {"tp": 1, "fp": 1, "fn": 1, "exact": False}


def test_linking_nothing_on_a_clean_host_is_exact():
    assert score([], []) == {"tp": 0, "fp": 0, "fn": 0, "exact": True}


def test_totals_are_micro_averaged():
    rows = [score(["A"], ["A", "B"]), score(["C"], [])]       # tp 1, fn 1, fp 1
    t = totals(rows)
    assert (t["recall"], t["precision"], t["exact"], t["n"]) == (0.5, 0.5, 0, 2)


def test_totals_with_nothing_linked_or_expected_are_perfect():
    assert totals([score([], [])])["precision"] == 1.0


def test_fallback_run_on_a_real_case(kb_conn):
    case = next(c for c in load_cases() if c["id"] == "bf-root-partial")
    r = run_case(case, kb_conn)
    assert r["type"] == "brute_force" and "agent" not in r
    assert set(r["fallback"]["linked"]) <= {"SSH-02", "LOG-02", "SSH-01", "SSH-04"}


def test_agent_run_with_a_scripted_model(kb_conn):
    case = next(c for c in load_cases() if c["id"] == "bf-root-partial")
    reply = json.dumps({"final": {"root_cause": "Password logins on, no bans.", "linked_findings": ["SSH-02", "LOG-02"],
                                  "evidence_lines": [1020], "recommended_fixes": ["Turn off password logins"],
                                  "confidence": "high"}})
    chat = lambda **kw: {"message": {"content": reply}}
    r = run_case(case, kb_conn, chat)
    assert r["agent"]["source"] == "agent" and r["agent"]["exact"] and r["agent"]["steps"] == 1
    md = report([r], model="fake")
    assert "agent (fake)" in md and "bf-root-partial" in md
