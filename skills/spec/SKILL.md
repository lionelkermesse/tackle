---
name: spec
description: Deep-analyze a ticket and produce a novice-friendly per-ticket implementation guide (+ branch, + seed files). WHY-then-WHAT, no source edits applied. Handles new-implementation, review-failed, and analyse (implementation-audit) tickets — reproduce-first for review, run-the-tests-and-report for analyse.
argument-hint: "<TICKET-REF e.g. PROJ-1234> [mode: auto (default) | new | review | analyse] [--ticket-dir=<path>] [--lang=<code>] [--base-branch=<branch>] [--spec[=openspec|speckit] | --openspec | --speckit]"
---

# /tackle:spec — Generate an implementation guide for a ticket

You have been invoked with: **`$ARGUMENTS`**

**Parse the invocation into these parts.** Strip every `--flag` out **first**, then read the positional tokens — that way a flag value can never be mistaken for the ticket-ref or the mode:

1. **Ticket reference** — the **first whitespace-delimited token** (e.g. `PROJ-1234`, `JIRA-1234`, `GH-#456`). Treat that whole token as the ticket ID — do not try to parse a project name out of it. It still must pass the Phase 1 regex.
2. **Mode** *(optional)* — a second token, accepted as `new`, `review`, `analyse`, `auto`, or the flag form `--mode=new` / `--mode review`. It tells tackle **what kind of ticket this is**:
   - **`new`** — a fresh feature / new implementation. No prior failing behaviour to reproduce.
   - **`review`** — a **review-failed / bounced-back** ticket: something was already built, QA/review/PO rejected it, and there is a **defect to reproduce first**. Triggers the reproduction step (Phase 6 §2) and the "confirm it's now fixed" manual check.
   - **`analyse`** *(alias `analyze`)* — an **implementation audit**: something was (supposedly) built, and the goal is to determine **how complete and how correct it is against the specification** — not to guide new work. Produces `analysis-report.md` **instead of** `implementation-guide.md`, runs the project's test pyramid (unit, integration, UI), reconstructs the ticket's status history and comment exchanges, estimates remaining work in hours, and lists PO/BA open questions. Read-only on git: **no new branch is created** (see Phase 3 analyse variant). `analyse` is **never auto-inferred** — only the explicit token selects it.
   - **`auto`** *(default when no mode token is given)* — **you determine the mode** in Phase 2 step 7 from the ticket status, body, and — most importantly — **the comments** (a rejection/QA-bounce/"still broken" comment thread is the strongest signal of `review`). Auto only ever picks `new` or `review`. Always state which mode you inferred and why.

   If the second token is neither a valid mode nor a flag, treat the input as ticket-ref-only (mode `auto`) and note it.
3. **Ticket directory** *(optional)* — a `--ticket-dir=<path>` / `--ticket-dir <path>` flag (aliases `--dir=`, `--ticketdir=`) anywhere in the invocation. It sets the **ticket store** — where fetched ClickUp content is cached (Phase 2). When given, it wins over `$TICKET_DIR` and skips Phase 2's interactive dir prompt.
4. **Documentation language** *(optional)* — a `--lang=<code>` / `--lang <code>` flag (aliases `--language=`, `--locale=`). It sets the language of **everything you write into the ticket folder** — the whole `implementation-guide.md` (all section headings, the `Why:`/`What:` prose, table headers, the manual-test steps) and the comments inside `seed.sh` / `seed.sql`.
   - Accept an ISO 639-1 code (`fr`, `en`, `de`, `es`, `nl`, `pt`, `it`, …) or a plain language name (`french`, `français`, `english`). Normalise to the code.
   - **Default when the flag is absent:** `en`. Do not try to infer the language from the ticket body — a French ticket may still want an English guide. Only the explicit flag decides.
   - **Never translate these, in any language:** code snippets, file paths, `path/to/file.ext:line` citations, identifiers, branch names, commit messages (they follow the repo's detected convention), CLI commands, SQL, environment-variable names, and quoted ClickUp comment text (quote the original, then gloss it in the target language if useful).
   - Your **chat replies to the user** also follow `--lang`. The section numbers (§1…§11) stay numeric so cross-references keep working.
5. **Base branch** *(optional)* — a `--base-branch=<branch>` / `--base-branch <branch>` flag (aliases `--base=`, `--from=`). It names the branch the ticket branch is created **from** (e.g. `--base-branch=dev4`). When given, it **wins over all of Phase 1's auto-detection** and Phase 3 branches straight off it.
   - Before using it, verify the branch exists: `git rev-parse --verify --quiet <branch>` (local) or `git rev-parse --verify --quiet origin/<branch>` (remote, after `git fetch`). If neither resolves, **stop and tell the user** — never silently fall back to a different base, since branching off the wrong base is exactly the mistake this flag exists to prevent.
   - If the flag is absent, Phase 1 step 6 auto-detects as before (symbolic-ref → conventions file → ask the user).
6. **Spec engine** *(optional)* — `--spec=openspec` (shortcut `--openspec`) or `--spec=speckit` (shortcut `--speckit`, aliases `--spec-kit`, `--spec=spec-kit`). A bare `--spec` auto-picks the engine the repo has: `<repo>/openspec` → OpenSpec, `<repo>/.specify` → Spec Kit, both → ask once, neither → warn and continue without one. When an engine is selected, tackle reads its context and writes its artifacts next to the guide (Phase 1 step 9, Phase 6.7).
   - **Absent = no spec engine is touched, read, detected or mentioned**, even if the repo has `openspec/` or `.specify/`. The run is exactly the flag-less tackle.
   - **A spec engine never blocks the guide.** If its pre-check fails, warn, skip every spec step, and produce the guide/report as usual — but the run ends **commit-blocked** (Phase 1 step 9, Phase 8).

**Every parameter is optional and has a default. `/tackle:spec PROJ-1234` alone must run end to end** — never block on a flag the user didn't pass, and never ask for one that has a usable default.

| Parameter | Flag | Default when absent |
|---|---|---|
| Ticket reference | *(positional, required)* | — the only mandatory input |
| Mode | `--mode=` / bare `new`\|`review`\|`analyse`\|`auto` | **`auto`** — inferred in Phase 2 step 7 from status + body + comments (`analyse` never inferred — explicit only) |
| Ticket directory | `--ticket-dir=` | `$TICKET_DIR` if set, else the Phase 2 Default/Custom prompt (Default = `$HOME/Documents/clickUp`) |
| Documentation language | `--lang=` | **`en`** — no prompt, no inference from the ticket body |
| Base branch | `--base-branch=` | auto-detected in Phase 1 step 6 (`origin/HEAD` → conventions file → ask only as a last resort) |
| Spec engine | `--spec[=openspec\|speckit]`, `--openspec`, `--speckit` | **off** — no spec engine detected, read or written, no prompt |

Only two things may ever prompt the user for a value: the ticket directory (when neither flag nor env var is set) and the base branch (only if auto-detection genuinely fails). (A bare `--spec` on a repo with both engines asks once which one — the user opted in to the flag.) Everything else resolves silently to its default.

Your job is to **fetch the ticket from ClickUp**, produce a step-by-step **learning walkthrough** in a **per-ticket folder**, pair it with seed files when manual tests need DB data, and leave the user on a fresh git branch named after the ticket. (In `analyse` mode the deliverable is an **audit report** instead — `analysis-report.md` — and no branch is created.) The user applies the source edits themself in their IDE — **you must NEVER edit source files**.

Ticket content is fetched live from the ClickUp REST API via `curl` + a personal token (no MCP server, no manual `~/Documents` dump required) and cached under `<ticket-store>/$ARGUMENTS/` (resolved from `--ticket-dir=` → `$TICKET_DIR` → prompt; default `$HOME/Documents/clickUp`) — see the Prerequisite section and Phase 2.

**Output location convention.** Everything for a single ticket **round** lives in **one** folder named after the ticket ID plus the round suffix — `$ARGUMENTS` on round 1, `$ARGUMENTS-v<N>` on later rounds (see Phase 2's round detection; matches the branch name). It holds the ticket cache (description, comments, attachments), the implementation guide, and the seed files, all together; each round gets its **own** folder so a new round never overwrites the previous round's guide. By default the folder is created under the user's home (`$HOME/Documents/clickUp/<folder-name>/`) so the artifacts survive across worktrees and aren't tied to one checkout. The location is chosen **once** in Phase 2 (a `--ticket-dir` flag, the `$TICKET_DIR` env var, or a single Default/Custom prompt) — there is no second location prompt. A **symlink** is then placed inside the repo (default `<repo>/.idea/tackle/<folder-name>`) so the IDE can browse the folder like any other project folder; `tackle/` there is only the symlink's directory name, not a separate real folder. Files written into the folder: `implementation-guide.md`, optionally `seed.sh` and `seed.sql`, and — with a working `--spec=speckit` — the `speckit/` feature folder.

The command is project-agnostic. Discover the surrounding repo's conventions; do not hardcode anything.

---

## Hard rules (read before doing anything)

1. **Never edit source files.** Only write into the tackle folder (plus, with OpenSpec, the git-ignored `<repo>/openspec/changes/<change-name>/` folder — Phase 6.7a). Spec Kit artifacts live **inside the tackle folder** (`<ticket-folder>/speckit/`), never in the repo. The tackle folder stays the home of every deliverable, with or without a spec engine. The user applies edits in their IDE — that is the whole point.
2. **Never stage, commit, push, force-push, or rebase published branches.** The only mutations you may perform are: fetching the ticket from ClickUp and writing it into the ticket folder (Phase 2), branch creation (Phase 3 — `new`/`review` modes only), tackle folder/symlink creation (Phase 4), and installing the global AI commit guard under `~/.config/git/hooks/` + `git config --global core.hooksPath` (Phase 1 step 10 — only when absent or tackle's own older version). The ClickUp fetch is **read-only** — HTTP GET only, never POST/PUT/DELETE; never create, update, comment on, or close tasks. In **`analyse` mode** you may additionally **run** the project's existing test suites and start/drive the app locally (build artifacts and test output are acceptable side effects) — but still zero source edits, zero git mutations, and any throwaway UI-test scripts go in the scratchpad, never the repo. In **every mode** you may start the project's local docker compose stack (Phase 4.5) — starting containers is allowed; deleting volumes/data is not.
3. **Re-verify every file path and line number before citing it.** Re-read the file right before quoting it in the guide (use whatever file-read primitive your runtime offers). If the line moves between read and write, re-verify.
4. **WHY before WHAT.** Every step in the guide starts with a short *Why* paragraph (the reason for the change, the constraint, the gotcha) and only then shows the *What* (the edit).
5. **Novice-friendly.** Expand domain abbreviations on first use. Recall any role / realm / module splits the project relies on.
6. **Match the depth of the discovered template** (typically several hundred lines). Do not compress sections away. If no template exists, produce the full 8-section skeleton anyway.
7. **No source edits, no `git add`, no `git commit`.** Just write the guide and seed files. Anything else is the user's job.
8. **On abort, print a rollback list.** If you stop after fetching the ticket, creating the branch, or the symlink, tell the user exactly what to remove (the single ticket folder path, branch name, symlink path) so they can roll back cleanly. Don't delete anything yourself.

---

## ⛔ CODE-BLOCK MANDATE — read this twice (the #1 failure mode)

The most common way this command fails is a guide that **describes** edits in prose bullets instead of **showing** them as code. A guide that says *"Add `Integer totalScore` to `Report.java`"* is **WRONG and REJECTED**. That is a description, not an edit. The implementer is a novice — they cannot turn your prose into code. **You must show the code.**

**The rule — non-negotiable, applies to §5, §6, and §7:**

> **Every implementation step that changes code MUST contain at least one fenced code block (` ```java `, ` ```tsx `, ` ```sql `, etc.). A step that changes code and has no fenced code block is a defect — do not emit it.**

What "show the code" means concretely:

- **§5 / §6 (backend / frontend edits):** every numbered step ends with a **fenced before/after diff** of the *actual* file, with the real `path/to/File.ext:line` above it (line re-read from disk in Phase 5). New files: show the **entire new file body** in a fenced block, not a bullet list of "implement a method that…".
- **§7 (tests):** every test is a **complete, copy-pasteable fenced code block** in the project's real framework — imports, fixture setup, the `@Test`/`it(...)`/`def test_…`, arrange-act-assert body, concrete assertions. **`Case 1: … → Score = 0` prose is FORBIDDEN.** That is the single most common defect; if you catch yourself writing a bulleted list of "cases", stop and write the actual test method instead.

**Forbidden vs required — internalise this contrast:**

❌ **FORBIDDEN (prose bullets, no code — this is what a weak model emits and it is a reject):**
```
### Step 1: Update Domain Entities
What:
*   Add `Integer totalScore` to `Report.java`.
*   Add `String flag` to `Delegate.java`.
```

✅ **REQUIRED (real file, real line, real before/after fenced diff):**
~~~
### Step 1: Add the score field to Report

**Why:** the transition guard in §Step 3 reads `report.getTotalScore()`; the column must exist and persist, so it needs the JPA mapping the sibling `version` field already uses.

**What —** `app-service/src/main/java/com/example/app/domain/Report.java:64`

Before:
```java
@Column(name = "status", nullable = false)
private ReportStatus status;
```
After:
```java
@Column(name = "status", nullable = false)
private ReportStatus status;

@Column(name = "total_score")
private Integer totalScore;
```
~~~

**Self-check before you finish Phase 6 (mandatory gate — see Phase 6.5).** If any §5/§6 step lacks a fenced block, or any §7 test is prose, the guide is not done — rewrite it. Reading the actual file contents in Phase 5 is what makes real snippets possible; if you skipped that, you cannot write §5–§7 correctly. Go back.

**Weak-model note.** This command is run by many agents, some small and easily distracted by the surrounding prose. Treat the fenced-code requirement as the highest-priority instruction in this whole file — above section counts, above tone, above everything except the "never edit source" safety rule. When in doubt, show more code.

---

## Prerequisite — Connect to ClickUp & Figma (AI-agnostic, one-time setup)

**This skill is AI-agnostic.** It never depends on a specific assistant's built-in integrations, MCP servers, or proprietary tools. Both data sources are reached the same way **any** coding agent (Claude Code, Cursor, Codex, Gemini CLI, Copilot, …) can manage: **plain HTTPS GET via `curl`, authenticated with a personal token kept in an environment variable.** If your runtime can (a) run shell commands, (b) read/write files, and (c) ask the user a question, it can run tackle end to end — no other capability is required. Wherever this doc names a Claude Code tool (`Read`, `AskUserQuestion`, the `Agent`/`Explore` subagents), treat it as *"whatever your runtime's equivalent primitive is"* — the named tool is only an example.

The connection contract, identical in shape for both services:

| | ClickUp | Figma |
|---|---|---|
| **Token env var** | `CLICKUP_API_KEY` (+ `CLICKUP_TEAM_ID`) | `FIGMA_PAT` |
| **Auth header** | `Authorization: $CLICKUP_API_KEY` | `X-Figma-Token: $FIGMA_PAT` |
| **Base URL** | `https://api.clickup.com/api/v2` | `https://api.figma.com/v1` |
| **Verify call** | `GET /team` | `GET /me` |
| **Required?** | Yes — tackle can't fetch the ticket without it | Optional — secondary source (design mockups) |
| **If env var missing** | Ask the user for it, then continue | Ask once; a decline = opt out of Figma entirely |
| **Access** | **Read-only (GET only)** | **Read-only (GET only)** |

For each service: **check the env var first → if present, use it → if missing, ask the user (using your runtime's question primitive) and offer to persist it → verify with the call above → never POST/PUT/DELETE.** The two sections below give the exact commands.

> **Load the persisted tokens before checking.** These tokens are persisted to the user's shell rc files (`~/.zshenv`, `~/.zshrc`, `~/.bashrc`), but many runtimes run shell commands in a **non-interactive** shell that does not auto-source them — so `$FIGMA_PAT` / `$CLICKUP_API_KEY` can read empty even when the token *is* persisted, causing a false "missing" and a needless re-ask. **Before deciding a var is missing, source the rc files, then read the var**, e.g.:
> ```bash
> for f in ~/.zshenv ~/.zshrc ~/.bashrc; do [ -f "$f" ] && . "$f"; done 2>/dev/null
> echo "CLICKUP_LEN=${#CLICKUP_API_KEY} TEAM_LEN=${#CLICKUP_TEAM_ID} PAT_LEN=${#FIGMA_PAT}"
> ```
> Only treat a var as missing (and ask the user) if it is still empty **after** this. Same rule for both services below.

### ClickUp (fetches the ticket)

Phase 2 reads the ticket through the **ClickUp REST API v2** using a personal API token — **not** through any MCP server. (The popular `@taazkareem/clickup-mcp-server` MCP gates `get_task`/`get_comments` behind a paid `CLICKUP_MCP_LICENSE_KEY`; the raw REST API has no such paywall, so we call it directly with `curl`.)

1. **Get two ClickUp secrets and export them as env vars:**
   - `CLICKUP_API_KEY` — ClickUp → *Settings → Apps → API Token* (personal token, starts `pk_`).
   - `CLICKUP_TEAM_ID` — the number in the workspace URL: `app.clickup.com/<TEAM_ID>/...`.
   ```bash
   # add to ~/.zshrc and/or ~/.bashrc, then re-source
   export CLICKUP_API_KEY="pk_YOUR_TOKEN"
   export CLICKUP_TEAM_ID="YOUR_TEAM_ID"
   ```
2. **Verify the token works** (lists the workspace — should print your team):
   ```bash
   curl -s -H "Authorization: $CLICKUP_API_KEY" https://api.clickup.com/api/v2/team
   ```
3. **No MCP server, no restart, no license key needed.** All ticket reads are plain HTTPS GETs (see Phase 2). **First source the rc files** per the note above, then check both vars. If either is still empty, **do not just tell the user to go edit their rc files — prompt interactively** (your runtime's question primitive), for each missing var, then persist idempotently and export for the current run — exactly as the Figma PAT is handled below:
   ```bash
   # for each missing var (VALUE = what the user typed):
   sed -i '/^export CLICKUP_API_KEY=/d' ~/.zshrc ~/.bashrc 2>/dev/null
   printf "export CLICKUP_API_KEY=%q\n" "$VALUE" | tee -a ~/.zshrc >> ~/.bashrc
   export CLICKUP_API_KEY="$VALUE"   # same shape for CLICKUP_TEAM_ID
   ```
   Then re-run the verify call. Both vars are **required** — unlike Figma, tackle cannot fetch the ticket without them, so there is no opt-out: keep prompting until both verify or the user aborts.
4. **Security:** the API token is full workspace access. Keep it out of chat/commits; rotate it if it leaks.

This skill **only reads** from ClickUp (HTTP GET only). It must never POST/PUT/DELETE — never create, update, comment on, move, or delete ClickUp tasks.

### Figma (renders attached to the guide)

Figma is a **secondary** source: tackle still runs fully without it, but when configured it pulls the design mockups into `attachments/figma/`. Set it up the same way as ClickUp — env vars, asked for when missing, persisted.

5. **Figma Personal Access Token — `$FIGMA_PAT`** (starts `figd_`, generated at https://www.figma.com/developers/api#access-tokens). Sent in the REST `X-Figma-Token` header, never `Authorization`.
   - **Check first (after sourcing the rc files per the note above):** `echo "PAT_LEN=${#FIGMA_PAT}"` — non-zero means already persisted (the `figma-connect` convention lives in `~/.zshenv`); use it, do **not** re-ask.
   - **If empty, ask the user once** (exactly as the ClickUp keys are required-on-demand): request the `figd_` token, warn it's plaintext-on-disk, then persist idempotently to both files and export for the current run:
     ```bash
     sed -i '/^export FIGMA_PAT=/d' ~/.zshenv ~/.bashrc 2>/dev/null
     printf "export FIGMA_PAT=%q\n" "$TOKEN" | tee -a ~/.zshenv >> ~/.bashrc
     export FIGMA_PAT="$TOKEN"
     ```
   - **A declined/empty PAT means the user does not want Figma.** Treat it as a clean opt-out: skip *all* Figma work for this run (no file-key resolution, no project/repo prompt, no `attachments/figma/`), note it in one line, and never re-ask later in the run. ClickUp attachments are unaffected. Steps 6–7 below only apply once a PAT is present.
6. **Figma file key — by project name** *(only when a PAT is present).* A Figma file is identified by its `FILE_KEY`. Resolve it in this order:
   - If a Figma URL appears in the ticket body/comments, take `FILE_KEY` straight from the URL (segment after `/file/`, `/design/`, or `/proto/`).
   - Otherwise resolve **by project name** via the persisted aliases (`figma-connect`): `$FIGMA_FILE_<PROJECT>` (e.g. `$FIGMA_FILE_SHOP`, `$FIGMA_FILE_BILLING`). If the user names the project, use that alias.
   - **If the user doesn't know the project, guess from the repo** detected in Phase 1 — uppercase the repo/module name and try `$FIGMA_FILE_<REPO>` (e.g. repo `shop` → `$FIGMA_FILE_SHOP`). Only ask the user if that alias is unset or the guess is ambiguous. To add a new alias: `export FIGMA_FILE_<ALIAS>=<FILE_KEY>` in `~/.zshenv` + `~/.bashrc`.
7. **Verify the PAT works:** `curl -s -H "X-Figma-Token: $FIGMA_PAT" "https://api.figma.com/v1/me" | head -c 200` should return your Figma account JSON (a `403` means the token is bad — re-ask).

Figma reads are **GET-only** (REST + PAT), never a write — same read-only contract as the ClickUp side.

---

## Phase 1 — Validate input and discover the project

1. If `$ARGUMENTS` is empty: stop and tell the user `Usage: /tackle:spec <TICKET-REF> [new|review|auto]`. Do not proceed.
2. Validate the **ticket ID** (the first token, after stripping any mode token): it must match `^[A-Za-z0-9._#-]+$` (no slashes, no `..`, no whitespace). If not, stop with a clear error — the ID is used both as a directory name and as a branch name, so anything fancier is unsafe. **From here on, every `$ARGUMENTS` in a path or branch name means this parsed ticket reference (the first token), never the raw invocation string with the mode token appended.**
3. Get the repo root: `git rev-parse --show-toplevel`. If the command fails, stop and tell the user this command requires a git repo.
4. Read context references in parallel (skip ones that don't exist). These names vary by agent; check whichever apply to your runtime:
   - **Repo-level conventions file** at `<repo>/` — commonly `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursorrules`, `.github/copilot-instructions.md`, or similar. Covers module layout, ports, base branch, build commands.
   - **Global personal rules file** for the agent in use — e.g. `~/.claude/CLAUDE.md` (Claude Code), `~/.config/cursor/instructions.md` (Cursor), or whatever the runtime supports. Covers commit format, naming conventions, etc.
   - **Project-scoped memory store** for the agent in use — e.g. `~/.claude/projects/<encoded-repo-path>/memory/MEMORY.md` (Claude Code), or the runtime's equivalent. Holds durable context the user has built up about this repo.
5. Detect the **structural template**: pick the most recently modified `implementation-guide.md` under `${TICKET_DIR:-$HOME/Documents/clickUp}/*/`, the legacy `$HOME/Documents/tackle/*/`, or `<repo>/.idea/tackle/*/`. If none exists, fall back to the most recent legacy `<repo>/.run/*-implementation-guide.md` (or `*-guide.md`, `*-runbook.md`). If absent everywhere, use the 8-section skeleton below. When a template is found, mirror its section order, headings, table shapes, and depth.
6. Detect the **base branch**:
   - **If `--base-branch=<branch>` was passed, use it and skip the rest of this step.** Verify it resolves (`git rev-parse --verify --quiet <branch>` or `origin/<branch>` after a `git fetch`); if it doesn't, stop and tell the user rather than falling back.
   - Otherwise try `git symbolic-ref refs/remotes/origin/HEAD` → strip `refs/remotes/origin/`.
   - If that fails, look for hints in the repo-level conventions file (`CLAUDE.md` / `AGENTS.md` / etc., whichever applies — see step 4) — e.g. `dev4`, `develop`, `main`.
   - As a last resort, ask the user which branch to base the ticket branch on.
7. Detect the **commit-message convention**: `git log --oneline -n 30 <base-branch>`. Pick up patterns like `[TYPE] TICKET : ...`, Conventional Commits (`feat(scope): ...`), Gitmoji, etc. Reuse whatever you find.
8. Detect **login credentials / seed setup**: scan `local-scripts/**`, `seed*`, `users.json`, `bootstrap*`, `docker-compose*.yml`, `.env*` for usernames/passwords/realms/DB connection details. Note what you found; if nothing, leave a `TODO` placeholder in the guide.
9. **Spec-engine pre-check (only with a spec flag — no flag = skip this step entirely, run no detection).**

   **Resolve the engine.** `--spec=openspec`/`--openspec` → OpenSpec; `--spec=speckit`/`--speckit` → Spec Kit; bare `--spec` → `<repo>/openspec` exists → OpenSpec, `<repo>/.specify` exists → Spec Kit, both → ask once, neither → **spec failure** (`no spec engine found`).

   **Check the engine.** Every check must hold — never run `openspec init` / `specify init`, never create `openspec/` / `.specify/`, never write to `.gitignore` or `.git/info/exclude` yourself:

   | Check | OpenSpec | Spec Kit |
   |---|---|---|
   | CLI installed | `openspec --version` | `specify --version` (or `uvx --from git+https://github.com/github/spec-kit.git specify --version`) |
   | Repo has a root | `<repo>/openspec` exists (a symlink outside the repo is the expected setup) | `<repo>/.specify` exists |
   | **Can never be committed** | `git -C <repo> check-ignore -q openspec` returns 0 **and** `git -C <repo> ls-files openspec` prints nothing | same with `.specify`; also `git -C <repo> ls-files .claude/commands \| grep speckit` prints nothing |
   | Fix to tell the user | add `/openspec` (no trailing slash — it may be a symlink) to `<repo>/.git/info/exclude` | add `/.specify` to `<repo>/.git/info/exclude` (or `~/.gitignore_global`) |

   **On any failed check → warn, continue, commit-block.** Tell the user in one line which check failed and its fix, then run the rest of tackle exactly as without a spec flag: no spec context read, Phase 6.7 skipped, guide/report/seeds/branch/symlink all produced normally. Record the failure as **`SPEC BLOCKER: <check> → <fix>`** — it is carried into the guide's header and §10, and into Phase 8, which **withholds the suggested commit message** until it is fixed. A failed ignore check is the most serious one: AI files would land in git.

   **On success, read the engine's context** — a second source beside the code:
   - **OpenSpec:** `openspec list --specs`, and every `openspec/specs/<capability>/spec.md` that touches the ticket's area — **documented current behaviour**, built up by earlier tickets. Prefix every `openspec` command of the run with `OPENSPEC_TELEMETRY=0`.
   - **Spec Kit:** `.specify/memory/constitution.md` — the project's **principles**, which every guide step must respect (Phase 5) — plus any `specs/*/spec.md` (or earlier `<ticket-store>/*/speckit/spec.md`) that touches the ticket's area. **Never run `.specify/scripts/*/create-new-feature.*`, `/speckit.specify`, or the Spec Kit git extension** — they create their own `NNN-name` branch and write into `specs/`; tackle owns the branch (Phase 3) and the folder.

10. **AI commit guard (every mode, every run, with or without a spec flag).** Tackle always creates `.idea/tackle/` and may touch spec folders, so make sure git refuses to commit them. The guard is a global hook dispatcher: `~/.config/git/hooks/dispatch` (+ one symlink per hook name), wired with `git config --global core.hooksPath`. It blocks commits that stage AI paths, then chains to the repo's own `.git/hooks/<name>`.

    Resolve the state, then act — **never overwrite anything that isn't tackle's own guard**:

    | State | Action |
    |---|---|
    | `git config --global core.hooksPath` resolves to `~/.config/git/hooks` **and** `dispatch` is executable **and** contains `# tackle-ai-guard v1` | ✓ nothing to do |
    | `core.hooksPath` unset **and** `~/.config/git/hooks/dispatch` absent | **install** (below), then re-check |
    | `dispatch` present with an **older** `tackle-ai-guard v<N>` marker | **install** (overwrite — it is tackle's own file), then re-check |
    | `core.hooksPath` points elsewhere, or `dispatch` exists **without** the marker (user's own) | do **not** touch; warn `⚠️ AI commit guard not installed: global core.hooksPath already set to <value>` |
    | `git -C <repo> config --local core.hooksPath` is set (husky v9, lefthook…) | the global guard does **not** run in this repo; warn `⚠️ repo overrides core.hooksPath (<value>) — AI commit guard inactive here, .gitignore_global still applies`. Never edit the repo's hooks (they are tracked files). |

    **Install** — run this block exactly as written, from column 0 (the heredoc `EOF` and the shebang must not be indented). It writes only under `~/.config/git/hooks/` + one global git setting:

```bash
hooks="$HOME/.config/git/hooks"
mkdir -p "$hooks"
cat > "$hooks/dispatch" <<'EOF'
#!/usr/bin/env bash
# tackle-ai-guard v1
# Global hook (core.hooksPath): blocks staged AI files, then chains to the repo's own .git/hooks/<name>.
set -u
name=$(basename "$0")

if [ "$name" = pre-commit ] || [ "$name" = pre-merge-commit ]; then
  ai='(^|/)(openspec|\.specify|\.claude|\.playwright-mcp|\.cursor|\.codex|\.gemini|\.serena|\.aider[^/]*)(/|$)'
  ai+='|(^|/)(CLAUDE(\.local)?\.md|AGENTS\.md|GEMINI\.md|\.mcp\.json|\.cursorrules|\.windsurfrules)$'
  ai+='|(^|/)\.github/copilot-instructions\.md$|(^|/)\.idea/tackle(/|$)'
  blocked=$(git diff --cached --name-only --diff-filter=ACMR | grep -E "$ai")
  if [ -n "$blocked" ]; then
    echo "⛔ Commit refused: AI tooling files are staged:" >&2
    echo "$blocked" | sed 's/^/   /' >&2
    echo "Unstage them: git restore --staged <path>" >&2
    exit 1
  fi
fi

repo_hook="$(git rev-parse --git-common-dir)/hooks/$name"
[ -x "$repo_hook" ] && exec "$repo_hook" "$@"
exit 0
EOF
chmod +x "$hooks/dispatch"
for h in applypatch-msg pre-applypatch post-applypatch pre-commit pre-merge-commit prepare-commit-msg commit-msg post-commit pre-rebase post-checkout post-merge pre-push post-rewrite push-to-checkout pre-auto-gc sendemail-validate post-index-change; do
  [ -e "$hooks/$h" ] && [ ! -L "$hooks/$h" ] && continue   # never replace a real file
  ln -sf dispatch "$hooks/$h"
done
git config --global core.hooksPath "$hooks"
```

    Before installing, check `<repo>/.git/hooks/` for executable hooks: the dispatcher chains to them, so they keep running — say so in the announcement. After installing, **prove it works** in a throwaway repo in the scratchpad (`git init`, `git add -f .claude/x`, `git commit` must exit non-zero with `⛔ Commit refused`), then delete that repo. A guard you did not watch refuse a commit is not installed. Guard warnings go into Phase 8; they do **not** withhold the commit message (only a `SPEC BLOCKER` does).

Announce briefly to the user what you discovered (one short paragraph) before going further.

---

## Phase 2 — Fetch the ticket from ClickUp (and persist it)

The ticket reference (`$ARGUMENTS`, e.g. `PROJ-1234`) is a ClickUp **custom task ID**. Fetch its content **directly from the ClickUp REST API** (via `curl`, using `$CLICKUP_API_KEY` + `$CLICKUP_TEAM_ID`) — do **not** require the user to have a local dump under `~/Documents` first, and do **not** use the ClickUp MCP server (its reads are paywalled). The local folder is now an output of this phase, not a precondition.

**Ticket store convention.** All fetched ticket content for a single ticket lives under `<ticket-store>/$ARGUMENTS/`. Resolve `<ticket-store>` **once**, in this precedence order, then stop:

1. **`--ticket-dir=<path>` flag** from the invocation (parsed in the header) — if present, use it and **skip the prompt**.
2. **`$TICKET_DIR` env var** — if set and non-empty, use it and **skip the prompt**.
3. **Otherwise prompt interactively** (your runtime's question primitive) with these options:
   - **Default** — `$HOME/Documents/clickUp` (recommended).
   - **Custom** — the user **types an absolute path directly** (an "Other"/free-text answer, or a plain-text path if your primitive has no free-text option). Never silently fall back to the default when the user wants custom — take the typed path.

Treat the chosen value as the **parent**. **Detect the ticket's round before creating anything** — run the Phase 3 round scan now (`git fetch`, then list `$ARGUMENTS` / `$ARGUMENTS-v*` local + remote; highest pushed round N means this run is round N+1). The per-ticket folder mirrors the round: round 1 → `<value>/$ARGUMENTS/`, round N ≥ 2 → **`<value>/$ARGUMENTS-v<N>/`** — a fresh folder per round so the previous round's guide, report, and seeds are **never overwritten**; the old folder stays untouched as the audit trail. (In `analyse` mode, use the round of the branch being audited.) Resolve the final directory once (`realpath -m`, no `~`/`$HOME`/vars) and call it `<ticket-folder>` for the rest of the run. Phase 3 reuses this round decision — the branch and the folder always carry the **same** `-vN`.

**Before you download a single attachment, read Appendix A (API cookbook).** It carries the concrete `curl` recipes and the failure modes that silently write the wrong bytes to disk: ClickUp attachments hidden in the comment `comment[]` array (not `comment_text`), pre-signed URLs that reject the `Authorization` header, Figma's `X-Figma-Token` header, the `node-id` dash-vs-colon conversion, and the mandatory verification after every download. It also covers **non-image attachments** — PDFs, `.docx`, `.xlsx`, `.csv`, archives — which you must download **and read**, not merely link.

Steps:

1. **Always refresh the cache — every run, old ticket or new.** A pre-existing `<ticket-folder>` is **never** grounds to skip fetching: the ticket may have gained comments, attachments, status changes, or an edited description since the last run, and a guide/report written from stale cache is wrong by construction. On every invocation, re-fetch the task body, the full comment thread, the attachment list (and, in analyse mode, the status history) fresh from the API and **overwrite the ticket-sourced cache files** (`$ARGUMENTS.md`, `comments.md`, `attachments.md`, `status-history.md`, `related-tickets.md`). Two guardrails:
   - **Generated artifacts are never clobbered by the refresh** — `implementation-guide.md`, `analysis-report.md`, `seed.sh`/`seed.sql` from a prior round stay untouched until their own phase rewrites them deliberately.
   - **Only if the API is unreachable this run** (network down, token invalid) may the stale cache be used as a fallback — and then every use of it is flagged: say so in chat and put a `⚠️ built from cached ticket data of <file mtime> — API unreachable` line at the top of the guide/report.
2. **Fetch from the ClickUp REST API** with `curl`. A ref like `PROJ-1234` is a **custom** task ID, so always pass `custom_task_ids=true&team_id=$CLICKUP_TEAM_ID` — without those, the API treats the path segment as a numeric internal id and 404s.
   - **Task body:**
     ```bash
     curl -s -H "Authorization: $CLICKUP_API_KEY" \
       "https://api.clickup.com/api/v2/task/$ARGUMENTS?custom_task_ids=true&team_id=$CLICKUP_TEAM_ID&include_markdown_description=true&include_subtasks=true"
     ```
     Capture: `name`, `status.status`, `priority.priority`, `assignees[].username`, `due_date`, the body (prefer `markdown_description`, else `description`, else `text_content`), `custom_fields`, parent/subtask links, **`linked_tasks[]` and `dependencies[]`** (these feed the related-ticket sweep in step 6), and the inline `attachments[]` (per attachment capture `id`, `title`, `url`, `thumbnail_large`, `mimetype`, `size` — these feed the download + naming + image-detection in step 3).
   - **Comments:**
     ```bash
     curl -s -H "Authorization: $CLICKUP_API_KEY" \
       "https://api.clickup.com/api/v2/task/$ARGUMENTS/comment?custom_task_ids=true&team_id=$CLICKUP_TEAM_ID"
     ```
     Capture the full `comments[]` thread (author `user.username`, `date`, `comment_text`) — these often hold the real acceptance detail.
   - **Error handling:** if the JSON has an `err` field (e.g. `"Task not found"`), the ref may be a numeric/internal id — retry once **without** `custom_task_ids`/`team_id` (`.../task/$ARGUMENTS`). If it still fails, fall back to step 4. A `401`/`OAUTH_*` error means the token is bad — stop and tell the user to re-check `$CLICKUP_API_KEY`.
   - Parse the JSON with whatever's available (`python3 -c`, `jq`); don't hand the raw blob to the user.
3. **Persist what you fetched** into `<ticket-folder>/` (`mkdir -p` first). These are the **required ticket files**:
   - `<ticket-folder>/$ARGUMENTS.md` — **required.** Front-matter header (id, name, status, priority, assignees, due date, url) followed by the full description body in markdown.
   - `<ticket-folder>/comments.md` — **required if the task has any comments.** One block per comment: author · timestamp · body.
   - `<ticket-folder>/attachments/` + `<ticket-folder>/attachments.md` — **required if the task has any attachments or any Figma links.** Attachments are saved into **per-source subdirectories** so ClickUp uploads and Figma renders never collide: `attachments/clickup/` and `attachments/figma/`. Download everything, then write one combined markdown index.
     - **ClickUp uploads** → `attachments/clickup/`. `mkdir -p <ticket-folder>/attachments/clickup/`. **Download every attachment regardless of type** — images *and* PDFs, `.docx`, `.xlsx`, `.csv`, archives. For each, build a unique local name `{id}_{title}` (spaces → underscores, keep the extension). The attachment **list** always comes from this run's fresh fetch — never from the old `attachments.md` — so newly added uploads are always caught. Per file: if `<ticket-folder>/attachments/clickup/<name>` already exists, **skip** the download (a ClickUp upload is immutable per `id` — same bytes); a local file whose `id` no longer appears in the fresh list gets a `(no longer on ticket)` note in the index rather than deletion. Otherwise use `dl_clickup` from **Appendix A.2**, which handles the auth-header retry, the redirect follow, and the post-download verification:
       ```bash
       dl_clickup "<url>" "<ticket-folder>/attachments/clickup/<name>" image   # screenshots: prefer thumbnail_large
       dl_clickup "<url>" "<ticket-folder>/attachments/clickup/<name>" doc     # pdf/docx/xlsx/csv: always the real `url`
       ```
       Images may use `thumbnail_large` (smaller, still legible) and fall back to `url`; **documents must always use `url`** — `thumbnail_large` is only a preview picture of the file, not the file. Then **read every document you downloaded** per Appendix A.2.1 and record its digest. A failed download or an unparseable document must **not** abort the run — log a one-line `⚠️` warning and continue.
     - **Figma renders** → `attachments/figma/`. First settle the **PAT** and the **file key** per the Prerequisite "Figma" section:
       - **PAT (gate):** if `$FIGMA_PAT` is empty, **ask the user once** (and persist it, exactly as the Prerequisite describes — same ask-on-demand treatment ClickUp gets). **If the user declines, that is a deliberate opt-out of Figma** — skip the entire Figma sub-step here (no file-key resolution, no project/repo prompt, no `attachments/figma/`), note it in one line, and do not ask again. Everything below runs only with a PAT in hand.
       - **File key:** resolve in order — (1) a Figma URL in the ticket body/comments → take `FILE_KEY` (segment after `/file/`, `/design/`, or `/proto/`) and any `node-id`; (2) else a project the user named → `$FIGMA_FILE_<PROJECT>`; (3) else **guess from the Phase-1 repo** → `$FIGMA_FILE_<REPO>` (uppercased), asking only if that alias is unset/ambiguous.
       - **Render only the specific mockup(s) the ticket needs — never the whole file/page/canvas.** Figma renders any node id you give it into a *single* PNG; hand it a top-level page or a frame that wraps the entire project and the API downsamples that enormous canvas into one image, producing the pixelated, barely-readable output you must avoid. Always drill down to the **individual screen / component frame(s) that the ticket actually touches** (the screen named in the scope, the component being changed) and render *those* nodes one-by-one. A handful of tight, legible frames beats one giant blurry canvas every time. If unsure which frames map to the ticket, render the few candidate frames individually and keep the relevant ones — do not fall back to rendering their parent container.
       - With both in hand, `mkdir -p <ticket-folder>/attachments/figma/`. For each **target frame node**, convert the URL's `-` node separator to the REST `:` form (`1732-78594` → `1732:78594`) and render to PNG (PAT in `X-Figma-Token`, never `Authorization`):
         ```bash
         # 1) ask Figma for a render URL for the node
         IMG_URL=$(curl -s -H "X-Figma-Token: $FIGMA_PAT" \
           "https://api.figma.com/v1/images/<FILE_KEY>?ids=<NODE:ID>&format=png&scale=2" \
           | python3 -c "import json,sys;print(json.load(sys.stdin)['images'].get('<NODE:ID>','') or '')")
         # 2) download the rendered PNG — always overwrite: same node id can hold an updated design
         [ -n "$IMG_URL" ] && curl -s -o "<ticket-folder>/attachments/figma/<FILE_KEY>_<node>.png" "$IMG_URL"
         ```
       - No node-id (whole-file link or a project-alias key with no specific node): **do not render the top-level page/canvas.** Walk the tree to find the individual frames that match the ticket scope — `GET /v1/files/<FILE_KEY>?depth=2` lists pages → their child frames with `id` + `name`. Match frame `name`s against the ticket's screen/feature (e.g. a ticket about "Fund report" → the frame named `Fund report`, not its parent page), pick the 1–few matching frame ids, and render **each frame id individually** through the same `/v1/images` call above. If nothing matches by name, render the most plausible top-level *frames* (a frame is `type:"FRAME"`, not the `CANVAS`/page that holds them) individually, or just record the link in the index if no single frame is sensible — never collapse to one whole-canvas render. Any Figma failure (bad PAT → `403`, unknown key → `404`) is a one-line `⚠️` warning, never an abort.
     - `attachments.md` — a single table `| source | filename | type | local path | url | digest |` covering **both** ClickUp and Figma items (`source` = `clickup` or `figma`). Then, **below the table, embed every image** (mimetype contains `image`, or title ends in `.png/.jpg/.jpeg/.gif/.webp`, or any Figma render) with `![title](attachments/<source>/<name>)` so it renders in the editor.
       **Non-image attachments are downloaded too, never link-only.** PDFs, `.docx`, `.xlsx`, `.csv`, archives — pull them all down (see Appendix A.2), **extract their text** (Appendix A.2.1), and put a 1–2 sentence `digest` in the table row saying what the document contains and what it settles. A document you couldn't parse gets `⚠️ not parsed — read it manually` in its digest cell, so the user knows the guide was written without it.
   Write the raw ClickUp content faithfully; do not summarise or drop sections at this stage.
4. **Fallback only if the REST fetch fails or the task genuinely can't be fetched.** Try the legacy local paths (`<ticket-folder>/$ARGUMENTS.txt`, then `<ticket-store>/$ARGUMENTS.txt`). If those also miss, ask the user to paste the ticket text inline or give a path, and still write it to `<ticket-folder>/$ARGUMENTS.md` so future runs are cached. Never invent ticket content.
5. Read the persisted text. Extract: goal, scope (which screen/service/role/feature), acceptance criteria, "Important" notes, edge cases, recipients, deadlines.
6. **Sweep the referenced tickets.** A ticket rarely stands alone: the real acceptance detail, the original spec, or the bug that caused this bounce-back often lives in a *sibling* ticket. Collect every reference, fetch each one **read-only**, and mine it for context the current ticket assumes but never states.

   **a. Collect the references** from four places:
   - **Structured ClickUp links** — `linked_tasks[]` and `dependencies[]` from the step-2 task body, plus `parent` and any `subtasks[]`.
   - **Ticket IDs in prose** — scan the description **and every comment** for the same ID shape as `$ARGUMENTS`. A generic regex that catches the usual conventions: `\b[A-Z][A-Z0-9]+-[0-9]+\b` (e.g. `PROJ-1234`, `LREAR-1216`). Derive the prefix from `$ARGUMENTS` itself when it has one, but do not *restrict* to that prefix — cross-project references are exactly the ones worth reading.
   - **ClickUp task URLs** — `https://app.clickup.com/t/<id>` or `.../t/<team>/<CUSTOM-ID>`; take the last path segment as the ref.
   - **Never** follow a reference that is obviously not a ticket (a commit SHA, a version tag like `V2-1`, a date). When unsure, fetch it — a 404 is cheap and non-fatal.

   **b. Deduplicate and bound the sweep.** Drop `$ARGUMENTS` itself and anything already fetched. Follow references **one level deep only** — read the tickets this ticket names, but do **not** recurse into *their* references (that explodes fast and drifts off-topic). Cap at **10** related tickets; if there are more, fetch the ones cited in the *comments* first (freshest signal), then those in the description, and **log a one-line `⚠️` naming the refs you skipped** — never silently truncate.

   **c. Fetch each one** with the same GET-only calls as step 2 (body + comments), same `custom_task_ids=true&team_id=$CLICKUP_TEAM_ID` handling and the same numeric-id retry. **A failed fetch is a `⚠️` warning, never an abort** — a referenced ticket may be in a workspace the token can't see.

   **d. Persist a digest,** not the raw dumps: write `<ticket-folder>/related-tickets.md` with one section per related ticket — `### <REF> — <name>` then a `Status · Relation · Why it matters here` line and a **short** summary (goal, and specifically what it tells us that `$ARGUMENTS` leaves unsaid). `Relation` is how you found it: `linked` / `dependency` / `parent` / `subtask` / `mentioned in description` / `mentioned in comment by <user>`. Keep each section tight — this is context, not an archive. Do not download the related tickets' attachments.

   **e. Feed it forward.** Use what you learned in the Phase 5 analysis and cite it in the guide the same way you cite code: name the ticket (`PROJ-1199 says the feed only delivers EXPECTED`). Anything a related ticket **contradicts** in the current ticket becomes a §3 open question. If a related ticket is the one that *caused* this review-failed ticket, its content is prime material for the §2 reproduction.

   If there are no references at all, write nothing and say so in one line.
7. **Determine the ticket mode** (`new` vs `review` — `analyse` is only ever explicit, never inferred). If the user passed an explicit mode token, honour it and skip inference. In explicit **`analyse`** mode, additionally fetch the ticket's **status history** now: `GET https://api.clickup.com/api/v2/task/<id>/time_in_status` (same auth/`custom_task_ids` handling as step 2; a 404/empty answer is a `⚠️`, not an abort) and persist it as `<ticket-folder>/status-history.md` — one chronological line per status with time spent in each. This feeds the analysis report's Timeline section. Otherwise (mode `auto`) infer it — **weight the comments heaviest**, they carry the real bounce-back signal:
   - **`review` signals:** a status like `Reopened` / `In Review` / `QA Failed` / `Rejected`; comments describing what is *still wrong* after a prior delivery ("this is still broken", "doesn't work on role X", "regression", QA screenshots of a failure, a reviewer requesting changes); the body referencing an earlier PR / commit / build that was rejected.
   - **`new` signals:** first-time `Open` / `To Do` status, a spec/acceptance-criteria body with no prior-delivery references, an empty or purely-clarifying comment thread.
   - **Record the outcome**: state `Mode: review (inferred from comments — QA bounced build #123)` or `Mode: new (explicit)` etc. in the Phase 1 announcement, and carry the mode forward — it decides whether Phase 6 emits the **§2 Reproduction** section and the reproduce-then-confirm manual checks.
   - If the signals genuinely conflict and no token was given, default to `review` (reproducing a non-bug is cheap; missing a real defect is not) and flag the ambiguity as a §3 open question.

---

## Phase 3 — Branch setup

**Analyse-mode variant — audit in place, create nothing.** In `analyse` mode you audit the implementation where it lives; you never create a branch:

1. Run `git status` — if there are uncommitted changes, surface them and ask (same as step 4 below); never stash silently.
2. `git fetch`, then check out **the ticket branch** if it exists (`git rev-parse --verify --quiet "$ARGUMENTS"` locally, else `origin/$ARGUMENTS` → check it out tracking). That branch *is* the implementation under audit.
3. If no ticket branch exists anywhere, the work was presumably merged: check out `<base-branch>` and `git pull --rebase`. State which branch + `<short-sha>` the audit runs against — the report cites it.
4. No `git checkout -b`, no commits, nothing pushed. Skip the rest of this phase and continue to Phase 4.

For `new` / `review` modes:

1. Run `git status` and `git branch --show-current`. If there are **uncommitted changes**, surface them with `git status --short` and ask the user how to proceed (commit elsewhere, stash, or abort). Do not silently stash or discard.
2. `git fetch`, then **detect the ticket's round**. List every branch for this ticket, local and remote: the plain name plus versioned ones (`git branch --list "$ARGUMENTS" "$ARGUMENTS-v*"` and `git branch -r --list "origin/$ARGUMENTS" "origin/$ARGUMENTS-v*"`). The plain branch counts as round 1; `-v<N>` is round N. Call the highest round found `<latest>` (e.g. `PROJ-1234-v2`), and note whether `origin/<latest>` exists — **a remote copy means `<latest>` was pushed at least once**.
3. **Pick the working branch by case:**
   - **No branch for the ticket anywhere** → fresh start: `git checkout <base-branch>` → `git pull --rebase` → `git checkout -b $ARGUMENTS`.
   - **`<latest>` exists but was never pushed** (no `origin/<latest>`) → the previous round was never delivered; **reuse it as-is**: `git checkout <latest>` and continue. No suffix bump.
   - **`<latest>` exists and was pushed at least once** → a delivered round is being reopened; **never reuse the pushed branch directly**. Create the next round branch **from `<latest>`'s tip** so the prior work carries forward: `git checkout -b $ARGUMENTS-v<N+1> <latest>` (plain `$ARGUMENTS` pushed → `-v2`; `-v2` pushed → `-v3`, and so on). If only the remote copy exists locally-untracked, branch from it directly: `git checkout -b $ARGUMENTS-v<N+1> origin/<latest>`. If local `<latest>` and `origin/<latest>` have **diverged**, ask the user which tip to base on — never guess, never reset either side. The round was already computed in Phase 2 (the ticket folder carries the same `-v<N+1>` suffix); if what you find here contradicts Phase 2's scan (e.g. a branch appeared meanwhile), stop and reconcile before creating anything.
   - **Current branch is already the correct target** (the reusable unpushed `<latest>`, or an already-created next-round branch) → announce that, then still run step 4.
4. **Rebase onto the base branch — always.** Whichever case applied, the working branch must end this phase sitting on the **up-to-date** base branch (`--base-branch` / Phase 1 auto-detection — `dev{x}`, `valid`, …): with the working branch checked out, `git rebase origin/<base-branch>` (fetch already ran in step 2). A branch just created from the freshly-pulled base tip is already up to date — say so instead of rebasing. This is safe because every branch this phase lands on is unpushed (pushed rounds are never reused — a new `-vN` is cut instead). If the rebase hits **conflicts**, run `git rebase --abort`, report the conflicting files, and ask the user how to proceed — never resolve conflicts on their behalf, never force anything.
5. Announce the outcome in one line — e.g. `Branch: PROJ-1234-v2 (round 2 — PROJ-1234 was pushed, branched from its tip at <short-sha>, rebased on origin/dev4)` — and use this branch name everywhere the ticket branch is referenced downstream (Phase 8 summary, commit/PR wording). The ticket **folder** carries the same round suffix as the branch (`<parent>/$ARGUMENTS-v<N>/` — resolved in Phase 2), so every round's guide and seeds live side by side and nothing from a previous round is ever overwritten.
6. Never `--force`, never `reset --hard`, never delete or rename an existing round branch, never touch the base branch's history.

---

## Phase 4 — Make the in-repo symlink (no second location prompt)

This phase runs **after** the ticket branch is checked out so any filesystem changes happen on the right branch and don't pollute the dirty-tree check.

**There is only one real folder, and it was already chosen in Phase 2.** The ticket cache, the implementation guide, and the seed files all live together in `<ticket-folder>` (default `$HOME/Documents/clickUp/$ARGUMENTS/`, or whatever the Phase 2 flag/env/prompt resolved). **Do not ask the user for a location again** — reuse `<ticket-folder>`. From here on it is also referred to as `<tackle-folder>`; they are the **same directory**. Guide and seed files are written there with simple names: `implementation-guide.md` (or `analysis-report.md` in analyse mode), `seed.sh`, `seed.sql` (the enclosing folder already identifies the ticket).

The only new artifact this phase creates is the **in-repo symlink** so the IDE can browse the folder: `<repo>/<anchor>/tackle/<folder-name>` → `<ticket-folder>`, where `<folder-name>` is the ticket folder's basename — `$ARGUMENTS` on round 1, `$ARGUMENTS-v<N>` on later rounds (so each round's symlink coexists with the previous ones) — and `<anchor>` is `.idea/` by default. (`tackle/` here is just the symlink's directory name inside the anchor — the historical convention — not a separate real folder.)

Steps:

1. Confirm `<ticket-folder>` already exists from Phase 2 (it was created when the ticket was persisted). No `mkdir`, no prompt.
2. Pick the **in-repo anchor** for the symlink. Default to `.idea` if `<repo>/.idea/` already exists or the user uses a JetBrains IDE. Otherwise ask: `.idea/`, `.vscode/`, or `.tackle/` at repo root. Create the anchor (`mkdir -p <repo>/<anchor>/tackle/`).
3. **Enforce gitignore for the anchor.** Run `git -C <repo> check-ignore -q <anchor>/tackle/<folder-name>`. If it returns non-zero (path is **not** ignored), stop and tell the user exactly which line to add to `.gitignore` (e.g. `.idea/tackle/`). Do not write to `.gitignore` yourself; do not create the symlink until the user confirms gitignore is fixed and re-runs `/tackle:spec`.
4. Create the symlink with the **fully resolved absolute** `<ticket-folder>` path as target (resolve once with `realpath -m` / `readlink -f`):
   - If it already exists as a **symlink pointing at the right target**, leave it alone.
   - If it exists as a **symlink pointing somewhere else**, surface the mismatch and ask before overwriting.
   - If it exists as a regular file or regular directory, **stop and ask** — never delete it silently (it may be the user's in-progress work).
   - Otherwise: `ln -s <resolved-absolute-ticket-folder> <repo>/<anchor>/tackle/<folder-name>`.
5. The symlink is purely a convenience for the IDE; every subsequent write happens inside the real `<ticket-folder>`, not through the symlink. Because the attachments downloaded in Phase 2 already live under `<ticket-folder>/attachments/` — the **same tree** the guide is written into — a relative `![](attachments/...)` reference resolves directly. **No attachment copy is needed** (the old two-tree copy step is gone).

**Platform note:** `ln -s` and `chmod +x` are Unix-only. On native Windows (without WSL) this phase will not work as-is — either skip the symlink step or have the user run inside WSL.

Announce `<ticket-folder>` and the chosen symlink path in one short line before continuing.

---

## Phase 4.5 — Database up & inspected (all modes)

Every mode needs eyes on the **real** database before analysing: seed decisions (§8 / Phase 7) must be grounded in what the tables actually contain, review-mode reproduction and analyse-mode test runs need a live DB, and a guide written against an imagined schema is guesswork. So before Phase 5:

1. **Find the stack definition.** Look for `docker-compose.yml` / `compose.yaml` / `docker-compose.*.yml` at the repo root and in the usual spots (`deploy/`, `docker/`, `dev/`), plus what the repo's conventions file (`CLAUDE.md` / `AGENTS.md` / README) says about local setup. Multiple candidate files or required profiles/env you can't resolve → ask the user which to use rather than picking one.
2. **Check whether it's already running:** `docker compose ps` (in the compose file's directory) — look for the DB service in `running`/`healthy` state. Also fine: the DB is reachable without compose (externally managed) — test the connection directly with the creds discovered from `.env` / compose / conventions.
3. **Not running → start it or ask.** Default: start it yourself, detached — `docker compose up -d` (scoped to the needed services if the file defines many, e.g. `docker compose up -d db keycloak`). Ask the user instead when starting is not obviously safe: secrets/vault values are required and absent, the compose file mutates data on boot, ports conflict with something already running, or `docker` isn't available in this session (then have the user run it: suggest `! docker compose up -d`). If the start fails, report the exact error and ask — never loop retrying.
4. **Verify DB access, then inspect the real state.** Connect with the project's client (`psql`, `mysql`, container-exec fallback) and capture what later phases need: the relevant tables' schema, row counts, and the actual status/value distributions for the entities the ticket touches (e.g. `SELECT status, count(*) …`). This snapshot is what §8/Phase 7 seed logic and the analyse coverage verdicts reason from — **real rows, not assumptions**.
5. **No DB reachable at all** (user declined, docker absent, external DB down): do not fabricate DB facts. State it in one line, carry on with the static analysis, and mark every DB-dependent claim accordingly — seeds become `⚠️ unvalidated against live DB`, analyse-mode items capped at `⚠️ (unverified)`, review-mode reproduction falls to its `UNVERIFIED` path.

Never `docker compose down -v`, never drop/truncate/volume-wipe anything — starting services is the only stack mutation allowed.

---

## Phase 5 — Deep analysis (up to 3 focused research passes)

Run **up to 3 focused research passes** over the codebase. If your runtime supports concurrent subagents / parallel tool calls (e.g. Claude Code's `Agent` tool with the `Explore` subagent type, or any other parallel-dispatch primitive), launch them in parallel; otherwise run the passes sequentially. Each pass gets a focused brief, templated from your Phase 1 discoveries so it fits the project's stack:

1. **Backend / domain trace** — trace from the entry points (HTTP controllers, RPC listeners, message handlers, CLI commands — whichever the project uses) down through services, repositories, domain entities, and security guards, for the entities/screens the ticket touches. Return file paths + line numbers + relationships.
2. **Frontend trace** — only if the project has a frontend. Identify the right SPA/app, the affected routes, the React/Vue/Svelte components, the API client functions, and any role-gated UI branches. If the project has no frontend, skip this pass.
3. **Reuse + tone scan** — look for existing patterns to lean on (email templates, notification triggers, similar past tickets, shared utilities) AND read the most recent `implementation-guide.md` under `${TICKET_DIR:-$HOME/Documents/clickUp}/*/` (or the legacy `$HOME/Documents/tackle/*/`) cover-to-cover to absorb its tone, depth, and section conventions. **On a round ≥ 2, additionally read the previous round's folder for this very ticket** (`$ARGUMENTS` / `$ARGUMENTS-v<N-1>`) — its guide shows exactly what was planned and delivered last time, which is prime material for the §2 reproduction and for explaining what changed between rounds.

**Conflict & clarification scan (feeds §3).** As you synthesise the passes, actively reconcile the **ticket** against the **code** and note every gap — do not silently "fix" the ticket's intent for it. Capture, with file:line evidence: (a) **ticket-vs-code conflicts** — the ticket asserts behaviour the code contradicts (e.g. "we read it live" when the code already stores it); (b) **missing / ambiguous acceptance criteria** — unstated roles, edge cases, recipients, deadlines, or *which* of two similarly-named screens is meant; (c) **decisions needing product/compliance sign-off** — data migrations / backfills, removing a field other teams may consume, anything touching money- or regulator-facing records; (d) **upstream dependencies** — work another team must land or confirm first; (e) **spec-engine conflicts** *(only when Phase 1 step 9 succeeded)* — the ticket contradicts an OpenSpec living spec, or a planned step would break a Spec Kit constitution principle (cite `constitution.md` + the principle). Also surface the project's own test setup here (framework, where tests live, fixture style) so §6 can mirror it. Each finding becomes a §3 line (with a recommended default) — and a real conflict may mean the rest of the guide is smaller or different than the ticket's literal wording suggests, so resolve it *before* writing §4+.

**Reproduction pass (review mode only).** If the ticket mode is `review`, additionally reconstruct **how to reproduce the reported defect** — this feeds Phase 6 §2. From the comments/body/QA screenshots, pull: the exact route/action/role/data that triggers the failure, the **observed wrong behaviour**, and the **expected** behaviour. Trace the current code path (file:line) that produces the wrong result so §4/§5 edits and the reproduction line up. If manual reproduction needs specific DB rows that the live/local system won't already have, note it here so Phase 7 seed can be scheduled **before** the reproduction step (see Phase 7 timing). If the defect genuinely can't be reproduced from the available info, say so and make "how do we reproduce this?" the first §3 open question.

**Reproduction steps are never guessed — they come from exactly one of these sources, checked in order:**

1. **Tester/BA steps in the ticket.** If the ticket body, a QA comment, or an attached test report gives explicit numbered reproduction steps, use them **verbatim** and cite the source (`per QA comment 2026-07-12` / `per attachments/clickup/qa_report.pdf`). Do not "improve" or reorder them.
2. **You reproduced it yourself.** Otherwise, before writing any step, **actually execute the reproduction** with whatever the environment allows — run the app/stack, drive the UI (browser tooling if available), curl the endpoint with a real token, or run the failing test — and **observe the wrong behaviour first-hand**. Only steps you have watched fail go in §2, each backed by what you observed (response body, screenshot, log line).
3. **Neither is possible.** No explicit tester/BA steps AND you cannot execute (no runnable env, missing creds, seed data unavailable this run): say so plainly, mark the §2 steps **`⚠️ UNVERIFIED — reconstructed from code reading, not executed`**, and make "confirm these reproduction steps with QA/BA" the first §3 open question.

Reading the code and inferring "this is probably how it fails" is **not** reproduction — code-derived steps presented without the `UNVERIFIED` marker are a defect. Record which source applied; Phase 6 §2 must state it as its provenance line.

**Audit pass (analyse mode only).** In `analyse` mode, Phase 5's job changes from "prepare to build" to "measure what was built". On top of the research passes, produce:

1. **Specification extraction.** From the ticket body, acceptance criteria, attachments, and related tickets, distil a numbered list of **verifiable spec items** — each one a concrete behaviour that can be checked ("role X sees column Y", "status moves to Z when the feed delivers"). Ambiguous or untestable spec lines become PO/BA open questions, not silently dropped items.
2. **Timeline reconstruction.** Merge `status-history.md` (Phase 2) with the full comment thread into one chronological narrative: every status transition, every QA/PO/dev exchange, what each one implied about scope or acceptance. Note where scope changed mid-ticket — a comment that redefined the spec supersedes the body, and the coverage matrix must judge against the *latest* agreed spec.
3. **Coverage tracing.** For **each** spec item, find the implementing code (file:line) — or establish that none exists. Partial implementations get the exact gap ("endpoint exists, role guard missing at `Controller.java:88`").
4. **Test execution — run, don't guess.** The same no-guessing law as the reproduction pass applies to every verdict here: a spec item is only ✅ if you **watched evidence of it working this run**. Execute, in order of what the project has:
   - **Unit tests** — the project's own command discovered in Phase 1 (`./mvnw test`, `yarn test --watchAll=false`, `pytest`, …). Capture the summary line (passed/failed/skipped counts).
   - **Integration tests** — the project's IT harness if present (`./mvnw verify`, Testcontainers suites, API tests). Same capture.
   - **UI tests** — if the repo has a Playwright (or Cypress/etc.) suite, run it. **Otherwise walk the spec items live in the browser** using the chrome-devtools MCP tooling (load it per its skill first): drive the real local app scenario by scenario, capture screenshots and the relevant network calls as evidence. **Never scaffold a new Playwright setup into the repo** — a throwaway spec, if genuinely useful, lives in the scratchpad and dies there.
   - A suite that **cannot** be run this session (env broken, DB down, no creds) is reported as `NOT RUN — <reason>`, and every spec item that depended on it is capped at `⚠️ partial (unverified)` — never promoted to ✅ on code reading alone.
5. **Effort estimation inputs.** For every ❌/⚠️ item, note what's actually left (files to touch, tests to add, unknowns) so the report's estimates are justified per-item, not invented.

**Attachment pass — actually read everything you downloaded.** Before (or alongside) the research passes, go through **every file** under `<ticket-folder>/attachments/` — **recurse into both `clickup/` and `figma/`**. An attachment that was downloaded but never opened contributed nothing.

- **Images** — open each one with whatever image-viewing primitive your runtime offers (Claude Code's `Read`, Cursor's image preview, etc.) so you actually *see* them. ClickUp uploads are usually annotated screenshots / error states; Figma renders are usually the target-UI mockup. If your runtime **cannot** render images, say so and fall back to the `attachments.md` captions + any alt text — don't pretend to have seen them.
- **Documents** (`.pdf`, `.docx`, `.xlsx`, `.csv`, `.txt`, …) — extract and read their text per **Appendix A.2.1**. These carry the detail the ticket body only gestures at: the recipient matrix, the field mapping, the regulator's template, the acceptance grid. Treat a document's content with the **same weight as the ticket description** — and when it contradicts the ticket, that's a §3 open question, not something you silently reconcile.

Use what you found to ground the Mental model (§1), the §2 reproduction, and the step-by-step edits. When a screenshot, a Figma mockup, or a document drives a decision, **say so explicitly and cite it** (`per attachments/clickup/8f2_recipients.pdf, p.3`) exactly as you'd cite `file.ext:line`. If a document couldn't be parsed, state that in the guide rather than writing around the gap.

**Capture the actual code, not just coordinates.** Returning `File.java:64` is not enough — §5–§7 need the *text* of the lines that change. For every edit site the ticket will touch, the research pass (or you, directly) must **read and quote the surrounding source lines verbatim** so Phase 6 can paste them into a real before/after fenced block. A pass that returns only paths + line numbers has not done its job: it must also return the code excerpt at each site (a few lines of context each side) and, for tests, the excerpt of an existing sibling test to mirror its imports/fixtures/idiom. If you reach Phase 6 without the actual source text in hand, you will be forced to write prose bullets — which are rejected (see the Code-block mandate). Go read the files first.

While the passes run (or between them, if running sequentially), you can read additional files yourself only if a specific question blocks progress; otherwise wait for the results, then synthesise.

---

## Phase 6 — Write the implementation guide (or the analysis report)

**Analyse mode writes a different document.** In `analyse` mode, skip the 11-section guide entirely and write **`<tackle-folder>/analysis-report.md`** with this skeleton (same depth/tone rules, same `--lang`, same citation discipline — every claim carries `file.ext:line`, a test-run excerpt, or a screenshot/network capture):

1. **Verdict & scorecard** — up front, one line: **`READY`** / **`NOT READY — ~<total>h remaining`**, then a scorecard table `Spec item | Status (✅/⚠️/❌) | Evidence | Est. remaining`. The reader gets the answer in ten seconds; everything below is justification.
2. **Ticket & specification** — the ticket goal in one paragraph, then the numbered verifiable spec items from Phase 5's specification extraction, flagging any item whose definition changed mid-thread ("per QA comment 2026-07-12, scope narrowed to role X").
3. **Timeline — statuses & exchanges** — chronological table `Date | Status / event | Who | What it meant for scope`, built from `status-history.md` + the comment thread. Close with time-in-status observations if telling (e.g. "3 weeks in `In Review` across two bounces").
4. **Coverage matrix (what's ready / partial / missing)** — one subsection per spec item: status, the implementing code (`path/File.ext:line` + short excerpt) or the absence, and the exact gap for ⚠️/❌ items.
5. **Test evidence** — one block per level, each with the exact command run and the captured result summary:
   - **Unit** — command, pass/fail counts, failing test names if any.
   - **Integration** — same.
   - **UI** — Playwright/Cypress run results if the repo has a suite; otherwise the live browser walk: per scenario, steps taken, screenshot reference, key network calls observed. Screenshots saved under `<ticket-folder>/attachments/analysis/` and embedded with relative paths.
   - Any level that was `NOT RUN` states the reason and which spec-item verdicts it caps at `⚠️ (unverified)`. **A test result you did not execute this run may not appear as a result** — same law as the §2 reproduction provenance.
6. **Remaining work & estimates** — numbered list of every ❌/⚠️ item: what's left concretely (files, tests, unknowns from Phase 5's estimation inputs), estimate in **hours at 0.5h granularity** with a one-line justification each, then a total split **dev vs test/verification**. Add a ±risk note where an open question below could swing the number.
7. **Open questions & clarifications for the PO / BA** — same shape as the guide's §3: numbered, each with the question, *why it matters*, and a **recommended default**. Source from spec ambiguities, mid-thread contradictions, and anything the tests surfaced that the ticket never specified. "No open questions" is written explicitly if true.
8. **If work resumes** — one short paragraph: which branch the audit ran against (`<branch>@<short-sha>`), and the suggested next step (`/tackle:spec <REF> review` to fix the gaps, or ship as-is).

Then apply the Phase 6.5 gate (analyse checks) and skip to Phase 7. Everything below in this phase is for `new`/`review` modes.

**Target path:** `<tackle-folder>/implementation-guide.md`
(default real path: `$HOME/Documents/clickUp/<folder-name>/implementation-guide.md` — `<folder-name>` = `$ARGUMENTS` or `$ARGUMENTS-v<N>` per the round; visible inside the repo via the symlink at `<repo>/<anchor>/tackle/<folder-name>/implementation-guide.md`)

**Section structure** — mirror the discovered template if one exists; otherwise use this 11-section skeleton:

1. **Mental model** — domain glossary, role/realm/module split if any, current code paths, *"the change in one sentence"*, then a **Local login credentials** table (username · password · email · group · realm · used-for). If you couldn't discover creds in Phase 1, put a `TODO` table with the columns and tell the user to fill it.
2. **Reproduce the defect first (review mode only)** — **keep this heading in every guide so the §3–§11 numbering stays stable, but fill it only for `review` mode. For `new` tickets, the whole section is one line: `N/A — new implementation, no prior defect to reproduce.`** In review mode, this is the step that makes a bounce-back ticket verifiable: the implementer must *see the bug before touching code* so §9 can prove it's gone afterward. Give a numbered `# | Login as (role) | Route / action | Seed needed? | Observed (wrong) | Expected` table built from Phase 5's reproduction pass. Start with `Why:` — the exact defect the reviewer/QA rejected, quoting the comment. **Immediately after `Why:`, add a `Steps source:` provenance line** stating which Phase 5 source produced the steps — one of: `Steps source: tester/BA steps quoted verbatim from <comment/report>`, `Steps source: reproduced live this run (<env/route>, observed <failing evidence>)`, or `Steps source: ⚠️ UNVERIFIED — reconstructed from code reading, not executed; confirm with QA/BA (see §3)`. A §2 with no provenance line, or with guessed steps presented as verified, is a defect — rewrite it. Then the reproduction steps, each tied to the current code path (`path/to/file.ext:line`) that produces the wrong result. **If reproduction needs seed data, say so here and point at §8, and state explicitly that the seed must run BEFORE these steps** (see Phase 7 timing). Close with: *"Capture the failing state (screenshot / response body) now — §9 re-runs these exact steps after the fix and they must pass."* If the bug can't be reproduced, this section says so and defers to the §3 open question.
3. **Open questions & clarifications for the PO / BA** — a numbered list of everything the implementer should confirm with the Product Owner / Business Analyst **before or during** the work. Each item: the question, *why it matters* (the ambiguity / risk), and your **recommended default** so work isn't blocked. Source them from Phase 5's conflict scan — include: (a) **ticket-vs-code conflicts** (the ticket asserts X but the code shows Y), (b) **missing/ambiguous acceptance criteria** (unstated roles, edge cases, recipients, deadlines), (c) **decisions with product/compliance impact** (data migrations / backfills, removing a field other teams may read, anything touching money- or regulator-facing records), and (d) **upstream dependencies** (another team must deliver/confirm something — e.g. a feed exposing a field). If there are genuinely none, write "No open questions — ticket is unambiguous and matches the code" rather than deleting the section. Put this section early on purpose: a blocker found here can save the whole implementation.
4. **What we're going to edit (overview)** — per-module file count, then a 1-line description of each edit. This is the table of contents for the next two sections.
5. **Backend, step by step** — one numbered step per edit. **Each step starts with `Why:`** then `What:` with the `path/to/File.ext:line` header and the exact before/after snippet **inside fenced code blocks** (a few lines of context each side; language-tagged — ` ```java `, ` ```go `, etc.). A brand-new file shows its **entire body** in one fenced block. **No step that changes code may be prose-only — see the Code-block mandate.** End the section with the project's standard build/sanity command (e.g. `./mvnw compile`, `npm run typecheck`, `go build ./...`).
6. **Frontend, step by step** — same shape as §5, same fenced before/after requirement (` ```tsx `, ` ```vue `, etc.). End with the project's frontend sanity command (e.g. `yarn build`). **Skip this section entirely if the project has no frontend.**
7. **Automated tests (unit + integration)** — **always include this section; the change is not done until it is covered.** Mirror the project's existing test setup discovered in Phase 1 (framework, directory layout, naming, fixtures — e.g. JUnit + Failsafe ITs with Testcontainers, Jest/RTL, pytest, Go `_test.go`). For **each** behavioural change in §5/§6, give a numbered test step with `Why:` (what regression it locks down) then `What:`: the exact test file path to add or extend (`src/test/...`, `*.test.tsx`, etc.) **and a complete, copy-pasteable test code block** — not a prose description of "the cases to assert". Write the actual test in the project's real framework/idiom (imports, fixture setup, `@Test`/`it(...)`/`def test_...`, the arrange-act-assert body, the concrete assertions), including the edge case that motivated the ticket. In **review mode**, one of these tests must be the **regression test that reproduces the §2 defect** — it fails against the old code and passes after §5/§6. Cover **unit** tests (the changed unit in isolation, mocked deps) AND, where the project has them, **integration** tests (the wired path — repository against a real migrated DB, controller/endpoint, RPC listener), each with its own code block. If a change alters an existing test's expectation, show the exact before/after of that test. End with the exact command that runs them (e.g. `./mvnw test`, `./mvnw verify`, `yarn test --watchAll=false`). If the project has **no** test harness at all, say so explicitly and state what you'd add — do not silently omit tests.
8. **Seed data** — only if a manual test **or the §2 reproduction** needs DB data the live/local system doesn't already have. Explain *why* the live tables don't already contain what's needed (e.g. an upstream feed only delivers a baseline status), then point at the two seed files Phase 7 will write. **State plainly WHEN to run the seed relative to implementation** — pick from the ticket context and say which applies and why:
   - **Before starting** — the change/reproduction can't even be exercised without the rows (review-mode reproduction that needs specific data; a feature whose very first manual step reads seeded rows). This is the common case.
   - **Between** (after the backend lands, before frontend/manual verification) — the seed depends on a new column/table/migration the implementer adds in §5, so it can only be applied once that migration exists.
   - **After implementation** — the seed only supports the final §9 manual pass and would be disturbed by intermediate work.
   Make it an explicit one-liner in the guide, e.g. *"Run `seed.sh` **before** §2 reproduction — the failing state needs a fund still in `EXPECTED` status."*
9. **Manual test plan** — a numbered table per role with columns `# | Route / action | Expected`. Cover the golden path AND the regression checks for the other role(s). **In review mode, the first block re-runs the §2 reproduction steps verbatim and asserts the bug is now gone** (observed == expected) — this is the proof the bounce-back is fixed; note where the pre-fix failing capture should match against. Add a DevTools-network check (which endpoints should/shouldn't be hit) and direct API checks with a Keycloak/OAuth/etc. token if the project uses one. If §8 scheduled a seed, restate its timing here. End with the project's `test` command.
10. **Commit & PR** — exact commit message in the project's detected convention. One-line PR description. List anything the PR description should call out (removed endpoints, removed query params, kept behaviour), and **any unresolved §3 questions the reviewer/PO still needs to answer**.
11. **If you get stuck** — `| Symptom | Likely cause | Fix |` table covering the realistic failure modes for the edits in §5, §6 and §7.

**Header / footer extras** (always include):
- A top-of-file `Ticket goal` paragraph in plain English.
- A `Mode:` line — `new` or `review` — right under the goal, with a one-clause reason if it was inferred (e.g. `Mode: review — QA bounced build #123, see comment thread`). This tells the implementer up front whether §2 reproduction applies.
- The branch name (`Branch: $ARGUMENTS`) right under it.
- Suggested commit message right under that. **If Phase 1 step 9 recorded a `SPEC BLOCKER`**, replace it (here and in §10) with `⛔ Do not commit yet — SPEC BLOCKER: <check> → <fix>. Fix it, re-run /tackle:spec with the same flags, then commit.`
- A bottom-of-file note: *"Once the ticket is merged you can delete the whole `$HOME/Documents/clickUp/<folder-name>/` folder (and the `<anchor>/tackle/<folder-name>` symlink inside the repo) — it's a working doc, not a permanent artifact."*

**Language.** Write the entire guide in the language resolved from `--lang` (default `en`) — headings, prose, `Why:`/`What:` labels, table headers, manual-test steps, and the `seed.sh` / `seed.sql` comments. Leave untranslated: code, file paths, `file.ext:line` citations, identifiers, CLI commands, SQL, env-var names, branch names, the commit message (it follows the repo's convention), and quoted ClickUp comment text (quote the original, gloss it after if useful). Section numbers stay numeric (§1…§11). `related-tickets.md` and the `attachments.md` digests follow `--lang` too.

**Markdown hygiene — the `**` end-of-line trap.** A line that **ends** with a closing `**` and is followed immediately by another line gets glued into the *same paragraph* when rendered, so a bold label swallows the text under it. Whenever a line ends with `**`, put a **blank line** after it before the next content:

```markdown
<!-- WRONG — renders as one run-on paragraph -->
**Why:**
The feed only delivers a baseline status.

<!-- RIGHT — blank line after the bold label -->
**Why:**

The feed only delivers a baseline status.
```

The same applies to a bold label that opens a list item or precedes a fenced block: close the bold, add a blank line, then the block. (If you want the text on the same visual line instead, keep it on the *same* line — `**Why:** The feed only…` — never split it across two adjacent lines.)

**Tone & style:**
- WHY before WHAT in every step. The Why is not a sentence — it's a short paragraph that names the constraint, the gotcha, or the reason the obvious shortcut doesn't work.
- Always cite `path/to/file.ext:line`. Re-read the file right before writing the snippet to confirm the line number.
- Match the depth of the discovered template (typically 500+ lines). Don't compress.
- **Embed every ticket image that informs a step** (a Figma target-UI mockup beside the frontend steps, an annotated ClickUp screenshot or error state in §1, a flow diagram in the mental model). The guide and the attachments live in the **same folder**, so reference them with a path **relative to `<ticket-folder>`** that keeps the source subdir — e.g. `![caption](attachments/figma/<name>)` or `![caption](attachments/clickup/<name>)`. That resolves both on disk and in the IDE through the symlink. Do not leave images download-only: if the ticket had at least one image (ClickUp upload or Figma render), at least the most relevant one must appear in the guide. The only images you may skip are ones with no bearing on any step (e.g. a decorative logo).
- **Cite the documents too.** A `.pdf` / `.docx` / `.xlsx` that informed a step gets named where it's used (`per attachments/clickup/8f2_recipients.pdf, p.3`), with the sentence or row that mattered quoted inline. Don't paste whole documents into the guide.

---

## Phase 6.5 — Self-audit gate (mandatory — do not skip)

Before moving on, **re-read the guide you just wrote** and run this checklist against it. This exists because the single most common failure is emitting §5–§7 as prose bullets with no code. If any check fails, **rewrite the offending section now** — do not hand the user a defective guide.

1. **Every §5 and §6 step that changes code contains at least one fenced code block.** Scan each numbered step. A step whose `What:` is only bullets like *"Add field X to Y.java"* or *"Update the array to include…"* with **no ` ``` ` block** is a defect → rewrite it with the real before/after fenced diff. Grep-style self-check you can run:
   ```bash
   # count fenced blocks in the guide; if §5/§6 have steps but blocks are near zero, you failed
   grep -c '^```' "<tackle-folder>/implementation-guide.md"
   ```
2. **Every §7 test is a complete fenced code block, not a list of "cases".** If you see `Case 1: … → …` prose or a bulleted list of assertions instead of an actual `@Test`/`it(...)`/`def test_…` method body in a fenced block, rewrite it as real code.
3. **Every code block that edits an existing file has a `path/to/File.ext:line` header** and the line was re-read from disk this run (not from memory).
4. **New files show their full body** in a fenced block, not a description of what to implement.
5. **Review mode:** §2 is filled (not the `N/A` placeholder) and §7 contains the regression test that reproduces the §2 defect. §2 carries its `Steps source:` provenance line — verbatim tester/BA steps, live-reproduced this run, or explicitly `⚠️ UNVERIFIED` with the matching §3 question. Steps inferred from code but presented without the `UNVERIFIED` marker fail this check.
6. **Every ticket image that informs a step is embedded** with a relative `![](attachments/<source>/<name>)` path.
7. **Every downloaded document was read, not just listed.** Each non-image attachment has a digest in `attachments.md`, or an explicit `⚠️ not parsed` note. A `.pdf`/`.docx`/`.xlsx` that informed a decision is cited where it's used.
8. **Referenced tickets were swept.** `related-tickets.md` exists (or you stated in one line that the ticket references none), and anything a related ticket contradicts appears as a §3 open question.
9. **The guide is written in the `--lang` language** (default `en`), while code, paths, `file.ext:line` citations, commands and the commit message stayed untranslated.
10. **Markdown `**` hygiene.** No line ends with a closing `**` while the next line carries content — that renders as one run-on paragraph. Self-check:
    ```bash
    # flag a line ending in ** whose next line is plain prose.
    # a following blank line, list item, table row, heading or fence is fine — only glued prose is a bug.
    awk '
      /^[[:space:]]*(```|~~~)/ { inblk = !inblk; prev = $(0); next }
      !inblk && prev ~ /\*\*$/ && $(0) !~ /^[[:space:]]*$/ \
        && $(0) !~ /^[[:space:]]*[-*|>#]/ && $(0) !~ /^[[:space:]]*[0-9]+\./ \
        { print FILENAME":"NR-1": glued bold label -> " prev }
      { prev = $(0) }' "<ticket-folder>/implementation-guide.md"
    ```
    Any hit → insert a blank line after the bold label (or pull the text up onto the same line) and re-run until it prints nothing.

**Analyse mode replaces checks 1–5 with these** (checks 6–10 apply unchanged, reading `analysis-report.md`):

1. **Every spec item in the scorecard appears in the coverage matrix and vice versa** — same numbering, no orphans.
2. **Every ✅ verdict has execution evidence from this run** — a test-run excerpt, screenshot, or network capture. A ✅ backed only by code reading is a defect → downgrade to `⚠️ (unverified)` and say why.
3. **Every test level (unit / IT / UI) is either a real captured run or an explicit `NOT RUN — <reason>`** — no silently absent level, no fabricated pass counts.
4. **Every ❌/⚠️ item has an estimate line, and the estimates sum to the total in the verdict.**
5. **The verdict line agrees with the matrix** — a `READY` verdict with any ❌ item, or a total that contradicts §6, is a defect.

State in one line that the audit passed (e.g. *"Self-audit: 14 fenced blocks across §5–§7, all edit steps carry file:line, tests are real code, 3 documents read, no glued bold labels — pass."*) before Phase 7. If it did not pass, you have not finished Phase 6.

---

## Phase 6.7 — Spec-engine artifacts (only when Phase 1 step 9 succeeded)

Skip this phase entirely without a spec flag, or when step 9 recorded a `SPEC BLOCKER`. It turns the analysis you already did into the engine's artifacts. It adds **no new research** — everything comes from Phase 5 and the guide. Run 6.7a **or** 6.7b, never both.

### 6.7a — OpenSpec change

Once the ticket ships, its behaviour can be folded into the repo's living specs.

**`analyse` mode writes no change.** There the living specs are only an extra specification source: a spec item backed by an existing `openspec/specs/` requirement cites it (`per openspec/specs/<capability>/spec.md — Requirement: …`), and a ticket-vs-living-spec contradiction becomes a PO/BA open question. Then skip to Phase 7.

For `new` / `review` modes:

1. **Change name** — the ticket folder's basename, **lowercased** (`PROJ-1234` → `proj-1234`, `PROJ-1234-v2` → `proj-1234-v2`); OpenSpec rejects uppercase. One change per round, same as the folder and the branch.
2. **Create it** from the repo root: `openspec new change "<change-name>"`. If the change already exists (re-run of the same round), reuse it and overwrite its artifacts — never touch another round's change, never touch `openspec/changes/archive/`.
3. **Write the artifacts the CLI asks for, in its order.** `openspec status --change "<change-name>" --json` lists them; for each one, `openspec instructions <artifact-id> --change "<change-name>" --json` gives the output path, the template and the rules — **follow that, not your memory of the format**. Content mapping:
   - **proposal** — the guide's `Ticket goal` + §1 "the change in one sentence" + the unresolved §3 questions.
   - **specs (deltas)** — the behaviour the ticket adds, changes or removes, as requirements with scenarios, under the capability it belongs to. Reuse an existing capability from `openspec/specs/` when one fits; in review mode the fixed defect is a `MODIFIED` requirement whose scenario is the §2 reproduction, now passing.
   - **design** — only if the CLI's instruction says it applies: the non-obvious decisions from the §5/§6 `Why:` paragraphs. Do not paste code.
   - **tasks** — one unchecked task per guide step, each pointing at it (`- [ ] 1.2 Add the score field — guide §5 step 1`), plus the §7 tests and the §9 manual pass. The **user** ticks them while applying the guide.
   - Artifacts follow `--lang` like the guide, except the structural keywords the validator parses (`## ADDED Requirements`, `### Requirement:`, `#### Scenario:`, `WHEN`/`THEN`, `SHALL`) which stay in English.
4. **Validate:** `openspec validate "<change-name>"`. Fix and re-run until it passes; a change that does not validate is not done.
5. **Hands off after that.** Never run `/opsx:apply` or the `openspec-apply-change` skill — they make the agent edit source files, which breaks Hard rule 1. Never run `openspec archive` either: the user runs `/opsx:archive` **after the ticket is merged**, and that is what merges the deltas into `openspec/specs/`.

### 6.7b — Spec Kit feature

Spec Kit has no living specs and no archive: a feature folder is a self-contained spec → plan → tasks set. Tackle writes it **inside the ticket folder**, so the repo gets nothing.

**`analyse` mode writes no feature.** If an earlier `<ticket-store>/*/speckit/` or a repo `specs/*/` folder covers this ticket, its `spec.md` acceptance scenarios are extra spec items (cite them like OpenSpec requirements) and its unticked `tasks.md` items become ⚠️ coverage items. Then skip to Phase 7.

For `new` / `review` modes:

1. **Folder** — `<ticket-folder>/speckit/`: a fixed path, no `NNN-` numbering, so a re-run of the same round overwrites it and a later round (`-v<N>`) gets its own. Export `SPECIFY_FEATURE_DIRECTORY=<ticket-folder>/speckit` for any Spec Kit command of the run. Never write `.specify/feature.json` or anything under `<repo>/specs/`.
2. **Templates** — follow the repo's own templates, not your memory of them: `specify preset resolve <name>` when the CLI has it, else `.specify/templates/<name>.md` (`spec-template`, `plan-template`, `tasks-template`). Keep their section order and mandatory sections.
3. **Content mapping:**
   - `spec.md` — the guide's `Ticket goal`, user stories with acceptance scenarios (Given/When/Then), functional requirements. Each unresolved §3 question appears as a `[NEEDS CLARIFICATION: …]` marker. In review mode the §2 reproduction is an acceptance scenario, now expected to pass.
   - `plan.md` — technical context and the **Constitution Check** filled from Phase 5's scan (each principle: respected / conflict → §3), plus the non-obvious decisions from the §5/§6 `Why:` paragraphs. No code.
   - `data-model.md` / `contracts/` — only if the ticket adds or changes entities or API contracts. Skip `research.md` / `quickstart.md` unless the template marks them mandatory.
   - `tasks.md` — one `- [ ] T001 …` per guide step, each pointing at it (`- [ ] T001 Add the score field — guide §5 step 1`), plus the §7 tests and the §9 manual pass. The **user** ticks them while applying the guide.
   - Artifacts follow `--lang` like the guide, except template headings and the `[NEEDS CLARIFICATION]` / `T001` markers.
4. **Self-check** (no CLI validator exists): every mandatory template section is filled; every `[NEEDS CLARIFICATION]` matches a §3 question and vice versa; every task points at a guide step and every guide step has a task. Fix until all hold.
5. **Hands off after that.** Never run `/speckit.implement` (it edits source files — Hard rule 1), `/speckit.specify` (it branches and writes into `specs/`) or `/speckit.tasks`/`/speckit.plan` over your files. The user may run `/speckit.analyze` (read-only) themself.

---

## Phase 7 — Seed files (conditional)

Write seed files **only if the guide's §8 concludes that a manual test — or the §2 review-mode reproduction — needs DB data the live/local system doesn't already have**. Otherwise skip this phase. (In `analyse` mode the same conditional applies to the audit itself: if exercising a spec item live needed rows that had to be seeded, the seed pair is written and cited in the report's Test evidence section; run it **before** the affected scenarios.)

**Carry the run-timing decision from §8 into the seed files themselves.** Whatever §8 decided (run **before** starting / **between** backend and manual / **after** implementation), echo it as a header comment at the top of `seed.sh` (e.g. `# Run BEFORE §2 reproduction — needs a fund still in EXPECTED status`) so the user can't run it at the wrong moment. If the seed depends on a migration the implementer adds in §5 (the "between" case), the comment must say which migration must exist first.

**Ground the seed in the Phase 4.5 DB snapshot.** Before writing a single `INSERT`/`UPDATE`, re-check the live tables: which required rows already exist (don't re-seed them), which statuses/values the data actually holds (target those, not assumed ones), and real FK values to reference. A seed written without looking at the running database is guesswork — if Phase 4.5 ended with no DB access, the seed files carry a `# ⚠️ unvalidated against live DB` header instead of silently pretending.

Mirror the shape of the most recent `seed.{sh,sql}` pair found under any existing ticket folder (`${TICKET_DIR:-$HOME/Documents/clickUp}/*/`, or the legacy `$HOME/Documents/tackle/*/`) if one exists. Otherwise:

- `<tackle-folder>/seed.sh`:
  - `#!/usr/bin/env bash` + `set -euo pipefail`.
  - Export `PGHOST/PGPORT/PGUSER/PGPASSWORD/PGDATABASE` defaults discoverable from the repo-level conventions file (`CLAUDE.md` / `AGENTS.md` / etc.) / docker-compose / `.env`; allow env-var override.
  - If `psql` is missing, print a clear fallback that runs the same SQL inside the project's DB container.
  - End with `psql -v ON_ERROR_STOP=1 -f seed.sql`.
  - Adapt to the project's DB engine if it's not Postgres (MySQL → `mysql`, MSSQL → `sqlcmd`, etc.).
- `<tackle-folder>/seed.sql`:
  - Wrapped in `BEGIN; … COMMIT;`.
  - Each `UPDATE` targets *the next row still in `<baseline status>`* (e.g. `WHERE id = (SELECT id FROM t WHERE status = 'EXPECTED' ORDER BY id LIMIT 1)`) so re-running the file is safe and never overwrites a manually-changed row.
  - End with `\echo` + `SELECT … GROUP BY status` summary blocks so the user gets a clear "what's now in the DB" recap.

Mark the shell script executable: `chmod +x <tackle-folder>/seed.sh`.

---

## Phase 8 — Final summary

Print a tight summary to the user:

- ✓ Mode: `new` | `review` | `analyse` (and, if inferred, the one-line reason — e.g. "review, from QA-bounce comment").
- **Analyse mode adds/replaces:** the **verdict line** (`READY` / `NOT READY — ~<total>h remaining`), spec items ✅/⚠️/❌ counts, which test levels ran vs `NOT RUN`, the audited branch@sha (no branch was created), count of PO/BA open questions, and the pointer targets `analysis-report.md` §1 instead of the guide.
- ✓ Language: the resolved `--lang` code, and the base branch used (plus whether it came from `--base-branch` or auto-detection).
- ✓ Related tickets swept (count + refs), and attachments retrieved (images / documents), with any `⚠️` that were skipped.
- ✓ Branch you're on (`$ARGUMENTS` or the round branch `$ARGUMENTS-v<N>`, its origin — base branch or previous round's tip — and confirmation it's rebased on `origin/<base-branch>` at `<short-sha>`).
- ✓ Ticket folder: `<ticket-folder>` (absolute path — holds the ticket cache, the guide, and any seed files).
- ✓ Symlink: `<repo>/<anchor>/tackle/<folder-name>` → the ticket folder.
- ✓ Files created (absolute paths under the ticket folder).
- ✓ **Only with a spec flag** (no flag → print nothing about spec engines):
  - OpenSpec: the change `openspec/changes/<change-name>/`, its validation result, and the reminder *"tick `tasks.md` as you apply the guide; after the merge run `/opsx:archive` to fold it into the living specs."*
  - Spec Kit: the folder `<ticket-folder>/speckit/`, its self-check result, and the reminder *"tick `speckit/tasks.md` as you apply the guide."*
  - Spec failure: `⚠️ SPEC BLOCKER: <check> → <fix>` — the guide was produced, the spec artifacts were not.
- ✓ AI commit guard: `already active` | `installed (verified)` | `⚠️ <warning from Phase 1 step 10>`.
- ✓ Suggested commit message (one line, project convention). **With a `SPEC BLOCKER`, print instead:** `⛔ Commit blocked — fix the spec setup first: <check> → <fix>, then re-run /tackle:spec with the same flags.` Never offer a commit message while the blocker stands, and if asked to commit anyway, refuse and repeat the fix.
- → Pointer: *"Open `<tackle-folder>/implementation-guide.md` (or, in the IDE, `<anchor>/tackle/<folder-name>/implementation-guide.md`) and start at §1 — Mental model."* New/review mode also add: *"Or let an agent apply it: `/tackle:impl <folder-name>`."*

Do **NOT** apply edits to any source file. Do **NOT** `git add`, `git commit`, or `git push`. The user takes it from here in their IDE.

---

## Appendix A — API cookbook: pulling attachments out of ClickUp and Figma

Phase 2 tells you *what* to download. This appendix tells you *how*, because both APIs have quiet failure modes that produce a file on disk which is **not** what you asked for. It covers **every attachment type** — images, PDFs, Word/Excel documents, CSVs, archives — not just screenshots. **Every call here is a GET. Never POST/PUT/DELETE.**

### A.1 — Golden rule: verify every download

> **Maintainer note — never write a bare dollar-digit in this file.** The harness replaces dollar-zero, dollar-one, dollar-two… with the words typed after `/tackle:spec` before the agent reads it, which silently corrupts shell and awk snippets. Shell positionals are written in brace form (`${1:?…}`, `${3:-doc}`), awk's whole-record as `$(0)`.

A `curl` that exits `0` proves nothing. ClickUp hands back an HTML login page and Figma hands back a JSON error body — both land as a "successful" file. After **every** download, check it. For images, assert the MIME type; for documents, assert it is non-empty and **not** an HTML error page:

```bash
verify_image() {                       # usage: verify_image <path>
  local f="${1:?path}"
  [ -s "$f" ] || { echo "⚠️  empty: $f"; rm -f "$f"; return 1; }
  case "$(file -b --mime-type "$f")" in
    image/*) return 0 ;;
    *) echo "⚠️  not an image ($(file -b --mime-type "$f")): $f"; head -c 200 "$f"; rm -f "$f"; return 1 ;;
  esac
}

verify_download() {                    # usage: verify_download <path>  — for PDFs, docx, xlsx, csv, ...
  local f="${1:?path}" mt
  [ -s "$f" ] || { echo "⚠️  empty: $f"; rm -f "$f"; return 1; }
  mt="$(file -b --mime-type "$f")"
  case "$mt" in
    text/html) echo "⚠️  got an HTML error page, not a file: $f"; head -c 200 "$f"; rm -f "$f"; return 1 ;;
    *) echo "ok: $f ($mt)"; return 0 ;;
  esac
}
```

A failed verification is a one-line `⚠️` warning and you move on. **A missing attachment never aborts the run** — the guide degrades to the `attachments.md` caption plus an explicit "not retrieved" note.

### A.2 — ClickUp attachments (images **and** documents)

**Where images hide.** Two places, and most agents only find the first:

1. `task.attachments[]` — the task's own uploads (from the step-2 task-body call).
2. **Inside comments.** `comment_text` is a *flattened string* and **silently drops images**. The images live in the structured `comment[]` array, in blocks with an `attachment` / `image` type. Parse the raw comment JSON, not `comment_text`:

```bash
curl -s -H "Authorization: $CLICKUP_API_KEY" \
  "https://api.clickup.com/api/v2/task/$ARGUMENTS/comment?custom_task_ids=true&team_id=$CLICKUP_TEAM_ID" \
| python3 -c '
import json, sys
for c in json.load(sys.stdin).get("comments", []):
    for blk in c.get("comment", []):
        att = blk.get("attachment") or {}
        if att.get("url"):
            print(c["user"]["username"], att.get("id",""), att.get("title",""), att["url"], sep="\t")
'
```

**Downloading.** The `url` / `thumbnail_large` fields are usually **pre-signed storage links**, not API endpoints. That means:

- **Follow redirects** (`-L`) — the first response is a 302.
- **Send the token, but be ready to retry without it.** Some pre-signed S3 URLs reject an unexpected `Authorization` header with a `403 SignatureDoesNotMatch`. Try authenticated first (it's needed for `attachments.clickup.com`), then retry bare:

```bash
dl_clickup() {                          # usage: dl_clickup <url> <dest> [image|doc]
  local url="${1:?url}" dest="${2:?dest}" kind="${3:-doc}" check
  [ "$kind" = image ] && check=verify_image || check=verify_download
  [ -f "$dest" ] && return 0            # idempotent: never re-download (Phase 2 rule)
  curl -sL -H "Authorization: $CLICKUP_API_KEY" -o "$dest" "$url" && "$check" "$dest" && return 0
  curl -sL -o "$dest" "$url" && "$check" "$dest" && return 0        # retry unauthenticated
  echo "⚠️  ClickUp download failed: $url"; return 1
}
```

- **Download every attachment, not just images.** A ticket's real spec is often a `.pdf`, `.docx`, `.xlsx`, or `.csv` — an acceptance matrix, a regulator's template, a mapping table. Skipping them means writing the guide blind. Route by `mimetype` / extension:
  - **Images** (`image/*`, `.png .jpg .jpeg .gif .webp .svg`) → `verify_image`, then embed in the guide.
  - **Documents** (`.pdf .docx .doc .odt .rtf .md .txt`) → download, then **extract the text and read it** (see A.2.1). Never rely on the filename alone.
  - **Spreadsheets / data** (`.xlsx .xls .ods .csv .tsv .json .xml`) → download, then read the sheet/rows. These usually hold the exact field mapping or status list the ticket references in passing.
  - **Archives** (`.zip`) → download, list the entries, and extract only what looks relevant (`unzip -l`, then `unzip -j`). Do not blindly expand a large archive.
  - **Anything else** (binaries, `.mp4`, unknown types) → download only if small, otherwise record the link in `attachments.md` and warn in one line.
- For a **document**, `thumbnail_large` is a preview image, **not the file**. Always take `url` for non-images; `thumbnail_large` is for screenshots only.
- **Name files `{id}_{title}`** with spaces → underscores, preserving the original extension. The `id` prefix is what keeps two `screenshot.png` (or two `spec.pdf`) uploads from colliding.
- **A download that fails, or a document you cannot parse, is a `⚠️` warning — never an abort.** Say so explicitly in `attachments.md` (`⚠️ not parsed — read it manually`) so the user knows the guide was written without it.

### A.2.1 — Reading the documents you downloaded

Downloading is half the job: an unread PDF informs nothing. After each non-image download, extract its text with whatever the runtime has, and **fold the content into the Phase 5 analysis** exactly like ticket prose. Try in order and stop at the first that works — if none is available, say so rather than guessing at the content:

| Type | Extraction (first that works) |
|---|---|
| `.pdf` | your runtime's native PDF reader (Claude Code's `Read` handles PDFs directly) → `pdftotext -layout f.pdf -` → `python3 -c` with `pypdf` |
| `.docx` | `python3 -c` with `python-docx` → `unzip -p f.docx word/document.xml` then strip tags → `pandoc -t plain f.docx` |
| `.xlsx` / `.ods` | `python3 -c` with `openpyxl` → `in2csv` / `libreoffice --headless --convert-to csv` |
| `.csv` / `.tsv` | read directly; print the header row + a few rows so the columns are visible |
| `.doc` (legacy) | `antiword` → `libreoffice --headless --convert-to txt` |
| `.txt` / `.md` / `.json` / `.xml` | read directly |

Keep a **short digest** of each document in `attachments.md` under its table row — what it contains and what it settles (e.g. *"3-page PDF: the recipient matrix. Confirms `AUDITOR` also receives the report — the ticket body never says so."*). If a document **contradicts** the ticket body, that is a §3 open question, and you cite the document the way you cite code. Do not paste an entire document into the guide; cite it and quote the lines that matter.

**Errors you will actually see:** `401` / `OAUTH_*` → bad `$CLICKUP_API_KEY`, stop and tell the user. `Task not found` in an `err` field → the ref was a numeric internal id, retry once **without** `custom_task_ids`/`team_id`. `429` → back off (see A.4).

### A.3 — Figma renders

**Auth header is `X-Figma-Token`, never `Authorization`.** Getting this wrong returns `403` with a body that looks like a permissions problem.

**Step 1 — find the right node.** Never render a `CANVAS` (a page) or a frame that wraps the whole project: Figma flattens whatever node you name into **one** PNG, so a page-level id yields a huge, unreadable image. Walk the tree and pick the individual screen/component frames the ticket touches:

```bash
# list pages -> their child frames (id + name + type), depth 2 is enough
curl -s -H "X-Figma-Token: $FIGMA_PAT" \
  "https://api.figma.com/v1/files/<FILE_KEY>?depth=2" \
| python3 -c '
import json, sys
doc = json.load(sys.stdin)["document"]
for page in doc.get("children", []):                 # type == CANVAS
    print(f"# page: {page[\"name\"]}")
    for n in page.get("children", []):
        print(f"  {n[\"id\"]:<12} {n[\"type\"]:<10} {n[\"name\"]}")
'
```

Match frame **names** against the ticket's screen/feature. Take the 1–few matching `FRAME` ids. If nothing matches by name, render the plausible top-level frames **individually** — never their parent.

**Step 2 — node-id format.** A URL carries `node-id=1732-78594` (a **dash**). The REST API wants `1732:78594` (a **colon**). Convert it, or every call returns an empty `images` map with no error:

```bash
NODE="${URL_NODE//-/:}"     # 1732-78594 -> 1732:78594
```

**Step 3 — render, then download.** `/v1/images` does **not** return pixels; it returns short-lived URLs (they expire — download immediately, never cache the URL). Batch several ids in **one** call to stay under the rate limit:

```bash
IDS="1732:78594,1732:78600"                       # comma-separated, one call
curl -s -H "X-Figma-Token: $FIGMA_PAT" \
  "https://api.figma.com/v1/images/<FILE_KEY>?ids=$IDS&format=png&scale=2" \
| python3 -c '
import json, sys
r = json.load(sys.stdin)
if r.get("err"): sys.exit(f"figma error: {r[\"err\"]}")
for node, url in r["images"].items():
    if url: print(node.replace(":", "-"), url, sep="\t")   # null url == render failed for that node
' | while IFS=$'\t' read -r node url; do
      dest="<ticket-folder>/attachments/figma/<FILE_KEY>_${node}.png"
      [ -f "$dest" ] || { curl -sL -o "$dest" "$url"; verify_image "$dest"; }
  done
```

**`scale=2`** is the sweet spot for legibility (max is `4`). Use `format=png` for UI; `svg` only if the guide needs a vector.

**A `null` value in the `images` map** means Figma could not render *that* node (often a hidden layer) — skip it with a `⚠️`, don't retry in a loop.

**Errors:** `403` → bad/expired PAT, or the file is in an org the token can't reach. `404` → wrong `FILE_KEY`. `400` → malformed `ids` (almost always the dash-vs-colon bug). Any Figma failure is a `⚠️` warning, never an abort — Figma is a **secondary** source.

### A.4 — Rate limits and politeness

Both APIs return **`429 Too Many Requests`**. Retry at most **3** times with exponential backoff (1s, 2s, 4s) and honour a `Retry-After` header if present. Prefer **one batched call** (Figma: many `ids`; ClickUp: one comment fetch) over a loop of single calls. If a batch still 429s, degrade to recording links in `attachments.md` and warn — never spin.

---

## Anti-patterns — do not do these

- ❌ Applying edits to source files yourself.
- ❌ Staging or committing on the user's behalf.
- ❌ Citing line numbers from memory without re-reading the file.
- ❌ Compressing sections away because "the ticket is small". Even a 1-file change gets the full mental-model + manual-test-plan treatment — the guide is a *learning* document.
- ❌ Carrying forward project-specific facts from a previous session (specific branch names, service names, realm names, etc.) when the current repo is a different one — always re-discover.
- ❌ Skipping the §2 reproduction on a `review`-mode ticket — the fix can't be proven without seeing the bug first.
- ❌ **Guessing §2 reproduction steps.** Steps come from tester/BA verbatim, or from a reproduction you actually executed and watched fail this run. Code-reading-derived steps without the `⚠️ UNVERIFIED` marker + §3 question are a defect, however plausible they look.
- ❌ **(analyse) Marking a spec item ✅ from code reading alone.** ✅ requires execution evidence from this run (test output, screenshot, network capture); otherwise it is `⚠️ (unverified)` at best.
- ❌ **(analyse) Reporting a test result you did not run** — fabricated/remembered pass counts, or a silently missing test level instead of an explicit `NOT RUN — <reason>`.
- ❌ **(analyse) Creating a branch, committing, or scaffolding Playwright/test infra into the repo.** The audit is read-only on git; throwaway UI scripts live in the scratchpad.
- ❌ **(analyse) Estimates without a coverage matrix behind them** — every hour claimed traces to a named ❌/⚠️ item with its concrete gap.
- ❌ Writing §7 tests as prose ("assert it returns the right value") instead of a real, copy-pasteable test code block in the project's framework.
- ❌ **Emitting any §5/§6 step that changes code as prose bullets with no fenced before/after block** (e.g. "Add field X to Y.java"). Show the actual before/after code — this is the #1 rejected pattern (see Code-block mandate + Phase 6.5 gate).
- ❌ Reaching Phase 6 without having read the actual source at each edit site, so you write descriptions instead of real snippets. Phase 5 must return the code text, not just file:line.
- ❌ Skipping the Phase 6.5 self-audit gate and handing over a guide with zero or near-zero fenced code blocks.
- ❌ Leaving seed timing implicit — §8 must say run **before / between / after** and why.
- ❌ Force-pushing or rewriting history on any shared branch.
- ❌ Silently stashing or discarding the user's uncommitted changes during Phase 3.
- ❌ Creating the in-repo symlink **before** Phase 3 has checked out the ticket branch, or **before** confirming `<anchor>/tackle/` is gitignored. (The ticket folder itself is created in Phase 2 and lives outside the repo, so it's exempt.)
- ❌ Asking the user for a storage location twice — the folder is chosen once in Phase 2; Phase 4 never re-prompts.
- ❌ Blocking on a flag the user didn't pass. Every parameter has a default; `/tackle:spec PROJ-1234` alone must run end to end.
- ❌ Downloading a `.pdf` / `.docx` / `.xlsx` and never opening it — an unread attachment informed nothing. Read it, or say `⚠️ not parsed`.
- ❌ **Skipping the Phase 2 refresh because the ticket folder already exists.** Body, comments, attachment list, and Figma renders are re-fetched every run; stale cache is only a flagged fallback when the API is unreachable — never a convenience.
- ❌ **Writing seed files or asserting DB-dependent facts without looking at the running database** (Phase 4.5). No DB reachable → the claim carries its `⚠️ unvalidated / unverified` marker; it is never stated as fact.
- ❌ **`docker compose down -v`, dropping/truncating tables, or wiping volumes.** Starting the stack is the only allowed mutation.
- ❌ **Writing a round-N run into a previous round's folder.** Round ≥ 2 gets its own `$ARGUMENTS-v<N>/` folder (matching the branch); the previous round's guide/report/seeds are an audit trail and are never overwritten.
- ❌ Recording non-image attachments as links only. Everything gets downloaded (Appendix A.2).
- ❌ Ignoring the tickets this ticket references — the missing acceptance criterion is usually in the sibling ticket.
- ❌ Ending a line with `**` and starting the next line with content — it renders as one glued paragraph. Blank line, always.
- ❌ Translating code, paths, `file.ext:line` citations, commands, or the commit message when `--lang` is not `en`.
- ❌ **Touching a spec engine without a spec flag** — detecting, reading or mentioning `openspec/` / `.specify/` on a flag-less run.
- ❌ **(OpenSpec)** Running `openspec init`, `/opsx:apply` or `openspec archive`, or writing a change into an `openspec/` folder that git does not ignore.
- ❌ **(Spec Kit)** Running `specify init`, `/speckit.specify`, `/speckit.implement`, `create-new-feature.*` or the git extension; writing into `<repo>/specs/` or `.specify/feature.json`; numbering the folder `NNN-…`.
- ❌ **Stopping the run because a spec pre-check failed** — warn and continue; the guide always ships. And the reverse: **offering a commit message while a `SPEC BLOCKER` stands.**
- ❌ **Overwriting a `core.hooksPath` or hook that isn't tackle's own guard**, editing a repo's tracked hooks, or reporting the guard installed without watching it refuse a test commit.
- ❌ Silently branching off a different base than `--base-branch` when that branch doesn't resolve. Stop and tell the user.
