import json

MARKS = {"pass": "PASS", "fail": "FAIL", "error": "ERR ", "not_applicable": "N/A "}


def summarize(results):
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return counts


def _mark(status):
    return MARKS.get(status, status)


def format_table(registry, results, source, card=None, controls=None):
    lines = [f"Attest scan: {source}", "", "Checks"]
    for entry, r in zip(registry, results):
        lines.append(f"  [{_mark(r['status'])}]  {r['id']:<8} {entry['title']}")
    counts = summarize(results)
    lines.append(
        f"  {counts.get('pass', 0)}/{len(results)} passed"
        f" · {counts.get('fail', 0)} failed"
        f" · {counts.get('error', 0)} could not be checked"
    )

    if card:
        names = {c["id"]: c["name"] for c in (controls or [])}
        lines += ["", "Common controls"]
        for cc, st in card["controls"].items():
            lines.append(f"  [{_mark(st)}]  {cc:<8} {names.get(cc, '')}")
        for fw in card["frameworks"]:
            c = fw["counts"]
            lines += ["", f"{fw['name']}: {c.get('pass', 0)}/{fw['assessed']} met"
                          f"  (covers {fw['assessed']} of {fw['total_requirements']} requirements; not a compliance verdict)"]
            for req, st in fw["requirements"].items():
                text = fw.get("texts", {}).get(req, "")
                if len(text) > 70:
                    text = text[:67] + "..."
                lines.append(f"  [{_mark(st)}]  {req:<10} {text}")
    return "\n".join(lines)


def format_json(registry, results, source, card=None, controls=None):
    findings = [dict(r, title=e["title"]) for e, r in zip(registry, results)]
    out = {"source": source, "summary": summarize(results), "findings": findings}
    if card:
        out.update(card)
    return json.dumps(out, indent=2)
