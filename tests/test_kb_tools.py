"""Knowledge base (SQLite) and the agent's read-only tools."""
import sqlite3

import pytest
import yaml

from attest.logs import kb
from attest.logs.incidents import group_incidents
from attest.logs.parse import parse_event
from attest.logs.rules import classify_all
from attest.logs.tools import INCIDENT_TYPES, TOOLS, Toolbox, ToolError, call_tool
from attest.registry import REGISTRY
TITLES = {e["id"]: e["title"] for e in REGISTRY}
from attest.registry import run_all
from attest.snapshot import load_snapshot


def make_incidents():
    lines = [f"Dec 10 06:00:{i:02d} LabSZ sshd[1]: Failed password for root from 1.1.1.1 port 22 ssh2" for i in range(12)]
    events = [{**parse_event(l), "line_no": n} for n, l in enumerate(lines, 1)]
    return classify_all(group_incidents(events))


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "kb.db"
    conn = kb.connect(path)
    kb.load_fix_notes(conn)
    yield path, conn
    conn.close()


@pytest.fixture
def box(db):
    path, _ = db
    ro = kb.connect(path, read_only=True)
    yield Toolbox(make_incidents(), run_all(load_snapshot("samples/weak.json")), ro)
    ro.close()


# ---------- seed file ----------

def test_seed_notes_use_real_types_and_check_ids():
    with open("data/kb_seed.yaml", encoding="utf-8") as f:
        notes = yaml.safe_load(f)["notes"]
    assert len(notes) >= 8
    for n in notes:
        assert n["incident_type"] in INCIDENT_TYPES
        assert n["checks"] and all(c in TITLES for c in n["checks"])


def test_every_incident_type_has_a_note(db):
    _, conn = db
    for t in INCIDENT_TYPES:
        assert kb.search(conn, t)["fix_notes"], t


# ---------- knowledge base ----------

def test_reloading_notes_does_not_duplicate(db):
    _, conn = db
    n = kb.load_fix_notes(conn)
    assert conn.execute("SELECT COUNT(*) FROM fix_notes").fetchone()[0] == n


def test_only_diagnosed_incidents_are_returned_as_past(db):
    _, conn = db
    inc = make_incidents()[0]
    kb.save_incident(conn, inc, "test")
    assert kb.search(conn, "brute_force")["past_incidents"] == []
    kb.save_incident(conn, inc, "test", diagnosis={"root_cause": "password logins on"})
    past = kb.search(conn, "brute_force")["past_incidents"]
    assert len(past) == 1 and past[0]["id"] == "test:INC-001"
    assert past[0]["diagnosis"] == {"root_cause": "password logins on"}


def test_saving_twice_updates_instead_of_duplicating(db):
    _, conn = db
    inc = make_incidents()[0]
    kb.save_incident(conn, inc, "test")
    kb.save_incident(conn, inc, "test")
    assert conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0] == 1


def test_sql_in_the_incident_type_is_just_data(db):
    _, conn = db
    assert kb.search(conn, "x' OR '1'='1") == {"fix_notes": [], "past_incidents": []}


def test_read_only_connection_refuses_writes(db):
    path, _ = db
    ro = kb.connect(path, read_only=True)
    with pytest.raises(sqlite3.OperationalError):
        ro.execute("DELETE FROM fix_notes")
    ro.close()


# ---------- tools ----------

def test_incident_events_have_line_numbers_and_untrusted_text(box):
    out = call_tool(box, "get_incident_events", {"incident_id": "INC-001", "limit": 3})
    assert out["total_events"] == 12 and out["shown"] == 3
    assert [l["line_no"] for l in out["lines"]] == [1, 2, 3]
    assert out["lines"][0]["text_untrusted"].startswith("Failed password for root")


def test_limit_defaults_and_bounds(box):
    assert call_tool(box, "get_incident_events", {"incident_id": "INC-001"})["shown"] == 12
    for bad in (0, 51, "5", 2.5, True):
        with pytest.raises(ToolError):
            call_tool(box, "get_incident_events", {"incident_id": "INC-001", "limit": bad})


def test_unknown_incident(box):
    with pytest.raises(ToolError, match="unknown incident_id"):
        call_tool(box, "get_incident_events", {"incident_id": "INC-999"})


def test_config_findings_by_area(box):
    out = call_tool(box, "get_config_findings", {"area": "ssh"})
    ids = [f["id"] for f in out["findings"]]
    assert ids == ["SSH-01", "SSH-02", "SSH-03", "SSH-04"]
    assert all(f["status"] == "fail" for f in out["findings"])       # weak sample
    assert out["findings"][0]["title"] == "Root login disabled"


def test_every_check_belongs_to_some_area(box):
    seen = set()
    for area in ("ssh", "accounts", "network", "logging", "updates"):
        seen |= {f["id"] for f in call_tool(box, "get_config_findings", {"area": area})["findings"]}
    assert seen == set(TITLES)


def test_bad_area(box):
    with pytest.raises(ToolError):
        call_tool(box, "get_config_findings", {"area": "/etc/shadow"})


def test_search_kb_tool(box):
    out = call_tool(box, "search_kb", {"incident_type": "brute_force"})
    assert any("SSH-02" in n["checks"] for n in out["fix_notes"])
    with pytest.raises(ToolError):
        call_tool(box, "search_kb", {"incident_type": "anything"})


@pytest.mark.parametrize("name, args", [
    ("delete_kb", {}),                                        # not a tool
    ("__init__", {}),                                         # exists on the object, but not allowlisted
    ("get_config_findings", {}),                              # required arg missing
    ("get_config_findings", {"area": "ssh", "path": "/etc"}), # unexpected arg
    ("search_kb", ["brute_force"]),                           # args not a dict
])
def test_call_tool_rejects_anything_off_the_allowlist(box, name, args):
    # wording of the message is up to tools.py; it must be a ToolError, never a Python crash
    with pytest.raises(ToolError):
        call_tool(box, name, args)


def test_allowlist_has_exactly_three_tools():
    assert sorted(TOOLS) == ["get_config_findings", "get_incident_events", "search_kb"]
