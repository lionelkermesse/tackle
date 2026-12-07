---
title: Flags
parent: Reference
nav_order: 1
---

# Flags
{: .no_toc }

Every flag is optional. A command given only its target runs end to end with the defaults below.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

---

## Shared

| Flag | Commands | Default | Meaning |
|---|---|---|---|
| `--context=<tokens>` | all | measured | Context window (`128k`, `200000`, `1m`) — [guide](../guides/context-window.md) |
| `--ticket-dir=<path>` | all | `$TICKET_DIR`, else `~/Documents/tickets` | Where ticket folders live |
| `--lang=<code>` | spec, rework, analyse | `en` | Language of the documents; code, paths and commands are never translated |
| `--tracker=<id>` | spec, rework, analyse | detected | `jira`, `github`, `gitlab`, `azure`, `linear`, `clickup`, `youtrack`, `local` |
| `--base-branch=<branch>` | spec, rework, analyse | detected | Base branch (aliases `--base=`, `--from=` for spec) |
| `--spec[=openspec\|speckit]`, `--openspec`, `--speckit` | spec, rework, analyse | off | Use the repo's OpenSpec / Spec Kit setup |

## `/tackle:tickets`

| Flag | Default | Meaning |
|---|---|---|
| `--tracker=<id>` | every tracker with working credentials | Only this tracker |
| `--all` | off | Include closed / done tickets |
| `--limit=<n>` | `50` | Rows per tracker |
| `--ticket-dir=<path>` | `$TICKET_DIR`, else `~/Documents/tickets` | Store read for the *tackle* column |

## `/tackle:spec` and `/tackle:rework`

| Flag | Default | Meaning |
|---|---|---|
| mode token `new` \| `rework` \| `analyse` \| `auto` (or `--mode=`) | `auto` | spec only; `rework` has it fixed. The old token `review` still means `rework`. |
| `--clarify` | off | Ask up to 5 open questions before writing the guide |
| `--restart` | off | Redo every phase; the downloaded ticket is kept |
| `--redo=<phase>` | — | `discover`, `fetch`, `workspace`, `research`, `questions`, `guide`, `audit`, `spec-engine`, `seeds` — that phase and every later one |

## `/tackle:impl`

| Flag | Default | Meaning |
|---|---|---|
| `--only=§5\|§6\|§7` | all | Apply only the backend, frontend or tests section |
| `--strategy=auto\|inline\|delegate` | `auto` | Force one pass or subagents |

## `/tackle:review`

| Flag | Default | Meaning |
|---|---|---|
| target | the current branch | MR/PR number, URL, branch or ticket ref |
| `--base=<branch>` | MR/PR target | Base for a branch target |
| `--ticket=<REF>` | from the branch name, MR title, MR description | None found → review without a ticket |
| `--lang=<code>[,<code>…]` | `en` | Exactly one file per listed language |
| `--depth=quick\|normal\|deep` | `normal` | Verification depth and per-finding check cap (—, 5, 10 tool calls) |
| `--build` | off | Compile and run the touched modules' tests |
| `--post[=inline\|summary]` | off | Post comments on the MR/PR, each batch after a preview and your yes |
| `--post-from=<pass\|latest\|file>` | — | Post an existing review file without reviewing again |
| `--verify[=<pass\|latest\|file>]` | — | Check that an earlier pass's findings are fixed and review the changes since for regressions |
| `--fresh` | off | Ignore an unfinished checkpoint; start a new pass |

## `/tackle:analyse`

| Flag | Default | Meaning |
|---|---|---|
| `--levels=unit,it,ui` | all three | Test levels to run |

## `/tackle:secaudit`

| Flag | Default | Meaning |
|---|---|---|
| target | the current repo | git URL, `group/project`, or a local path |
| `--branch=<ref>`, `--ref=`, `-b` | remote default / current checkout | Branch, tag or sha to audit |
| `--scope=<modules>` | all | Modules to audit |
| `--tests=all\|security\|none` | `all` | Test suites to run |
| `--live[=<base-url>]` | off | Probe a locally running instance |
| `--verify` | off | Re-check every finding against today's code |
| `--restart` | off | Abandon the unfinished audit, start a new one |
| `--lang=en\|en,fr` | `en` | Deliverable languages |
| `--ticket=<name>` | `SECAUDIT-<repo>` | Output folder name |
| `--workdir=<path>` | `$SECAUDIT_WORKDIR`, else `~/Documents/secaudit/clones` | Where clones and worktrees go |
| `--doc` | — | Print the full documentation and stop |

## Environment variables

| Variable | Used by | Meaning |
|---|---|---|
| `TICKET_DIR` | all | Ticket store |
| `TACKLE_TRACKER` | tickets, spec, rework, analyse, review | Default tracker |
| Tracker credentials | tickets, spec, rework, analyse, review | [Per tracker](../guides/trackers.md) |
| `FIGMA_PAT`, `FIGMA_FILE_<PROJECT>` | spec, rework, analyse | Figma mockups |
| `SECAUDIT_WORKDIR`, `SECAUDIT_GIT_HOST`, `SECAUDIT_ALLOW_REMOTE` | secaudit | Clone location, host for `group/project`, written authorisation to probe a non-local host |
| `CLAUDE_CODE_AUTO_COMPACT_WINDOW` | all | Read as the context window when no `--context` is given |
