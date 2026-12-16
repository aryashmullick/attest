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
    # stable sort: within the same status, keep CC-01..CC-09 order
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


SHORT_NAMES = {"nist_csf_2": "NIST CSF", "csa_ce_2025": "CSA CE"}


def dashboard_context(snapshot, compare=None):
    """Everything the one-screen dashboard needs. `compare` is an optional earlier snapshot."""
    ctx = scan_context(snapshot)
    card = ctx["card"]
    controls = load_controls()
    # NIST first, then the rest in file order
    frameworks = sorted(load_frameworks(), key=lambda f: f["framework"]["id"] != "nist_csf_2")
    fw_status = {fw["id"]: fw["requirements"] for fw in card["frameworks"]}

    prev_checks, prev_card = {}, None
    if compare is not None:
        prev_results = run_all(compare)
        prev_checks = {r["id"]: r["status"] for r in prev_results}
        prev_card = build(prev_results)

    # columns of the matrix: one per framework, in a fixed order
    fw_cols = []
    for fw in frameworks:
        m = fw["framework"]
        summary = next(c for c in card["frameworks"] if c["id"] == m["id"])
        prev = next((c for c in prev_card["frameworks"] if c["id"] == m["id"]), None) if prev_card else None
        fw_cols.append({
            "id": m["id"],
            "name": m["name"],
            "short": SHORT_NAMES.get(m["id"], m["name"]),
            "total": m["total_requirements"],
            "assessed": summary["assessed"],
            "counts": summary["counts"],
            "prev_met": prev["counts"].get("pass", 0) if prev else None,
            "requirements": [{"id": r["id"], "text": r["text"], "controls": r["controls"],
                              "status": fw_status[m["id"]].get(r["id"], "error")}
                             for r in fw["requirements"]],
        })

    # rows of the matrix: controls in CC order (the matrix is a map, so it doesn't re-sort)
    status_of = {c["id"]: c["status"] for c in ctx["checks"]}
    rows = []
    for ctl in controls:
        rows.append({
            "id": ctl["id"],
            "name": ctl["name"],
            "goal": ctl["goal"],
            "status": card["controls"].get(ctl["id"], "error"),
            "checks": [{"id": cid, "status": status_of.get(cid, "error")} for cid in ctl["checks"]],
            "cells": {col["id"]: [r for r in col["requirements"] if ctl["id"] in r["controls"]] for col in fw_cols},
        })

    # findings: every check, failures first, with its links up the chain
    findings = []
    for c in ctx["checks"]:
        ctl_ids = [ctl["id"] for ctl in controls if c["id"] in ctl["checks"]]
        reqs = [{"fw": col["short"], "id": r["id"], "text": r["text"], "status": r["status"]}
                for col in fw_cols for r in col["requirements"] if set(r["controls"]) & set(ctl_ids)]
        findings.append({
            "id": c["id"], "title": c["title"], "status": c["status"], "reason": c["reason"],
            "evidence": c["evidence"], "controls": ctl_ids, "requirements": reqs,
            "prev": prev_checks.get(c["id"]),
        })
    findings.sort(key=lambda f: STATUS_ORDER.get(f["status"], 1))

    prev_counts = count(prev_checks.values()) if compare is not None else None
    return {
        **ctx,
        "fw_cols": fw_cols,
        "matrix": rows,
        "findings": findings,
        "prev_counts": prev_counts,
        "changed": sum(1 for f in findings if f["prev"] and f["prev"] != f["status"]),
    }


# Explanations take seconds, so each distinct result is explained once per server run.
# The key includes status and evidence: if the machine changes, the explanation is redone.
_explain_cache = {}


def cached_explanation(check):
    key = (check["id"], check["status"], json.dumps(check["evidence"], sort_keys=True))
    if key in _explain_cache:
        return _explain_cache[key]
    result = explain(check, check["title"])
    # cache only real answers: if Ollama was down, try again next time instead of keeping the template
    if result["source"] == "ai":
        _explain_cache[key] = result
    return result


def fleet_context(snapshots):
    """Home page: every machine side by side. `snapshots` maps name -> loaded snapshot."""
    controls = load_controls()
    machines = []
    fail_count = {}   # check id -> how many machines fail it
    for name, snap in snapshots.items():
        ctx = scan_context(snap)
        card = ctx["card"]
        meta = ctx["meta"]
        host = meta.get("hostname")
        for c in ctx["checks"]:
            if c["status"] == "fail":
                fail_count[c["id"]] = fail_count.get(c["id"], 0) + 1
        machines.append({
            "name": name,
            "host": host or name,
            "note": meta.get("note"),
            "timestamp": meta.get("timestamp") or "",
            "scanned_at": ctx["scanned_at"],
            "counts": ctx["check_counts"],
            "total": len(ctx["checks"]),
            "frameworks": [{"short": SHORT_NAMES.get(fw["id"], fw["name"]), "met": fw["counts"].get("pass", 0),
                            "assessed": fw["assessed"]} for fw in sorted(card["frameworks"], key=lambda f: f["id"] != "nist_csf_2")],
            "controls": {cid: st for cid, st in card["controls"].items()},
        })
    # worst machine first: most failing checks, then most "can't check"
    machines.sort(key=lambda m: (-m["counts"].get("fail", 0), -m["counts"].get("error", 0), m["name"]))

    titles = {e["id"]: e["title"] for e in REGISTRY}
    top = sorted(fail_count.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    totals = {}
    for m in machines:
        for st, n in m["counts"].items():
            totals[st] = totals.get(st, 0) + n
    return {
        "machines": machines,
        "controls": controls,
        "top_failures": [{"id": cid, "title": titles.get(cid, ""), "machines": n} for cid, n in top],
        "totals": totals,
        "total_checks": sum(m["total"] for m in machines),
        "latest": max((m for m in machines if m["timestamp"]), key=lambda m: m["timestamp"], default=None),
    }


# ---------------- incidents ----------------
SEVERITY_ORDER = ["critical", "high", "medium", "low", "info"]
TYPE_LABELS = {
    "suspected_compromise": "Suspected compromise",
    "password_spraying": "Password spraying",
    "brute_force": "Brute force",
    "user_enumeration": "Username probing",
    "background": "Background noise",
}
MAX_EVENTS_SHOWN = 400


def _fmt_clock(dt):
    return f"{dt:%b %d %H:%M:%S}"


def _duration(start, end):
    s = int((end - start).total_seconds())
    return f"{s // 60}m {s % 60:02d}s" if s >= 60 else f"{s}s"


def incident_row(inc, stored):
    return {
        "id": inc["id"], "type": inc["type"], "type_label": TYPE_LABELS.get(inc["type"], inc["type"]),
        "severity": inc["severity"], "sev_rank": SEVERITY_ORDER.index(inc["severity"]),
        "ip": inc["ip"], "failures": inc["failures"], "users": len(inc["usernames"]),
        "accepted": len(inc["accepted"]), "events": len(inc["events"]),
        "start": _fmt_clock(inc["start"]), "duration": _duration(inc["start"], inc["end"]),
        "reason": inc["reason"],
        "diagnosis": stored.get("source") if stored else None,
    }


def incidents_context(snapshot, incidents, store, log):
    """The incident queue for one log, judged against one host's scan."""
    ctx = scan_context(snapshot)
    rows = [incident_row(i, store.get(f"{log}/{i['id']}")) for i in incidents]
    # triage order: most severe first, then the biggest, then time
    rows.sort(key=lambda r: (r["sev_rank"], -r["failures"], r["id"]))
    sev_counts = {s: sum(1 for r in rows if r["severity"] == s) for s in SEVERITY_ORDER}
    stored_rows = [r for r in rows if r["diagnosis"]]
    top = max(incidents, key=lambda i: i["failures"], default=None)
    return {
        **ctx,
        "rows": rows,
        "sev_counts": sev_counts,
        "attacks": sum(1 for r in rows if r["type"] != "background"),
        "total_failures": sum(i["failures"] for i in incidents),
        "top_ip": top["ip"] if top and top["failures"] else None,
        "top_failures": top["failures"] if top else 0,
        "stored": len(stored_rows),
        "stored_agent": sum(1 for r in stored_rows if r["diagnosis"] == "agent"),
        "checks_brief": {c["id"]: {"title": c["title"], "status": c["status"]} for c in ctx["checks"]},
    }


def incident_detail(inc, stored):
    """One incident for the detail pane. Log text is attacker-controlled: the page inserts it as text."""
    cited = set(stored["diagnosis"]["evidence_lines"]) if stored else set()
    events = inc["events"]
    shown = events[:MAX_EVENTS_SHOWN]
    # never hide a line the diagnosis cites, even past the cap
    shown += [e for e in events[MAX_EVENTS_SHOWN:] if e["line_no"] in cited]
    return {
        **incident_row(inc, stored),
        "end": _fmt_clock(inc["end"]),
        "usernames": inc["usernames"][:30],
        "more_usernames": max(0, len(inc["usernames"]) - 30),
        "lines": [{"n": e["line_no"], "time": e.get("time", ""), "type": e["type"], "text": e["message"],
                   "cited": e["line_no"] in cited} for e in shown],
        "hidden_lines": len(events) - len(shown),
        "stored": stored,
    }
