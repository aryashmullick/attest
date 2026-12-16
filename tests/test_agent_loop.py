"""The agent loop and its fallback, driven by scripted fake models (no Ollama needed)."""
import json

import pytest

from attest.logs import kb
from attest.logs.agent import fallback_diagnosis, run_agent
from attest.logs.incidents import group_incidents
from attest.logs.parse import parse_event
from attest.logs.rules import classify_all
from attest.logs.tools import Toolbox
from attest.registry import run_all
from attest.snapshot import load_snapshot


def make_incident():
    lines = [f"Dec 10 06:00:{i:02d} LabSZ sshd[1]: Failed password for root from 1.1.1.1 port 22 ssh2" for i in range(12)]
    events = [{**parse_event(l), "line_no": n} for n, l in enumerate(lines, 1)]
    return classify_all(group_incidents(events))[0]          # INC-001, brute force, lines 1..12


@pytest.fixture
def kb_path(tmp_path):
    path = tmp_path / "kb.db"
    conn = kb.connect(path)
    kb.load_fix_notes(conn)
    conn.close()
    return path


def toolbox(kb_path, sample="weak"):
    inc = make_incident()
    return inc, Toolbox([inc], run_all(load_snapshot(f"samples/{sample}.json")), kb.connect(kb_path, read_only=True))


def scripted(*replies):
    it = iter(replies)
    seen = []
    def chat(model=None, messages=None, **kwargs):
        seen.append([dict(m) for m in messages])
        return {"message": {"content": next(it)}}
    chat.seen = seen
    return chat


def final(lines=(1, 2), findings=("SSH-02",)):
    return json.dumps({"final": {"root_cause": "Password logins are on.", "linked_findings": list(findings),
                                 "evidence_lines": list(lines), "recommended_fixes": ["Set PasswordAuthentication no"],
                                 "confidence": "high"}})


# ---------- the loop ----------

def test_tool_then_final(kb_path):
    inc, box = toolbox(kb_path)
    out = run_agent(inc, box, scripted('{"tool": "get_config_findings", "args": {"area": "ssh"}}', final()))
    assert out["source"] == "agent" and out["steps"] == 2 and out["blocked"] == 0
    assert out["diagnosis"].linked_findings == ["SSH-02"]
    assert [a["outcome"] for a in out["audit"]] == ["ran", "accepted"]


def test_tool_result_is_fed_back_to_the_model(kb_path):
    inc, box = toolbox(kb_path)
    chat = scripted('{"tool": "get_config_findings", "args": {"area": "ssh"}}', final())
    run_agent(inc, box, chat)
    last_user = chat.seen[1][-1]
    assert last_user["role"] == "user" and "Result of get_config_findings" in last_user["content"]
    assert "SSH-01" in last_user["content"]


def test_unknown_tool_is_blocked_and_the_model_can_recover(kb_path):
    inc, box = toolbox(kb_path)
    out = run_agent(inc, box, scripted('{"tool": "delete_everything"}', final()))
    assert out["source"] == "agent" and out["blocked"] == 1
    assert out["audit"][0]["outcome"] == "blocked" and "delete_everything" in out["audit"][0]["why"]


def test_guard_rejection_is_fed_back(kb_path):
    inc, box = toolbox(kb_path)
    chat = scripted(final(lines=(999,)), final())
    out = run_agent(inc, box, chat)
    assert out["blocked"] == 1 and out["steps"] == 2
    assert out["audit"][0]["outcome"] == "rejected by guard"
    assert "999" in chat.seen[1][-1]["content"]


def test_first_message_has_facts_but_no_raw_log_text(kb_path):
    inc, box = toolbox(kb_path)
    chat = scripted(final())
    run_agent(inc, box, chat)
    first_user = chat.seen[0][1]["content"]
    assert "INC-001" in first_user and "brute_force" in first_user
    assert "Failed password for root" not in first_user
    assert isinstance(chat.seen[0][0]["content"], str)


# ---------- fallback ----------

def test_fallback_on_weak_host_links_failed_checks(kb_path):
    inc, box = toolbox(kb_path)
    d = fallback_diagnosis(inc, box)["diagnosis"]
    assert d.linked_findings == ["LOG-02", "SSH-01", "SSH-02", "SSH-04"]
    assert d.evidence_lines == [1, 2, 3, 4, 5] and d.confidence == "low"


def test_fallback_on_hardened_host_finds_no_weakness(kb_path):
    inc, box = toolbox(kb_path, "hardened")
    d = fallback_diagnosis(inc, box)["diagnosis"]
    assert d.linked_findings == [] and "No related configuration weakness" in d.root_cause
    assert d.recommended_fixes                                  # never empty


def test_model_unavailable_falls_back(kb_path):
    inc, box = toolbox(kb_path)
    def down(**kwargs):
        raise ConnectionError("ollama not running")
    out = run_agent(inc, box, down)
    assert out["source"] == "fallback" and out["diagnosis"] is not None
    assert out["audit"][0]["outcome"] == "model unavailable"


def test_a_broken_reply_is_retried_not_treated_as_down(kb_path):
    import ollama
    inc, box = toolbox(kb_path)
    replies = iter([ollama.ResponseError("token repeat limit reached", 500), final()])
    def flaky(**kwargs):
        r = next(replies)
        if isinstance(r, Exception):
            raise r
        return {"message": {"content": r}}
    out = run_agent(inc, box, flaky)
    assert out["source"] == "agent" and out["steps"] == 2 and out["blocked"] == 1
    assert out["audit"][0]["outcome"] == "model error"


def test_model_not_installed_falls_back(kb_path):
    import ollama
    inc, box = toolbox(kb_path)
    def missing(**kwargs):
        raise ollama.ResponseError("model not found", 404)
    out = run_agent(inc, box, missing)
    assert out["source"] == "fallback" and out["audit"][0]["outcome"] == "model unavailable"


def test_running_out_of_steps_falls_back_and_keeps_the_trail(kb_path):
    inc, box = toolbox(kb_path)
    out = run_agent(inc, box, scripted(*["hello"] * 6))
    assert out["source"] == "fallback" and out["steps"] == 6 and out["blocked"] == 6
    assert [a["outcome"] for a in out["audit"]][-2:] == [
        "no final answer within 6 steps", "template diagnosis from all three tools, no model"]


def test_thinking_is_turned_off_and_dropped_for_models_without_it():
    from attest.logs.agent import no_thinking_chat

    class FakeClient:
        class ResponseError(Exception):
            pass
        calls = []

        @classmethod
        def chat(cls, **kw):
            cls.calls.append(kw)
            if kw.get("think") is False and kw["model"] == "plain":
                raise cls.ResponseError('"plain" does not support thinking')
            return {"message": {"content": "{}"}}

    chat = no_thinking_chat(FakeClient)
    chat(model="thinker", messages=[])
    chat(model="plain", messages=[])
    chat(model="plain", messages=[])
    assert [("think" in c, c["model"]) for c in FakeClient.calls] == [
        (True, "thinker"), (True, "plain"), (False, "plain"), (False, "plain")]
