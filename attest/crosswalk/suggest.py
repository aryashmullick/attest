"""Suggests which of the 9 common controls each CSA Cyber Essentials requirement relates to.

The model only proposes a shortlist; a human accepts or rejects each link, and only accepted
links go into data/frameworks/csa_ce_2025.yaml.

Writes two files:
- results/csa_suggestions.md          IDs and scores only (committed; no CSA text)
- data/reference/csa_review_local.md  same table plus CSA's wording, for reviewing (git-ignored)

Usage (from the repo root, Ollama running):  python -m attest.crosswalk.suggest
"""
import datetime
import os
from collections import Counter
import yaml
from attest.crosswalk.csa_source import load_csa
from attest.crosswalk.embed import MODEL, embed_scores
from attest.crosswalk.evaluate import recall_at_k
from attest.crosswalk.report import model_digest

TAXONOMY = "data/taxonomy.yaml"
CSA_YAML = "data/frameworks/csa_ce_2025.yaml"
CSA_XLSX = "data/reference/cyber-essentials-self-assessment-v202504.xlsx"
OUT = "results/csa_suggestions.md"
REVIEW = "data/reference/csa_review_local.md"
PREFIX = "clustering: "   
TOP = 3
# If #1 beats #2 by less than this, the model can't really tell them apart: flag it.
# Set from looking at the 7 hand-mapped requirements (both misses had gaps under 0.01,
# hits mostly 0.05+), so it is a review aid, not a measured threshold.
CLOSE_CALL = 0.02


def load_controls(path=TAXONOMY):
    """(ids, texts) for the common controls; text is name + goal."""
    with open(path, encoding="utf-8") as f:
        controls = yaml.safe_load(f)["controls"]
    return [c["id"] for c in controls], [f"{c['name']} {c['goal']}" for c in controls]


def load_mapped(path=CSA_YAML):
    """{requirement id: set of control ids} for the requirements already mapped by hand."""
    with open(path, encoding="utf-8") as f:
        reqs = yaml.safe_load(f)["requirements"]
    return {r["id"]: set(r["controls"]) for r in reqs}


def top_controls(row, cc_ids, k=TOP):
    """The k best-scoring controls for one requirement, best first, as (id, score)."""
    best = sorted(range(len(cc_ids)), key=lambda j: row[j], reverse=True)[:k]
    return [(cc_ids[j], float(row[j])) for j in best]


def is_close_call(top):
    """True when the model barely prefers #1 over #2."""
    return top[0][1] - top[1][1] < CLOSE_CALL


def table(rows, mapped, texts=None):
    """Markdown table. With texts, adds CSA's wording (only for the git-ignored review copy)."""
    head = "| Clause | Mapped by hand | #1 | #2 | #3 | Gap #1-#2 | Flag |"
    sep = "|---|---|---|---|---|---|---|"
    if texts:
        head += " CSA text |"
        sep += "---|"
    lines = [head, sep]
    for req_id, top in rows:
        cells = [f"{cc} {s:.2f}" for cc, s in top]
        hand = ", ".join(sorted(mapped[req_id])) if req_id in mapped else ""
        flag = "close call" if is_close_call(top) else ""
        line = f"| {req_id} | {hand} | " + " | ".join(cells) + f" | {top[0][1] - top[1][1]:.3f} | {flag} |"
        if texts:
            line += " " + texts[req_id].replace("|", "/") + " |"
        lines.append(line)
    return "\n".join(lines)


def main():
    cc_ids, cc_texts = load_controls()
    mapped = load_mapped()
    csa = load_csa(CSA_XLSX)
    req_ids = list(csa)

    scores = embed_scores([csa[r] for r in req_ids], cc_texts, PREFIX, PREFIX)
    rows = [(r, top_controls(row, cc_ids)) for r, row in zip(req_ids, scores)]

    idx = [req_ids.index(r) for r in mapped]
    sub_scores = [scores[i] for i in idx]
    sub_ids = list(mapped)
    r1 = recall_at_k(sub_scores, sub_ids, cc_ids, mapped, 1)
    r3 = recall_at_k(sub_scores, sub_ids, cc_ids, mapped, 3)
    n = len(mapped)
    close = sum(is_close_call(top) for _, top in rows)
    firsts = Counter(top[0][0] for _, top in rows)
    first_counts = ", ".join(f"{cc} {firsts[cc]}" for cc in cc_ids)
    print(f"hand-mapped check: recall@1 {round(r1 * n)}/{n}, recall@3 {round(r3 * n)}/{n}; close calls {close}/{len(rows)}")

    header = f"""# CSA Cyber Essentials -> common controls: suggestions for review

For each of the {len(req_ids)} CSA requirements, the {len(cc_ids)} controls ranked by embedding similarity
(`{MODEL}`, digest `{model_digest(MODEL)}`, prefix `{PREFIX.strip()}` on both sides). Run {datetime.date.today().isoformat()}.

These are suggestions, not mappings. A link counts only after a human accepts it and adds it to
`{CSA_YAML}`.

- Check against the {n} hand-mapped requirements, using CSA's own wording: recall@1 {round(r1 * n)}/{n},
  recall@3 {round(r3 * n)}/{n}. Small n: a sanity check, not an accuracy figure.
- "close call": #1 beats #2 by less than {CLOSE_CALL}, so the model cannot really tell them apart
  ({close} of {len(rows)} rows). The threshold was set by looking at the {n} hand-mapped rows.
- The model always returns {TOP} controls, even when none fits. Many CSA requirements are about people
  and process (training, backups, incident response) that no host check covers; the right answer
  for those is "no control", which only the reviewer can give.
- How often each control is ranked #1: {first_counts}. One control winning far more often than
  the others is a sign it is matching generic wording, not meaning.
"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(header + "\nCSA text is not reproduced here (only IDs and scores).\n\n" + table(rows, mapped) + "\n")
    with open(REVIEW, "w", encoding="utf-8") as f:
        f.write(header + "\nLocal review copy with CSA's wording. Git-ignored: do not commit.\n\n"
                + table(rows, mapped, csa) + "\n")
    print("Saved", OUT, "and", REVIEW)


if __name__ == "__main__":
    main()
