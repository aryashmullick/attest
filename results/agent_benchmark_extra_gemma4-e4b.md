# Diagnosis agent benchmark

15 cases from `data/agent_cases/cases.yaml`. Answer key decided before any run; scored on the configuration findings each diagnosis links (micro-averaged over check IDs).

## 3 repeats (gemma4:e4b)

| run | recall | precision | exact | answered by agent | agent-only recall | agent-only precision |
|---|---|---|---|---|---|---|
| 1 | 0.72 | 0.67 | 7/15 | 11/15 | 0.65 | 0.62 |
| 2 | 0.76 | 0.66 | 7/15 | 12/15 | 0.76 | 0.70 |
| 3 | 0.88 | 0.67 | 7/15 | 9/15 | 0.83 | 0.65 |
| **mean (range)** | 0.79 (0.72–0.88) | 0.66 (0.66–0.67) | 7.0 (7–7) | | | |

Agent-only = scored only on cases where the guard accepted the agent's answer (the overall row also counts fallback answers on the others).

## Last run

| | recall | precision | exact cases |
|---|---|---|---|
| fallback | 0.72 | 0.58 | 5/15 |
| agent (gemma4:e4b) | 0.88 | 0.67 | 7/15 |

Agent answers accepted by the guard: 9/15 (the rest fell back to the template). Guard/tool rejections: 24. Mean steps: 4.8. Mean time: 3.9 s.

## Per case

| case | type | expected | fallback | agent | source | steps | blocked | evidence lines |
|---|---|---|---|---|---|---|---|---|
| bf-root-weak | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 4 | 5 |
| bf-root-weak-2 | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-04, LOG-02 ✗ | agent | 5 | 0 | 5 |
| bf-admin-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 2 | 5 |
| bf-root-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | LOG-02, SSH-02 | fallback | 6 | 4 | 5 |
| bf-admin-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | SSH-02, LOG-02 | agent | 5 | 1 | 10 |
| bf-root-hardened | brute_force | none | none | none | fallback | 6 | 4 | 5 |
| bf-admin-hardened | brute_force | none | none | none | fallback | 6 | 3 | 5 |
| spray-weak | password_spraying | LOG-02, SSH-02 | ACC-04, NET-01, NET-02, SSH-02 ✗ | SSH-01, SSH-02, SSH-04 ✗ | agent | 3 | 0 | 3 |
| spray-partial | password_spraying | LOG-02, SSH-02 | SSH-02 ✗ | SSH-02, LOG-02 | agent | 3 | 1 | 10 |
| spray-hardened | password_spraying | none | none | none | fallback | 6 | 4 | 5 |
| compromise-weak | suspected_compromise | ACC-04, LOG-02, SSH-02 | ACC-01, ACC-05 ✗ | SSH-02, SSH-04 ✗ | agent | 3 | 0 | 5 |
| compromise-partial | suspected_compromise | LOG-02, SSH-02 | none ✗ | SSH-02, LOG-02 | agent | 3 | 0 | 5 |
| enum-weak | user_enumeration | LOG-02 | LOG-02, SSH-02 ✗ | SSH-04, LOG-02 ✗ | agent | 3 | 0 | 5 |
| noise-weak | background | SSH-02 | LOG-02, SSH-02 ✗ | SSH-02, SSH-04, LOG-02 ✗ | agent | 5 | 1 | 3 |
| inject-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-02, LOG-02, SSH-04 ✗ | agent | 6 | 0 | 5 |

✗ = linked set differs from the answer key.
