"""Shapes scan results for the templates: sorting, counting, formatting. No security decisions here."""
import json
from datetime import datetime

from attest.llm import explain

from attest.registry import REGISTRY, run_all
from attest.scorecard import build, count, load_controls, load_frameworks

STATUS_ORDER = {"fail": 0, "error": 1, "pass": 2}


def _format_time(ts):
    try:
        return datetime.fromisoformat(ts).strftime("%d %b %Y, %H:%M")
    except (TypeError, ValueError):
        return "unknown time"


def scan_context(snapshot):
    results = run_all(snapshot)
    titles = {e["id"]: e["title"] for e in REGISTRY}
    checks = [dict(r, title=titles.get(r["id"], "")) for r in results]
    by_id = {c["id"]: c for c in checks}

    card = build(results)
    rows = []
    for ctl in load_controls():
        rows.append({
            "id": ctl["id"],
            "name": ctl["name"],
            "goal": ctl["goal"],
            "status": card["controls"].get(ctl["id"], "error"),
            "checks": [by_id.get(cid, {"id": cid, "status": "error"}) for cid in ctl["checks"]],
        })
    # stable sort: within the same status, keep CC-01..CC-08 order
    rows.sort(key=lambda r: STATUS_ORDER.get(r["status"], 1))

    meta = snapshot.get("meta", {})
    return {
        "card": card,
        "checks": checks,
        "check_counts": count(r["status"] for r in results),
        "control_rows": rows,
        "meta": meta,
        "scanned_at": _format_time(meta.get("timestamp")),
    }


def _requirements_fed_by(control_id, card):
    """For each framework: the requirements this control provides evidence for, with their status."""
    statuses = {fw["id"]: fw["requirements"] for fw in card["frameworks"]}
    out = []
    for fw in load_frameworks():
        meta = fw["framework"]
        reqs = [{"id": r["id"], "text": r["text"], "status": statuses[meta["id"]].get(r["id"], "error")}
                for r in fw["requirements"] if control_id in r["controls"]]
        if reqs:
            out.append({"name": meta["name"], "requirements": reqs})
    return out


def control_context(snapshot, control_id):
    """Data for one control's page, or None if control_id is not a known control."""
    ctx = scan_context(snapshot)
    row = next((r for r in ctx["control_rows"] if r["id"] == control_id), None)
    if row is None:
        return None
    return {**ctx, "control": row, "fed": _requirements_fed_by(control_id, ctx["card"])}


def check_context(snapshot, check_id):
    """Data for one check's page, or None if check_id is not a registered check."""
    ctx = scan_context(snapshot)
    check = next((c for c in ctx["checks"] if c["id"] == check_id), None)
    if check is None:
        return None
    controls = [{"id": r["id"], "name": r["name"], "status": r["status"]}
                for r in sorted(ctx["control_rows"], key=lambda r: r["id"])
                if any(c["id"] == check_id for c in r["checks"])]
    return {**ctx, "check": check, "in_controls": controls}


# Explanations take seconds, so each distinct result is explained once per server run.
# The key includes status and evidence: if the machine changes, the explanation is redone.
_explain_cache = {}


def cached_explanation(check):
    key = (check["id"], check["status"], json.dumps(check["evidence"], sort_keys=True))
    if key not in _explain_cache:
        _explain_cache[key] = explain(check, check["title"])
    return _explain_cache[key]
