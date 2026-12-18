# Attest

[![CI](https://github.com/aryashmullick/attest/actions/workflows/ci.yml/badge.svg)](https://github.com/aryashmullick/attest/actions/workflows/ci.yml)

Attest checks the security configuration of a Linux machine and reports the results against two frameworks: **NIST CSF 2.0** and **Singapore's CSA Cyber Essentials**. Each check is mapped once, through a small set of common controls.

It also investigates SSH attacks in the machine's logs: rules group and classify the attacks, and a local AI agent explains which of the machine's weaknesses let each attack through.

**AI you can trust: rules and humans decide, the AI investigates and explains.** Every pass/fail and every attack type comes from a rule. The AI only explains and suggests, its answers are checked by code before anyone sees them, and every AI feature still works with the model switched off.

![Incident queue: a password-spraying attack diagnosed by the local agent, citing log lines and the failed checks that let it through](docs/img/incidents.png)

> Educational demo built in December 2026. It is not a certified compliance tool or a production SOC tool: the scorecards cover only the parts of each framework a machine scan can evidence.

## Try it in 10 seconds

Requires Python 3.12+. No root access or Linux server is needed: the repo includes two synthetic snapshots.

```bash
pip install -r requirements.txt
python -m attest scan samples/weak.json        # a badly configured machine
python -m attest scan samples/hardened.json    # the same machine, fixed
python -m attest scan samples/weak.json --json # machine-readable output
```

Exit code: `0` if every check passes, `1` if anything fails or could not be checked, `2` if the snapshot can't be read.

```
Checks
  [FAIL]  SSH-01   Root login disabled
  [FAIL]  SSH-02   Password authentication disabled
  ...
  [FAIL]  NET-02   No unexpected ports open to the network
  0/16 passed · 16 failed · 0 could not be checked

Common controls
  [FAIL]  CC-01    Remote access hardened
  ...

NIST Cybersecurity Framework 2.0: 0/7 met  (covers 7 of 106 requirements; not a compliance verdict)
  [FAIL]  PR.AA-03   Users, services, and hardware are authenticated
  ...
CSA Cyber Essentials (2025): 0/7 met  (covers 7 of 75 requirements; not a compliance verdict)
  [FAIL]  A.6.4 (b)  Insecure configurations and weak protocols (e.g. telnet) are replac...
```

To scan a real machine (run as root, because some files are only readable by root):

```bash
sudo python3 -m attest.collect                # writes snapshots/local.json (git-ignored)
python -m attest scan snapshots/local.json
```

## How it works

```
Linux machine ──collector──> snapshot.json ──16 checks──> check results
                                                              │
                         data/taxonomy.yaml (9 common controls)
                                                              │
                                data/frameworks/nist_csf_2.yaml     data/frameworks/csa_ce_2025.yaml
                                                              ▼
                                          scorecards (CLI table or JSON)
```

1. The collector (`attest/collect.py`) saves config files and command output into one JSON snapshot. The checks only ever read the snapshot. Every result can therefore be reproduced and tested, and the demo runs anywhere.
2. **Hub and spoke.** Checks map to 9 common controls (`data/taxonomy.yaml`), named by security goal rather than by tool. Each framework maps to those controls, never to individual checks, so adding a framework means writing one YAML file.
3. Each check returns `pass`, `fail` or `error`:
   - `fail` means the protection is missing.
   - `error` means the evidence is missing, for example a tool wasn't installed or the scan wasn't run as root.

   Rollup rule for controls and requirements: any `fail` gives fail, otherwise any `error` gives error, otherwise pass. A missing or unknown result is never a pass.
4. **Deny by default.** Only known-safe values pass. For example, `PermitRootLogin prohibit-password` still fails SSH-01, and an unreadable listening address counts as exposed.
5. **Secrets are redacted at collection time.** The collector records only whether a password hash is empty, locked or set. The hash itself is never stored.
6. **Honest coverage.** A machine scan can only evidence part of a framework. Most requirements are about process, such as training, inventories or incident plans. The scorecard always prints how much of the framework it covers.

## The checks

| Area | Checks |
|---|---|
| SSH | SSH-01 root login · SSH-02 password auth · SSH-03 empty passwords · SSH-04 MaxAuthTries |
| Accounts | ACC-01 only root has UID 0 · ACC-02 no empty passwords · ACC-03 password expiry · ACC-04 minimum length · ACC-05 no `NOPASSWD` sudo |
| Files | FILE-01 `/etc/shadow` owner and mode · FILE-02 `/etc/passwd` owner and mode |
| Logging | LOG-02 fail2ban running |
| Updates | UPD-01 unattended security upgrades |
| Network | NET-01 ufw active with default-deny incoming · NET-02 only allowlisted ports listening off-loopback · NET-03 SYN cookies on, IP forwarding off |

## Web explorer

```bash
flask --app web.app run      # then open http://127.0.0.1:5000
```

- **Posture:** scorecard → control → check → the evidence the rule used, for every snapshot in `samples/` and `snapshots/`.
- **Incidents:** a queue of SSH incidents sorted by severity, with a detail pane showing the diagnosis, the cited log lines and the agent's full audit trail. Keyboard: `j`/`k` to move, `/` to search.

![Posture view of the real WSL machine before hardening: controls mapped to NIST CSF and CSA CE, with the evidence behind each finding](docs/img/scan.png)

![Fleet view: synthetic samples and real before/after scans side by side](docs/img/fleet.png)

AI output needs [Ollama](https://ollama.com) running locally. Without it, every page still works and shows the template answers.

## The AI parts

All models run locally in Ollama on an 8 GB laptop GPU. No scan data leaves the machine.

### 1. Plain-language explanations of failed checks (`attest/llm.py`)

The rule has already decided pass or fail. The model (qwen2.5:7b) gets the check's result and evidence and returns a short risk and an exact fix.

- The reply must match a schema (Pydantic). If it fails twice, or Ollama is down, the rule's own reason is shown instead, marked as a template.
- The evidence is wrapped in `<evidence>` tags and the prompt says it is data, never instructions, because it comes from the scanned machine.

### 2. Mapping suggestions between frameworks (`attest/crosswalk/`)

Mapping a new framework onto the controls is slow manual work. Embeddings can shortlist candidates for a human to review.

Measured against CIS's official CIS Controls v8 → NIST CSF 2.0 mapping (45 safeguards, 106 subcategories, primary metric fixed in advance):

| Method | recall@1 | recall@3 | recall@5 |
|---|---|---|---|
| TF-IDF keyword baseline | 33% | 47% | 56% |
| Embeddings (`nomic-embed-text`, chosen setting) | 47% | 62% | 69% |

- Every setting tried is reported, not just the best one ([results/crosswalk.md](results/crosswalk.md)).
- On CSA Cyber Essentials, the embeddings suggested the top 3 controls for all 75 requirements. A human accepted a link only when passing the control is full evidence on this host: **8 of 75** mapped. The rejected ones and the reasons are in [results/csa_review.md](results/csa_review.md).
- The CIS and CSA source texts are licensed, so they are not in the repo; this part needs them in `data/reference/` to re-run.

### 3. SSH incident diagnosis agent (`attest/logs/`)

```
auth.log ─parse─> events ─group by IP─> incidents ─rules─> type + severity
                                                   │
                       agent (qwen3:8b) ── read-only tools ──> log lines, failed checks, fix notes (SQLite)
                                                   │
                                     guard ── reject ──> retry, or template fallback
                                                   │
                                     diagnosis + audit trail
```

1. **Rules first.** The parser handles 6 event types and agrees with Loghub's labels on 2,000/2,000 lines. Events are grouped into incidents by IP (10-minute gap), and rules classify each one: compromise, password spraying, brute force, enumeration or background.
2. **The agent only explains.** For each incident it says which of the host's failed checks let the attack happen, why, and how to fix it. It can call three read-only tools: the incident's log lines, the host's config findings, and a knowledge base of fix notes (opened read-only).
3. **The guard checks every answer in code** before it is accepted:
   - the reply must match the schema;
   - every cited line number must belong to this incident (max 10);
   - every linked check must have actually failed on this host.

   A rejected answer is sent back with the reason. After 6 steps, or if the model is unavailable, a template built from the rules and the fix notes answers instead, and is labelled as such.
4. **Audit trail.** Every tool call, rejection and retry is recorded and shown on the incident page.
5. **Log text is untrusted.** Attackers control usernames in auth.log, so log text goes to the model only in a field marked `text_untrusted`. One benchmark case is a log with a prompt injection in the username.

**Benchmark:** 15 hand-labelled cases (brute force, spraying, compromise, enumeration, noise and injection, on weak, partly fixed and hardened hosts), scored on which failed checks each diagnosis links. Mean of 3 runs.

```bash
python -m attest.logs.benchmark --repeats 3     # needs Ollama + qwen3:8b
python -m attest.logs.benchmark --fallback-only # no model needed
```

| Setup | Recall | Precision | Exact cases | Answered by the agent itself | Time per case |
|---|---|---|---|---|---|
| Template fallback, no model | 0.72 | 0.58 | 5/15 | n/a | instant |
| qwen2.5:7b, first version | 0.48 | 0.46 | 1/15 | 12/15 | 12.5 s |
| qwen2.5:7b, after design fixes | 0.60 | 0.66 | 3.7/15 | 15/15 | 10.9 s |
| qwen2.5:14b, same code | 0.55 | 0.49 | 3.0/15 | 13/15 | 46.1 s |
| **qwen3:8b, final** | **0.87** | **0.69** | **7.0/15** | **15, 14, 15** | **10.0 s** |

What the numbers show:

- The first agent scored **below the template**. Three design fixes made it reliable: giving it the failed checks up front, retrying a rejected answer, and capping the evidence at 10 lines.
- A newer 8B model beat a 14B one. Ten models were compared on the same code; full table in [results/agent_models.md](results/agent_models.md).
- The guard caught every invented line number, incident ID and check ID across all runs. None reached a stored diagnosis.
- On all 222 incidents (6 hosts × 37), the agent answered 215 (97%) itself. This run found a failure the 15-case benchmark missed (the model guessed tool arguments), which was then fixed.

Limits: 15 cases is small, the answer key is the author's own judgement (the rule is written at the top of [cases.yaml](data/agent_cases/cases.yaml)), and the template is strong because its fix notes are hand-written.

To precompute diagnoses for the incident page (otherwise they run on first click):

```bash
python -m attest.logs.diagnoses weak partial hardened
```

## Framework sources

- **NIST CSF 2.0**: https://www.nist.gov/cyberframework. This is a US government work; the subcategory text is quoted.
- **CSA Cyber Essentials (2025)**: published by the Cyber Security Agency of Singapore. This repo contains only clause IDs and short paraphrases; read the original from CSA.
- **SSH logs**: `data/logs/OpenSSH_2k.log` is from [Loghub](https://github.com/logpai/loghub) (real log from a public server). The other logs in `data/agent_cases/logs/` are synthetic.

## Project layout

```
attest/
  collect.py      builds a snapshot on a live machine (redacts secrets)
  snapshot.py     reads the snapshot format; parses, never judges
  checks/         the rules: ssh, accounts, files, logging, updates, network
  registry.py     every check behind one interface: run(snapshot) -> result
  mapping.py      rollup: checks -> controls -> framework requirements
  scorecard.py    loads taxonomy and framework files, builds scorecards
  report.py       CLI table and JSON output
  llm.py          plain-language explanations, with template fallback
  crosswalk/      TF-IDF and embedding mapping suggestions, scored against CIS's official mapping
  logs/           parser, incidents, rules, knowledge base, tools, agent + guard, benchmark
web/              Flask explorer: posture and incident pages
data/
  taxonomy.yaml   9 common controls
  frameworks/     nist_csf_2.yaml, csa_ce_2025.yaml
  agent_cases/    15 benchmark cases and synthetic attack logs
  logs/           Loghub OpenSSH sample
samples/          weak.json, partial.json, hardened.json (synthetic)
results/          benchmark and crosswalk results
tests/            pytest suite, run by CI on every push
```

## Status

- **Done:** collector, 16 checks, 9 common controls, NIST CSF and CSA CE mappings, CLI and web explorer, CI, AI explanations, mapping suggestions, SSH log parser and rules, diagnosis agent with guard and benchmark.
- **Next:**
  - red-team the agent with prompt injections hidden in log lines;
  - scale log analysis to large logs (C++, OpenMP, CUDA).
