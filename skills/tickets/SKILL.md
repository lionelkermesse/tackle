---
name: tickets
description: List the tickets assigned to you in your tracker (Jira, GitHub, GitLab, Azure DevOps, Linear, ClickUp, YouTrack), open ones first by last update, with where each stands in tackle (no folder yet, spec running, guide ready, implementation started, reviewed) and the command to run next. Read-only.
argument-hint: "[--tracker=<id>] [--all] [--limit=<n>] [--ticket-dir=<path>]"
---

# /tackle:tickets — What is on my plate

You have been invoked with: **`$ARGUMENTS`**

Read-only: one search call per tracker, no write anywhere — not to the tracker, not to the ticket store, not to the repo.

## Flags

| Flag | Default | Effect |
|---|---|---|
| `--tracker=<id>` | see step 1 | Only this tracker |
| `--all` | off | Include closed / done tickets |
| `--limit=<n>` | 50 | Rows per tracker |
| `--ticket-dir=<path>` | `$TICKET_DIR`, else `$HOME/Documents/tickets` (or the legacy `$HOME/Documents/clickUp` when only that one exists) | Ticket store, for the *tackle* column |

## Steps

1. **Trackers.** Read `../../references/trackers.md` (relative to this skill's directory) §1, §4, §6 and, in §3, only the *Check* and *Errors* lines of the trackers you use. Read the credential variables as §4 step 1 says (rc files only when empty). Use, first match wins: `--tracker` → `$TACKLE_TRACKER` → **every** tracker whose credentials are set and whose check call (§3) passes → none: ask once which tracker, then follow §4 to get its credentials. Say which trackers are used and why.
2. **Search.** Run the §6 query of each tracker, with `--all` / `--limit` applied, and sort the rows by last update, newest first — never trust the API order. Parse with `python3 -c` or `jq`; never print raw JSON. A failing tracker → one line with the HTTP status and the hint from its §3 *Errors*, then continue with the others.
3. **Where each one stands.** Resolve the store (table above, no prompt). For each key take the highest round folder (`<store>/<KEY>` or `<store>/<KEY>-v<N>`) and report the furthest state found (check folders in `python3` with `glob`, not a shell glob: zsh aborts on a pattern with no match):

   | Found in the folder | tackle state | Next |
   |---|---|---|
   | no folder | — | `/tackle:spec <KEY>` |
   | `spec-progress.md` without `implementation-guide.md` | spec running | `/tackle:spec <KEY>` (resumes) |
   | `implementation-guide.md` | guide ready | `/tackle:impl <KEY>` |
   | `progress.md` | impl started | `/tackle:impl <KEY>` (resumes) |
   | `review-*.md` | reviewed | `/tackle:review` |

   A ticket whose tracker status says it was sent back (e.g. *reopened*, *rejected*, *to fix*) while a folder exists → next is `/tackle:rework <KEY>`.
4. **Show it.** One table per tracker, most recently updated first:

   ```text
   Jira — 7 open tickets assigned to you
   | Key       | Title                         | Status      | Prio | Due        | Updated    | tackle      | Next                    |
   | PROJ-1234 | Export invoices as PDF        | In progress | High | 2026-12-05 | 2026-12-01 | guide ready | /tackle:impl PROJ-1234  |
   ```

   Titles cut at 50 characters; dates as `YYYY-MM-DD`; the ticket URL only when the user asks. End with a one-line count per status, and say when `--limit` cut the list.

## Rules

- Never create, assign, move, comment on or close anything; never write the list into a file.
- A call refused by the agent's permission system: retry once at most, never route around it, stop and say what was refused (`../../references/permissions.md` §2).
- Never echo a token; never send the user's name or email anywhere other than the tracker's own API.
