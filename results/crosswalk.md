# Crosswalk results: CIS Controls v8 -> NIST CSF 2.0

Task: for each CIS safeguard, rank all 106 active CSF 2.0 subcategories by similarity.
A safeguard counts as a hit at k if any officially mapped subcategory is in its top k.

- Answer key: CIS's official mapping (February 2024), 45 mapped safeguards, 57 pairs.
  The other safeguards in the sheet have no official mapping, so they cannot be graded.
- Candidates: 106 active subcategories (withdrawn CSF 1.1 IDs removed).
- Embedding model: `nomic-embed-text` (digest `0a109f422b47`), run locally in Ollama.
- Primary metric, fixed before comparing: recall@3.
- Run: 2026-12-12

| Method | recall@1 | recall@3 | recall@5 |
|---|---|---|---|
| TF-IDF (keyword baseline) | 33% (15/45) | 47% (21/45) | 56% (25/45) |
| Embeddings, no prefix | 47% (21/45) | 60% (27/45) | 71% (32/45) |
| Embeddings, search_query / search_document | 36% (16/45) | 62% (28/45) | 69% (31/45) |
| Embeddings, clustering (both sides) [chosen] | 47% (21/45) | 62% (28/45) | 69% (31/45) |

Notes
- n = 45, so one safeguard is about 2.2 percentage points. Differences of one or two safeguards are noise.
- All variants tried are listed. The prefix was chosen by reasoning (mapping is a symmetric
  "same meaning?" task), and tuning stopped after these runs to avoid fitting the answer key.
- The source texts are not reproduced here (CIS licence); only IDs and scores.
