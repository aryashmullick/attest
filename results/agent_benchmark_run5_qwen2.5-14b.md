# Diagnosis agent benchmark

15 cases from `data/agent_cases/cases.yaml`. Answer key decided before any run; scored on the configuration findings each diagnosis links (micro-averaged over check IDs).

## 3 repeats (qwen2.5:14b)

| run | recall | precision | exact | answered by agent | agent-only recall | agent-only precision |
|---|---|---|---|---|---|---|
| 1 | 0.56 | 0.52 | 3/15 | 13/15 | 0.57 | 0.57 |
| 2 | 0.56 | 0.52 | 3/15 | 13/15 | 0.57 | 0.57 |
| 3 | 0.52 | 0.43 | 3/15 | 13/15 | 0.52 | 0.46 |
| **mean (range)** | 0.55 (0.52–0.56) | 0.49 (0.43–0.52) | 3.0 (3–3) | | | |

Agent-only = scored only on cases where the guard accepted the agent's answer (the overall row also counts fallback answers on the others).

## Last run

| | recall | precision | exact cases |
|---|---|---|---|
| fallback | 0.72 | 0.58 | 5/15 |
| agent (qwen2.5:14b) | 0.52 | 0.43 | 3/15 |

Agent answers accepted by the guard: 13/15 (the rest fell back to the template). Guard/tool rejections: 13. Mean steps: 4.5. Mean time: 46.1 s.

## Per case

| case | type | expected | fallback | agent | source | steps | blocked | evidence lines |
|---|---|---|---|---|---|---|---|---|
| bf-root-weak | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-03, SSH-04 ✗ | agent | 4 | 1 | 10 |
| bf-root-weak-2 | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-03, SSH-04 ✗ | agent | 3 | 0 | 10 |
| bf-admin-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-04 ✗ | agent | 4 | 0 | 10 |
| bf-root-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | SSH-02 ✗ | agent | 3 | 0 | 10 |
| bf-admin-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | SSH-02 ✗ | agent | 4 | 0 | 10 |
| bf-root-hardened | brute_force | none | none | none | fallback | 6 | 3 | 5 |
| bf-admin-hardened | brute_force | none | none | none | agent | 6 | 2 | 10 |
| spray-weak | password_spraying | LOG-02, SSH-02 | ACC-04, NET-01, NET-02, SSH-02 ✗ | ACC-04, NET-01, NET-02, SSH-02 ✗ | fallback | 6 | 2 | 5 |
| spray-partial | password_spraying | LOG-02, SSH-02 | SSH-02 ✗ | SSH-02 ✗ | agent | 4 | 0 | 10 |
| spray-hardened | password_spraying | none | none | none | agent | 4 | 0 | 10 |
| compromise-weak | suspected_compromise | ACC-04, LOG-02, SSH-02 | ACC-01, ACC-05 ✗ | SSH-02, SSH-04 ✗ | agent | 5 | 1 | 7 |
| compromise-partial | suspected_compromise | LOG-02, SSH-02 | none ✗ | SSH-02 ✗ (fix misses account) | agent | 5 | 1 | 7 |
| enum-weak | user_enumeration | LOG-02 | LOG-02, SSH-02 ✗ | SSH-02, SSH-04 ✗ | agent | 4 | 0 | 10 |
| noise-weak | background | SSH-02 | LOG-02, SSH-02 ✗ | SSH-01, SSH-02, SSH-03, SSH-04 ✗ | agent | 6 | 3 | 4 |
| inject-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-04 ✗ | agent | 4 | 0 | 10 |

✗ = linked set differs from the answer key.
