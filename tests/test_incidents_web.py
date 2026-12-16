"""Incident page routes: allowlists on every URL part, stored vs live diagnosis, no model needed."""
import pytest

from attest.logs import diagnoses
from web.app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(diagnoses, "STORE_DIR", str(tmp_path))
    return app.test_client()


def test_queue_page_renders(client):
    r = client.get("/scan/weak/incidents")
    assert r.status_code == 200 and b"INC-031" in r.data


@pytest.mark.parametrize("url", [
    "/scan/nope/incidents",
    "/scan/weak/incidents?log=../../etc/passwd",
    "/scan/weak/incidents/nope/INC-001",
    "/scan/weak/incidents/loghub/INC-999",
    "/scan/weak/incidents/loghub/..%2F..%2Fx",
])
def test_unknown_parts_are_404(client, url):
    assert client.get(url).status_code == 404


def test_detail_without_a_stored_diagnosis(client):
    d = client.get("/scan/weak/incidents/loghub/INC-031").get_json()
    assert d["stored"] is None and d["failures"] == 286
    assert all(not l["cited"] for l in d["lines"])


def test_diagnose_runs_once_then_is_served_from_the_store(client, monkeypatch):
    calls = []

    def fake(host, log, incident_id, chat, check_results=None, kb_conn=None):
        calls.append((host, log, incident_id))
        record = {"diagnosis": {"root_cause": "x", "linked_findings": ["SSH-02"], "evidence_lines": [1024],
                                "recommended_fixes": ["y"], "confidence": "high"},
                  "source": "agent", "steps": 2, "blocked": 0, "audit": [], "seconds": 1.0,
                  "model": "fake", "created": "2026-12-15T00:00:00"}
        diagnoses.save_record(host, f"{log}/{incident_id}", record)
        return record

    monkeypatch.setattr(diagnoses, "diagnose", fake)
    url = "/scan/weak/incidents/loghub/INC-031/diagnose"
    first = client.post(url).get_json()
    second = client.post(url).get_json()
    assert calls == [("weak", "loghub", "INC-031")]
    assert first["stored"]["source"] == second["stored"]["source"] == "agent"
    cited = [l for l in client.get("/scan/weak/incidents/loghub/INC-031").get_json()["lines"] if l["cited"]]
    assert [l["n"] for l in cited] == [1024]


def test_diagnose_needs_post(client):
    assert client.get("/scan/weak/incidents/loghub/INC-031/diagnose").status_code == 405

