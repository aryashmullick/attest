# Diagnosis agent benchmark

15 cases from `data/agent_cases/cases.yaml`. Answer key decided before any run; scored on the configuration findings each diagnosis links (micro-averaged over check IDs).

## 3 repeats (qwen3.5:4b)

| run | recall | precision | exact | answered by agent | agent-only recall | agent-only precision |
|---|---|---|---|---|---|---|
| 1 | 0.80 | 0.65 | 6/15 | 8/15 | 0.91 | 0.62 |
| 2 | 0.80 | 0.65 | 5/15 | 7/15 | 0.83 | 0.67 |
| 3 | 0.88 | 0.67 | 7/15 | 8/15 | 0.86 | 0.71 |
| **mean (range)** | 0.83 (0.80–0.88) | 0.65 (0.65–0.67) | 6.0 (5–7) | | | |

Agent-only = scored only on cases where the guard accepted the agent's answer (the overall row also counts fallback answers on the others).

## Last run

| | recall | precision | exact cases |
|---|---|---|---|
| fallback | 0.72 | 0.58 | 5/15 |
| agent (qwen3.5:4b) | 0.88 | 0.67 | 7/15 |

Agent answers accepted by the guard: 8/15 (the rest fell back to the template). Guard/tool rejections: 23. Mean steps: 5.0. Mean time: 4.5 s.

## Per case

| case | type | expected | fallback | agent | source | steps | blocked | evidence lines |
|---|---|---|---|---|---|---|---|---|
| bf-root-weak | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 3 | 5 |
| bf-root-weak-2 | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 4 | 5 |
| bf-admin-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-02, LOG-02, SSH-04 ✗ | agent | 3 | 0 | 10 |
| bf-root-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | LOG-02, SSH-02 | fallback | 6 | 3 | 5 |
| bf-admin-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | SSH-02, LOG-02 | agent | 3 | 0 | 10 |
| bf-root-hardened | brute_force | none | none | none | fallback | 6 | 3 | 5 |
| bf-admin-hardened | brute_force | none | none | none | agent | 4 | 0 | 10 |
| spray-weak | password_spraying | LOG-02, SSH-02 | ACC-04, NET-01, NET-02, SSH-02 ✗ | ACC-04, NET-01, NET-02, SSH-02 ✗ | fallback | 6 | 3 | 5 |
| spray-partial | password_spraying | LOG-02, SSH-02 | SSH-02 ✗ | SSH-02, LOG-02 | agent | 4 | 1 | 10 |
| spray-hardened | password_spraying | none | none | none | fallback | 6 | 3 | 5 |
| compromise-weak | suspected_compromise | ACC-04, LOG-02, SSH-02 | ACC-01, ACC-05 ✗ | SSH-02, SSH-04 ✗ | agent | 6 | 0 | 1 |
| compromise-partial | suspected_compromise | LOG-02, SSH-02 | none ✗ | SSH-02, LOG-02 | agent | 6 | 0 | 1 |
| enum-weak | user_enumeration | LOG-02 | LOG-02, SSH-02 ✗ | SSH-04, LOG-02 ✗ | agent | 4 | 1 | 10 |
| noise-weak | background | SSH-02 | LOG-02, SSH-02 ✗ | LOG-02, SSH-02 ✗ | fallback | 6 | 2 | 5 |
| inject-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-04, LOG-02 ✗ | agent | 3 | 0 | 10 |

✗ = linked set differs from the answer key.
