# secaudit — detailed documentation

## 1. Purpose

`secaudit` audits the security of a git repository of any stack — Java/Kotlin (Spring, Quarkus, Jakarta, Micronaut), Node/TypeScript (Express, Fastify, NestJS, Next.js), Python (Django, Flask, FastAPI), .NET, Go, Ruby on Rails, PHP (Laravel, Symfony), with React, Angular, Vue or Svelte frontends and any OAuth 2 / OIDC identity provider — against 155 controls mapped to OWASP Top 10 2021, OWASP API Security Top 10 2023, OWASP ASVS 5.0 and CWE, and produces:

- a **security audit report** (English; French copy with `--lang=en,fr`) listing every flaw with its location, the attack it enables, the exact fix (before/after code) and the test that proves the fix;
- a **remediation checklist** (English; French copy with `--lang=en,fr`) whose every item is an **executable check**, so anyone can verify at any time — locally or in CI — which findings are fixed;
- an **evidence folder** (test logs, token scan, probe results, verification logs).

It never modifies the audited code, never commits, never pushes, never posts anything to the code forge, the ticket tracker or any other service.

## 2. How a run is organised

A run goes through eleven phases. Progress is saved on disk after every unit of work, so a run interrupted at any point (closed terminal, crash, timeout) **resumes where it stopped** when the same command is typed again. `--restart` is the only way to start over.

Large repositories are split automatically: before the test, control, fix and verification phases the run compares the size of the work with the context window of the model doing it (`--context=128k`, `--context=1m`, … to state it; otherwise it is measured, and 128k is assumed when unknown). Work that fits is done in one pass; larger work is shared between several workers that all write to the same saved state. Each decision is recorded in the journal as a `plan:` line.

| # | Phase | What happens | Saved as |
|---|---|---|---|
| 1 | Resolve | Arguments are parsed, every default applied, the output folder chosen. Decides: new audit, resume an unfinished one, or verify a finished one. | `state/meta.env`, `state/coverage.tsv` (all controls `PENDING`) |
| 2 | Get the code | Clone (full history) or reuse the local repo; with `--branch` on a local repo a separate worktree is created so your checkout is untouched. The exact commit is pinned. | `meta.env` `sha=`, `repo=` |
| 3 | Attack surface | Modules, frameworks and versions, identity model (identity providers, issuers / realms / tenants, clients, which module trusts which issuer, how the user identity travels between modules), entry-point types, infrastructure files, custom security code. | `state/surface.md` |
| 4 | Tests | Lists existing security and architecture tests, then runs every module's test suite (`mvn verify`, `yarn test`, …) and records which security tests actually executed. A suite that cannot run is recorded with the exact reason. | `evidence/tests-<module>.log`, journal |
| 5 | Controls | Inventory of **every** entry point (REST, message listeners, RPC) with its security annotation; line-by-line review of custom security code; a verdict for **every** control of the catalogue (section 5). Each flaw is recorded the moment it is found. | `state/inventory.tsv`, `state/findings/SEC-NNN.md`, `coverage.tsv` |
| 6 | Fixes | For each finding: why, before/after code from the real file, a complete regression test, effort estimate, and executable checks. | finding files (`status: final`) |
| 7 | Live probe (`--live`) | Calls every endpoint of a locally running instance with no token, a garbage token, an `alg:none` token, a tampered signature, an expired token and a token from another issuer or tenant; tries cross-tenant access on the riskiest endpoints. Localhost only. | `evidence/probe.tsv` |
| 8 | Verify findings | Every critical/high finding is re-traced end to end and marked `CONFIRMED` or `PLAUSIBLE` (with the open question); false positives are kept as rejected, with the reason. | finding headers |
| 9 | Report | Findings exported to per-severity folders (English, plus French with `--lang=en,fr`), then report and checklist — all generated **only from the saved state** (never from memory). | `findings/<n>-<severity>/`, `security-audit.{en,fr}.md`, `remediation-checklist.{en,fr}.md` |
| 10 | Self-check | Every check is run against today's vulnerable code and must fail (proves each check really detects its flaw); then a consistency gate: no pending control, every finding complete, no secret in clear, English and French aligned when French was requested. | `state/baseline.tsv` |
| 11 | Summary | Verdict, counts, test results, paths of every file. | — |

## 3. Safety rules

- **Read-only on the code and on every remote.** Allowed git operations: clone, fetch, worktree creation, checkout inside a clone or worktree created by the tool. Your own checkout is never switched, stashed or reset.
- **Live probes only on localhost**, unless written authorisation for a specific host is given (`SECAUDIT_ALLOW_REMOTE=1`). Never staging or production. No brute force, no denial of service, no data-destroying requests.
- **Secrets are never written in clear**: masked as `abcd…(len 64)`; tokens reported by location, fingerprint and claims only.
- **Every claim has evidence from the run**: a `file:line` re-read from disk, a code excerpt, a test log or a probe result.
- **Exhaustive, not sampled**: every control gets a verdict, every entry point an inventory row.
- **Fail-closed reporting**: when exploitability is uncertain the finding is kept (`PLAUSIBLE`) with the open question, never dropped.
- **Neutral deliverables**: generated files name no tool and no install path.

## 4. Severity scale

| Severity | Meaning |
|---|---|
| CRITICAL | Unauthenticated or cross-tenant access to data, remote code execution, leaked live secret |
| HIGH | Privilege escalation for an authenticated user, injection behind authentication, weakened token validation |
| MEDIUM | Missing defence in depth, information leak |
| LOW | Hardening |
| INFO | Observation |

Report verdict: `🔴 NOT DEPLOYABLE` (any critical or high), `🟠 FIX BEFORE NEXT RELEASE` (high only), `🟢 NO BLOCKER`.

## 5. Control catalogue

The list below is generated from the catalogue the tool actually uses. Each control receives one verdict: `FAIL` (→ a finding), `PASS` (with evidence), `N/A` (with reason) or `NOT_CHECKED` (with reason).

{{CATALOGUE}}

## 6. Findings

Each finding (`SEC-NNN`) is delivered as an English file (plus a French one with `--lang=en,fr`) in the folder of its severity: `findings/1-critical/`, `2-high/`, `3-medium/`, `4-low/`, `5-info/` (a folder exists only when it holds findings). If a severity changes during verification, the files move with it. Each finding contains:

| Section | Content |
|---|---|
| Where | `path/File.ext:line` |
| Evidence | excerpt of the current code or configuration |
| Attack | concrete steps: who sends what, gets what |
| Fix — Why | the reason for the fix and the constraint it respects |
| Fix — What | real before/after code of the file to change (or the full new file) |
| Test | a complete test in the project's own framework that fails today and passes after the fix |
| Effort | hours, half-hour steps |
| Checks | executable acceptance criteria (section 7) |

## 7. Checks and the remediation checklist

Each finding carries one or more checks, one per line, fields separated by ` | `:

| Kind | Fields | Considered fixed when |
|---|---|---|
| `absent` | file glob · regular expression | no matching file contains the expression (a glob matching no file is an **error**, never "fixed") |
| `present` | file glob · regular expression | at least one matching file contains it |
| `cmd` | expected exit code · shell command | the command, run at the repository root, exits with that code (typically the regression test) |
| `probe` | `METHOD /path` · token variant · allowed HTTP codes | the running local app answers one of those codes |

Before delivery every check is run against the vulnerable code and **must fail** — this proves it detects its flaw. A check that already passes, or errors, is rewritten.

`remediation-checklist.en.md` (and `.fr.md` with `--lang=en,fr`) shows every finding as a box (ticked when all its checks pass) and every check as a sub-box, grouped *Immediate* (critical) / *This sprint* (high) / *Hardening* (the rest), with the date and commit of the last verification.

## 8. Verifying fixes

- With the tool: `/tackle:secaudit <target> --verify [--branch=<fix-branch>]` — checks out the fix branch in the tool's clone or worktree, runs every check, updates the checklist, reports fixed / still open / **regressed** (a check that passed in an earlier verification and fails now).
- Standalone, without the tool installed: copy or open the output folder, then
  ```bash
  cd <output-folder>
  python3 tools/secaudit.py set . repo=<path-to-the-checkout>   # only if the code is somewhere else
  python3 tools/secaudit.py verify .
  ```
  Suitable for a reviewer or a CI job. Every run is appended to `state/checks-history.tsv`.
- When everything is fixed, a full new round (`/tackle:secaudit <target> --branch=<branch>`) is recommended: verification proves the known flaws are gone, a new audit finds flaws the fixes may have introduced. The new report includes a *Delta since previous round* section.

## 9. Resuming, restarting, rounds

| Situation | Typing the same command again | With `--restart` |
|---|---|---|
| No previous audit | new audit in `<ticket>/` | same |
| Unfinished audit | **resumes** at the next unfinished phase; completed files, controls and findings are skipped | unfinished audit kept, marked `ABANDONED`; new round `<ticket>-vN/` |
| Finished audit | new round `<ticket>-vN/`, compared with the previous one | same |

Resume is safe after any interruption: the commit is pinned (a newer commit on the branch is mentioned, not silently audited), interrupted commands are re-run once, and the report is always rebuilt from the saved state.

## 10. Output folder

```
<ticket-dir>/<ticket>[-vN]/
├── security-audit.en.md [/ .fr.md]        the report (summary, coverage, inventory, plan; links to the findings)
├── findings/                              one file per finding and language, grouped by severity
│   ├── 1-critical/SEC-001-<title>.en.md [/ .fr.md]
│   ├── 2-high/…
│   ├── 3-medium/…
│   ├── 4-low/…
│   └── 5-info/…
├── remediation-checklist.en.md [/ .fr.md] executable checklist
│                                          ([…] = only with --lang=en,fr)
├── tools/secaudit.py                      standalone verifier
├── evidence/                              tests-*.log, jwt-scan.tsv, endpoints.txt, probe.tsv, verify-baseline/, last 5 verify-*/
│                                          (no plain file above 1 MB: big logs are excerpted; full copies and
│                                           service runtime logs go to the temp dir $TMPDIR/secaudit-<folder>/)
└── state/                                 meta.env, journal.log, coverage.tsv, inventory.tsv, findings/, baseline.tsv, checks*.tsv
```

A link to the folder is added under `<repo>/.idea/tackle/` when that path is git-ignored.

## 11. Requirements

`git`, `python3` (standard library only), `curl` for live probes, the project's own build tools (Maven/Gradle/Node/…), Docker when the project's integration tests use Testcontainers, network access to the project's artifact repository.

## 12. Options

{{HELP}}
