---
title: /tackle:secaudit
parent: Commands
nav_order: 7
---

# `/tackle:secaudit` — security audit
{: .no_toc }

A security audit of a whole repository, any stack, against 155 controls mapped to OWASP Top 10, OWASP API Security Top 10, ASVS and CWE. Every flaw comes with the attack it enables, the exact fix, a regression test and an executable check.
{: .fs-6 .fw-300 }

## Usage

```text
/tackle:secaudit [git URL | group/project | path] [flags]
```

```text
/tackle:secaudit                                        # the current repo
/tackle:secaudit https://github.com/acme/shop.git -b main
/tackle:secaudit ./shop --scope=api,web --tests=security
/tackle:secaudit ./shop --live=http://localhost:8080    # also probe a local instance
/tackle:secaudit ./shop --verify                        # which findings are fixed now?
/tackle:secaudit --doc                                  # print the full documentation
```

| Flag | Default | Meaning |
|---|---|---|
| `--branch=<ref>` / `-b` | remote default / current checkout | Branch, tag or sha to audit; a local repo gets a separate worktree |
| `--scope=<modules>` | all | Restrict to some modules; the rest is reported `NOT AUDITED` |
| `--tests=all\|security\|none` | `all` | Which test suites to run |
| `--live[=<url>]` | off | Probe a **locally** running instance: no token, garbage token, `alg:none`, tampered signature, expired token, token from another issuer |
| `--verify` | off | Re-run every finding's checks against today's code: fixed / still open / regressed |
| `--restart` | off | Abandon the unfinished audit (kept, marked) and start a new one |
| `--lang=en\|en,fr` | `en` | Deliverable languages |
| `--ticket=`, `--ticket-dir=`, `--workdir=` | `SECAUDIT-<repo>` … | Where the results and clones go |
| `--context=<tokens>` | measured | Override the context window |

## Stacks and controls

Java/Kotlin (Spring, Quarkus, Jakarta, Micronaut) · Node/TypeScript (Express, Fastify, NestJS, Next.js) · Python (Django, Flask, FastAPI) · .NET · Go · Ruby on Rails · PHP · React, Angular, Vue, Svelte frontends · any OAuth 2 / OIDC identity provider.

| Family | Controls | |
|---|---|---|
| Identity provider & OAuth/OIDC config | 24 | issuers, realms, clients, flows |
| Token validation | 13 | signature, `alg`, audience, expiry, issuer |
| Authentication on every entry point | 10 | REST, listeners, RPC |
| Access control & authorization, IDOR | 26 | role and ownership per endpoint |
| Injection, frontend, headers, crypto | 40 | SQL/NoSQL/command, XSS, CORS/CSRF, CSP |
| Secrets, messaging, data protection, logging, tests, architecture | 42 | leaked tokens, queues, PII, missing security tests |

## Deliverables

- **Security report** — every flaw: location, evidence, the attack, why the fix works, before/after code from the real file, a complete regression test, effort.
- **Remediation checklist** — every item is an **executable check**; each one is run against today's vulnerable code and must fail, which proves it really detects the flaw. Run it any time, locally or in CI.
- **Evidence folder** — test logs, token scan, probe results.

## Safety

Read-only on the code and every remote: clone, fetch and worktree creation only; your checkout is never switched. Live probes only on localhost (a remote host needs explicit written authorisation via `SECAUDIT_ALLOW_REMOTE=1`); no brute force, no denial of service. Secrets are never written in clear. Every control gets a verdict — exhaustive, not sampled — and an uncertain finding is kept as `PLAUSIBLE`, never dropped.

Progress is saved after every unit of work: an interrupted audit resumes where it stopped.
