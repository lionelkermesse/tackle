---
title: /tackle:spec
parent: Commands
nav_order: 2
---

# `/tackle:spec` — ticket → implementation guide
{: .no_toc }

Reads a ticket the way a senior developer would — body, comments, attachments, linked tickets, mockups, the code and the database — and writes a step-by-step guide a junior developer (or another agent) can follow. It never edits source files.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

---

## Usage

```text
/tackle:spec <TICKET-REF> [new | rework | analyse | auto] [flags]
```

```text
/tackle:spec PROJ-1234                          # mode detected from the ticket
/tackle:spec PROJ-1234 new --lang=fr            # new feature, guide in French
/tackle:spec https://acme.atlassian.net/browse/PROJ-1234
/tackle:spec acme/shop#42 --tracker=github      # a GitHub issue
/tackle:spec PROJ-1234 --base-branch=develop
/tackle:spec PROJ-1234 --clarify                # ask the top open questions first
/tackle:spec PROJ-1234 --spec=openspec          # also write an OpenSpec change
/tackle:spec PROJ-1234 --redo=guide             # keep the research, rewrite the guide
```

`/tackle:spec PROJ-1234` alone always runs end to end: every flag has a default, and only two things can ever prompt you — the ticket folder location (first run, when `TICKET_DIR` is unset) and the base branch (only if detection fails).

## Modes

| Mode | When | What changes |
|---|---|---|
| `auto` *(default)* | You don't say | Detected from the status, the body and above all the comments: a rejection / QA bounce / "still broken" thread means `rework`, otherwise `new`. Conflicting signals → `rework`, flagged as an open question. |
| `new` | A fresh feature | No reproduction section. |
| `rework` | QA, review or the PO sent it back | §2 reproduces the defect first; a regression test locks it down; §9 re-runs the reproduction to prove it is fixed. Same as [`/tackle:rework`](rework.md). |
| `analyse` | Something exists, you want an audit | Hands off to [`/tackle:analyse`](analyse.md). Never auto-detected. |

## Flags

| Flag | Default | Meaning |
|---|---|---|
| `--ticket-dir=<path>` | `$TICKET_DIR`, else `~/Documents/tickets` | Where ticket folders live |
| `--tracker=<id>` | detected | `jira`, `github`, `gitlab`, `azure`, `linear`, `clickup`, `youtrack`, `local` |
| `--lang=<code>` | `en` | Language of the guide, seeds and chat replies. Code, paths and commands are never translated. |
| `--base-branch=<branch>` | detected | Branch the ticket branch is created from. Must exist — tackle stops rather than falling back. |
| `--spec[=openspec\|speckit]` | off | Also write OpenSpec / Spec Kit artifacts (see below) |
| `--clarify` | off | Ask up to 5 open questions before the guide is written |
| `--restart` | off | Ignore the checkpoint and redo every phase (the downloaded ticket is kept) |
| `--redo=<phase>` | — | Redo one phase and everything after it: `discover`, `fetch`, `workspace`, `research`, `questions`, `guide`, `audit`, `spec-engine`, `seeds` |
| `--context=<tokens>` | measured | Override the context window (`128k`, `1m`) |

## What it does

| # | Phase | Writes |
|---|---|---|
| 1 | **Discover** the repo: stack, modules, build and test commands, test setup, base branch, commit convention, local credentials; installs the AI commit guard if missing | `context.md` |
| 2 | **Fetch** the ticket, comments, every attachment (PDF/Word/Excel are read, not just listed), linked tickets one level deep, Figma frames; decide the mode | `<KEY>.md`, `comments.md`, `attachments/`, `attachments.md`, `related-tickets.md` |
| 3 | **Branch**: new branch from the up-to-date base, or the next round `-v2`, `-v3` when the previous round was pushed; rebased on the base. In a worktree when your directory has uncommitted changes. | — |
| 4 | **Symlink** the ticket folder into the IDE (`.idea/tackle/<folder>`, git-ignored) | — |
| 4.5 | **Database**: start the local stack if needed, inspect the touched tables | `db.md` |
| 5 | **Research**: numbered requirements, then the verbatim code at every edit site, the test setup, conflicts, the reproduction (rework) | `requirements.md`, `research/*.md` |
| 5.5 | **Questions** with a recommended default each | `questions.md` |
| 6 | **Guide**, written part by part from the research files | `guide-parts/`, `implementation-guide.md` |
| 6.5 | **Audit**: 13 checks — code blocks everywhere, real tests, line numbers re-read, images embedded, documents read, language, markdown, requirement coverage… | `audit.md` |
| 6.7 | **Spec engine** artifacts (with `--spec`) | `openspec/changes/…` or `speckit/` |
| 7 | **Seed files**, when a manual test needs data the database lacks | `seed.sh`, `seed.sql` |
| 8 | **Summary** with the commit message | — |

## The guide

Eleven sections, always in this order so cross-references stay stable:

1. **Mental model** — glossary, current code paths, the change in one sentence, local login credentials.
2. **Reproduce the defect first** — rework mode only (`N/A` otherwise). Steps come from the tester verbatim, from a reproduction actually run, or are marked `⚠️ UNVERIFIED`.
3. **Open questions for the PO / BA** — from `questions.md`, each with the answer or the default used.
4. **Overview** — files per module and a **coverage matrix** `Requirement | Steps | Tests`.
5. **Backend, step by step** — each step: `Why:`, `Covers: R<n>`, `What:` with `path/File.ext:line` and a fenced before/after block.
6. **Frontend, step by step** — same shape.
7. **Automated tests** — complete, copy-pasteable tests in the project's own framework; in rework mode, the regression test first.
8. **Seed data** — and *when* to run it: before, between or after the implementation.
9. **Manual test plan** — per role; rework mode re-runs §2 and expects it to pass.
10. **Commit & PR** — the commit message in the repo's convention.
11. **If you get stuck** — symptom · cause · fix.

{: .tip }
**Questions you can answer later.** Fill the `Answer:` lines in `questions.md` and run the same command again: only the guide parts affected by those answers are rewritten.

## With OpenSpec or Spec Kit

With `--spec=openspec`, the guide's requirements become an OpenSpec change (`openspec/changes/<folder>/`: proposal, spec deltas, tasks), validated with `openspec validate`. With `--spec=speckit`, a Spec Kit feature folder is written **inside the ticket folder** (`speckit/`: spec, plan, tasks). tackle never runs the engine's apply/implement commands and never archives; the repo must git-ignore the engine folder, or the run ends with a `SPEC BLOCKER` and no commit message.

## Related

- [Resume and checkpoints](../guides/resume.md) — what happens when a run stops
- [`/tackle:impl`](impl.md) — apply the guide
