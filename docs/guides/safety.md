---
title: Safety model
parent: Guides
nav_order: 4
---

# Safety model
{: .no_toc }

What tackle can touch, what it never touches, and how it keeps AI files out of your repositories.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

---

## At a glance

| Area | spec / rework | impl | review | analyse | secaudit |
|---|---|---|---|---|---|
| Ticket tracker | read | — | read | read | — |
| Forge (MR/PR) | — | — | read; comments only with `--post` | — | — |
| Your source files | read | **edits** | read | read | read |
| git | fetch, create the ticket branch (or a worktree) | worktree if needed | fetch | fetch, worktree | clone, fetch, worktree |
| Commit / push | never | never | never | never | never |
| Local stack | may start containers | — | — | may start containers, run tests | runs tests; probes **localhost** with `--live` |

## Your git history

tackle never stages, commits, pushes, force-pushes or rebases a published branch. `spec` creates the ticket branch from the up-to-date base and rebases only that new, unpushed branch; a rebase conflict is aborted and reported, never resolved for you. A pushed round is never reused: the next round gets a new `-vN` branch.

## Your checkout

tackle never switches the branch of your working directory away from what you have there, and never stashes, discards or commits your changes. When a command needs another branch — `impl` applying a guide for a branch you are not on, `spec` running while you have uncommitted work — it uses a **git worktree**:

- an existing worktree of that branch is reused;
- otherwise one is created at `<repo>/.worktrees/<branch>`, with `/.worktrees/` added to `.git/info/exclude` if needed (never to the tracked `.gitignore`);
- the ticket-folder symlink is recreated inside it, and the project's install step runs before the first build;
- the report tells you the path to commit from. tackle never removes a worktree — `git worktree remove <path>` when you are done.

## Posting to merge requests

Only `/tackle:review` can write to the forge, and only when **you** pass `--post` or `--post-from` — never on its own, never inferred from "review this MR". Each batch is shown first and needs your explicit yes; a yes covers that batch only. It posts **comments only**: never an approval, a "request changes", a label, a resolved thread or a merge, and nothing on the ticket tracker.

## Your database

Starting the project's local containers is allowed (`docker compose up -d`). Deleting volumes, dropping or truncating tables is not. Seed files are written for you to run, wrapped in a transaction and written to be safe to re-run; tackle runs them only when you ask.

## No AI trace in your repositories

Some workplaces forbid AI tooling in the codebase. tackle is built so that nothing it produces can reach a repository's history:

- **Everything lives outside the repo.** Ticket folders are in `~/Documents/tickets/`; the repo only gets a **symlink** under `.idea/tackle/` (or `.vscode/`, `.tackle/`), and tackle refuses to create it until `git check-ignore` confirms the path is ignored.
- **A global commit guard.** On its first run `spec` installs a small hook dispatcher in `~/.config/git/hooks/` (via `git config --global core.hooksPath`) that **refuses any commit staging an AI path** — `.claude/`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursor/`, `.codex/`, `.gemini/`, `openspec/`, `.specify/`, `.mcp.json`, `.idea/tackle/`… — then chains to the repo's own hook. It is proven on a throw-away repo before it is reported as installed, and it never replaces a hook setup that is not its own.
- **Repos that override hooks** (husky, lefthook) bypass the global guard; tackle warns you when it sees one.
- Commit messages suggested by tackle follow your repo's convention and never mention AI.

## Credentials and secrets

Tokens are read from environment variables; a missing one is asked for once and saved to your shell profile (you are warned it is plain text). `secaudit` never writes a secret in clear: values are masked (`abcd…(len 64)`), tokens are reported by location and fingerprint only.

## Live probing (`secaudit --live`)

Localhost only, unless you give written authorisation for a specific host (`SECAUDIT_ALLOW_REMOTE=1`). Never staging or production; no brute force, no denial of service, no data-destructive call.
