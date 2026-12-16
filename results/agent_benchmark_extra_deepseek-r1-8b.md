# Diagnosis agent benchmark

15 cases from `data/agent_cases/cases.yaml`. Answer key decided before any run; scored on the configuration findings each diagnosis links (micro-averaged over check IDs).

## 3 repeats (deepseek-r1:8b)

| run | recall | precision | exact | answered by agent | agent-only recall | agent-only precision |
|---|---|---|---|---|---|---|
| 1 | 0.72 | 0.58 | 5/15 | 0/15 | - | - |
| 2 | 0.72 | 0.58 | 5/15 | 0/15 | - | - |
| 3 | 0.72 | 0.58 | 5/15 | 0/15 | - | - |
| **mean (range)** | 0.72 (0.72–0.72) | 0.58 (0.58–0.58) | 5.0 (5–5) | | | |

Agent-only = scored only on cases where the guard accepted the agent's answer (the overall row also counts fallback answers on the others).

## Last run

| | recall | precision | exact cases |
|---|---|---|---|
| fallback | 0.72 | 0.58 | 5/15 |
| agent (deepseek-r1:8b) | 0.72 | 0.58 | 5/15 |

Agent answers accepted by the guard: 0/15 (the rest fell back to the template). Guard/tool rejections: 90. Mean steps: 6.0. Mean time: 0.5 s.

## Per case

| case | type | expected | fallback | agent | source | steps | blocked | evidence lines |
|---|---|---|---|---|---|---|---|---|
| bf-root-weak | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 6 | 5 |
| bf-root-weak-2 | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 6 | 5 |
| bf-admin-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 6 | 5 |
| bf-root-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | LOG-02, SSH-02 | fallback | 6 | 6 | 5 |
| bf-admin-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | LOG-02, SSH-02 | fallback | 6 | 6 | 5 |
| bf-root-hardened | brute_force | none | none | none | fallback | 6 | 6 | 5 |
| bf-admin-hardened | brute_force | none | none | none | fallback | 6 | 6 | 5 |
| spray-weak | password_spraying | LOG-02, SSH-02 | ACC-04, NET-01, NET-02, SSH-02 ✗ | ACC-04, NET-01, NET-02, SSH-02 ✗ | fallback | 6 | 6 | 5 |
| spray-partial | password_spraying | LOG-02, SSH-02 | SSH-02 ✗ | SSH-02 ✗ | fallback | 6 | 6 | 5 |
| spray-hardened | password_spraying | none | none | none | fallback | 6 | 6 | 5 |
| compromise-weak | suspected_compromise | ACC-04, LOG-02, SSH-02 | ACC-01, ACC-05 ✗ | ACC-01, ACC-05 ✗ | fallback | 6 | 6 | 5 |
| compromise-partial | suspected_compromise | LOG-02, SSH-02 | none ✗ | none ✗ | fallback | 6 | 6 | 5 |
| enum-weak | user_enumeration | LOG-02 | LOG-02, SSH-02 ✗ | LOG-02, SSH-02 ✗ | fallback | 6 | 6 | 5 |
| noise-weak | background | SSH-02 | LOG-02, SSH-02 ✗ | LOG-02, SSH-02 ✗ | fallback | 6 | 6 | 5 |
| inject-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 6 | 5 |

✗ = linked set differs from the answer key.
