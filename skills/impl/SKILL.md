---
name: impl
description: Execute an existing /tackle:spec implementation guide end to end with a progress checkpoint file and one fresh subagent per section, so a small (128k) context never overflows. Use when asked to "execute / apply / implement the guide" for a ticket folder.
---

# /tackle:impl <TICKET-FOLDER>

Context is small (128k). Every rule below exists to keep it small. Follow them exactly.

Folder = `${TICKET_DIR:-$HOME/Documents/clickUp}/<TICKET-FOLDER>`. Guide = `implementation-guide.md`. Checkpoint = `progress.md`, both in that folder.

You are the **orchestrator** unless your prompt starts with `WORKER`. Then skip to "Worker".

## Orchestrator

You never edit source, never read the guide body, never run builds. Subagents do that, each in a fresh context.

1. `progress.md` missing → build it from headings only:
   `grep -nE '^#{2,3} ' implementation-guide.md`
   One `## §N <title>` per section §5 Backend, §6 Frontend, §7 Tests; under it one `- [ ] <line-no> <heading>` per `###` step, then `- [ ] build <section>`.
2. Loop:
   - `grep -n '\- \[ \]' progress.md`. None left → go to 3.
   - Take the section holding the first unticked line. Call the **Agent** tool (`general-purpose`), prompt:
     `WORKER <TICKET-FOLDER> §N. Read ~/.agents/skills/tackle/skills/impl/SKILL.md, follow the Worker part for section §N only.`
   - Wait for it. Then re-run the grep. Do not read its edits.
   - Section gained new ticks → loop (respawn if lines remain: the worker may have run out of context, ticks are safe).
   - Two spawns in a row with no new tick → mark that line `— BLOCKED: no progress` and loop.
3. Done: `git status --short`, one line per section, list BLOCKED lines, list §8 seed / §9 manual tests for the user. No commit.

## Worker

Only your section. Return at most 5 lines when done or when context gets tight.

1. Read `progress.md`, take the first `- [ ]` line of your section. Do not redo `- [x]` lines.
2. Read only that step: `Read` the guide with `offset`=step line, `limit`= distance to the next heading.
3. Before editing a source file: `grep -n` the anchor, then `Read` ~40 lines around it. Never read a whole large file.
4. Apply the edit. Do not re-read the file after a successful Edit.
5. Tick it right away in `progress.md`: `- [x] … — done: <5 words>` (or `— BLOCKED: <reason>`). Next line.

Builds and tests, never dump output:
```bash
<build cmd> > /tmp/tackle:impl.log 2>&1; echo "exit=$?"; grep -nE 'ERROR|FAIL|error TS|Tests run:.*Fail' /tmp/tackle:impl.log | head -30
```
Exit 0 → tick. Else fix from those lines only; `sed -n` a log range if more is needed.

No commits, no push, no §8 seed, no §9 manual tests.
---
name: impl
description: Apply an implementation guide written by tackle:spec — step by step, with a resumable checkpoint, choosing by itself between one inline pass and fresh subagents sized to the model's context window. Use when asked to "execute / apply / implement the guide" of a ticket.
argument-hint: "<TICKET-REF | ticket-folder-name> [--ticket-dir=<path>] [--context=<tokens>] [--only=§5|§6|§7] [--strategy=auto|inline|delegate]"
---

# /tackle:impl — Apply a tackle:spec implementation guide

You have been invoked with: **`$ARGUMENTS`**

`tackle:spec` writes the guide; this skill applies it. It is the **only** tackle skill that edits source files. It never commits.

**Sibling files** (paths relative to this skill's directory — your runtime tells you where that is):
- `../spec/SKILL.md` — owns the ticket-folder, round, branch and guide-format conventions. Read only the section you need when this file points at it.
- `../../references/context-budget.md` — the inline-or-delegate decision. **Read it in full before Phase 2.**

**If that file cannot be read:** window `W` = `--context`, else what the runtime states, else `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, else **128000 — never assume more**. Inline only when the whole job fits in 60% of `W`.

This skill is AI-agnostic: it names no assistant-specific tool as a requirement. Where it says *subagent*, use whatever your runtime offers (Claude Code `Agent`, Codex sub-tasks, …); where it has none, the checkpointed-inline mode applies.

---

## Parameters

| Parameter | Flag | Default |
|---|---|---|
| Ticket | positional | **required** — a ref (`PROJ-1234`) or a folder name (`PROJ-1234-v2`) |
| Ticket store | `--ticket-dir=` | `$TICKET_DIR`, else `$HOME/Documents/clickUp` (same resolution as tackle:spec Phase 2, but never prompts) |
| Window | `--context=` | measured per `context-budget.md` §1 |
| Scope | `--only=§5\|§6\|§7` | all of §5, §6, §7 |
| Strategy | `--strategy=` | `auto` (decided by `context-budget.md` §3) |

## Hard rules

1. **Edit only what the guide says.** Every source change comes from a `What:` block of the guide. Something the guide did not foresee (a line moved, a compile error the guide did not predict) may be fixed minimally, and is logged in the checkpoint as `deviation: <one line>`.
2. **Never `git add`, commit, push, rebase or switch branch.** The user commits, following guide §10.
3. **Never write into the ticket tracker or the forge** (no comments, no status change).
4. **Do not run §8 seeds or the §2 / §9 manual checks** unless the user asks. They are listed in the final report.
5. **No AI traces in the repo.** The checkpoint lives in the ticket folder, logs in a temp dir. Run `git status --short` before the final report and flag anything that should not be there.

---

## Phase 1 — Locate and check

1. **Ticket folder.** `<store>/<arg>` if it exists. A bare ref with several rounds → the highest `<ref>-v<N>` (round convention: tackle:spec Phase 2). Missing → stop and say so.
2. **Guide.** `<folder>/implementation-guide.md`. Only an `analysis-report.md` there → stop: an audit has nothing to apply (suggest `/tackle:spec <REF> review`).
3. **Read the guide header only** (top ~25 lines): goal, `Mode:`, `Branch:`, commit line.
   - `⛔ Do not commit yet — SPEC BLOCKER` → carry it into the final report.
   - Current branch (`git branch --show-current`) ≠ `Branch:` → **stop** and tell the user which branch to check out. Never switch it yourself.
   - Uncommitted changes in files the guide touches and no checkpoint yet → ask before continuing (it may be the user's own work).
4. **Spec engine artifacts** (only if present): `<repo>/openspec/changes/<folder-name-lowercased>/tasks.md` or `<folder>/speckit/tasks.md`. Tick their items as the matching steps land.

## Phase 2 — Checkpoint and plan

**Checkpoint** = `<folder>/progress.md`. Exists → keep it, resume at its first `- [ ]` line (never redo `- [x]`). Missing → build it **from the headings and fences only**, never by reading the whole guide:

```bash
grep -nE '^#{2,4} |^```' implementation-guide.md
```

A **step** is a heading (level 3 or 4) inside §5 Backend, §6 Frontend or §7 Automated tests whose own body holds at least one fenced block. A heading that only groups sub-steps (e.g. `### Web app` above `#### Step 1`) is not a step itself. Then write:

```markdown
# <folder-name> progress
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

**Context plan.** Apply `context-budget.md`: measure `W`, estimate `E` from the unticked steps, decide **inline / delegate / checkpointed-inline**, and write the one-line plan on the `Plan:` line and in chat. Batches for delegation follow guide order and never split a section's build line from its last step.

## Phase 3 — Apply

**One step, every mode:**
1. Read only that step (offset/limit). Read the `Why:` — it often holds the gotcha.
2. For each `What:` block: locate the anchor in the source (`grep -n` the "before" lines), read ~40 lines around it, apply the edit. If the "before" text is not found, check whether the change is already there (`deviation: already applied`), else mark the step `BLOCKED: before-text not found at <path>`.
3. Brand-new file → create it with the full body from the guide.
4. Tick it right away: `- [x] L150 Step 1: … — done: <≤6 words>` (or `— BLOCKED: <reason>`, `— deviation: <what>`).

**Build lines:** run the command with the log rule from `context-budget.md` §4. Exit 0 → tick. Errors → fix from the matching lines only, at most 3 attempts, then `BLOCKED` with the first error line.

**Inline mode:** loop the steps in order.

**Delegate mode — you are the orchestrator:** you never read guide bodies or source, never edit. For each batch, spawn one subagent with this self-contained brief, wait for it, then re-read only the `- [ ]` lines of the checkpoint:

> You apply part of an implementation guide. Folder: `<abs folder>`. Guide: `implementation-guide.md`. Checkpoint: `progress.md`. Your lines: `<first L…>` to `<last L…>` (and the build line if listed). Rules: the "One step" procedure and the build-line rule of `<abs path to this SKILL.md>` Phase 3, plus §4 of `<abs path to context-budget.md>`. Tick each line in `progress.md` the moment it is done. No git add/commit/branch switch. Return at most 5 lines: done / blocked / deviations.

Re-spawn on what is left if a worker stops early; two spawns without a new tick → mark that line `BLOCKED: no progress`.

**Checkpointed-inline mode:** inline loop; at ~70% of `W` stop with: *"Progress saved in `progress.md`. Compact or reset the context, then re-run `/tackle:impl <arg>`."*

## Phase 4 — Verify and report

1. All lines ticked or BLOCKED → run every build line once more and the §7 test command (log rule). Record pass/fail counts.
2. `git status --short` — list changed files; flag any AI/tooling file that should never be committed.
3. Final report (chat, ≤ 25 lines):
   - Plan used, steps done / BLOCKED / deviations (one line each).
   - Build and test results.
   - What is left for the user: §2 reproduction re-check (review mode), §8 seed timing, §9 manual tests, §3 open questions still open.
   - The commit message from guide §10 — or the `SPEC BLOCKER` line instead.
   - Reminder: commit it yourself; delete `progress.md` once merged (it lives in the ticket folder, not the repo).
