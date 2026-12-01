---
name: secaudit
description: Use when asked to audit an application or git repository of any stack (Java/Kotlin Spring, Quarkus, Node/Express/NestJS/Next.js, Python Django/Flask/FastAPI, .NET, Go, Rails, PHP; React/Angular/Vue/Svelte frontends) for security flaws against OWASP Top 10, OWASP API Security Top 10, ASVS and CWE — identity provider / OAuth / OIDC configuration, endpoints reachable without authentication, token validation, leaked tokens and secrets, missing authorization and IDOR, injection, XSS, CORS/CSRF, headers, cryptography, dependencies, exposed management endpoints, missing security or architecture tests — when given a git URL or project path and a branch to clone and security-test, when resuming an interrupted security audit, when re-checking whether reported security findings have been fixed, or on /tackle:secaudit.
---

# /tackle:secaudit — Security audit of a repository, with a fix guide

Invocation arguments: **`$ARGUMENTS`** (if your tool does not substitute this placeholder, use the text the user typed after the command name).

**No arguments is a complete, valid invocation** — empty, blank, or a literal unsubstituted placeholder all mean the same: audit the current git repository at its current checkout with every default below. **Never ask the user which arguments they meant;** go straight to Phase 1. (If an unfinished audit exists for this repo, Phase 1 resumes it.)

Your job: **get the target repository locally (clone it if needed), build an exhaustive inventory of its attack surface, check every control in [checklist.md](checklist.md), run its test suites, optionally probe the running app, and write a security audit report** that lists every flaw **and** shows how to fix it — WHY-then-WHAT, real `file:line`, fenced before/after code, and the test that locks each fix in — **plus a remediation checklist whose every item is an executable check**, so the fixes can be validated automatically, by anyone, at any time. Same spirit as `/tackle`: the user applies the fixes in their IDE. **You never edit the audited source.**

This skill is tool-agnostic: it only needs a shell, `git`, `python3`, file read/write, and the project's own build tools. Wherever it says "parallel workers", use whatever your tool offers (sub-tasks, background jobs) — or do the work sequentially; the output contract is the same.

**`<skill-dir>`** = the absolute directory containing this `SKILL.md`. Resolve it once at start; every script below is invoked as `python3 <skill-dir>/…` / `bash <skill-dir>/…`.

**Context budget.** Before each heavy phase (4, 5, 6, 8) decide whether it runs in your own context or is split across workers, using `<skill-dir>/../../references/context-budget.md` (read it once, at the end of Phase 3). If it cannot be read: window `W` = `--context`, else what your tool states about its own model, else the context-window setting your tool exposes in the environment, else **128000 — never assume more**; a phase runs in one pass only when it fits in 60% of `W`. The state folder already makes every mode resumable; the budget only decides **who** does the work.

| File | What | When |
|---|---|---|
| [checklist.md](checklist.md) | Every control, by ID (`IP-`, `TK-`, `AN-`, `AC-`, `AZ-`, `IN-`, `FE-`, `HD-`, `CR-`, `SC-`, `MQ-`, `DP-`, `LG-`, `TS-`, `AR-`), how to check it per stack, what counts as a finding, default severity, OWASP / CWE references; ends with the **Stack guide** (where each concept lives in each framework) | Phase 3 (Stack guide) and Phase 5 (all of it) |
| [fix-templates.md](fix-templates.md) | Fix and test templates `T1`…`T16`, each with variants per stack (Spring, Node/NestJS, Python, .NET, Go, frontends, identity providers) | Phase 6 |
| `state.py` | Durable audit state: init, status, verdicts, findings, journal, consistency gate, **fix verification (`verify`) and checklist** | **Every phase** |
| `jwt_scan.py` | JWTs in working tree + full git history, with `exp` → VALID / EXPIRED / NO-EXP | Phase 5 (TK-09) |
| `GUIDE.md` | Human documentation printed by `--doc` (no need to read it during an audit) | `--doc` only |
| `probe.sh` | Every endpoint with no / garbage / `alg:none` / tampered / expired / other-issuer tokens | Phase 7 (`--live` only) |

---

## 🧠 MEMORY MODEL — the files are the memory (read this before anything else)

An audit is long. Your working context **will** be truncated, summarised or lost (context limits, compaction, crash, the user closing the session). Anything that exists only in your context is **lost**. Therefore:

> **The state folder `<out>/state/` is the single source of truth. Your context is a cache of it. If they disagree, the state folder wins.**

`<out>/state/` layout (created by `state.py init`, never hand-edited except where noted):

| File | Holds | Written by |
|---|---|---|
| `meta.env` | target, branch, pinned sha, flags, `status=RUNNING\|DONE\|ABANDONED` | `state.py init` / `set` |
| `journal.log` | append-only timeline; `<phase>\tdone` lines mark completed phases | `state.py log` (and every other command) |
| `coverage.tsv` | one row per checklist ID: `PENDING` → `FAIL`/`PASS`/`N/A`/`NOT_CHECKED` + evidence + finding ids | `state.py verdict` / `finding` |
| `findings/SEC-NNN.md` | one file per finding (working copy, flat): header (`severity`, `controls`, `confidence`, `status`) + sections | `state.py finding` creates it; **you fill the sections and edit the header fields** |
| `inventory.tsv` | one row per entry point | you, **one line per `>>` append** |
| `inventory.done` | source files fully inventoried (one path per line) | you, `>>` append after each file |
| `surface.md` | durable Phase 3 facts (stacks, modules, identity providers / issuers / tenants, identity flow, custom security code) | you, append as you learn |
| `baseline.tsv` | every check run on the vulnerable code — each must be `OPEN` | `state.py verify --baseline` |
| `checks.tsv` / `checks-history.tsv` | latest / all fix-verification results | `state.py verify` |

**The six memory rules — non-negotiable:**

1. **Write-ahead.** The moment you notice a flaw, run `state.py finding` **before** opening the next file or running the next command. The moment a control is decided, run `state.py verdict`. Never hold more than **one** unrecorded observation in context.
2. **Checkpoint every unit of work.** After each inventoried source file → append to `inventory.done`. After each module's test run → evidence log exists + journal line. After each phase → `state.py log <phase> done`.
3. **Resume from disk, never from recollection.** At the start of every invocation, after any summarisation/compaction of your context, and whenever you are unsure what has been done: run `python3 <skill-dir>/state.py status <out>`, read `surface.md`, then continue at **NEXT PHASE**, skipping every source file in `inventory.done`, every ID not `PENDING`, every finding already `final`. Never redo completed work; never trust a summary of earlier turns over `status`.
4. **Long commands leave a trail.** Before starting a build/test/probe, log the exact command and its output file (`state.py log 4-tests "start mvn -B verify > evidence/tests-app-service.log"`). On resume, an output file without its `done` journal line means the command was interrupted → re-run that single command, nothing else.
5. **Report from state only.** Phase 9 assembles the report exclusively from `findings/`, `coverage.tsv`, `inventory.tsv`, `surface.md`, `evidence/`. If something is not in the state folder, it is not in the report — so record it first.
6. **The pinned sha is the audit.** `meta.env` pins the commit. On resume, re-check it out (`git checkout --detach <sha>`) even if the branch moved; mention the newer remote head in the report. Auditing a newer head = `--restart`.
7. **Permission checks: fail fast, never fight them.** Before cloning or reading code, run the write probe of `../../references/permissions.md` §1; a refused action is retried once at most, never routed around with another tool, and ends the run cleanly (§2).

---

## Parse the invocation

Strip every `--flag` **first**, then read the positional token.

1. **Target** *(positional, optional)*:
   - a **git URL** (`https://…/group/project.git`, `git@host:group/project.git`) → clone it (Phase 2);
   - a **shorthand** `group/project` (no scheme, contains `/`, not an existing local path) → `https://<host>/group/project.git`, `<host>` = `$SECAUDIT_GIT_HOST`, else the host of the current repo's `origin`, else ask once;
   - an **existing local path** → audit that repo;
   - **absent** → the current repo (`git rev-parse --show-toplevel`); not in a repo → stop with the usage line.
2. **`--branch=<branch|tag|sha>`** (aliases `--ref=`, `-b <branch>`) — the branch to audit, for **any** target type. Resolved as `origin/<branch>` after `git fetch` (a tag or sha is accepted too). Not resolvable → **stop and list the closest matches** (`git branch -r --list '*<branch>*'`); never fall back silently. Default: clone → remote default branch (`origin/HEAD`); local path → current checkout, audited as-is.
3. **`--ticket=<REF>`** — output folder name (`^[A-Za-z0-9._#-]+$`). Default `SECAUDIT-<repo-name>`.
4. **`--ticket-dir=<path>`** — parent of the output folder: flag → `$TICKET_DIR` → `$HOME/Documents/tickets` (or the legacy `$HOME/Documents/clickUp` when only that one exists).
5. **`--workdir=<path>`** — where clones/worktrees live: flag → `$SECAUDIT_WORKDIR` → `$HOME/Documents/secaudit/clones`.
6. **`--scope=<module,...>`** — restrict to some modules. Default: all. Out-of-scope modules are reported `NOT AUDITED`.
7. **`--tests=all|security|none`** — `all` (default) runs every suite; `security` only the security/architecture tests found in Phase 4; `none` skips execution (TS/AR verdicts capped at unverified).
8. **`--lang=en|en,fr`** — deliverable languages; English always, French only when explicitly requested.
9. **`--live[=<base-url>]`** — enables Phase 7 probing of a **local** instance. Absent → Phase 7 `NOT RUN`.
10. **`--verify`** — do not audit: re-run every finding's checks against the code as it is now (see *Verify mode*), refresh the remediation checklist, report what is fixed / still open / regressed. Combine with `--branch=<fix-branch>` to validate a fix branch.
11. **`--restart`** — discard the unfinished audit and start over: the old folder is **kept** and marked `status=ABANDONED`, a new round folder is created. Without it, an unfinished audit is **always resumed**.

| Parameter | Default when absent |
|---|---|
| Target | current repo |
| `--branch` | clone: remote default branch · local path: current checkout |
| `--ticket` | folder `SECAUDIT-<repo-name>` |
| `--ticket-dir` | `$TICKET_DIR`, else `$HOME/Documents/tickets` (legacy `$HOME/Documents/clickUp` when only that one exists) |
| `--workdir` | `$SECAUDIT_WORKDIR`, else `$HOME/Documents/secaudit/clones` |
| `--scope` | all modules |
| `--tests` | `all` |
| `--lang` | `en` — French copies only with `--lang=en,fr` |
| `--live` | off |
| `--verify` | off → audit (or resume the unfinished one) |
| `--restart` | off → resume if an unfinished audit exists |
| `--doc` | — prints the complete documentation of every task (`python3 <skill-dir>/state.py start --doc`, built from `GUIDE.md` + the live control catalogue), then stops |
| `-h`, `--help` | — prints every option, default, output file and example (`python3 <skill-dir>/state.py start --help`), then stops |

**`/tackle:secaudit` alone, inside a repo, must run end to end — and re-typing the same command after an interruption must continue where it stopped.** The only prompts allowed: unknown git host for a shorthand, credentials the clone needs, the Phase 7 start decision when starting is not obviously safe, and a resume whose flags conflict with the stored ones (ask: resume with stored flags, or `--restart`).

---

## Hard rules

1. **Never edit the audited source.** Write only into `<out>`. Endpoint lists, probe output, test logs → `<out>/evidence/`.
   **Keep the deliverable light:** no plain file in `<out>` above 1 MB. Runtime logs of services you start (Phase 7) go to the temp dir `${TMPDIR:-/tmp}/tackle:secaudit-<out-folder-name>/` — throwaway, **never** in `<out>` or any permanent folder; quote only the relevant lines in a finding. Tool outputs that can be huge (`yarn audit --json`, dependency reports) → save a summary (`--summary`, counts, the HIGH/CRITICAL entries) instead of the raw dump. `state.py compact` enforces it before the gate.
2. **Read-only on every remote.** Allowed: `git clone`, `git fetch`, `git worktree add`, `git checkout` **inside a clone or worktree this skill created**. Never commit, push, open MRs/issues, comment on the forge or the ticket tracker, or change any remote setting. In the user's own checkout: no checkout, no stash, no reset.
3. **Never probe anything but localhost** unless the user gave written authorization for that exact host in this session (then `SECAUDIT_ALLOW_REMOTE=1`). Never staging or production. No brute force, no DoS, no data-destroying requests.
4. **Never write a secret in full** — not in messages, state, or report. Mask as `abcd…(len 64)`. JWTs: location + fingerprint + claims only (`jwt_scan.py` output).
5. **Evidence from this run** for every claim: `path/File.ext:line` re-read from disk, a fenced excerpt, a test log, or a probe result. A result you did not execute may not appear as a result.
6. **Exhaustive, not sampled.** Every checklist ID gets a verdict; every entry point gets an inventory row.
7. **Fail-closed reporting.** Unsure whether exploitable → report at the checklist's default severity with confidence `PLAUSIBLE` and the open question; never drop it.
8. **Deliverables are neutral.** Nothing the skill writes into `<out>` (reports, checklist, findings, evidence) may name the tooling used to produce it or the skill's install path — they read as a plain engineering audit. The checklist's re-run command uses the copy in `<out>/tools/` with a relative path.
9. **On abort, print a rollback list** (clone/worktree if created, `<out>`, symlink) and remind that re-running the same command resumes. Delete nothing yourself.

---

## ⛔ FIX-CODE MANDATE — the #1 failure mode

A finding that says *"add an object-level check to the endpoint"* is **rejected**. Every finding file, before it may be marked `status: final`, contains:

- **Where** — `path/File.ext:line`.
- **Evidence** — fenced excerpt of the current code/config.
- **Attack** — concrete steps: who sends what, gets what.
- **Fix — Why** — one short paragraph.
- **Fix — What** — real `path/File.ext:line`, fenced **Before** / **After** of the actual code or config (re-read from disk). New file → full body.
- **Test** — complete fenced test in the project's own framework that **fails now and passes after the fix**. Config-only fixes → the exact verification command and expected output.
- **Effort** — hours, 0.5 h steps.
- **Checks** — the executable acceptance criteria (format below). At least one check per finding; prefer one `absent` (the flaw's signature is gone) **and** one `present` or `cmd` (the fix / its regression test is there and passes). Each check must be **OPEN on today's code** — proven by the baseline run in Phase 10.
- Header field **`title_fr`** — *only when French was requested (`--lang=en,fr`)*: the French title.

✅ shape (this is the body of `findings/SEC-003.md` under its header; the example is a Spring service — use the audited stack's own language, framework and test idiom):
~~~
## Where
`orders-service/src/main/java/.../OrderController.java:58`

## Evidence
```java
@PreAuthorize("hasRole('customer')")
@GetMapping("/orders/{id}")
public OrderDto get(@PathVariable UUID id) {
```

## Attack
A customer of tenant A sends `GET /api/orders/{id}` with the id of an order of tenant B → 200 with B's order. Only the role is checked; nothing ties the order to the caller.

## Fix — Why
The identifier comes from the caller, so the check must bind the object to the caller; the existing `PermissionEvaluator` already handles type `Order`.

## Fix — What
`orders-service/src/main/java/.../OrderController.java:58`

Before:
```java
@PreAuthorize("hasRole('customer')")
```
After:
```java
@PreAuthorize("hasRole('customer') and hasPermission(#id, 'Order', 'read')")
```

## Test
`orders-service/src/test/java/.../OrderControllerSecurityIT.java`
```java
// complete test class / method here
```

## Effort
1.5 h

## Checks
```
absent  | orders-service/src/main/java/**/OrderController.java | @PreAuthorize\("hasRole\('customer'\)"\)\s*\n\s*@GetMapping\("/orders/\{id\}"\)
present | orders-service/src/main/java/**/OrderController.java | hasPermission\(#id, 'Order', 'read'\)
cmd     | 0 | cd orders-service && ./mvnw -q -Dit.test=OrderControllerSecurityIT verify
probe   | GET /api/orders/ORDER-OF-TENANT-B | none | 401,403
```
~~~

**Check line format** (inside the fenced block under `## Checks`, fields separated by ` | `):

| Kind | Fields | Fixed when |
|---|---|---|
| `absent` | glob (relative to repo) · Python regex | no matching file contains the regex; a glob matching **no file is an ERROR**, never "fixed" |
| `present` | glob · regex | at least one matching file contains it |
| `cmd` | expected exit code · shell command (run in the repo root) | the command exits with that code — use it for the regression test of the **Test** section |
| `probe` | `METHOD /path` · `none`\|`garbage`\|`expired`\|`other_issuer` · allowed codes | the local endpoint answers one of the codes (needs `SECAUDIT_BASE_URL`; skipped otherwise) |

Regexes must target the **vulnerable construct precisely** (not a whole file, not a word that also appears in the fix). Config findings use `absent`/`present` on the config file; Identity-provider-only fixes use `cmd` with a read-only admin CLI call piped to `grep` (`kcadm.sh get …`, `auth0 apps show …`, `az ad app show …` — see T13).

---

## Phase 1 — Resume or start (every invocation, first thing)

Run, passing the user's arguments **exactly as typed — or nothing at all**:

```bash
python3 <skill-dir>/state.py start <arguments>
```

The script does the whole of Phase 1 deterministically — you do not parse arguments or pick defaults yourself:

- prints `== RESOLVED PARAMETERS` (every value, each marked `(default)`, `(from $VAR)` or given) — show this block to the user;
- picks the mode and prints `OUT=<folder>` and a `NEXT:` line:
  - **`MODE: NEW AUDIT`** — state initialised in `OUT`, Phase 1 recorded done → go to Phase 2. (A previous `DONE` round is recorded as `previous=` for §11 Delta.)
  - **`MODE: RESUME`** — an unfinished audit exists; the `state.py status` output follows → read `OUT/state/surface.md`, re-check out the pinned sha, continue at its **NEXT PHASE**. A `!! flags differ` line → ask the user: resume with the stored flags, or re-run with `--restart`. A `!! the control checklist changed` line (the audit was started with an older checklist) → do not resume; ask the user to re-run with `--restart`.
  - **`MODE: VERIFY`** — go to *Verify mode* with `OUT`.
- with `--doc`: prints the full documentation (phases, safety rules, all controls, findings, checks, verification, resume, outputs) and exits 0 → **show that output to the user verbatim and stop**;
- with `-h` / `--help`: prints the full option reference and exits 0 → **show that output to the user verbatim and stop** (no audit);
- exits non-zero with a one-line reason on an invalid invocation (unknown option, bad `--tests`, target not found) → show it with the usage line and stop.

Use `OUT` as `<out>` for the rest of the run.

## Phase 2 — Get the code

**Clone target (URL / shorthand):**

1. `<clone>` = `<workdir>/<repo-name>`. Exists with the same `origin` → `git -C <clone> fetch --all --prune --tags`. Exists with a different origin → stop and ask.
2. Otherwise `git clone <url> <clone>` — **full history** (SC-03 / TK-09 need it; no `--depth`). Auth failure → ask the user to run that clone command in their own terminal, then continue.
3. `git -C <clone> checkout --detach origin/<branch>` (default `origin/HEAD`'s target).

**Local path, no `--branch`:** no clone, no checkout. Note `git status --short | wc -l` (dirty files are audited as they are; say so in `surface.md`).

**Local path with `--branch`:** never switch the user's checkout. `git -C <repo> fetch --prune`, then `git -C <repo> worktree add --detach <workdir>/<repo-name>@<branch-slug> origin/<branch>` (reuse it if it exists for the same repo). Audit and test **in the worktree**; it shares the full history.

Then: `state.py set <out> sha=<full-sha> code=<clone|worktree|in-place> repo=<absolute-path-audited>`.

**IDE symlink:** `git -C <repo> check-ignore -q .idea/tackle/<folder>` → if ignored: if `<repo>/.idea/tackle/<folder>` already exists and `realpath` of it equals `<out>` → nothing to do (**never** run `ln -s` onto an existing link — it would create a link *inside* the output folder); if it does not exist → `ln -s <out> <repo>/.idea/tackle/<folder>`; anything else (file, dir, link elsewhere) → leave it and warn. Not ignored → skip and warn with the line to add to the global git ignore file.

`state.py log 2-code done`. Announce: `Target: <url|path> @ <branch>@<sha> · code: <clone|worktree|in place> · output: <out>`.

## Phase 3 — Discover the stack and the attack surface

Append each fact to `state/surface.md` **as you learn it** (memory rule 1):

1. **Modules & build tools** — every dir with `pom.xml` / `build.gradle*` / `package.json` / `pyproject.toml` / `requirements*.txt` / `go.mod` / `*.csproj` / `*.sln` / `Gemfile` / `composer.json` (skip `node_modules/`, `target/`, `build/`, `dist/`, `vendor/`, `bin/`, `obj/`); apply `--scope`.
2. **Per module:** language, framework + versions, role (API, frontend, SPA host, worker, library), how it builds and tests (wrapper or not), and the **Stack guide** row of `checklist.md` that applies — read that row now and note in `surface.md` where this module keeps its routes, authentication setup, authorization primitive, token validation and test client.
3. **Identity model:** identity provider(s) or in-app login, issuers / realms / tenants, clients, which module trusts which issuer, how identity travels between modules (bearer, forwarded JWT, session cookie, message header, gateway header) — as a short text diagram.
4. **Entry-point types:** HTTP routes / controllers, GraphQL resolvers, server actions, message consumers, RPC / gRPC, WebSocket, webhooks, file upload/download, jobs reading external input.
5. **Infrastructure files:** identity-provider configuration (exports, Terraform/Ansible/Pulumi), docker-compose, Dockerfiles, reverse-proxy / gateway config, Helm / Kubernetes, IaC, CI pipelines, encrypted secret stores.
6. **Custom security code** (auth middleware, guards, filters, aspects, permission evaluators / policies, tenant filters, run-as helpers) — path list; read line by line in Phase 5.
7. Repo conventions files (`README*`, `CONTRIBUTING*`, `SECURITY*`, `AGENTS.md` or similar) for build/run instructions and local credentials.
8. **Context plan.** Read `context-budget.md`. `W` = `context` from `meta.env` (set by `--context`) or measured per its §1. Estimate each heavy phase with these unit costs (1 token ≈ 4 bytes):

   | Phase | Estimate `E` |
   |---|---|
   | 4 — tests | 8k per module (output is log-filtered, memory rule 4) |
   | 5 — controls | `checklist.md` ≈ 8k once **per worker**, + 3k per source file holding entry points, + custom security code bytes ÷ 4, + 1k per checklist ID |
   | 6 — fixes | `fix-templates.md` ≈ 3k once per worker, + 6k per draft finding |
   | 8 — verify | 4k per CRITICAL/HIGH finding still `UNVERIFIED` |

   Phases 4 and 5 are estimated now from `surface.md`; phases 6 and 8 are **re-estimated when they start** (the finding count is only known then). Record each decision: `state.py log <phase> "plan: W=<W>, E≈<E> → one pass | <n> workers | one pass with resets"`, and say it in one line.

`state.py log 3-surface done`.

## Phase 4 — Run the tests (unless `--tests=none`)

**Why:** a security test that exists but does not run (disabled, excluded, security switched off in the test profile) protects nothing. TS/AR verdicts come from what actually executed.

1. **Inventory security & architecture tests** (static), with the idioms of the module's stack (Stack guide): tests that call endpoints without / with identities and assert 401/403 (`spring-security-test` `jwt()` / `@WithMockUser`, Supertest, DRF `APIClient.force_authenticate`, FastAPI `TestClient`, `WebApplicationFactory`, `httptest`, request specs, Laravel `actingAs`), policy / guard unit tests, architecture rules (ArchUnit, ArchUnitTS, dependency-cruiser, import-linter, NetArchTest, Semgrep), Cypress / Playwright auth specs → list them in `surface.md` under `## Security tests`.
2. **Per module**, log the command first (memory rule 4), then run with a generous timeout, output to `<out>/evidence/tests-<module>.log`. Use the command the repo documents; otherwise:
   - Maven `./mvnw -B verify` (wrapper) or `mvn -B verify` · Gradle `./gradlew check` (integration tests with Testcontainers need Docker: check `docker info` first).
   - Node `npm ci && npm test` · `yarn install --frozen-lockfile && CI=true yarn test` · `pnpm install --frozen-lockfile && pnpm test` (Angular: `ng test --watch=false`; Jest/Vitest: `--watchAll=false` / `--run`).
   - Python `pytest` (Django: `python manage.py test` when there is no pytest config) · .NET `dotnet test` · Go `go test ./...` · Ruby `bundle exec rspec` / `bin/rails test` · PHP `vendor/bin/phpunit` / `php artisan test`.
   - `--tests=security`: only the files from step 1.
3. After each module: `state.py log 4-tests "done <module>: <pass>/<fail>/<skip>, security tests executed: <list or none>"` — counts from the runner's report (JUnit XML in `target/*-reports` / `build/test-results`, Jest/Vitest summary, pytest summary, `dotnet test` / `go test` output).
4. Cannot run (no network to the artifact repo, no Docker, compile error) → `state.py log 4-tests "NOT RUN <module>: <exact reason>"`. No retry loops, no invented counts.
5. **Split across workers** when the Phase 3 plan says so: one worker per module, **one after another** (test suites compete for Docker, ports and the build cache). Each worker receives `<out>`, `<skill-dir>`, the module path, its exact test command, steps 2–4 above and memory rule 4, and returns one line: `<module>: <pass>/<fail>/<skip>, security tests executed: <list or none>` (or the `NOT RUN` reason). You write that line to the journal. Modules already carrying a `done <module>` journal line are skipped.

`state.py log 4-tests done`.

## Phase 5 — Check every control

Read [checklist.md](checklist.md) now, whole (re-read it after any resume — it is not in your context anymore).

1. **Entry-point inventory first (AZ-02/03).** Per source file holding entry points: append one line per entry point to `state/inventory.tsv` (`module⇥class#method⇥verb+path or queue⇥annotation verbatim (method or class)⇥caller-supplied id params⇥verdict`), then append the file path to `state/inventory.done`. Skip files already in `inventory.done`.
2. **Custom security code line by line** (from `surface.md`). Fail-open patterns: a "deny" value that is always true, `default -> true`, swallowed exceptions returning allow, a missing identity leading to an unsecured path, elevated contexts not restored in `finally`, time-bound rights computed once at startup.
3. **Every checklist family, every ID:**
   - flaw → `python3 <skill-dir>/state.py finding <out> <SEVERITY> <ID[,ID]> <title>` **immediately**; fill at least **Where** and **Evidence** in the created file right away (the rest in Phase 6). This also marks the IDs `FAIL`.
   - no flaw → `state.py verdict <out> <ID> PASS "<file:line or command — one line>"`; not applicable → `N/A "<why>"`; cannot check → `NOT_CHECKED "<why>"`.
   - TK-09: `python3 <skill-dir>/jwt_scan.py <repo> > <out>/evidence/jwt-scan.tsv`.
4. **Parallel workers** when the Phase 3 plan says the phase does not fit in one pass (and your tool offers workers): split by family groups (`IP+TK+AN+AC`, `AZ`, `IN+FE+HD+CR`, `SC+MQ+DP+LG+TS+AR`). A group too big for one worker's budget is split further: `AZ` by module or by batches of entry-point files, the others by family. Each worker receives `<out>`, `<skill-dir>`, `<repo>`, its families (and files), and the six memory rules; it reads **only its families' sections** of `checklist.md`, **writes directly through `state.py`** (it is locked for concurrent writers) and `>>` appends, and returns only a one-line count — the state folder carries the content. After all workers return, run `state.py status`: any ID still `PENDING` goes to a new worker (or to you, if it fits); two rounds without progress on an ID → `NOT_CHECKED "worker made no progress"`.
5. Anything the checklist does not name → `state.py finding` with control `<FAMILY>-other`. The checklist is a floor, not a ceiling.
6. Loop until `state.py status` shows `PENDING=0`. Then `state.py log 5-controls done`.

## Phase 6 — Write the fixes

For each finding with `status: draft` (from `state.py status`): re-read the cited lines from disk, fill every mandate section, using [fix-templates.md](fix-templates.md) adapted to the repo's names, versions and test idioms (mirror an existing test class of the same module). Then write its **`## Checks`** block and its `title_fr`, and set `status: final` in the file header. One finding at a time — finish and save it before starting the next.

**Guard rails:** if AR-01 or TS-02 failed, their finding's fix must contain the full architecture guard rule (T7) and the endpoint-enumeration test (T8) per module, in the module's own stack, adapted to its packages, routes and roles.

**Context plan** (re-estimate now from the draft count, Phase 3 step 8): too big for one pass → batches of draft findings, one worker per batch (parallel is fine — each finding is its own file). Each worker receives `<out>`, `<skill-dir>`, `<repo>`, its `SEC-NNN` ids, this phase's instructions, the FIX-CODE MANDATE section of this file, and memory rules 1–3; it finishes one finding at a time and returns one line (`done: SEC-…, left draft: SEC-…`). Afterwards `state.py status`: findings still `draft` go to a new worker.

`state.py log 6-fixes done`.

## Phase 7 — Dynamic probe (`--live` only; otherwise `state.py log 7-probe "NOT RUN — --live not given"` then `done`)

1. **Local instance.** `--live=<url>` → use it (localhost only). Bare `--live` → start the stack as the repo documents (bootstrap script / `docker compose up -d` / local-profile run), with application output redirected to `${TMPDIR:-/tmp}/tackle:secaudit-<out-folder-name>/<module>.log` (temporary; not `<out>`). Starting is allowed; `down -v` / wiping data never. Ask when secrets are missing or ports conflict. Stop what you started at the end of the phase and log it.
2. Endpoint list from `inventory.tsv` → `<out>/evidence/endpoints.txt` (`METHOD /context-path/path`).
3. Optional tokens: `VALID_TOKEN` (local test user), `EXPIRED_TOKEN` (an `EXPIRED` local token from `jwt-scan.tsv`, or an aged one), `OTHER_ISSUER_TOKEN` (a valid token from another issuer, realm or tenant). Missing → those variants `NOT RUN`.
4. `bash <skill-dir>/probe.sh <base-url> <out>/evidence/endpoints.txt > <out>/evidence/probe.tsv`. Any `LEAK` → `state.py finding … CRITICAL AN-09 …`. `CHECK_*` rows → investigate and classify.
5. With tenant A's token and a known object of tenant B, try the top AZ-03 rows (GET only) → confirmed IDOR: set `confidence: CONFIRMED` in that finding.

`state.py log 7-probe done`.

## Phase 8 — Verify findings

For every CRITICAL/HIGH finding with `confidence: UNVERIFIED`: re-read the code path end to end (entry point → annotation → evaluator → query) and set `confidence: CONFIRMED` (execution evidence or unambiguous code path) or `PLAUSIBLE` (depends on something not visible — say what in **Attack**). Proven wrong → `status: rejected` + one line why (kept for §10). Save after each finding.

Too many to verify in one pass (re-estimate now, Phase 3 step 8) → batches of findings to **fresh** workers; a reader who did not write the finding also makes the check less anchored on the first reading. Each worker receives `<out>`, `<skill-dir>`, `<repo>`, its `SEC-NNN` ids and this phase's instructions, and returns one line per finding: `SEC-NNN CONFIRMED | PLAUSIBLE | rejected — <why>`. `state.py log 8-verify done`.

## Phase 9 — Write the report — from state only

**Shrink evidence first:** `python3 <skill-dir>/state.py compact <out>`, so every evidence file already has its final name (`.gz`, excerpt) before anything references it.

**Findings folder next.** `python3 <skill-dir>/state.py export <out>` writes every non-rejected finding to `<out>/findings/<n>-<severity>/SEC-NNN-<slug>.en.md` (`1-critical/`, `2-high/`, `3-medium/`, `4-low/`, `5-info/`; empty severities get no folder). English is always produced. **Only if `meta.env` has `langs=en,fr`** (the user passed `--lang=en,fr`), it lists the `.fr.md` files still missing: write each one next to its `.en.md` — same sections and code blocks, French prose, code/paths/IDs untranslated, first line `# SEC-NNN · SEVERITY · <title_fr>`. One file at a time, saved before the next. Re-run `export` whenever a finding changes (it moves files when a severity changes and keeps existing translations).

Then write `<out>/security-audit.en.md` — and, **only with `langs=en,fr`**, `<out>/security-audit.fr.md` with the same content in natural French (no franglais; code, paths, identifiers, commands, control IDs untranslated; same finding IDs and order). Never produce French unless it was requested. Build every report **only** from the state folder (memory rule 5). Write section by section and save after each, so a resume continues the report instead of rewriting it.

1. **Verdict & scorecard** — first line: `🔴 NOT DEPLOYABLE — <n> critical, <n> high` / `🟠 FIX BEFORE NEXT RELEASE — <n> high` / `🟢 NO BLOCKER — <n> medium, <n> low`. Counts by severity and family; top-5 findings, one line each.
2. **Target & attack surface** — URL/path, `branch@sha`, date, flags, modules audited / not audited, identity-flow diagram, stacks per module, entry-point counts per type and issuer/tenant (from `surface.md`, `inventory.tsv`).
3. **Findings** — one sub-section per severity (`### Critical`, `### High`, …) holding a table `ID | Title | Controls | Confidence | Effort | File`, where *File* links to `findings/<n>-<severity>/SEC-NNN-<slug>.<lang>.md` (the report in each language links to the files of that language). The full findings live in those files, not in the report.
4. **Coverage matrix** — every row of `coverage.tsv`, with each control's OWASP / CWE reference from `checklist.md`; then a **compliance summary**: findings per OWASP Top 10 2021 category and per OWASP API Security Top 10 2023 category (a category with no finding and all its controls `PASS` is shown as covered; with `NOT_CHECKED` controls it is shown as partly covered).
5. **Entry-point inventory** — all of `inventory.tsv`.
6. **Test evidence** — per module from the `4-tests` journal lines and `evidence/tests-*.log`; security/arch tests found and executed; `NOT RUN` reasons.
7. **Tokens & secrets** — `jwt-scan.tsv` summary and masked secret findings with rotation advice.
8. **Dynamic probe** — `probe.tsv` summary per variant, or `NOT RUN`.
9. **Remediation plan** — *Immediate* (CRITICAL), *This sprint* (HIGH), *Hardening* (MEDIUM/LOW), *Guard rails* (architecture rule + endpoint-enumeration test + CI gates); finding IDs, effort, owner type (dev / ops / identity-provider admin); totals dev vs ops.
10. **Open questions & rejected candidates** — questions for tech lead / security officer / PO with recommended defaults; `status: rejected` findings and why.
11. **Delta since previous round** *(when `meta.env` `previous` is set)* — per previous finding `FIXED` / `STILL OPEN` / `REGRESSED`, then new ones. Match findings by location and flaw, not by control ID: a previous round may have used an older checklist with other IDs.
12. **Re-run** — the exact `/tackle:secaudit …` invocation for the next round, and the note that an interrupted run resumes by re-typing it.

Then generate the remediation checklist: `python3 <skill-dir>/state.py checklist <out>` → `<out>/remediation-checklist.en.md` (plus `.fr.md` with `langs=en,fr`) (every finding as a checkbox, every check as a sub-checkbox, the last verification result, and the one-line command to re-run it). Link it from §9 of the report.

`state.py log 9-report done`.

## Phase 10 — Self-audit gate (mandatory)

0. **Shrink (again, in case Phase 9 added files):** `python3 <skill-dir>/state.py compact <out>` — every `.log` above 1 MB becomes an excerpt (first lines + errors/warnings/test summaries/access decisions) with the full log gzipped in `${TMPDIR:-/tmp}/tackle:secaudit-<out-folder-name>/` (temporary); any other file above 1 MB is gzipped.
1. **Self-validate the checks:** `python3 <skill-dir>/state.py verify <out> --baseline` — runs every check against the vulnerable code. Every check must come out `OPEN`: a check that is `FIXED` or `ERROR` on today's code does not detect its flaw → rewrite it (Phase 6) and re-run the baseline.
2. `python3 <skill-dir>/state.py gate <out>` must print `gate ok`. It fails on: any `PENDING` ID, verdict without evidence, finding not linked or not `final`, CRITICAL/HIGH not verified, finding with fewer than two fenced blocks, unmasked JWT, any plain file above 1 MB in `<out>`, missing `title_fr` or French file (only with `langs=en,fr`), finding without checks or with the example checks, no baseline or a baseline older than a finding, any baseline check not `OPEN`. Fix what it lists (back to the phase concerned), re-run.
3. Report checks:
   - with `langs=en,fr`: every non-rejected `SEC-` appears in both reports' §3 in the same order: `diff <(grep -oE 'SEC-[0-9]{3}' <out>/security-audit.en.md | uniq) <(grep -oE 'SEC-[0-9]{3}' <out>/security-audit.fr.md | uniq)` is empty; every link in §3 resolves to an existing file;
   - §4 has as many rows as `coverage.tsv`, §5 as `inventory.tsv`;
   - `grep -nE 'eyJ[A-Za-z0-9_-]{20,}\.' <out>/*.md` prints nothing;
   - the verdict line matches the counts;
   - no line ending in `**` directly followed by prose (put a blank line after bold labels).
4. `state.py log 10-gate done` then `state.py set <out> status=DONE finished=<iso-date>`.

## Phase 11 — Final summary (chat)

- Verdict line + counts by severity.
- `branch@sha`, clone / worktree path (or in place), modules audited / skipped.
- Tests per module: ran / passed / failed or `NOT RUN`; security tests executed; architecture guard rule present yes/no.
- Probe: ran / `NOT RUN`, leaks found.
- Context plans used (from the `plan:` journal lines): which phases ran in one pass, which were split and into how many workers.
- Absolute paths: `security-audit.en.md`, `findings/` (per-severity folders with their counts), `remediation-checklist.en.md` (and the `.fr.md` files if French was requested), `evidence/`, `state/`; the verify command; symlink or ignore warning; worktree cleanup command if one was created.
- → *"Start with §1, then the §9 Immediate batch."*

No source edits, no commits, nothing posted anywhere.

## Verify mode (`--verify`) — validate the fixes

No audit is run; the existing findings' checks are the acceptance tests.

1. Phase 1 lookup, but take the highest round with `status=DONE` (none → stop: "no finished audit to verify — run /tackle:secaudit first").
2. Get the code to verify, never touching the user's own checkout:
   - `--branch=<fix-branch>` → in the audit's clone or worktree (`meta.env` `repo`, created by this skill): `git fetch --prune` then `git checkout --detach origin/<fix-branch>`. If `repo` is the user's own checkout (code=in-place) → create a worktree for that branch instead (Phase 2 rule) and verify there with `state.py set <out> repo=<worktree>`.
   - no `--branch` → fetch and check out the latest commit of the audited branch the same way (in-place → verify the checkout as it is).
3. Run the tests the checks depend on if they need a build (the `cmd` checks do it themselves).
4. `python3 <skill-dir>/state.py verify <out>` (with `SECAUDIT_BASE_URL` set if `--live` and probe checks exist). It writes `checks.tsv`, appends `checks-history.tsv`, and rewrites `remediation-checklist.{en,fr}.md`.
5. Report in chat: `<n>/<total> findings fixed @<sha>`, the still-open ones by severity, and any **regression** (a check `FIXED` in an earlier run of `checks-history.tsv` and `OPEN` now). `ERROR` results mean the check itself is stale (file moved / renamed): say which and propose the corrected check line — do not mark the finding fixed.
6. All fixed → recommend a full new round (`/tackle:secaudit <target> --branch=<branch>`) to catch flaws the fixes may have introduced; verify mode only proves the known flaws are gone.

The same verification runs standalone from the output folder: `cd <out> && python3 tools/secaudit.py verify .` (printed at the top of the checklist; `tools/secaudit.py` is a copy written by `state.py checklist`) — usable in CI or by a reviewer. It reads `state/meta.env` `repo=` to find the code; on another machine, `python3 tools/secaudit.py set . repo=<path-to-checkout>` first.

---

## Common mistakes

| Mistake | Correct |
|---|---|
| Noting a flaw "to write up later" | `state.py finding` now — later may never exist in your context |
| Resuming from what you remember | `state.py status` + `surface.md`, every time |
| Re-scanning everything after an interruption | Skip `inventory.done` files, non-`PENDING` IDs, `final` findings |
| Writing the report from memory | Only from the state folder |
| Sampling a few controllers | Inventory every entry point |
| A role check present → PASS | Role-only on a handler taking a caller-supplied id → AZ-03 FAIL |
| Authorization annotations / decorators everywhere → PASS | AZ-01 (the mechanism that evaluates them is on) and AZ-08 (non-HTTP handlers have the caller's identity) first |
| CSRF disabled → finding | Only with cookie/session auth (HD-02) |
| "Tests exist" → TS PASS | Executed this run, security not disabled in tests (TS-06) |
| Pasting a found token/secret as evidence | Location + fingerprint + masked value |
| Fix written as prose | Before/After + test, per the mandate |
| Check that matches the whole file or a word present in the fix too | Regex on the exact vulnerable construct; baseline must show `OPEN` |
| Marking a finding fixed because its check `ERROR`ed | `ERROR` = stale check; fix the check, never the verdict |
