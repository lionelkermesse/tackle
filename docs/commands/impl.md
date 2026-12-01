---
title: /tackle:impl
parent: Commands
nav_order: 4
---

# `/tackle:impl` — apply the guide
{: .no_toc }

Applies an implementation guide written by `/tackle:spec`, step by step, with a checkpoint after every step. The only tackle command that edits source files — and it never commits.
{: .fs-6 .fw-300 }

## Usage

```text
/tackle:impl <TICKET-REF | folder-name> [flags]
```

```text
/tackle:impl PROJ-1234                 # the highest round, e.g. PROJ-1234-v2
/tackle:impl PROJ-1234-v2
/tackle:impl PROJ-1234 --only=§6       # frontend only
/tackle:impl PROJ-1234 --strategy=delegate
```

| Flag | Default | Meaning |
|---|---|---|
| `--only=§5\|§6\|§7` | all three | Apply only the backend, frontend or test section |
| `--strategy=auto\|inline\|delegate` | `auto` | Force one pass or subagents instead of letting the window decide |
| `--context=<tokens>` | measured | Override the context window |
| `--ticket-dir=<path>` | `$TICKET_DIR` | Ticket store |

## How it works

1. **Locate** the ticket folder and its guide; read only the guide's header.
2. **Branch check.** If the branch checked out in your directory is not the guide's `Branch:`, impl does **not** stop and does **not** switch it: it works in a git worktree of that branch (an existing one is reused). Your checkout stays exactly as it was. → [How worktrees are handled](../guides/safety.md#your-checkout)
3. **Checkpoint.** `progress.md` in the ticket folder lists every step (`- [ ] L150 Step 1: …`) and build line, built from the guide's headings only.
4. **Plan.** Measures the window and picks: **inline** (fits), **delegate** (one fresh worker per batch, run one after another), or **checkpointed inline** (no subagents: stop at ~70% and ask you to re-run).
5. **Apply.** For each step: read only that step, find the "before" code in the source, apply the "after", tick the line. A step whose code is already there is marked `already applied`; one whose "before" text is gone is `BLOCKED`. Build lines run with their output kept in a log, at most three fix attempts.
6. **Verify.** All build lines and the test command once more; `git status` to flag any file that should not be there.

## The report

- The plan used; steps done, blocked and deviations
- Build and test results
- The requirements fully implemented (from `requirements.md` and the steps' `Covers:` lines)
- What is left for you: the §2 reproduction re-check (rework), seeds, manual tests, open questions
- The commit message from the guide — **you** commit, from the worktree path when one was used

{: .note }
impl does not run seed files or manual checks unless you ask. Delete `progress.md` once the work is merged; it lives in the ticket folder, never in the repo.
