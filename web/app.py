from flask import Flask, abort, jsonify, render_template, request
import os
import glob
from attest.registry import run_all
from attest.snapshot import load_snapshot
import threading

from attest.logs import diagnoses
from attest.logs.agent import no_thinking_chat
from web.view import (cached_explanation, check_context, control_context, dashboard_context, fleet_context,
                      incident_detail, incidents_context, scan_context)

app = Flask(__name__)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def available_snapshots():
    found = {}
    for p in ["samples","snapshots"]: # snapshot files override files with same name in samples
        for path in glob.glob(os.path.join(ROOT, p, "*.json")):
            name = os.path.splitext(os.path.basename(path))[0]
            found[name] = path
    return found

def load_by_name(name):
    paths = available_snapshots()
    if name not in paths:
        abort(404)
    snap = load_snapshot(paths.get(name))
    return paths, snap

@app.route("/")
def index():
    # names only: visitors don't need to know where files live on the server
    snaps = {name: load_snapshot(path) for name, path in sorted(available_snapshots().items())}
    return render_template("index.html", **fleet_context(snaps))

@app.route("/scan/<name>")
def scan(name):
    paths, snap = load_by_name(name)
    # ?vs=<other> compares against another snapshot; it goes through the same allowlist
    vs = request.args.get("vs") or None
    compare = load_by_name(vs)[1] if vs else None
    return render_template("scan.html", name=name, vs=vs, snapshots=sorted(paths),
                           **dashboard_context(snap, compare))

@app.route("/scan/<name>/control/<control_id>")
def scan_control(name, control_id):
    paths, snap = load_by_name(name)
    ctx = control_context(snap, control_id)
    if ctx is None:
        abort(404)
    return render_template("control.html", name=name, snapshots=sorted(paths), **ctx)

@app.route("/scan/<name>/check/<check_id>")
def scan_check(name, check_id):
    paths, snap = load_by_name(name)
    ctx = check_context(snap, check_id)
    if ctx is None:
        abort(404)
    return render_template("check.html", name=name, snapshots=sorted(paths), **ctx)

@app.route("/scan/<name>/check/<check_id>/explain")
def scan_check_explain(name, check_id):
    # same allowlist checks as the page itself; returns JSON for the page's script
    paths, snap = load_by_name(name)
    ctx = check_context(snap, check_id)
    if ctx is None:
        abort(404)
    return jsonify(cached_explanation(ctx["check"]))


# ---------------- incidents ----------------
def _incident(log, incident_id):
    # both come from the URL: the log must be a known key, the id a real incident of that log
    if log not in diagnoses.LOGS:
        abort(404)
    inc = next((i for i in diagnoses.incidents_for(log) if i["id"] == incident_id), None)
    if inc is None:
        abort(404)
    return inc


@app.route("/scan/<name>/incidents")
def scan_incidents(name):
    paths, snap = load_by_name(name)
    log = request.args.get("log", "loghub")
    if log not in diagnoses.LOGS:
        abort(404)
    ctx = incidents_context(snap, diagnoses.incidents_for(log), diagnoses.load_store(name), log)
    return render_template("incidents.html", name=name, log=log, logs=diagnoses.LOGS,
                           snapshots=sorted(paths), **ctx)


@app.route("/scan/<name>/incidents/<log>/<incident_id>")
def scan_incident_json(name, log, incident_id):
    load_by_name(name)
    inc = _incident(log, incident_id)
    return jsonify(incident_detail(inc, diagnoses.load_store(name).get(f"{log}/{incident_id}")))


_running = {}            # (host, log, id) -> lock, so two clicks don't run the model twice
_running_guard = threading.Lock()


@app.route("/scan/<name>/incidents/<log>/<incident_id>/diagnose", methods=["POST"])
def scan_incident_diagnose(name, log, incident_id):
    paths, snap = load_by_name(name)
    _incident(log, incident_id)
    key = (name, log, incident_id)
    with _running_guard:
        lock = _running.setdefault(key, threading.Lock())
    with lock:
        record = diagnoses.load_store(name).get(f"{log}/{incident_id}")
        if record is None:
            import ollama
            record = diagnoses.diagnose(name, log, incident_id, no_thinking_chat(ollama), run_all(snap))
    return jsonify(incident_detail(_incident(log, incident_id), record))
