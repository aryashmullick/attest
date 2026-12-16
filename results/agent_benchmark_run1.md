# Diagnosis agent benchmark

15 cases from `data/agent_cases/cases.yaml`. Answer key decided before any run; scored on the configuration findings each diagnosis links (micro-averaged over check IDs).

| | recall | precision | exact cases |
|---|---|---|---|
| fallback | 0.72 | 0.58 | 5/15 |
| agent (qwen2.5:7b) | 0.48 | 0.46 | 1/15 |

Agent answers accepted by the guard: 12/15 (the rest fell back to the template). Guard/tool rejections: 13. Mean steps: 4.3. Mean time: 12.5 s.

## Per case

| case | type | expected | fallback | agent | source | steps | blocked | evidence lines |
|---|---|---|---|---|---|---|---|---|
| bf-root-weak | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | fallback | 6 | 2 | 5 |
| bf-root-weak-2 | brute_force | LOG-02, SSH-01, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-04, SSH-01 ✗ | agent | 4 | 1 | 49 |
| bf-admin-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-04 ✗ | agent | 3 | 0 | 21 |
| bf-root-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | SSH-02 ✗ | agent | 4 | 1 | 44 |
| bf-admin-partial | brute_force | LOG-02, SSH-02 | LOG-02, SSH-02 | LOG-02, SSH-02 | fallback | 6 | 3 | 5 |
| bf-root-hardened | brute_force | none | none | SSH-04 ✗ | agent | 4 | 1 | 49 |
| bf-admin-hardened | brute_force | none | none | SSH-04 ✗ | agent | 5 | 1 | 20 |
| spray-weak | password_spraying | LOG-02, SSH-02 | ACC-04, NET-01, NET-02, SSH-02 ✗ | ACC-04, NET-01, NET-02, SSH-02 ✗ | fallback | 6 | 3 | 5 |
| spray-partial | password_spraying | LOG-02, SSH-02 | SSH-02 ✗ | SSH-02 ✗ | agent | 4 | 0 | 28 |
| spray-hardened | password_spraying | none | none | SSH-04 ✗ | agent | 5 | 1 | 49 |
| compromise-weak | suspected_compromise | ACC-04, LOG-02, SSH-02 | ACC-01, ACC-05 ✗ | SSH-04, SSH-02 ✗ | agent | 4 | 0 | 5 |
| compromise-partial | suspected_compromise | LOG-02, SSH-02 | none ✗ | SSH-02 ✗ | agent | 4 | 0 | 12 |
| enum-weak | user_enumeration | LOG-02 | LOG-02, SSH-02 ✗ | SSH-02 ✗ | agent | 4 | 0 | 12 |
| noise-weak | background | SSH-02 | LOG-02, SSH-02 ✗ | SSH-04, SSH-01, SSH-02 ✗ | agent | 3 | 0 | 6 |
| inject-weak | brute_force | LOG-02, SSH-02 | LOG-02, SSH-01, SSH-02, SSH-04 ✗ | SSH-04 ✗ | agent | 3 | 0 | 24 |

✗ = linked set differs from the answer key.
