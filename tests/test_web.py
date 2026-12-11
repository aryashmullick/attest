import pytest

from web.app import app


@pytest.fixture
def client():
    return app.test_client()


@pytest.mark.parametrize("url", [
    "/",
    "/scan/weak",
    "/scan/hardened",
    "/scan/weak/control/CC-06",
    "/scan/weak/check/NET-02",
])
def test_pages_load(client, url):
    assert client.get(url).status_code == 200


@pytest.mark.parametrize("url", [
    "/scan/nope",
    "/scan/..%2Fsamples%2Fweak",
    "/scan/../samples/weak",
    "/scan/weak/control/CC-99",
    "/scan/weak/check/NOPE",
    "/scan/weak/check/..%2F..%2Fetc%2Fpasswd",
    "/scan/nope/check/NET-02",
])
def test_unknown_or_malicious_names_are_404(client, url):
    assert client.get(url).status_code == 404


def test_index_does_not_leak_server_paths(client):
    html = client.get("/").get_data(as_text=True)
    assert "weak" in html
    assert "/mnt/" not in html and ".json" not in html


def test_check_page_shows_evidence_and_reason(client):
    html = client.get("/scan/weak/check/NET-02").get_data(as_text=True)
    assert "0.0.0.0:23" in html and "0.0.0.0:3306" in html
    assert "not by AI" in html


def test_control_page_shows_framework_requirements(client):
    html = client.get("/scan/weak/control/CC-06").get_data(as_text=True)
    assert "PR.IR-01" in html and "A.4.4 (e)" in html


def test_evidence_is_html_escaped(client):
    # snapshot content comes from the scanned machine: it must never become live HTML
    from flask import render_template
    with app.test_request_context():
        html = render_template("check.html", name="x", snapshots=[],
                               check={"id": "T-1", "title": "t", "status": "fail", "reason": "r",
                                      "evidence": {"k": "<script>alert(1)</script>"}},
                               in_controls=[])
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_explain_endpoint_returns_json_and_is_cached(client, monkeypatch):
    import web.view as view
    calls = []

    def fake_explain(check, title):
        calls.append(check["id"])
        return {"risk": "r", "fix": "f", "source": "ai"}

    monkeypatch.setattr(view, "explain", fake_explain)
    monkeypatch.setattr(view, "_explain_cache", {})
    for _ in range(2):
        r = client.get("/scan/weak/check/SSH-01/explain")
        assert r.status_code == 200 and r.get_json() == {"risk": "r", "fix": "f", "source": "ai"}
    assert calls == ["SSH-01"]   # second request served from the cache


@pytest.mark.parametrize("url", ["/scan/nope/check/SSH-01/explain", "/scan/weak/check/NOPE/explain"])
def test_explain_endpoint_uses_the_same_allowlist(client, url):
    assert client.get(url).status_code == 404


def test_passing_check_has_no_ai_panel(client):
    html = client.get("/scan/hardened/check/SSH-01").get_data(as_text=True)
    assert "ai-panel" not in html
