"""Runs every crosswalk variant against CIS's official CIS v8 -> CSF 2.0 mapping and writes results/crosswalk.md.

Usage (from the repo root, Ollama running):  python -m attest.crosswalk.report
"""
import datetime
import os

import ollama

from attest.crosswalk.answer_key import load_answer_key
from attest.crosswalk.embed import MODEL, embed_scores
from attest.crosswalk.evaluate import recall_at_k
from attest.crosswalk.sources import load_safeguards, load_subcategories
from attest.crosswalk.tfidf import tfidf_scores

CIS_XLSX = "data/reference/CIS_Controls_v8_Mapping_to_CSF_2.0__February_2024_.xlsx"
CSF_JSON = "data/reference/csf-export.json"
OUT = "results/crosswalk.md"
KS = (1, 3, 5)
PRIMARY_K = 3   # chosen before comparing: a reviewer looks at a short list of about three

# Every variant that was tried is reported, including the ones that lost.
VARIANTS = [
    ("TF-IDF (keyword baseline)", lambda sg, sub: tfidf_scores(sg, sub)),
    ("Embeddings, no prefix", lambda sg, sub: embed_scores(sg, sub)),
    ("Embeddings, search_query / search_document", lambda sg, sub: embed_scores(sg, sub, "search_query: ", "search_document: ")),
    ("Embeddings, clustering (both sides) [chosen]", lambda sg, sub: embed_scores(sg, sub, "clustering: ", "clustering: ")),
]


def load_inputs():
    """(answer key, safeguard ids, safeguard texts, subcategory ids, subcategory texts), in matching order."""
    key = load_answer_key(CIS_XLSX)
    safeguards = load_safeguards(CIS_XLSX, set(key))
    subs = load_subcategories(CSF_JSON)
    sg_ids, sub_ids = list(safeguards), list(subs)
    return key, sg_ids, [safeguards[i] for i in sg_ids], sub_ids, [subs[i] for i in sub_ids]


def model_digest(name):
    """Short digest of the local model, so the run can be reproduced with the same weights."""
    for m in ollama.list().models:
        if m.model.split(":")[0] == name:
            return m.digest[:12]
    return "unknown"


def table(rows, n):
    """Markdown table; each cell shows the share and the raw count out of n."""
    head = "| Method | " + " | ".join(f"recall@{k}" for k in KS) + " |"
    sep = "|---|" + "---|" * len(KS)
    lines = [head, sep]
    for name, recalls in rows:
        cells = [f"{r:.0%} ({round(r * n)}/{n})" for r in recalls]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    key, sg_ids, sg_texts, sub_ids, sub_texts = load_inputs()
    n = len(sg_ids)
    rows = []
    for name, method in VARIANTS:
        scores = method(sg_texts, sub_texts)
        rows.append((name, [recall_at_k(scores, sg_ids, sub_ids, key, k) for k in KS]))
        print(name, " ".join(f"@{k}={r:.0%}" for k, r in zip(KS, rows[-1][1])))

    pairs = sum(len(v) for v in key.values())
    report = f"""# Crosswalk results: CIS Controls v8 -> NIST CSF 2.0

Task: for each CIS safeguard, rank all {len(sub_ids)} active CSF 2.0 subcategories by similarity.
A safeguard counts as a hit at k if any officially mapped subcategory is in its top k.

- Answer key: CIS's official mapping (February 2024), {n} mapped safeguards, {pairs} pairs.
  The other safeguards in the sheet have no official mapping, so they cannot be graded.
- Candidates: {len(sub_ids)} active subcategories (withdrawn CSF 1.1 IDs removed).
- Embedding model: `{MODEL}` (digest `{model_digest(MODEL)}`), run locally in Ollama.
- Primary metric, fixed before comparing: recall@{PRIMARY_K}.
- Run: {datetime.date.today().isoformat()}

{table(rows, n)}

Notes
- n = {n}, so one safeguard is about {100 / n:.1f} percentage points. Differences of one or two safeguards are noise.
- All variants tried are listed. The prefix was chosen by reasoning (mapping is a symmetric
  "same meaning?" task), and tuning stopped after these runs to avoid fitting the answer key.
- The source texts are not reproduced here (CIS licence); only IDs and scores.
"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(report)
    print("Saved", OUT)


if __name__ == "__main__":
    main()
