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
