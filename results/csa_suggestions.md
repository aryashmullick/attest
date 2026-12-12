# CSA Cyber Essentials -> common controls: suggestions for review

For each of the 75 CSA requirements, the 9 controls ranked by embedding similarity
(`nomic-embed-text`, digest `0a109f422b47`, prefix `clustering:` on both sides). Run 2026-12-12.

These are suggestions, not mappings. A link counts only after a human accepts it and adds it to
`data/frameworks/csa_ce_2025.yaml`.

- Check against the 7 hand-mapped requirements, using CSA's own wording: recall@1 5/7,
  recall@3 5/7. Small n: a sanity check, not an accuracy figure.
- "close call": #1 beats #2 by less than 0.02, so the model cannot really tell them apart
  (33 of 75 rows). The threshold was set by looking at the 7 hand-mapped rows.
- The model always returns 3 controls, even when none fits. Many CSA requirements are about people
  and process (training, backups, incident response) that no host check covers; the right answer
  for those is "no control", which only the reviewer can give.
- How often each control is ranked #1: CC-01 6, CC-02 3, CC-03 4, CC-04 5, CC-05 7, CC-06 5, CC-07 39, CC-08 4, CC-09 2. One control winning far more often than
  the others is a sign it is matching generic wording, not meaning.

CSA text is not reproduced here (only IDs and scores).

| Clause | Mapped by hand | #1 | #2 | #3 | Gap #1-#2 | Flag |
|---|---|---|---|---|---|---|
| A.1.4 (a) |  | CC-07 0.71 | CC-05 0.69 | CC-01 0.68 | 0.015 | close call |
| A.1.4 (b) |  | CC-07 0.74 | CC-05 0.71 | CC-03 0.70 | 0.030 |  |
| A.1.4 (c) |  | CC-07 0.75 | CC-05 0.72 | CC-08 0.70 | 0.035 |  |
| A.1.4 (d) |  | CC-05 0.70 | CC-01 0.68 | CC-07 0.68 | 0.022 |  |
| A.1.4 (e) |  | CC-07 0.76 | CC-05 0.69 | CC-08 0.69 | 0.067 |  |
| A.2.4 (a) |  | CC-07 0.69 | CC-02 0.62 | CC-01 0.61 | 0.063 |  |
| A.2.4 (b) |  | CC-01 0.69 | CC-09 0.67 | CC-07 0.67 | 0.013 | close call |
| A.2.4 (c) |  | CC-07 0.65 | CC-01 0.60 | CC-04 0.59 | 0.051 |  |
| A.2.4 (d) |  | CC-07 0.67 | CC-05 0.60 | CC-02 0.59 | 0.068 |  |
| A.2.4 (e) |  | CC-07 0.72 | CC-08 0.65 | CC-01 0.64 | 0.073 |  |
| A.2.4 (f) |  | CC-07 0.77 | CC-04 0.72 | CC-05 0.71 | 0.046 |  |
| A.2.4 (g) |  | CC-07 0.72 | CC-08 0.69 | CC-04 0.68 | 0.038 |  |
| A.2.4 (h) |  | CC-07 0.73 | CC-04 0.72 | CC-05 0.70 | 0.006 | close call |
| A.2.4 (i) |  | CC-07 0.72 | CC-03 0.68 | CC-04 0.67 | 0.045 |  |
| A.2.4 (j) |  | CC-07 0.73 | CC-04 0.72 | CC-05 0.71 | 0.012 | close call |
| A.2.4 (k) |  | CC-07 0.74 | CC-04 0.72 | CC-05 0.71 | 0.019 | close call |
| A.2.4 (l) |  | CC-07 0.70 | CC-05 0.67 | CC-04 0.67 | 0.027 |  |
| A.3.4 (a) |  | CC-07 0.64 | CC-05 0.63 | CC-02 0.61 | 0.008 | close call |
| A.3.4 (b) |  | CC-07 0.65 | CC-03 0.64 | CC-05 0.63 | 0.011 | close call |
| A.3.4 (c) |  | CC-05 0.75 | CC-03 0.73 | CC-07 0.73 | 0.020 |  |
| A.3.4 (d) |  | CC-05 0.72 | CC-06 0.69 | CC-07 0.69 | 0.034 |  |
| A.3.4 (e) |  | CC-05 0.70 | CC-07 0.69 | CC-03 0.66 | 0.010 | close call |
| A.4.4 (a) |  | CC-07 0.79 | CC-08 0.77 | CC-01 0.72 | 0.020 |  |
| A.4.4 (b) |  | CC-07 0.78 | CC-05 0.76 | CC-08 0.73 | 0.025 |  |
| A.4.4 (c) |  | CC-07 0.81 | CC-08 0.77 | CC-05 0.77 | 0.046 |  |
| A.4.4 (d) |  | CC-01 0.74 | CC-05 0.72 | CC-07 0.72 | 0.020 |  |
| A.4.4 (e) | CC-06 | CC-06 0.82 | CC-09 0.76 | CC-07 0.70 | 0.066 |  |
| A.4.4 (f) |  | CC-06 0.84 | CC-03 0.76 | CC-07 0.76 | 0.079 |  |
| A.4.4 (g) |  | CC-06 0.75 | CC-01 0.73 | CC-09 0.72 | 0.023 |  |
| A.4.4 (h) |  | CC-07 0.76 | CC-05 0.76 | CC-04 0.75 | 0.008 | close call |
| A.4.4 (i) |  | CC-06 0.78 | CC-09 0.77 | CC-01 0.75 | 0.012 | close call |
| A.4.4 (j) |  | CC-05 0.73 | CC-08 0.71 | CC-07 0.71 | 0.017 | close call |
| A.5.4 (a) |  | CC-02 0.77 | CC-03 0.70 | CC-05 0.68 | 0.069 |  |
| A.5.4 (b) |  | CC-02 0.77 | CC-05 0.69 | CC-03 0.69 | 0.079 |  |
| A.5.4 (c) |  | CC-05 0.72 | CC-03 0.71 | CC-04 0.70 | 0.012 | close call |
| A.5.4 (d) | CC-04 | CC-04 0.76 | CC-05 0.75 | CC-01 0.73 | 0.013 | close call |
| A.5.4 (e) |  | CC-04 0.80 | CC-03 0.78 | CC-02 0.78 | 0.016 | close call |
| A.5.4 (f) |  | CC-02 0.75 | CC-04 0.74 | CC-03 0.72 | 0.007 | close call |
| A.5.4 (g) |  | CC-04 0.75 | CC-05 0.75 | CC-09 0.73 | 0.009 | close call |
| A.5.4 (h) |  | CC-05 0.71 | CC-07 0.67 | CC-03 0.67 | 0.036 |  |
| A.5.4 (i) |  | CC-07 0.71 | CC-05 0.69 | CC-09 0.69 | 0.017 | close call |
| A.5.4 (j) |  | CC-01 0.76 | CC-03 0.75 | CC-04 0.74 | 0.015 | close call |
| A.5.4 (k) |  | CC-03 0.68 | CC-02 0.68 | CC-08 0.67 | 0.001 | close call |
| A.5.4 (l) | CC-03 | CC-03 0.83 | CC-02 0.77 | CC-01 0.75 | 0.061 |  |
| A.5.4 (m) | CC-08 | CC-08 0.86 | CC-03 0.80 | CC-01 0.80 | 0.057 |  |
| A.5.4 (n) |  | CC-03 0.88 | CC-02 0.85 | CC-05 0.80 | 0.026 |  |
| A.5.4 (o) |  | CC-01 0.75 | CC-05 0.74 | CC-04 0.74 | 0.011 | close call |
| A.5.4 (p) |  | CC-03 0.75 | CC-01 0.75 | CC-04 0.75 | 0.001 | close call |
| A.6.4 (a) |  | CC-07 0.78 | CC-01 0.74 | CC-03 0.73 | 0.043 |  |
| A.6.4 (b) | CC-09 | CC-01 0.76 | CC-06 0.75 | CC-04 0.75 | 0.006 | close call |
| A.6.4 (c) | CC-09 | CC-07 0.74 | CC-04 0.73 | CC-06 0.72 | 0.002 | close call |
| A.6.4 (d) |  | CC-07 0.73 | CC-05 0.71 | CC-04 0.70 | 0.023 |  |
| A.6.4 (e) |  | CC-07 0.70 | CC-09 0.69 | CC-01 0.67 | 0.015 | close call |
| A.6.4 (f) |  | CC-06 0.80 | CC-07 0.78 | CC-04 0.76 | 0.024 |  |
| A.6.4 (g) |  | CC-08 0.82 | CC-01 0.75 | CC-05 0.74 | 0.071 |  |
| A.6.4 (h) |  | CC-08 0.76 | CC-07 0.75 | CC-01 0.73 | 0.011 | close call |
| A.6.4 (i) |  | CC-04 0.79 | CC-08 0.79 | CC-01 0.78 | 0.006 | close call |
| A.6.4 (j) |  | CC-01 0.71 | CC-07 0.69 | CC-09 0.69 | 0.016 | close call |
| A.7.4 (a) |  | CC-07 0.80 | CC-04 0.74 | CC-05 0.71 | 0.057 |  |
| A.7.4 (b) |  | CC-07 0.76 | CC-04 0.71 | CC-08 0.68 | 0.055 |  |
| A.7.4 (c) | CC-07 | CC-07 0.76 | CC-04 0.71 | CC-08 0.67 | 0.057 |  |
| A.7.4 (d) |  | CC-07 0.71 | CC-04 0.69 | CC-01 0.69 | 0.021 |  |
| A.8.4 (a) |  | CC-07 0.70 | CC-05 0.67 | CC-08 0.67 | 0.027 |  |
| A.8.4 (b) |  | CC-07 0.72 | CC-08 0.69 | CC-01 0.68 | 0.030 |  |
| A.8.4 (c) |  | CC-07 0.78 | CC-04 0.72 | CC-08 0.72 | 0.056 |  |
| A.8.4 (d) |  | CC-07 0.77 | CC-04 0.71 | CC-08 0.70 | 0.060 |  |
| A.8.4 (e) |  | CC-07 0.72 | CC-01 0.71 | CC-04 0.70 | 0.011 | close call |
| A.8.4 (f) |  | CC-04 0.78 | CC-05 0.77 | CC-03 0.76 | 0.005 | close call |
| A.8.4 (g) |  | CC-07 0.74 | CC-04 0.71 | CC-03 0.69 | 0.032 |  |
| A.8.4 (h) |  | CC-07 0.76 | CC-08 0.70 | CC-01 0.70 | 0.058 |  |
| A.8.4 (i) |  | CC-07 0.76 | CC-08 0.73 | CC-04 0.71 | 0.034 |  |
| A.9.4 (a) |  | CC-08 0.69 | CC-07 0.68 | CC-06 0.67 | 0.009 | close call |
| A.9.4 (b) |  | CC-09 0.70 | CC-06 0.68 | CC-07 0.68 | 0.014 | close call |
| A.9.4 (c) |  | CC-09 0.67 | CC-08 0.66 | CC-07 0.65 | 0.011 | close call |
| A.9.4 (d) |  | CC-07 0.68 | CC-08 0.68 | CC-06 0.67 | 0.003 | close call |
