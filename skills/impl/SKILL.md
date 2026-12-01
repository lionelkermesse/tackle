---
name: impl
description: Apply an implementation guide written by tackle:spec — step by step, with a resumable checkpoint, choosing by itself between one inline pass and fresh subagents sized to the model's context window. Use when asked to "execute / apply / implement the guide" of a ticket.
argument-hint: "<TICKET-REF | ticket-folder-name> [--ticket-dir=<path>] [--context=<tokens>] [--only=§5|§6|§7] [--strategy=auto|inline|delegate]"
---

# /tackle:impl — Apply a tackle:spec implementation guide

You have been invoked with: **`$ARGUMENTS`**

`tackle:spec` writes the guide; this skill applies it. It is the **only** tackle skill that edits source files. It never commits.

**Sibling files** (paths relative to this skill's directory — your runtime tells you where that is):
- `../spec/SKILL.md` — owns the ticket-folder, round, branch and guide-format conventions. It is a router: the phase this file points at lives in `../spec/phases/` (its phase table says which file). Read only that file.
- `../../references/worktree.md` — how to work on the guide's branch when another branch is checked out (Phase 1 step 3).
- `../../references/context-budget.md` — the inline-or-delegate decision. **Read it in full before Phase 2.**

**If that file cannot be read:** window `W` = `--context`, else what the runtime states, else `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, else **128000 — never assume more**. Inline only when the whole job fits in 60% of `W`.

This skill is AI-agnostic: it names no assistant-specific tool as a requirement. Where it says *subagent*, use whatever your runtime offers (Claude Code `Agent`, Codex sub-tasks, …); where it has none, the checkpointed-inline mode applies.

---

## Parameters

| Parameter | Flag | Default |
|---|---|---|
| Ticket | positional | **required** — a ref (`PROJ-1234`) or a folder name (`PROJ-1234-v2`) |
| Ticket store | `--ticket-dir=` | `$TICKET_DIR`, else `$HOME/Documents/tickets` (or the legacy `$HOME/Documents/clickUp` when only that one exists) (same resolution as tackle:spec Phase 2, but never prompts) |
| Window | `--context=` | measured per `context-budget.md` §1 |
| Scope | `--only=§5\|§6\|§7` | all of §5, §6, §7 |
| Strategy | `--strategy=` | `auto` (decided by `context-budget.md` §3) |

## Hard rules

1. **Edit only what the guide says.** Every source change comes from a `What:` block of the guide. Something the guide did not foresee (a line moved, a compile error the guide did not predict) may be fixed minimally, and is logged in the checkpoint as `deviation: <one line>`.
2. **Never `git add`, commit, push, rebase, or switch the branch of the user's directory.** Creating a worktree for the guide's branch (`references/worktree.md`) is allowed. The user commits, following guide §10.
3. **Never write into the ticket tracker or the forge** (no comments, no status change).
4. **Do not run §8 seeds or the §2 / §9 manual checks** unless the user asks. They are listed in the final report.
5. **No AI traces in the repo.** The checkpoint lives in the ticket folder, logs in a temp dir. Run `git status --short` before the final report and flag anything that should not be there.
6. **Permission checks: fail fast, never fight them.** Before any discovery, run the preflight of `../../references/permissions.md` §1 (relative to this skill's directory): one write probe (no network probe). An action refused or not run by the agent's permission system is retried once at most, never routed around with another tool, and ends the run cleanly (§2).

---

## Phase 1 — Locate and check

1. **Ticket folder.** `<store>/<arg>` if it exists. A bare ref with several rounds → the highest `<ref>-v<N>` (round convention: tackle:spec Phase 2). Missing → stop and say so.
2. **Guide.** `<folder>/implementation-guide.md`. Only an `analysis-report.md` there → stop: an audit has nothing to apply (suggest `/tackle:spec <REF>` for a new guide, or `/tackle:spec <REF> rework` if QA sent it back).
3. **Read the guide header only** (top ~25 lines): goal, `Mode:`, `Branch:`, commit line.
   - `⛔ Do not commit yet — SPEC BLOCKER` → carry it into the final report.
   - Current branch (`git branch --show-current`) ≠ `Branch:` → **do not stop and do not switch**: work in a worktree for `Branch:` per `../../references/worktree.md` (an existing worktree of that branch is reused). Every later command, edit, build and test runs there; record `Worktree: <path>` on the second line of `progress.md` so a re-run goes straight back to it.
   - Uncommitted changes in files the guide touches (in the directory you will work in) and no checkpoint yet → ask before continuing (it may be the user's own work).
4. **Spec engine artifacts** (only if present): `<repo>/openspec/changes/<folder-name-lowercased>/tasks.md` or `<folder>/speckit/tasks.md`. Tick their items as the matching steps land.

## Phase 2 — Checkpoint and plan

**Checkpoint** = `<folder>/progress.md`. Exists → keep it, resume at its first `- [ ]` line (never redo `- [x]`). Missing → build it **from the headings and fences only**, never by reading the whole guide:

```bash
grep -nE '^#{2,4} |^```' implementation-guide.md
```

A **step** is a heading (level 3 or 4) inside §5 Backend, §6 Frontend or §7 Automated tests whose own body holds at least one fenced block. A heading that only groups sub-steps (e.g. `### Web app` above `#### Step 1`) is not a step itself. Then write:

```markdown
# <folder-name> progress
Worktree: <abs path, or "none — user's checkout">
Plan: <filled in by the context plan below>

## §5 Backend
- [ ] L150 Step 1: <heading text>
- [ ] L175 Step 2: <heading text>
- [ ] build §5: <the command that closes §5 in the guide>
## §6 Frontend
…
## §7 Tests
…
- [ ] run tests: <the test command from §7>
```

`L<n>` is the heading's line number, so a step is read with offset = that line, limit = distance to the next heading.

**Context plan.** Apply `context-budget.md`: measure `W`, estimate `E` from the unticked steps, decide **inline (3a) / delegate (3b) / checkpointed-inline (3c)**, and write the one-line plan on the `Plan:` line and in chat. Batches for delegation follow guide order and never split a section's build line from its last step.

## Phase 3 — Apply

Run the one subsection the Phase 2 plan chose: **3a**, **3b** or **3c**. All three apply steps with the same two procedures, defined once here.

**Step procedure** (used by 3a, 3c, and by every 3b worker):
1. Read only that step (offset/limit). Read the `Why:` — it often holds the gotcha.
2. For each `What:` block: locate the anchor in the source (`grep -n` the "before" lines), read ~40 lines around it, apply the edit. If the "before" text is not found, check whether the change is already there (`deviation: already applied`), else mark the step `BLOCKED: before-text not found at <path>`.
3. Brand-new file → create it with the full body from the guide.
4. Tick it right away: `- [x] L150 Step 1: … — done: <≤6 words>` (or `— BLOCKED: <reason>`, `— deviation: <what>`).

**Build-line procedure:** run the command with the log rule from `context-budget.md` §4. Exit 0 → tick. Errors → fix from the matching lines only, at most 3 attempts, then `BLOCKED` with the first error line.

### 3a — Inline (the whole job fits in your window)

Loop the unticked lines of `progress.md` in order: a step line → Step procedure; a build line → Build-line procedure. Then go to Phase 4.

### 3b — Delegate (orchestrator + workers)

**You are the orchestrator.** Your context must stay small for the whole run, so:
- you never read guide bodies or source files, and never edit;
- you only read the `- [ ]` lines of `progress.md` and the workers' short replies.

**Loop**, one batch at a time, in guide order (batches come from the Phase 2 plan):
1. Spawn one subagent with the worker brief below, filled in for this batch.
2. Wait for it to finish. Batches run one after another, never in parallel: they edit the same tree and builds depend on earlier steps.
3. Re-read only the `- [ ]` lines of `progress.md`.
   - Batch fully ticked → next batch.
   - Lines of the batch still unticked (the worker ran out of context or crashed — its ticks are safe) → spawn a new worker on what is left.
   - Two spawns in a row with no new tick → mark that line `BLOCKED: no progress` and move on.
4. No batch left → Phase 4.

**Worker brief** (self-contained — the worker knows nothing else):

> You apply part of an implementation guide. Work in the git directory `<abs repo or worktree path>` — every edit, build and test there. Folder: `<abs folder>`. Guide: `implementation-guide.md`. Checkpoint: `progress.md`. Your lines: `<first L…>` to `<last L…>` (and the build line if listed). Rules: the Step procedure and the Build-line procedure of `<abs path to this SKILL.md>` Phase 3, plus §4 of `<abs path to context-budget.md>`. Tick each line in `progress.md` the moment it is done. No git add/commit/branch switch. Return at most 5 lines: done / blocked / deviations.

**The worker's job:** read the Step and Build-line procedures named in its brief, apply its lines in order, tick each one, and return the short summary. It does not plan, does not touch lines outside its range, and does not report file contents.

### 3c — Checkpointed inline (too big, and no subagents available)

Same loop as 3a, watching your context: at ~70% of `W` stop with: *"Progress saved in `progress.md`. Compact or reset the context, then re-run `/tackle:impl <arg>`."* The re-run resumes at the first unticked line.

## Phase 4 — Verify and report

1. All lines ticked or BLOCKED → run every build line once more and the §7 test command (log rule). Record pass/fail counts.
2. `git status --short` (in the worktree when one is used) — list changed files; flag any AI/tooling file that should never be committed.
3. Final report (chat, ≤ 25 lines):
   - Where the changes are: the worktree path when one was used (*"commit from `<path>`; your checkout on `<branch>` was not touched"*).
   - Plan used, steps done / BLOCKED / deviations (one line each).
   - Requirements: when `<folder>/requirements.md` exists, the `R<n>` whose every `Covers:` step is ticked, and those left with a BLOCKED step (`grep -nE '^### R|Covers:'` — never read the guide in full for it).
   - Build and test results.
   - What is left for the user: §2 reproduction re-check (rework mode), §8 seed timing, §9 manual tests, §3 open questions still open.
   - The commit message from guide §10 — or the `SPEC BLOCKER` line instead.
   - Reminder: commit it yourself; delete `progress.md` once merged (it lives in the ticket folder, not the repo).
