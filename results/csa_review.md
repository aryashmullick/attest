# CSA Cyber Essentials (2025): review of the suggested control links

Input: `results/csa_suggestions.md` (embedding shortlist, top 3 of 9 controls per requirement).
Rule applied to every row: **accept a link only if passing that control's checks is real evidence
the requirement is met on this host.** Partial evidence is not accepted, because the scorecard would
then show "met" for something Attest did not verify.

Result: **8 of 75 requirements mapped** (7 earlier by hand, 1 new). The other 67 are listed below
by reason. CSA's wording is not reproduced; descriptions are short paraphrases.

## Accepted

| Clause | Control | Why |
|---|---|---|
| A.7.4 (a) | CC-07 | Critical patches applied promptly: automatic security updates (UPD-01) are direct evidence. Model's #1. |

The 7 earlier mappings (A.4.4 e, A.5.4 d/l/m, A.6.4 b/c, A.7.4 c) were kept.

## Rejected: people, paperwork or process (no host check can see it)

A.1.4 (a)-(e) training and hygiene guidance · A.2.4 (a)-(l) asset inventory, approvals, disposal ·
A.3.4 (a)-(e) data inventory, protection process, leakage, media disposal · A.4.4 (f) firewall rule
review · A.4.4 (h) authorised software only · A.4.4 (i) trusted networks · A.4.4 (j) reporting
suspicious email · A.5.4 (a)-(c) account inventory and approvals · A.5.4 (h)-(k) contractors, NDAs,
physical access, account reviews · A.5.4 (n) change password on compromise · A.5.4 (p) password
managers · A.6.4 (d)-(e) third-party security · A.7.4 (b) compatibility testing · A.8.4 (a)-(i)
backups · A.9.4 (a)-(d) incident response plan.

## Rejected: out of scope (mobile, IoT, email, browsers)

A.4.4 (d), A.4.4 (g), A.6.4 (j), A.7.4 (d), A.8.4 (e).

## Rejected: technical, but no current check gives full evidence (gaps)

| Clause | Closest control | What is missing |
|---|---|---|
| A.4.4 (a)-(c) | none | No anti-malware check (installed, scanning on access, signatures updated). |
| A.5.4 (e) | CC-02 | ACC-01/02 catch extra root and empty-password accounts, not dormant or shared ones. |
| A.5.4 (f) | CC-04 | Admin rights need re-authentication, but nothing shows the admin account isn't used daily. |
| A.5.4 (o) | CC-01 | SSH keys instead of passwords is not MFA. |
| A.6.4 (a) | all | Attest itself is a baseline configuration checker, but no single control covers "security configuration enforced". |
| A.6.4 (f) | none | Auto-connect / auto-run is a desktop setting, not checked. |
| A.6.4 (g)-(h) | CC-08 | fail2ban reads auth logs; no check that audit logging is enabled. |
| A.6.4 (i) | none | No idle-session timeout check (e.g. sshd ClientAliveInterval, shell TMOUT). |

These are the candidates for new checks: A.6.4 (g) (auth logging enabled) and A.6.4 (i) (idle
timeout) are the cheapest to add to the collector.

## What the shortlist got right and wrong

- For A.7.4 (a), the accepted link was the model's #1.
- The model's #1 was CC-07 for 39 of 75 rows, mostly people/process rows where the right answer is
  "no control". It cannot say "none", so every suggestion needs a reviewer.
