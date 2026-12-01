---
name: spec
description: Deep-analyze a ticket and produce a novice-friendly per-ticket implementation guide (+ branch, + seed files). WHY-then-WHAT, no source edits applied. Handles new-implementation tickets and bounced-back tickets (mode `rework`: reproduce the defect first, then a guide for the fix); `analyse` hands off to tackle:analyse. Resumable — every phase writes its result to the ticket folder, so an interrupted or compacted run continues where it stopped. Not a code review: to review a branch or MR/PR, use tackle:review.
argument-hint: "<TICKET-REF e.g. PROJ-1234> [mode: auto (default) | new | rework | analyse] [--ticket-dir=<path>] [--lang=<code>] [--base-branch=<branch>] [--spec[=openspec|speckit] | --openspec | --speckit] [--clarify] [--restart | --redo=<phase>] [--context=<tokens>]"
---

# /tackle:spec — Generate an implementation guide for a ticket

You have been invoked with: **`$ARGUMENTS`**

**Parse the invocation into these parts.** Strip every `--flag` out **first**, then read the positional tokens — that way a flag value can never be mistaken for the ticket-ref or the mode:

1. **Ticket reference** — the **first whitespace-delimited token** (e.g. `PROJ-1234`, `JIRA-1234`, `GH-#456`). Treat that whole token as the ticket ID — do not try to parse a project name out of it. It still must pass the Phase 1 regex.
2. **Mode** *(optional)* — a second token, accepted as `new`, `rework`, `analyse`, `auto`, or the flag form `--mode=new` / `--mode rework`. It tells tackle **what kind of ticket this is**:
   - **`new`** — a fresh feature / new implementation. No prior failing behaviour to reproduce.
   - **`rework`** — a **review-failed / bounced-back** ticket: something was already built, QA/review/PO rejected it, and there is a **defect to reproduce first**. Triggers the reproduction step (Phase 6 §2) and the "confirm it's now fixed" manual check. `/tackle:rework <REF>` is the same thing as its own command (it routes here). The old token `review` is still accepted as an alias of `rework` (say `review → rework` in one line). **This mode writes a guide for fixing the ticket; it does not review code.** A request to review a branch, a commit range or an MR/PR is `tackle:review` — if that is what the user asked for, stop and say so instead of running this skill.
   - **`analyse`** *(alias `analyze`)* — an **implementation audit**. **Hand off immediately:** read `../analyse/SKILL.md` (relative to this skill's directory) and follow it with the same ticket ref and flags; nothing below in this file runs in analyse mode. `analyse` is **never auto-inferred** — only the explicit token selects it.
   - **`auto`** *(default when no mode token is given)* — **you determine the mode** in Phase 2 step 7 from the ticket status, body, and — most importantly — **the comments** (a rejection/QA-bounce/"still broken" comment thread is the strongest signal of `rework`). Auto only ever picks `new` or `rework`. Always state which mode you inferred and why.

   If the second token is neither a valid mode nor a flag, treat the input as ticket-ref-only (mode `auto`) and note it.
3. **Ticket directory** *(optional)* — a `--ticket-dir=<path>` / `--ticket-dir <path>` flag (aliases `--dir=`, `--ticketdir=`) anywhere in the invocation. It sets the **ticket store** — where fetched ticket content is cached (Phase 2). When given, it wins over `$TICKET_DIR` and skips Phase 2's interactive dir prompt.
4. **Documentation language** *(optional)* — a `--lang=<code>` / `--lang <code>` flag (aliases `--language=`, `--locale=`). It sets the language of **everything you write into the ticket folder** — the whole `implementation-guide.md` (all section headings, the `Why:`/`What:` prose, table headers, the manual-test steps) and the comments inside `seed.sh` / `seed.sql`.
   - Accept an ISO 639-1 code (`fr`, `en`, `de`, `es`, `nl`, `pt`, `it`, …) or a plain language name (`french`, `français`, `english`). Normalise to the code.
   - **Default when the flag is absent:** `en`. Do not try to infer the language from the ticket body — a French ticket may still want an English guide. Only the explicit flag decides.
   - **Never translate these, in any language:** code snippets, file paths, `path/to/file.ext:line` citations, identifiers, branch names, commit messages (they follow the repo's detected convention), CLI commands, SQL, environment-variable names, and quoted ticket comment text (quote the original, then gloss it in the target language if useful).
   - Your **chat replies to the user** also follow `--lang`. The section numbers (§1…§11) stay numeric so cross-references keep working.
5. **Base branch** *(optional)* — a `--base-branch=<branch>` / `--base-branch <branch>` flag (aliases `--base=`, `--from=`). It names the branch the ticket branch is created **from** (e.g. `--base-branch=dev4`). When given, it **wins over all of Phase 1's auto-detection** and Phase 3 branches straight off it.
   - Before using it, verify the branch exists: `git rev-parse --verify --quiet <branch>` (local) or `git rev-parse --verify --quiet origin/<branch>` (remote, after `git fetch`). If neither resolves, **stop and tell the user** — never silently fall back to a different base, since branching off the wrong base is exactly the mistake this flag exists to prevent.
   - If the flag is absent, Phase 1 step 6 auto-detects as before (symbolic-ref → conventions file → ask the user).
6. **Tracker** *(optional)* — `--tracker=<id>` (`clickup`, `jira`, `github`, `gitlab`, `azure`, `linear`, `youtrack`, `local`). Overrides the detection of `references/trackers.md` §1 (URL host → `$TACKLE_TRACKER` → ref shape → the one tracker with credentials → ask once).
7. **Spec engine** *(optional)* — `--spec=openspec` (shortcut `--openspec`) or `--spec=speckit` (shortcut `--speckit`, aliases `--spec-kit`, `--spec=spec-kit`). A bare `--spec` auto-picks the engine the repo has: `<repo>/openspec` → OpenSpec, `<repo>/.specify` → Spec Kit, both → ask once, neither → warn and continue without one. When an engine is selected, tackle reads its context and writes its artifacts next to the guide (Phase 1 step 9, Phase 6.7).
   - **Absent = no spec engine is touched, read, detected or mentioned**, even if the repo has `openspec/` or `.specify/`. The run is exactly the flag-less tackle.
   - **A spec engine never blocks the guide.** If its pre-check fails, warn, skip every spec step, and produce the guide/report as usual — but the run ends **commit-blocked** (Phase 1 step 9, Phase 8).
8. **Clarify** *(optional)* — `--clarify`. Before the guide is written, ask the user the open questions of `questions.md` (at most 5, most blocking first) and record the answers there (Phase 5.5). Without it nothing is asked: unanswered questions use their recommended default and stay listed in §3.
9. **Resume control** *(optional)* — `--restart` ignores the checkpoint and redoes every phase (the ticket cache and downloaded attachments are kept); `--redo=<phase>` (`discover`, `fetch`, `workspace`, `research`, `questions`, `guide`, `audit`, `spec-engine`, `seeds`) unticks that phase and every phase after it. Without either, a run **resumes** from `spec-progress.md` (see *Checkpoint and resume*).
10. **Window** *(optional)* — `--context=<tokens>` (`128k`, `1m`), passed to `../../references/context-budget.md` §1.

`<KEY>` everywhere below (and in the phase files) is the **ticket key** of Phase 1 step 2 — never the raw invocation string.

**Every parameter is optional and has a default. `/tackle:spec PROJ-1234` alone must run end to end** — never block on a flag the user didn't pass, and never ask for one that has a usable default.

| Parameter | Flag | Default when absent |
|---|---|---|
| Ticket reference | *(positional, required)* | — the only mandatory input |
| Mode | `--mode=` / bare `new`\|`rework`\|`analyse`\|`auto` | **`auto`** — inferred in Phase 2 step 7 from status + body + comments (`analyse` never inferred — explicit only) |
| Ticket directory | `--ticket-dir=` | `$TICKET_DIR` if set, else the Phase 2 Default/Custom prompt (Default = `$HOME/Documents/tickets`, or the legacy `$HOME/Documents/clickUp` when only that one exists) |
| Tracker | `--tracker=` | detected per `references/trackers.md` §1; asked once only when nothing decides |
| Documentation language | `--lang=` | **`en`** — no prompt, no inference from the ticket body |
| Base branch | `--base-branch=` | auto-detected in Phase 1 step 6 (`origin/HEAD` → conventions file → ask only as a last resort) |
| Spec engine | `--spec[=openspec\|speckit]`, `--openspec`, `--speckit` | **off** — no spec engine detected, read or written, no prompt |
| Clarify | `--clarify` | **off** — questions keep their recommended default |
| Resume | `--restart`, `--redo=<phase>` | **resume** from `spec-progress.md` when it exists |
| Window | `--context=` | measured per `context-budget.md` §1 |

Only two things may ever prompt the user for a value: the ticket directory (when neither flag nor env var is set) and the base branch (only if auto-detection genuinely fails). (A bare `--spec` on a repo with both engines asks once which one — the user opted in to the flag.) Everything else resolves silently to its default.

Your job is to **fetch the ticket from its tracker** (ClickUp, Jira, GitHub, GitLab, Azure DevOps, Linear, YouTrack, or a local file), produce a step-by-step **learning walkthrough** in a **per-ticket folder**, pair it with seed files when manual tests need DB data, and leave the user on a fresh git branch named after the ticket. (In `analyse` mode the deliverable is an **audit report** instead — `analysis-report.md` — and no branch is created.) The user applies the source edits themself in their IDE — **you must NEVER edit source files**.

Ticket content is fetched live from the tracker's API with plain `curl` / its official CLI and a personal token (no MCP server, no manual dump required) — **how** for each tracker lives in `../../references/trackers.md` (relative to this skill's directory) — and cached under `<ticket-store>/<KEY>/`, where `<KEY>` is the ticket key of trackers.md §2 (store resolved from `--ticket-dir=` → `$TICKET_DIR` → prompt) — see the Prerequisite section and Phase 2.

**Output location convention.** Everything for a single ticket **round** lives in **one** folder named after the ticket ID plus the round suffix — `<KEY>` on round 1, `<KEY>-v<N>` on later rounds (see Phase 2's round detection; matches the branch name). It holds the ticket cache (description, comments, attachments), the implementation guide, and the seed files, all together; each round gets its **own** folder so a new round never overwrites the previous round's guide. By default the folder is created under the user's home (the ticket store — `$TICKET_DIR`, else `$HOME/Documents/tickets` or the legacy `$HOME/Documents/clickUp` — `/<folder-name>/`) so the artifacts survive across worktrees and aren't tied to one checkout. The location is chosen **once** in Phase 2 (a `--ticket-dir` flag, the `$TICKET_DIR` env var, or a single Default/Custom prompt) — there is no second location prompt. A **symlink** is then placed inside the repo (default `<repo>/.idea/tackle/<folder-name>`) so the IDE can browse the folder like any other project folder; `tackle/` there is only the symlink's directory name, not a separate real folder. Files written into the folder: the checkpoint `spec-progress.md`, the phase results (`context.md`, `db.md`, `requirements.md`, `research/`, `questions.md`, `guide-parts/`, `audit.md`), `implementation-guide.md`, optionally `seed.sh` and `seed.sql`, and — with a working `--spec=speckit` — the `speckit/` feature folder.

The command is project-agnostic. Discover the surrounding repo's conventions; do not hardcode anything.

---

## Hard rules (read before doing anything)

1. **Never edit source files.** Only write into the tackle folder (plus, with OpenSpec, the git-ignored `<repo>/openspec/changes/<change-name>/` folder — Phase 6.7a). Spec Kit artifacts live **inside the tackle folder** (`<ticket-folder>/speckit/`), never in the repo. The tackle folder stays the home of every deliverable, with or without a spec engine. The user applies edits in their IDE — that is the whole point.
2. **Never stage, commit, push, force-push, or rebase published branches.** The only mutations you may perform are: fetching the ticket from its tracker and writing it into the ticket folder (Phase 2), branch creation, in place or in a worktree (Phase 3 — `new`/`rework` modes only), tackle folder/symlink creation (Phase 4), and installing the global AI commit guard under `~/.config/git/hooks/` + `git config --global core.hooksPath` (Phase 1 step 10 — only when absent or tackle's own older version). The tracker fetch is **read-only** — HTTP GET only (Linear: GraphQL `query` only), never create, update, comment on, assign, move or close anything (`references/trackers.md`). In **every mode** you may start the project's local docker compose stack (Phase 4.5) — starting containers is allowed; deleting volumes/data is not.
3. **Re-verify every file path and line number before citing it.** Re-read the file right before quoting it in the guide (use whatever file-read primitive your runtime offers). If the line moves between read and write, re-verify.
4. **WHY before WHAT.** Every step in the guide starts with a short *Why* paragraph (the reason for the change, the constraint, the gotcha) and only then shows the *What* (the edit).
5. **Novice-friendly.** Expand domain abbreviations on first use. Recall any role / realm / module splits the project relies on.
6. **Match the depth of the discovered template** (typically several hundred lines). Do not compress sections away. If no template exists, produce the full 11-section skeleton anyway (Phase 6).
7. **No source edits, no `git add`, no `git commit`.** Just write the guide and seed files. Anything else is the user's job.
8. **On abort, print a rollback list.** If you stop after fetching the ticket, creating the branch, or the symlink, tell the user exactly what to remove (the single ticket folder path, branch name, symlink path) so they can roll back cleanly. Don't delete anything yourself.
9. **Work from files, not from memory.** Every phase writes its result into the ticket folder before the next phase starts, and later phases read those files instead of relying on what is still in context. Anything you only "remember" is lost at the next compaction.
10. **Permission checks: fail fast, never fight them.** Before any discovery, run the preflight of `../../references/permissions.md` §1 (relative to this skill's directory): one write probe and the tracker's check call. An action refused or not run by the agent's permission system is retried once at most, never routed around with another tool, and ends the run cleanly (§2).

---

## How this skill is organised — read only the phase you run

This file is the router. The instructions of each phase live in their own file under `phases/` (paths relative to this skill's directory — your runtime tells you where that is). **Read a phase file right before running that phase, and only that one.** Never load all of them: on a small window, that alone would fill a third of it.

| Phase | File | Writes (in `<ticket-folder>`) | Done when (gate) |
|---|---|---|---|
| 1 Discover | `phases/01-discover.md` | `context.md` | stack, build/test commands, test setup, base branch, commit convention, credentials, template and guard state are all filled (or `TODO` with a reason) |
| 2 Fetch | `phases/02-fetch.md` (+ `appendix-api.md` before downloading) | `<KEY>.md`, `comments.md`, `attachments/`, `attachments.md`, `related-tickets.md` | `<KEY>.md` exists; every attachment row has a digest or `⚠️`; mode decided |
| 3 Branch | `phases/03-workspace.md` §Phase 3 | — (`Decisions` in the checkpoint) | current branch = recorded branch, rebased |
| 4 Symlink | `phases/03-workspace.md` §Phase 4 | — | symlink resolves to `<ticket-folder>` |
| 4.5 Database | `phases/03-workspace.md` §Phase 4.5 | `db.md` | schema + counts of the touched tables, or the `no DB` line |
| 5 Research | `phases/04-research.md` | `requirements.md`, `research/*.md` | gates listed in that file (every edit site has a verbatim excerpt) |
| 5.5 Questions | `phases/04-research.md` §Phase 5.5 | `questions.md` | every question has a recommended default |
| 6 Guide | `phases/05-guide.md` | `guide-parts/*.md` → `implementation-guide.md` | every part written, then assembled |
| 6.5 Audit | `phases/06-audit.md` | `audit.md` | every check passes, coverage complete |
| 6.7 Spec engine | `phases/07-spec-engine.md` | `openspec/changes/…` or `speckit/` | validated / self-checked (only with a spec flag) |
| 7 Seeds | `phases/08-finish.md` §Phase 7 | `seed.sh`, `seed.sql` | only if §8 needs them |
| 8 Summary | `phases/08-finish.md` §Phase 8 | — | summary printed |

`appendix-api.md` holds the download and Figma recipes (Appendix A); `../../references/trackers.md` the tracker adapters; `../../references/context-budget.md` the inline-or-delegate rule. Cross-references such as "Phase 2 step 6" or "Appendix A.2.1" point into those files.

---

## Checkpoint and resume (do this first, before Phase 1)

The checkpoint is `<ticket-folder>/spec-progress.md`. It is what makes the run survive an interrupt, a crash or a compaction.

**0. Preflight.** Run hard rule 10's preflight now, before anything else; a refused probe stops the run here, in seconds.

**1. Find it.** Derive `<KEY>` (Phase 1 step 2 — for a plain `ABC-123` it is the ref itself). Resolve the store **without prompting**: `--ticket-dir` → `$TICKET_DIR` → `$HOME/Documents/tickets` (or the legacy `$HOME/Documents/clickUp`) if it exists. Look at `<store>/<KEY>/` and the highest `<store>/<KEY>-v<N>/`, and read its `spec-progress.md`.

| What you find | What runs |
|---|---|
| Nothing, or `--restart` | **Fresh run.** Phase 1 and 2 run normally; the checkpoint is created in Phase 2 step 3, as soon as the folder exists. On `--restart`, the ticket cache and `attachments/` stay (downloads are skipped when the file exists); every other phase file is rewritten and `audit.md` is deleted. |
| A finished checkpoint (no `- [ ]` left) whose `branch` has since been pushed (`git ls-remote --heads origin <branch>` prints it) | **Fresh run of the next round** — a delivered round is being reopened, so the round rule of Phase 2 / Phase 3 gives a new `-v<N+1>` folder and branch. Never a delta on a pushed round. |
| Any other checkpoint | **Resume** (step 2). |

**2. Resume.** Say `Resuming <folder-name> at <first unticked line>` in one line, then, in this order:

1. Read `Decisions` and `context.md` — they **replace** re-discovery: never ask again for the store, base branch, anchor or mode they record. Of Phase 1, re-run only step 9 (when the spec flag differs) and step 10 (guard check).
2. **Always re-run the Phase 2 refresh** — `phases/02-fetch.md` steps 1–3, 6 and 8 (downloads already on disk are skipped). It saves the previous cache to `.prev/` first and recomputes the `ticket` fingerprint, so a stale ticket is never used and the delta has something to compare.
3. Apply the invalidation table (§5).
4. Check the branch (§6).
5. Keep the recorded `Plan:` and the recorded batch cut (the site ranges on the `P6` lines) — re-read `../../references/context-budget.md` only to watch the 70% stop, never to re-cut ticked work. Delete any `guide-parts/` file that has no line in the checkpoint before assembling.
6. Continue at the first unticked line. Nothing unticked after the invalidation table → re-run `P8` only (print the summary again, saying nothing changed).

**3. Format** — keep it small; it is re-read many times:

```markdown
# <folder-name> spec progress
Flags: mode=<auto|new|rework> lang=<code> spec=<off|openspec|speckit> tracker=<id> base=<branch|auto>
Plan: <context plan line, e.g. W=112k, E≈190k → delegate (research 5 workers, guide 6 parts)>

## Decisions
- key=<KEY> tracker=<id> store=<abs path> folder=<abs path> round=<N>
- base=<branch> branch=<branch> anchor=<.idea|.vscode|.tackle> worktree=<abs path|none>
- mode=<new|rework> (<one-clause reason>)
- spec=<off|openspec ok|speckit ok|SPEC BLOCKER: <check> → <fix>> guard=<active|installed|⚠️ …>

## Inputs
- ticket=<sha256 of ticket-fingerprint.txt> (Phase 2 step 8)
- questions=<sha256 of the Answer: lines of questions.md>

## Phases
- [x] P1 discover → context.md
- [x] P2 fetch → <KEY>.md, comments.md, attachments.md, related-tickets.md, ticket-fingerprint.txt
- [ ] P3 branch
- [ ] P4 symlink
- [ ] P4.5 db → db.md
- [ ] P5 requirements → requirements.md, attachments.md digests
- [ ] P5 backend → research/backend.md
- [ ] P5 frontend → research/frontend.md          (or: — skipped: no frontend)
- [ ] P5 tests+reuse → research/tests.md, research/reuse.md
- [ ] P5 conflicts → research/conflicts.md
- [ ] P5 repro → research/repro.md               (rework mode only)
- [ ] P5.5 questions → questions.md
- [ ] P6 §1-§4 → guide-parts/01-04-overview.md
- [ ] P6 §5 batch 01 (S1–S6) → guide-parts/05-backend-01.md
- [ ] P6 §5 batch 02 (S7–S9) → guide-parts/05-backend-02.md
- [ ] P6 §6 batch 01 (S10–S13) → guide-parts/06-frontend-01.md
- [ ] P6 §7 → guide-parts/07-tests-01.md
- [ ] P6 §8-§11 → guide-parts/08-11-closing.md
- [ ] P6 assemble → implementation-guide.md
- [ ] P6.5 audit → audit.md
- [ ] P6.7 spec engine                            (only with a spec flag)
- [ ] P7 seeds                                    (or: — skipped: no seed needed)
- [ ] P8 summary
```

Phase 5 and 6 fill in their lines when they plan their units. Part files are always `NN-<name>-NN.md` (two-digit batch, at most 99), except the two fixed ones `01-04-overview.md` and `08-11-closing.md`, so `cat guide-parts/*.md` sorts in guide order. Every `P6 §5`/`§6` line records its site range — that range **is** the batch on a resume.

**4. Tick rule.** Write the phase's file first, check its gate (phase table above), then tick: `- [x] P5 backend → research/backend.md — 6 sites`. A gate that fails is not ticked; a unit that cannot be done is `— BLOCKED: <reason>` and the run carries on. **Never tick from memory** and never redo a ticked line unless §5 says so.

**5. Invalidation — what a change forces to redo** (on every resume, after the Phase 2 refresh). Where a row names exact lines, only those are unticked; otherwise unticking a line unticks every line after it.

| Change since the checkpoint | Untick |
|---|---|
| `ticket` fingerprint differs (new comment, edited body, new attachment, new linked ticket) | **nothing wholesale** — run the *ticket delta* (§7) |
| `questions` hash differs (`Answer:` lines filled by hand) | the parts holding the steps/sections named in the `Affects:` line of each changed answer (find them with `grep -n '^### Step'` in `guide-parts/`), plus `01-04-overview`, `08-11-closing`, `P6 assemble` and later |
| `mode` flag differs from the recorded mode | from `P5 requirements` |
| `--lang` differs | `P5 requirements`, `P5.5` and every `P6` line and later (the `research/` files hold code and stay) |
| spec flag differs | Phase 1 step 9 (re-run it alone), `P5 conflicts`, `P5.5`, `01-04-overview`, `08-11-closing`, `P6 assemble` and later |
| `--base-branch` differs, or the current branch ≠ `branch` | `P3` only (§6) |
| `--redo=<phase>` | that phase and every line after it |
| `--restart` | everything (see §1) |

Whenever `P6.5` is unticked by this table or by the delta, **delete `audit.md`**: the audit then runs every check again, not only its old `FAIL` lines.

**6. Branch on resume.** A resume never creates a second branch. If the current branch is the recorded one, P3 stays ticked. Otherwise P3 runs again, and its case table finds the recorded branch as the reusable one; uncommitted changes send it to a worktree (Phase 3 step 1). A recorded `worktree=` is reused as-is.

**7. Ticket delta** — a changed ticket must never throw away hours of research for one new comment:

1. Write `ticket-delta.md` by comparing `.prev/` with the fresh cache (Phase 2 step 1): new comments (ids absent from `.prev/ticket-fingerprint.txt`), the body diff (`diff .prev/<KEY>.md <KEY>.md`), new or removed attachments, new linked tickets.
2. Insert the unticked line `P5 delta (<date>) → requirements.md, research/*.md` after the last `P5` line, then run the **`delta` unit** of `phases/04-research.md`: it updates `requirements.md` in place (ids kept, never renumbered), records each id's verdict (`unchanged` / `changed` / `new` / `dropped`) in `ticket-delta.md`, researches only the changed and new ones, and updates `questions.md` (a comment that answers a question fills its `Answer:`).
3. All `unchanged` and no answer filled → nothing else is redone. Say `Ticket changed (<n> new comments) — no requirement affected, guide kept.` and go on.
4. Otherwise untick exactly: every 05/06/07 part whose `Covers:` names an affected requirement **and every 05/06/07 part after the first of them** (step numbers shift), the parts named by the `Affects:` of a newly filled answer, `01-04-overview`, `08-11-closing`, `P6 assemble`, `P6.5` (delete `audit.md`) and later. Sites of a new requirement always get a **new last batch line** of their section with their own range (`P6 §5 batch 03 (S14–S15) → guide-parts/05-backend-03.md`); existing lines keep their range.
5. Only now record the new `ticket=` (and `questions=` if `questions.md` changed) in `Inputs`, then tick `P5 delta` — in this order, so an interrupt anywhere before leaves the delta pending and the next resume finishes it (the `.prev/` copy is skipped while `ticket=` is stale).
6. Tell the user in one line which requirements changed and which parts are being rewritten. A full redo is only ever explicit: `--redo=research`.


---

## Context plan

Apply `../../references/context-budget.md` (read it in full once, before Phase 5) to the work **still unticked**:

- **Window `W`** — `--context`, else the runtime, else `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, else **128000 — never assume more**.
- **Estimate** — 25k per research unit, 8k per guide part plus 2k per §5–§7 step, 15k for the audit; Phase 1–4.5 together ≈ 30k.
- **Inline** when it fits in 60% of `W`. **Delegate** otherwise, if your runtime can spawn subagents: research units, the questions, guide parts, the spec-engine artifacts and the seeds go to fresh workers (briefs in `phases/04-research.md` and `phases/05-guide.md`; for P5.5, P6.7 and P7 brief a worker with that phase file, the ticket folder and the checkpoint line). You, the orchestrator, then read only `spec-progress.md` and the workers' ≤5-line replies — never the research or guide files themselves, except during the audit, one part at a time.
- **Checkpointed inline** when it does not fit and there are no subagents: work inline, tick after every unit, and at about 70% of `W` stop with *"Progress saved in `spec-progress.md`. Compact or reset the context, then re-run `/tackle:spec <KEY>` with the same flags."* The re-run resumes at the first unticked line.

Write the one-line plan on the `Plan:` line and in chat.

**Order of workers.** `requirements` first; then `backend`, `frontend` and `tests+reuse`, in parallel when the runtime allows it (separate files); then `conflicts` and `repro`, which read the others. Guide parts run one after another, never in parallel (step numbering carries from part to part).

---

## Anti-patterns — do not do these

- ❌ Applying edits to source files yourself.
- ❌ Staging or committing on the user's behalf.
- ❌ Citing line numbers from memory without re-reading the file.
- ❌ Compressing sections away because "the ticket is small". Even a 1-file change gets the full mental-model + manual-test-plan treatment — the guide is a *learning* document.
- ❌ Carrying forward project-specific facts from a previous session (specific branch names, service names, realm names, etc.) when the current repo is a different one — always re-discover.
- ❌ Skipping the §2 reproduction on a `rework`-mode ticket — the fix can't be proven without seeing the bug first.
- ❌ **Guessing §2 reproduction steps.** Steps come from tester/BA verbatim, or from a reproduction you actually executed and watched fail this run. Code-reading-derived steps without the `⚠️ UNVERIFIED` marker + §3 question are a defect, however plausible they look.
- ❌ Writing §7 tests as prose ("assert it returns the right value") instead of a real, copy-pasteable test code block in the project's framework.
- ❌ **Emitting any §5/§6 step that changes code as prose bullets with no fenced before/after block** (e.g. "Add field X to Y.java"). Show the actual before/after code — this is the #1 rejected pattern (see Code-block mandate + Phase 6.5 gate).
- ❌ Reaching Phase 6 without having read the actual source at each edit site, so you write descriptions instead of real snippets. Phase 5 must return the code text, not just file:line.
- ❌ Skipping the Phase 6.5 self-audit gate and handing over a guide with zero or near-zero fenced code blocks.
- ❌ Leaving seed timing implicit — §8 must say run **before / between / after** and why.
- ❌ Force-pushing or rewriting history on any shared branch.
- ❌ Silently stashing or discarding the user's uncommitted changes during Phase 3, or stopping because of them — use a worktree (`references/worktree.md`).
- ❌ Creating the in-repo symlink **before** Phase 3 has checked out the ticket branch, or **before** confirming `<anchor>/tackle/` is gitignored. (The ticket folder itself is created in Phase 2 and lives outside the repo, so it's exempt.)
- ❌ Asking the user for a storage location twice — the folder is chosen once in Phase 2; Phase 4 never re-prompts.
- ❌ Blocking on a flag the user didn't pass. Every parameter has a default; `/tackle:spec PROJ-1234` alone must run end to end.
- ❌ Downloading a `.pdf` / `.docx` / `.xlsx` and never opening it — an unread attachment informed nothing. Read it, or say `⚠️ not parsed`.
- ❌ **Skipping the Phase 2 refresh because the ticket folder already exists.** Body, comments, attachment list, and Figma renders are re-fetched every run; stale cache is only a flagged fallback when the API is unreachable — never a convenience.
- ❌ **Writing seed files or asserting DB-dependent facts without looking at the running database** (Phase 4.5). No DB reachable → the claim carries its `⚠️ unvalidated / unverified` marker; it is never stated as fact.
- ❌ **`docker compose down -v`, dropping/truncating tables, or wiping volumes.** Starting the stack is the only allowed mutation.
- ❌ **Writing a round-N run into a previous round's folder.** Round ≥ 2 gets its own `<KEY>-v<N>/` folder (matching the branch); the previous round's guide/report/seeds are an audit trail and are never overwritten.
- ❌ Recording non-image attachments as links only. Everything gets downloaded (Appendix A.2).
- ❌ Ignoring the tickets this ticket references — the missing acceptance criterion is usually in the sibling ticket.
- ❌ Ending a line with `**` and starting the next line with content — it renders as one glued paragraph. Blank line, always.
- ❌ Translating code, paths, `file.ext:line` citations, commands, or the commit message when `--lang` is not `en`.
- ❌ **Touching a spec engine without a spec flag** — detecting, reading or mentioning `openspec/` / `.specify/` on a flag-less run.
- ❌ **(OpenSpec)** Running `openspec init`, `/opsx:apply` or `openspec archive`, or writing a change into an `openspec/` folder that git does not ignore.
- ❌ **(Spec Kit)** Running `specify init`, `/speckit.specify`, `/speckit.implement`, `create-new-feature.*` or the git extension; writing into `<repo>/specs/` or `.specify/feature.json`; numbering the folder `NNN-…`.
- ❌ **Stopping the run because a spec pre-check failed** — warn and continue; the guide always ships. And the reverse: **offering a commit message while a `SPEC BLOCKER` stands.**
- ❌ **Overwriting a `core.hooksPath` or hook that isn't tackle's own guard**, editing a repo's tracked hooks, or reporting the guard installed without watching it refuse a test commit.
- ❌ **Holding research or guide text only in context.** Every phase writes its file before the next starts; Phase 6 reads the research files, not memory.
- ❌ **Writing the whole guide in one pass**, or editing `implementation-guide.md` directly — write and fix `guide-parts/`, then re-assemble.
- ❌ **Redoing ticked lines of `spec-progress.md`** without a reason from the invalidation table, or ticking a line whose file fails its gate.
- ❌ **Re-asking on resume** what the checkpoint `Decisions` already records (store, base branch, anchor, mode).
- ❌ **Overwriting an `Answer:`** the user wrote in `questions.md`, or renumbering the questions.
- ❌ A §5–§7 step or test with no `Covers:` line, or a clear requirement no step and no test serves.
- ❌ Silently branching off a different base than `--base-branch` when that branch doesn't resolve. Stop and tell the user.
