"""Stored diagnoses: run the agent once per (host, log, incident) and keep the result, so the incident
page opens instantly. Anything not stored yet is diagnosed live by the web app and then stored.

    python -m attest.logs.diagnoses              # every host in samples/ and snapshots/, every log
    python -m attest.logs.diagnoses weak partial # only these hosts

Files: data/diagnoses/<host>.json = {"<log>/<incident id>": record}. Git-ignored: they are derived data,
and the ones for real snapshots describe a real machine.
"""
import glob
import json
import os
import sys
import threading
import time
from datetime import datetime

from attest.logs import kb
from attest.logs.agent import AGENT_MODEL, no_thinking_chat, run_agent
from attest.logs.incidents import group_incidents
from attest.logs.parse import parse_file
from attest.logs.rules import classify_all
from attest.logs.tools import Toolbox
from attest.registry import run_all
from attest.snapshot import load_snapshot

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STORE_DIR = os.path.join(ROOT, "data", "diagnoses")
KB_FILE = os.path.join(ROOT, "data", "kb.db")

# The logs the page can show. Keys are the only log names accepted from a URL.
LOGS = {
    "loghub": {"path": "data/logs/OpenSSH_2k.log", "label": "Loghub OpenSSH (2,000 lines, real)"},
    "compromise": {"path": "data/agent_cases/logs/compromise.log", "label": "Built: guessed password"},
    "enumeration": {"path": "data/agent_cases/logs/enumeration.log", "label": "Built: username probing"},
    "injection": {"path": "data/agent_cases/logs/injection.log", "label": "Built: prompt injection in usernames"},
}

_incidents_cache = {}
_lock = threading.Lock()


def incidents_for(log):
    """Classified incidents of one log, parsed once per process."""
    if log not in LOGS:
        raise KeyError(log)
    if log not in _incidents_cache:
        _incidents_cache[log] = classify_all(group_incidents(parse_file(os.path.join(ROOT, LOGS[log]["path"]))))
    return _incidents_cache[log]


def hosts():
    """name -> snapshot path; snapshots/ overrides samples/ with the same name (as in the web app)."""
    found = {}
    for folder in ("samples", "snapshots"):
        for path in sorted(glob.glob(os.path.join(ROOT, folder, "*.json"))):
            found[os.path.splitext(os.path.basename(path))[0]] = path
    return found


def _store_path(host):
    return os.path.join(STORE_DIR, f"{host}.json")


def load_store(host):
    try:
        with open(_store_path(host), encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_record(host, key, record):
    """Read-merge-write, then swap the file in, so a reader never sees half a file."""
    with _lock:
        os.makedirs(STORE_DIR, exist_ok=True)
        store = load_store(host)
        store[key] = record
        tmp = _store_path(host) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(store, f, indent=1)
        os.replace(tmp, _store_path(host))


def open_kb():
    """Rebuild the fix notes from the seed file, then hand the tools a read-only connection."""
    conn = kb.connect(KB_FILE)
    kb.load_fix_notes(conn)
    conn.close()
    return kb.connect(KB_FILE, read_only=True)


def diagnose(host, log, incident_id, chat, check_results=None, kb_conn=None, model=AGENT_MODEL):
    """Run the agent on one incident against one host and store the result."""
    incidents = incidents_for(log)
    incident = next(i for i in incidents if i["id"] == incident_id)
    if check_results is None:
        check_results = run_all(load_snapshot(hosts()[host]))
    conn = kb_conn or open_kb()
    start = time.perf_counter()
    res = run_agent(incident, Toolbox(incidents, check_results, conn), chat, model=model)
    record = {
        "diagnosis": res["diagnosis"].model_dump(),
        "source": res["source"],
        "steps": res["steps"],
        "blocked": res["blocked"],
        "audit": res["audit"],
        "seconds": round(time.perf_counter() - start, 1),
        "model": model,
        "created": datetime.now().isoformat(timespec="seconds"),
    }
    # a template answer because Ollama was down is shown but not kept, so the next visit tries the model again
    if not any(a.get("outcome") == "model unavailable" for a in res["audit"]):
        save_record(host, f"{log}/{incident_id}", record)
    return record


def main(names):
    import ollama
    all_hosts = hosts()
    chosen = names or sorted(all_hosts)
    unknown = [n for n in chosen if n not in all_hosts]
    if unknown:
        sys.exit(f"unknown host(s): {unknown}; choose from {sorted(all_hosts)}")
    conn = open_kb()
    chat = no_thinking_chat(ollama)
    for host in chosen:
        results = run_all(load_snapshot(all_hosts[host]))
        done = load_store(host)
        for log in LOGS:
            for inc in incidents_for(log):
                key = f"{log}/{inc['id']}"
                if key in done:
                    continue
                r = diagnose(host, log, inc["id"], chat, results, conn)
                print(f"{host:<10} {key:<22} {inc['type']:<21} {r['source']:<8} "
                      f"{', '.join(r['diagnosis']['linked_findings']) or 'none':<24} {r['seconds']} s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
