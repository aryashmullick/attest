from flask import Flask, abort, jsonify, render_template, request
import os
import glob
from attest.snapshot import load_snapshot
from web.view import cached_explanation, check_context, control_context, dashboard_context, fleet_context, scan_context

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
