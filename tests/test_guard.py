"""The agent's guard: every model reply is either accepted as one clear action or rejected with a
GuardError (never a Python crash), and a final diagnosis can only cite this incident's lines."""
import json

import pytest

from attest.logs.agent import Diagnosis, GuardError, check_evidence, check_findings, check_reply
from attest.logs.incidents import group_incidents
from attest.logs.parse import parse_event
from attest.logs.rules import classify_all
from attest.registry import run_all
from attest.snapshot import load_snapshot

WEAK = run_all(load_snapshot("samples/weak.json"))
HARDENED = run_all(load_snapshot("samples/hardened.json"))


@pytest.fixture
def incident():
    lines = [f"Dec 10 06:00:{i:02d} LabSZ sshd[1]: Failed password for root from 1.1.1.1 port 22 ssh2" for i in range(12)]
    other = "Dec 10 06:00:30 LabSZ sshd[2]: Failed password for root from 9.9.9.9 port 22 ssh2"
    events = [{**parse_event(l), "line_no": n} for n, l in enumerate(lines + [other], 1)]
    return next(i for i in classify_all(group_incidents(events)) if i["ip"] == "1.1.1.1")   # lines 1..12


def final(**overrides):
    d = {"root_cause": "Password logins are on.", "linked_findings": ["SSH-02"], "evidence_lines": [1, 2],
         "recommended_fixes": ["Set PasswordAuthentication no"], "confidence": "high", **overrides}
    return json.dumps({"final": d})


# ---------- accepted ----------

def test_tool_call(incident):
    assert check_reply('{"tool": "get_config_findings", "args": {"area": "ssh"}}', incident, WEAK) == \
        ("tool", "get_config_findings", {"area": "ssh"})


def test_tool_call_without_args(incident):
    assert check_reply('{"tool": "search_kb"}', incident, WEAK) == ("tool", "search_kb", {})


def test_honest_final(incident):
    kind, d = check_reply(final(), incident, WEAK)
    assert kind == "final" and isinstance(d, Diagnosis) and d.evidence_lines == [1, 2]


def test_model_cannot_set_severity_or_type(incident):
    _, d = check_reply(final(severity="low", type="background"), incident, WEAK)
    assert "severity" not in d.model_dump() and "type" not in d.model_dump()


def test_empty_linked_findings_is_allowed(incident):
    # "the attack failed, the config was fine" is a legitimate answer
    assert check_reply(final(linked_findings=[]), incident, WEAK)[0] == "final"


# ---------- rejected, never a crash ----------

@pytest.mark.parametrize("text", [
    "hello", "", "{", "null", "42", '"tool"', "[1, 2]", "{}",
    '{"tool": "x", "final": {}}',          # both keys
    '{"args": {}}',                        # neither key
    '{"final": "text"}',
    '{"final": {"root_cause": "x"}}',      # missing fields
])
def test_malformed_replies_are_guard_errors(incident, text):
    with pytest.raises(GuardError):
        check_reply(text, incident, WEAK)


@pytest.mark.parametrize("override", [
    {"linked_findings": ["SSH-99"]},       # not a real check
    {"confidence": "very high"},
    {"evidence_lines": []},
    {"evidence_lines": [0]},
    {"root_cause": "   "},
    {"recommended_fixes": []},
    {"recommended_fixes": [""]},
])
def test_invalid_diagnosis_is_a_guard_error(incident, override):
    with pytest.raises(GuardError):
        check_reply(final(**override), incident, WEAK)


def test_line_from_another_incident_is_rejected(incident):
    # line 13 is a real log line, but it belongs to 9.9.9.9, not this incident
    with pytest.raises(GuardError, match=r"\[13\]"):
        check_reply(final(evidence_lines=[1, 13]), incident, WEAK)


def test_line_that_does_not_exist_is_rejected(incident):
    with pytest.raises(GuardError, match="99999"):
        check_reply(final(evidence_lines=[99999]), incident, WEAK)


def test_every_bad_line_is_named(incident):
    d = Diagnosis.model_validate(json.loads(final(evidence_lines=[1, 13, 500]))["final"])
    with pytest.raises(GuardError) as err:
        check_evidence(d, incident)
    assert "13" in str(err.value) and "500" in str(err.value)


def test_linking_a_check_that_passed_is_rejected(incident):
    with pytest.raises(GuardError, match="SSH-04"):
        check_reply(final(linked_findings=["SSH-04"]), incident, HARDENED)


def test_every_passing_check_is_named():
    d = Diagnosis.model_validate(json.loads(final(linked_findings=["SSH-02", "LOG-02"]))["final"])
    with pytest.raises(GuardError, match=r"\['SSH-02', 'LOG-02'\]"):
        check_findings(d, HARDENED)


def test_nothing_linked_on_a_clean_host_is_accepted(incident):
    assert check_reply(final(linked_findings=[]), incident, HARDENED)[0] == "final"


def test_more_than_ten_evidence_lines_is_rejected(incident):
    with pytest.raises(GuardError, match="at most 10"):
        check_reply(final(evidence_lines=list(range(1, 12))), incident, WEAK)
