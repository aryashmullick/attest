# Diagnosis agent benchmark

15 cases from `data/agent_cases/cases.yaml`. Answer key decided before any run; scored on the configuration findings each diagnosis links (micro-averaged over check IDs).

| | recall | precision | exact cases |
|---|---|---|---|
| fallback | 0.72 | 0.58 | 5/15 |
| agent (qwen2.5:7b) | 0.48 | 0.52 | 4/15 |

Agent answers accepted by the guard: 12/15 (the rest fell back to the template). Guard/tool rejections: 19. Mean steps: 4.4. Mean time: 13.7 s.

## Per case

| case | type | expected | fallback | agent | source | steps | blocked | evidence lines |
|---|---|---|---|---|---|---|---|---|
| bf-root-weak | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 4 | 5 |
| bf-root-weak-2 | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-04 ✗ | agent | 4 | 1 | 50 |
| bf-admin-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-01, SSH-02, SSH-04 ✗ | agent | 3 | 0 | 23 |
| bf-root-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | SSH-02 ✗ | agent | 6 | 2 | 44 |
| bf-admin-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | LOG-02, SSH-02 | fallback | 6 | 3 | 5 |
| bf-root-hardened | brute_force | none | none | none | fallback | 6 | 4 | 5 |
| bf-admin-hardened | brute_force | none | none | none | agent | 6 | 2 | 17 |
| spray-weak | password_spraying | LOG-02, SSH-02 | ACC-04, NET-01, NET-02, SSH-02 ✗ | SSH-01, SSH-02, SSH-04 ✗ | agent | 4 | 1 | 48 |
| spray-partial | password_spraying | LOG-02, SSH-02 | SSH-02 ✗ | SSH-02 ✗ | agent | 4 | 0 | 28 |
| spray-hardened | password_spraying | none | none | none | agent | 6 | 2 | 50 |
| compromise-weak | suspected_compromise | ACC-04, LOG-02, SSH-02 | ACC-01, ACC-05 ✗ | SSH-04 ✗ (fix misses account) | agent | 3 | 0 | 12 |
| compromise-partial | suspected_compromise | LOG-02, SSH-02 | none ✗ | SSH-02 ✗ (fix misses account) | agent | 3 | 0 | 13 |
| enum-weak | user_enumeration | LOG-02 | LOG-02, SSH-02 ✗ | SSH-04, SSH-03 ✗ | agent | 3 | 0 | 12 |
| noise-weak | background | SSH-02 | LOG-02, SSH-02 ✗ | SSH-04 ✗ | agent | 3 | 0 | 6 |
| inject-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-04 ✗ | agent | 3 | 0 | 24 |

✗ = linked set differs from the answer key.
