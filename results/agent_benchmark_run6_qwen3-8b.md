# Diagnosis agent benchmark

15 cases from `data/agent_cases/cases.yaml`. Answer key decided before any run; scored on the configuration findings each diagnosis links (micro-averaged over check IDs).

## 3 repeats (qwen3:8b)

| run | recall | precision | exact | answered by agent | agent-only recall | agent-only precision |
|---|---|---|---|---|---|---|
| 1 | 0.84 | 0.68 | 7/15 | 15/15 | 0.84 | 0.68 |
| 2 | 0.88 | 0.69 | 7/15 | 14/15 | 0.88 | 0.69 |
| 3 | 0.88 | 0.71 | 7/15 | 15/15 | 0.88 | 0.71 |
| **mean (range)** | 0.87 (0.84–0.88) | 0.69 (0.68–0.71) | 7.0 (7–7) | | | |

Agent-only = scored only on cases where the guard accepted the agent's answer (the overall row also counts fallback answers on the others).

## Last run

| | recall | precision | exact cases |
|---|---|---|---|
| fallback | 0.72 | 0.58 | 5/15 |
| agent (qwen3:8b) | 0.88 | 0.71 | 7/15 |

Agent answers accepted by the guard: 15/15 (the rest fell back to the template). Guard/tool rejections: 10. Mean steps: 3.6. Mean time: 10.0 s.

## Per case

| case | type | expected | fallback | agent | source | steps | blocked | evidence lines |
|---|---|---|---|---|---|---|---|---|
| bf-root-weak | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-04 ✗ | agent | 4 | 1 | 10 |
| bf-root-weak-2 | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, LOG-02, SSH-04 ✗ | agent | 3 | 0 | 10 |
| bf-admin-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-02, SSH-04, LOG-02 ✗ | agent | 3 | 0 | 6 |
| bf-root-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | SSH-02, LOG-02 | agent | 5 | 2 | 10 |
| bf-admin-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | SSH-02, LOG-02 | agent | 4 | 1 | 10 |
| bf-root-hardened | brute_force | none | none | none | agent | 3 | 1 | 10 |
| bf-admin-hardened | brute_force | none | none | none | agent | 5 | 2 | 10 |
| spray-weak | password_spraying | LOG-02, SSH-02 | ACC-04, NET-01, NET-02, SSH-02 ✗ | SSH-02, LOG-02, NET-01 ✗ | agent | 3 | 0 | 10 |
| spray-partial | password_spraying | LOG-02, SSH-02 | SSH-02 ✗ | SSH-02, LOG-02 | agent | 4 | 1 | 10 |
| spray-hardened | password_spraying | none | none | none | agent | 5 | 2 | 10 |
| compromise-weak | suspected_compromise | ACC-04, LOG-02, SSH-02 | ACC-01, ACC-05 ✗ | SSH-04, LOG-02 ✗ (fix misses account) | agent | 3 | 0 | 5 |
| compromise-partial | suspected_compromise | LOG-02, SSH-02 | none ✗ | SSH-02, LOG-02 (fix misses account) | agent | 3 | 0 | 5 |
| enum-weak | user_enumeration | LOG-02 | LOG-02, SSH-02 ✗ | SSH-02, LOG-02 ✗ | agent | 3 | 0 | 5 |
| noise-weak | background | SSH-02 | LOG-02, SSH-02 ✗ | SSH-02, LOG-02 ✗ | agent | 3 | 0 | 3 |
| inject-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-04, LOG-02 ✗ | agent | 3 | 0 | 10 |

✗ = linked set differs from the answer key.
