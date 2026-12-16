# Diagnosis agent: design changes and model size

Same 15 cases and answer key (`data/agent_cases/cases.yaml`), all local on an RTX 4070 Laptop (8 GB).
Scored on the configuration findings each diagnosis links, micro-averaged over check IDs.
Rows marked "mean of 3" were run three times, because the model samples (temperature 0.2).

| setup | recall | precision | exact cases | answered by the agent | time per case |
|---|---|---|---|---|---|
| fallback template (no model) | 0.72 | 0.58 | 5/15 | n/a | instant |
| qwen2.5:7b, first agent | 0.48 | 0.46 | 1/15 | 12/15 | 12.5 s |
| qwen2.5:7b + guard rejects passing checks | 0.48 | 0.52 | 4/15 | 12/15 | 13.7 s |
| qwen2.5:7b + failed checks given up front, retries, 10-line cap (mean of 3) | 0.60 | 0.66 | 3.7/15 | 15/15 | 10.9 s |
| **qwen3:8b, same code, thinking off (mean of 3)** | **0.92** | **0.67** | **7.7/15** | **15/15** | **8.7 s** |
| qwen2.5:14b, same code (mean of 3; 38% on CPU) | 0.55 | 0.49 | 3.0/15 | 13/15 | 46.1 s |
| **qwen3:8b + valid incident types named in prompt and tool errors (final, mean of 3)** | **0.87** | **0.69** | **7.0/15** | **15, 14, 15** | **10.0 s** |

## Other models, same code (mean of 3; December 2026 versions from the Ollama library)

"Answered by agent" = cases per run where the guard accepted the model's own answer; on the rest the fallback
template answered, and its answer is included in that row's recall and precision.

| model | recall | precision | exact | answered by agent (3 runs) | time per case |
|---|---|---|---|---|---|
| **qwen3:8b** | **0.92** | **0.67** | **7.7/15** | **15, 15, 15** | 8.7 s |
| ministral-3:8b | 0.87 | 0.57 | 6.3/15 | 7, 8, 8 | 14.1 s |
| granite4.2:8b | 0.83 | 0.65 | 5.7/15 | 9, 9, 11 | 15.8 s |
| qwen3.5:4b | 0.83 | 0.65 | 6.0/15 | 8, 7, 8 | 4.5 s |
| gemma4:e4b | 0.79 | 0.66 | 7.0/15 | 11, 12, 9 | 3.9 s |
| lfm2.5:8b | 0.68 | 0.54 | 4.7/15 | 3, 5, 5 | 4.0 s |
| qwen3.5:9b | 0.72 | 0.56 | 5.0/15 | 0, 1, 0 | 7.1 s |
| deepseek-r1:8b | 0.72 | 0.58 | 5.0/15 | 0, 0, 0 | 0.5 s |

- qwen3.5:9b kept calling tools (every config area, even though the failed checks were in the first message) and
  ran out of its 6 steps, so the fallback answered almost every case.
- deepseek-r1:8b never produced a reply: Ollama 0.40.21 failed on JSON-constrained output for it
  ("Unexpected empty grammar stack"), so its row is the fallback's score, not the model's.
- Thinking mode was turned off for every model that has one.

Chosen for the agent: **qwen3:8b**, the only model that answered every case itself, with the highest recall.

Final change, found by the precompute rather than the benchmark: on all 222 incidents (6 hosts x 37) the agent answered
only 129 itself, because it kept guessing `search_kb` incident types ("SSH brute-force") and the tool error did not list
the valid ones. Naming the valid types in the prompt and in the error raised that to 215/222 (97%). The benchmark was
re-run after this change (final row above): recall 0.92 -> 0.87, precision 0.67 -> 0.69. The comparison rows for other
models were run before this change.

What the rows show:
- The design changes made the 7B reliable (every case answered by the agent) and more precise, but it still missed weaknesses.
- A newer 8B model beat both the fixed template and a model nearly twice its size. Model generation mattered more than parameter count here.
- The 14B was slower (it does not fit in 8 GB) and scored below the 7B on this task.
- The guard rejected every invented line number, incident ID and check ID across all runs; none reached a stored diagnosis.
- qwen3:8b with its default "thinking" mode took 159 s on one case and failed the reply format; with thinking off it took 15 s and answered cleanly.

Limits: 15 cases is small, the answer key is the author's own judgement (rule in `cases.yaml`), and the fallback's
strength comes from hand-written fix notes. Per-case tables: `agent_benchmark_run*.md`.
