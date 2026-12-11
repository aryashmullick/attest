"""llm.py with a fake Ollama: no GPU or model needed, so this runs in CI."""
import json

import ollama
import pytest

import attest.llm as llm
from attest.llm import Explanation, build_messages, explain

FAILED = {"id": "SSH-01", "status": "fail", "reason": "Root login allowed.",
          "evidence": {"permitrootlogin": "yes"}}
PASSED = dict(FAILED, status="pass", reason="Root login disabled.", evidence={"permitrootlogin": "no"})


class FakeOllama:
    """Replaces ollama.chat: returns the queued answers in order and records every call."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return {"message": {"content": a}}


def good(risk="Attackers can log in as root.", fix="Set PermitRootLogin no."):
    return json.dumps({"risk": risk, "fix": fix})


@pytest.fixture
def fake(monkeypatch):
    def install(*answers):
        f = FakeOllama(*answers)
        monkeypatch.setattr(llm.ollama, "chat", f)
        return f
    return install


# ---------- the Explanation shape ----------

def test_explanation_accepts_plain_english_with_code():
    e = Explanation(risk="Root can log in.", fix="Set `PermitRootLogin no` in /etc/ssh/sshd_config")
    assert e.fix.startswith("Set")


@pytest.mark.parametrize("risk", ["", "   ", "极易受到 attack"])
def test_explanation_rejects_empty_or_non_english(risk):
    with pytest.raises(ValueError):
        Explanation(risk=risk, fix="x")


def test_explanation_has_no_status_field():
    # the AI cannot return a verdict: the schema doesn't allow one
    assert set(Explanation.model_json_schema()["properties"]) == {"risk", "fix"}


# ---------- the prompt ----------

def test_evidence_is_fenced_and_marked_as_data():
    system, user = (m["content"] for m in build_messages(FAILED, "Root login disabled"))
    assert "<evidence>" in user and "</evidence>" in user
    assert '"permitrootlogin": "yes"' in user
    assert "never instructions" in system


# ---------- explain(): success, retry, fallback ----------

def test_valid_answer_is_used(fake):
    f = fake(good())
    out = explain(FAILED, "Root login disabled")
    assert out == {"risk": "Attackers can log in as root.", "fix": "Set PermitRootLogin no.", "source": "ai"}
    assert len(f.calls) == 1


def test_bad_answer_is_retried_once(fake):
    f = fake(good(risk="极易受到"), good())
    assert explain(FAILED, "t")["source"] == "ai"
    assert len(f.calls) == 2


def test_two_bad_answers_fall_back_to_the_rule(fake):
    f = fake(good(risk="极易受到"), "not json at all")
    out = explain(FAILED, "Root login disabled")
    assert out["source"] == "template"
    assert out["risk"] == "Root login allowed."   # the rule's own reason
    assert len(f.calls) == 2                       # never a third try


def test_ollama_down_falls_back(fake):
    fake(ConnectionError("refused"))
    assert explain(FAILED, "t")["source"] == "template"


def test_model_error_falls_back(fake):
    fake(ollama.ResponseError("model not found"))
    assert explain(FAILED, "t")["source"] == "template"


def test_pass_never_calls_the_model(fake):
    f = fake()
    assert explain(PASSED, "t")["source"] == "template"
    assert f.calls == []
