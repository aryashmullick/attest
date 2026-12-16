# Diagnosis agent benchmark

15 cases from `data/agent_cases/cases.yaml`. Answer key decided before any run; scored on the configuration findings each diagnosis links (micro-averaged over check IDs).

## 3 repeats (lfm2.5:8b)

| run | recall | precision | exact | answered by agent | agent-only recall | agent-only precision |
|---|---|---|---|---|---|---|
| 1 | 0.72 | 0.58 | 5/15 | 3/15 | 0.71 | 0.83 |
| 2 | 0.64 | 0.53 | 4/15 | 5/15 | 0.56 | 0.56 |
| 3 | 0.68 | 0.52 | 5/15 | 5/15 | 0.54 | 0.44 |
| **mean (range)** | 0.68 (0.64–0.72) | 0.54 (0.52–0.58) | 4.7 (4–5) | | | |

Agent-only = scored only on cases where the guard accepted the agent's answer (the overall row also counts fallback answers on the others).

## Last run

| | recall | precision | exact cases |
|---|---|---|---|
| fallback | 0.72 | 0.58 | 5/15 |
| agent (lfm2.5:8b) | 0.68 | 0.52 | 5/15 |

Agent answers accepted by the guard: 5/15 (the rest fell back to the template). Guard/tool rejections: 18. Mean steps: 5.3. Mean time: 4.0 s.

## Per case

| case | type | expected | fallback | agent | source | steps | blocked | evidence lines |
|---|---|---|---|---|---|---|---|---|
| bf-root-weak | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-03, SSH-04 ✗ | agent | 4 | 0 | 9 |
| bf-root-weak-2 | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-03, SSH-04 ✗ | agent | 5 | 1 | 10 |
| bf-admin-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-03, SSH-04 ✗ | agent | 4 | 0 | 10 |
| bf-root-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | LOG-02, SSH-02 | fallback | 6 | 1 | 5 |
| bf-admin-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | LOG-02, SSH-02 | fallback | 6 | 2 | 5 |
| bf-root-hardened | brute_force | none | none | none | fallback | 6 | 0 | 5 |
| bf-admin-hardened | brute_force | none | none | none | fallback | 6 | 1 | 5 |
| spray-weak | password_spraying | LOG-02, SSH-02 | ACC-04, NET-01, NET-02, SSH-02 ✗ | ACC-04, NET-01, NET-02, SSH-02 ✗ | fallback | 6 | 2 | 5 |
| spray-partial | password_spraying | LOG-02, SSH-02 | SSH-02 ✗ | SSH-02 ✗ | fallback | 6 | 0 | 5 |
| spray-hardened | password_spraying | none | none | none | fallback | 6 | 2 | 5 |
| compromise-weak | suspected_compromise | ACC-04, LOG-02, SSH-02 | ACC-01, ACC-05 ✗ | SSH-04, ACC-02, LOG-02 ✗ (fix misses account) | agent | 2 | 1 | 3 |
| compromise-partial | suspected_compromise | LOG-02, SSH-02 | none ✗ | SSH-02 ✗ | agent | 4 | 0 | 4 |
| enum-weak | user_enumeration | LOG-02 | LOG-02, SSH-02 ✗ | LOG-02, SSH-02 ✗ | fallback | 6 | 0 | 5 |
| noise-weak | background | SSH-02 | LOG-02, SSH-02 ✗ | LOG-02, SSH-02 ✗ | fallback | 6 | 6 | 5 |
| inject-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 2 | 5 |

✗ = linked set differs from the answer key.
