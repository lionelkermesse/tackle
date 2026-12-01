---
title: Resume and checkpoints
parent: Guides
nav_order: 2
---

# Resume and checkpoints
{: .no_toc }

Every command keeps its state in files, never only in the model's memory. Interrupt it, let the context compact, close the terminal — run the same command again and it continues where it stopped.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

---

## The checkpoints

| Command | Checkpoint (in the ticket folder) | Resumes at |
|---|---|---|
| spec / rework | `spec-progress.md` | the first unticked phase or guide part |
| impl | `progress.md` | the first unticked step |
| review | `review-progress.md` + the live review file | the first unit not reviewed yet |
| analyse | `analysis-progress.md` + `analysis-evidence.md` | the first unit without evidence |
| secaudit | `state/` | the first unfinished task |

A line is ticked only after its file exists and passes its check — never from memory.

## `/tackle:spec` in detail

```markdown
# PROJ-1234-v2 spec progress
Flags: mode=auto lang=en spec=off tracker=jira base=auto
Plan: W=128k, E≈190k → delegate (research 5 workers, guide 6 parts)

## Decisions
- key=PROJ-1234 tracker=jira store=/home/me/Documents/tickets folder=…/PROJ-1234-v2 round=2
- base=develop branch=PROJ-1234-v2 anchor=.idea worktree=none
- mode=rework (QA comment 2026-11-20)

## Inputs
- ticket=3f9a… questions=7c1e…

## Phases
- [x] P1 discover → context.md
- [x] P2 fetch → PROJ-1234.md, comments.md, attachments.md, related-tickets.md
- [x] P5 requirements → requirements.md
- [x] P5 backend → research/backend.md — 7 sites
- [ ] P5 frontend → research/frontend.md
…
```

On a re-run:

1. **Decisions are reused** — the store, base branch, anchor and mode are not asked again.
2. **The ticket is refreshed** (cheap: downloaded files are skipped) and compared with its fingerprint.
3. **Only what changed is redone**:

| What changed | What is redone |
|---|---|
| nothing | nothing — it continues, or prints the summary again |
| a new comment, edited body, new attachment | the requirements are updated in place (ids kept); only changed or new requirements are researched; only the guide parts that cover them are rewritten |
| you filled `Answer:` lines in `questions.md` | only the guide parts those answers affect |
| `--lang` | requirements, questions and guide (the code research is kept) |
| `--mode` | from the requirements on |
| `--base-branch`, or you are on another branch | the branch phase only |
| `--redo=<phase>` | that phase and everything after it |
| `--restart` | everything (the downloaded ticket is kept) |

A delivered round that was pushed is never reopened: a new run starts the next round (`-v3`) in its own folder.

## Answer questions after the fact

`questions.md` lists every open question with a recommended default:

```markdown
### Q1 — Does the auditor also get the reminder e-mail?
Why it matters: R1 says "the report"; ReminderJob.java:57 sends a second mail with the same recipients.
Recommended default: yes — same recipient list
Affects: R1, §5 step 3, §7 test 2
Answer:
```

The guide uses the default and says so. Write `Answer: no — only the report`, run `/tackle:spec PROJ-1234` again, and only §1–§4, the parts behind *§5 step 3* and *§7 test 2*, and §8–§11 are rewritten. Use `--clarify` to be asked the top five questions before the guide is written instead.

## Reviews: passes

A review run on the same MR head resumes its pass. A new run writes a new pass file (`review-MR42-1.en.md`) and never overwrites the previous one; see [`/tackle:review`](../commands/review.md#passes-and-re-reviews).
