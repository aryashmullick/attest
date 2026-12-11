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


def test_template_fallback_is_not_cached(client, monkeypatch):
    # Ollama down on the first request must not stick for the whole server run
    import web.view as view
    calls = []

    def fake_explain(check, title):
        calls.append(check["id"])
        return {"risk": "r", "fix": "f", "source": "template"}

    monkeypatch.setattr(view, "explain", fake_explain)
    monkeypatch.setattr(view, "_explain_cache", {})
    for _ in range(2):
        client.get("/scan/weak/check/SSH-01/explain")
    assert calls == ["SSH-01", "SSH-01"]


@pytest.mark.parametrize("url", ["/scan/nope/check/SSH-01/explain", "/scan/weak/check/NOPE/explain"])
def test_explain_endpoint_uses_the_same_allowlist(client, url):
    assert client.get(url).status_code == 404


def test_passing_check_has_no_ai_panel(client):
    html = client.get("/scan/hardened/check/SSH-01").get_data(as_text=True)
    assert "ai-panel" not in html


def test_dashboard_has_matrix_findings_and_data(client):
    html = client.get("/scan/weak").get_data(as_text=True)
    assert 'class="matrix"' in html and 'id="findings"' in html
    assert 'data-filter-req="NIST CSF PR.IR-01"' in html
    assert 'id="dash-data"' in html


def test_compare_shows_deltas(client):
    html = client.get("/scan/hardened?vs=weak").get_data(as_text=True)
    assert "+7 vs weak" in html            # both frameworks went from 0/7 to 7/7
    assert "+16 vs weak" in html           # checks went from 0/16 to 16/16
    assert "was fail" in html


@pytest.mark.parametrize("vs", ["nope", "..%2F..%2Fetc%2Fpasswd"])
def test_compare_name_uses_the_allowlist(client, vs):
    assert client.get(f"/scan/weak?vs={vs}").status_code == 404


def test_embedded_json_cannot_break_out_of_the_script_tag(client, monkeypatch):
    # evidence containing </script> must stay inside the JSON, escaped
    import web.view as view
    real = view.scan_context

    def poisoned(snapshot):
        ctx = real(snapshot)
        ctx["checks"][0]["evidence"] = {"x": "</script><script>alert(1)</script>"}
        return ctx

    monkeypatch.setattr(view, "scan_context", poisoned)
    html = client.get("/scan/weak").get_data(as_text=True)
    assert "</script><script>alert(1)" not in html


def test_index_shows_fleet_overview(client):
    html = client.get("/").get_data(as_text=True)
    assert "Fleet posture" in html
    assert "weak-sample" in html                      # hostname from the snapshot's meta
    assert 'href="/scan/weak/control/CC-01"' in html  # heatmap cells open the control
    # the weak sample fails every core check, so it is the most common failure's machine
    assert "Most common failure" in html
