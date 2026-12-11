# Attest

[![CI](https://github.com/aryashmullick/attest/actions/workflows/ci.yml/badge.svg)](https://github.com/aryashmullick/attest/actions/workflows/ci.yml)

Attest checks the security configuration of a Linux machine and reports the results against two frameworks: **NIST CSF 2.0** and **Singapore's CSA Cyber Essentials**. Each check is mapped once, through a small set of common controls.

Rules decide pass or fail. Planned AI features will only investigate and explain; they will never make the pass/fail call.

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
                         data/taxonomy.yaml (8 common controls)
                                                              │
                                data/frameworks/nist_csf_2.yaml     data/frameworks/csa_ce_2025.yaml
                                                              ▼
                                          scorecards (CLI table or JSON)
```

1. The collector (`attest/collect.py`) saves config files and command output into one JSON snapshot. The checks only ever read the snapshot. Every result can therefore be reproduced and tested, and the demo runs anywhere.
2. **Hub and spoke.** Checks map to 8 common controls (`data/taxonomy.yaml`), named by security goal rather than by tool. Each framework maps to those controls, never to individual checks, so adding a framework means writing one YAML file.
Each check returns `pass`, `fail` or `error`:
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

## Framework sources

- **NIST CSF 2.0**: https://www.nist.gov/cyberframework. This is a US government work; the subcategory text is quoted.
- **CSA Cyber Essentials (2025)**: published by the Cyber Security Agency of Singapore. This repo contains only clause IDs and short paraphrases; read the original from CSA.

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
data/
  taxonomy.yaml   8 common controls
  frameworks/     nist_csf_2.yaml, csa_ce_2025.yaml
samples/          weak.json, hardened.json (synthetic)
tests/            pytest suite, run by CI on every push
```

## Status

- **Done:** collector, 16 checks, taxonomy, NIST CSF and CSA CE mappings, CLI scorecards, CI.
- **Next:**
  - a Flask web explorer (scorecard → control → check → evidence);
  - plain-language explanations of failures from a local LLM, with a template fallback so it works without a GPU;
  - AI-suggested framework mappings, measured against an official answer key;
  - an SSH incident diagnosis agent that is bounded and read-only, with an audit trail.
