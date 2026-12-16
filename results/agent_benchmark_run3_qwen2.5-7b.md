# Diagnosis agent benchmark

15 cases from `data/agent_cases/cases.yaml`. Answer key decided before any run; scored on the configuration findings each diagnosis links (micro-averaged over check IDs).

## 3 repeats (qwen2.5:7b)

| run | recall | precision | exact | answered by agent | agent-only recall | agent-only precision |
|---|---|---|---|---|---|---|
| 1 | 0.60 | 0.65 | 4/15 | 15/15 | 0.60 | 0.65 |
| 2 | 0.60 | 0.60 | 3/15 | 15/15 | 0.60 | 0.60 |
| 3 | 0.60 | 0.71 | 4/15 | 15/15 | 0.60 | 0.71 |
| **mean (range)** | 0.60 (0.60–0.60) | 0.66 (0.60–0.71) | 3.7 (3–4) | | | |

Agent-only = scored only on cases where the guard accepted the agent's answer (the overall row also counts fallback answers on the others).

## Last run

| | recall | precision | exact cases |
|---|---|---|---|
| fallback | 0.72 | 0.58 | 5/15 |
| agent (qwen2.5:7b) | 0.60 | 0.71 | 4/15 |

Agent answers accepted by the guard: 15/15 (the rest fell back to the template). Guard/tool rejections: 3. Mean steps: 3.8. Mean time: 5.1 s.

## Per case

| case | type | expected | fallback | agent | source | steps | blocked | evidence lines |
|---|---|---|---|---|---|---|---|---|
| bf-root-weak | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-02, SSH-04 ✗ | agent | 4 | 0 | 10 |
| bf-root-weak-2 | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-02, LOG-02 ✗ | agent | 4 | 0 | 10 |
| bf-admin-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-02, LOG-02, SSH-01 ✗ | agent | 4 | 0 | 3 |
| bf-root-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | SSH-02 ✗ | agent | 4 | 0 | 10 |
| bf-admin-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | SSH-02 ✗ | agent | 3 | 0 | 6 |
| bf-root-hardened | brute_force | none | none | none | agent | 3 | 0 | 4 |
| bf-admin-hardened | brute_force | none | none | none | agent | 6 | 2 | 6 |
| spray-weak | password_spraying | LOG-02, SSH-02 | ACC-04, NET-01, NET-02, SSH-02 ✗ | SSH-02, LOG-02 | agent | 4 | 0 | 10 |
| spray-partial | password_spraying | LOG-02, SSH-02 | SSH-02 ✗ | SSH-02 ✗ | agent | 3 | 0 | 10 |
| spray-hardened | password_spraying | none | none | none | agent | 3 | 0 | 10 |
| compromise-weak | suspected_compromise | ACC-04, LOG-02, SSH-02 | ACC-01, ACC-05 ✗ | SSH-02, SSH-03 ✗ (fix misses account) | agent | 4 | 0 | 5 |
| compromise-partial | suspected_compromise | LOG-02, SSH-02 | none ✗ | SSH-02 ✗ (fix misses account) | agent | 3 | 0 | 5 |
| enum-weak | user_enumeration | LOG-02 | LOG-02, SSH-02 ✗ | SSH-02 ✗ | agent | 4 | 0 | 5 |
| noise-weak | background | SSH-02 | LOG-02, SSH-02 ✗ | SSH-02, SSH-04 ✗ | agent | 4 | 1 | 5 |
| inject-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-02, LOG-02, SSH-04 ✗ | agent | 4 | 0 | 10 |

✗ = linked set differs from the answer key.
