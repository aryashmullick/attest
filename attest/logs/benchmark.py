"""Run the diagnosis agent and the no-model fallback on every case in data/agent_cases/cases.yaml and
score the configuration findings each one links against the answer key.

    python -m attest.logs.benchmark                  # agent (needs Ollama) + fallback
    python -m attest.logs.benchmark --fallback-only  # no model needed

Scoring is over check IDs, summed across all cases (micro-average):
  recall    = expected findings that were linked / all expected findings
  precision = linked findings that were expected / all linked findings
A case is "exact" when the linked set equals the expected set (so on a hardened host, linking nothing).
"""
import argparse
import time

import yaml

from attest.logs import kb
from attest.logs.agent import AGENT_MODEL, fallback_diagnosis, no_thinking_chat, run_agent
from attest.logs.incidents import group_incidents
from attest.logs.parse import parse_file
from attest.logs.rules import classify_all
from attest.logs.tools import Toolbox
from attest.registry import run_all
from attest.snapshot import load_snapshot

CASES_FILE = "data/agent_cases/cases.yaml"
KB_FILE = "data/kb.db"
OUT_FILE = "results/agent_benchmark.md"


def load_cases(path=CASES_FILE):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)["cases"]


def score(linked, expected):
    linked, expected = set(linked), set(expected)
    return {"tp": len(linked & expected), "fp": len(linked - expected), "fn": len(expected - linked),
            "exact": linked == expected}


def mentions_ok(diagnosis, words):
    text = " ".join(diagnosis.recommended_fixes + [diagnosis.root_cause]).lower()
    return all(w.lower() in text for w in words)


def totals(rows):
    tp = sum(r["tp"] for r in rows)
    fp = sum(r["fp"] for r in rows)
    fn = sum(r["fn"] for r in rows)
    return {"recall": tp / (tp + fn) if tp + fn else 1.0,
            "precision": tp / (tp + fp) if tp + fp else 1.0,
            "exact": sum(r["exact"] for r in rows), "n": len(rows)}


def build_kb(path=KB_FILE):
    conn = kb.connect(path)
    kb.load_fix_notes(conn)
    conn.close()
    return kb.connect(path, read_only=True)


def run_case(case, kb_conn, chat=None, cache=None, model=None):
    """Score the fallback (always) and the agent (when chat is given) on one case."""
    cache = {} if cache is None else cache
    if case["log"] not in cache:
        cache[case["log"]] = classify_all(group_incidents(parse_file(case["log"])))
    incidents = cache[case["log"]]
    incident = next(i for i in incidents if i["id"] == case["incident"])
    box = Toolbox(incidents, run_all(load_snapshot(case["host"])), kb_conn)
    words = case.get("expect_fix_mentions", [])

    out = {"id": case["id"], "type": incident["type"], "expected": sorted(case["expect_findings"])}
    fb = fallback_diagnosis(incident, box)["diagnosis"]
    out["fallback"] = {"linked": fb.linked_findings, "mentions_ok": mentions_ok(fb, words),
                       **score(fb.linked_findings, case["expect_findings"])}
    if chat is not None:
        start = time.perf_counter()
        res = run_agent(incident, box, chat, **({"model": model} if model else {}))
        d = res["diagnosis"]
        out["agent"] = {"linked": d.linked_findings, "mentions_ok": mentions_ok(d, words),
                        "source": res["source"], "steps": res["steps"], "blocked": res["blocked"],
                        "evidence": len(d.evidence_lines), "seconds": round(time.perf_counter() - start, 1),
                        **score(d.linked_findings, case["expect_findings"])}
    return out


def ids(xs):
    return ", ".join(xs) if xs else "none"


def repeat_summary(runs, model):
    """One line per repeat plus mean and range: the model samples, so one run is not enough."""
    rows = []
    for results in runs:
        a = [r["agent"] for r in results]
        own = [x for x in a if x["source"] == "agent"]
        rows.append({**totals(a), "accepted": len(own), "own": totals(own) if own else None})
    lines = [f"## {len(runs)} repeats ({model})", "",
             "| run | recall | precision | exact | answered by agent | agent-only recall | agent-only precision |",
             "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        o = r["own"]
        lines.append(f"| {i} | {r['recall']:.2f} | {r['precision']:.2f} | {r['exact']}/{r['n']} | {r['accepted']}/{r['n']} | "
                     + (f"{o['recall']:.2f} | {o['precision']:.2f} |" if o else "- | - |"))
    def span(key):
        v = [r[key] for r in rows]
        return f"{sum(v) / len(v):.2f} ({min(v):.2f}–{max(v):.2f})"
    ex = [r["exact"] for r in rows]
    lines.append(f"| **mean (range)** | {span('recall')} | {span('precision')} | "
                 f"{sum(ex) / len(ex):.1f} ({min(ex)}–{max(ex)}) | | | |")
    lines += ["", "Agent-only = scored only on cases where the guard accepted the agent's answer "
                  "(the overall row also counts fallback answers on the others).", ""]
    return "\n".join(lines)


def report(results, model=None, runs=None):
    lines = ["# Diagnosis agent benchmark", "",
             f"{len(results)} cases from `{CASES_FILE}`. Answer key decided before any run; "
             "scored on the configuration findings each diagnosis links (micro-averaged over check IDs).", ""]
    if runs and len(runs) > 1:
        lines += [repeat_summary(runs, model), "## Last run", ""]
    who = ["fallback"] + (["agent"] if "agent" in results[0] else [])
    lines += ["| | recall | precision | exact cases |", "|---|---|---|---|"]
    for w in who:
        t = totals([r[w] for r in results])
        name = f"agent ({model})" if w == "agent" and model else w
        lines.append(f"| {name} | {t['recall']:.2f} | {t['precision']:.2f} | {t['exact']}/{t['n']} |")
    if "agent" in who:
        a = [r["agent"] for r in results]
        lines += ["", f"Agent answers accepted by the guard: {sum(x['source'] == 'agent' for x in a)}/{len(a)} "
                      f"(the rest fell back to the template). Guard/tool rejections: {sum(x['blocked'] for x in a)}. "
                      f"Mean steps: {sum(x['steps'] for x in a) / len(a):.1f}. "
                      f"Mean time: {sum(x['seconds'] for x in a) / len(a):.1f} s."]
    lines += ["", "## Per case", ""]
    head = "| case | type | expected | fallback |"
    sep = "|---|---|---|---|"
    if "agent" in who:
        head += " agent | source | steps | blocked | evidence lines |"
        sep += "---|---|---|---|---|"
    lines += [head, sep]
    for r in results:
        mark = lambda x: ids(x["linked"]) + ("" if x["exact"] else " ✗") + ("" if x["mentions_ok"] else " (fix misses account)")
        row = f"| {r['id']} | {r['type']} | {ids(r['expected'])} | {mark(r['fallback'])} |"
        if "agent" in r:
            a = r["agent"]
            row += f" {mark(a)} | {a['source']} | {a['steps']} | {a['blocked']} | {a['evidence']} |"
        lines.append(row)
    lines += ["", "✗ = linked set differs from the answer key."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fallback-only", action="store_true")
    parser.add_argument("--model", help="Ollama model for the agent (default: the agent's AGENT_MODEL)")
    parser.add_argument("--out", default=OUT_FILE)
    parser.add_argument("--repeats", type=int, default=1)
    args = parser.parse_args()

    chat, model = None, None
    if not args.fallback_only:
        import ollama
        model = args.model or AGENT_MODEL
        chat = no_thinking_chat(ollama)

    conn = build_kb()
    cache, runs = {}, []
    for n in range(args.repeats if chat else 1):
        results = []
        for case in load_cases():
            r = run_case(case, conn, chat, cache, model)
            results.append(r)
            a = r.get("agent")
            print(f"[{n + 1}] {r['id']:<20} fallback {ids(r['fallback']['linked']):<24}"
                  + (f" agent {ids(a['linked'])} [{a['source']}, {a['steps']} steps, {a['seconds']} s]" if a else ""),
                  flush=True)
        runs.append(results)
    text = report(runs[-1], model, runs)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
