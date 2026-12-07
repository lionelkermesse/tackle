---
title: /tackle:review
parent: Commands
nav_order: 5
---

# `/tackle:review` — code review
{: .no_toc }

A local, read-only review of a merge/pull request or a branch against its ticket. Every finding is verified against the code and comes with a fix snippet; findings land in a file the moment they are verified.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

---

## Usage

```text
/tackle:review [MR/PR number | URL | branch | TICKET-REF] [flags]
```

```text
/tackle:review 42                              # MR !42 / PR #42
/tackle:review https://gitlab.example.com/acme/shop/-/merge_requests/42
/tackle:review                                 # the current branch (and its open MR/PR)
/tackle:review feature/PROJ-1234-export --base=develop
/tackle:review 42 --lang=en,fr                 # two files, same content
/tackle:review 42 --depth=deep --build         # second reader + compile and run tests
/tackle:review 42 --post                       # post the findings while reviewing, batch by batch
/tackle:review 42 --post-from=latest           # post an existing review file
/tackle:review 42 --verify                     # were the findings fixed? any regression?
```

## Flags

| Flag | Default | Meaning |
|---|---|---|
| `--base=<branch>` | the MR/PR target | Base branch for a branch target |
| `--ticket=<REF>` | from the branch name, then the MR title/description | The ticket to check the change against. None found → the review runs without one. |
| `--lang=<code>[,<code>…]` | `en` | One file per language, exactly the ones listed |
| `--depth=quick\|normal\|deep` | `normal` | `quick`: HIGH and above, no verify pass. `deep`: every finding re-checked by a second reader, runtime checks allowed, plus `--build`. |
| `--build` | off | Compile and run the tests of the touched modules |
| `--post[=inline\|summary]` | off | Also post on the MR/PR — see [Posting](#posting) |
| `--post-from=<pass\|latest\|file>` | — | Post an existing review file, no new review |
| `--verify[=<pass\|latest\|file>]` | — | Check the findings of an earlier pass (default: latest) against the new head, and review only the changes since for regressions |
| `--fresh` | off | Ignore an unfinished checkpoint and start a new pass |
| `--context=<tokens>` | measured | Override the context window |

## How it works

1. **Resolve** the target (MR metadata read-only, `git fetch`, never a checkout), the ticket and the ticket folder.
2. **Inventory** the diff, write a one-page brief, and **start the report file right away** with a `⏳ in progress` status line.
3. **Units.** The diff is cut into units of related files (controller + service + DTO; a test with its code; a frontend feature folder), at most ~600 changed lines each.
4. **Each unit:** review against the checklist → verify each finding → **append it to the report** (`F1`, `F2`… numbers never change) → one line in chat. Units run inline or as parallel read-only subagents, depending on the window.
5. **Cross-cutting pass** for what is missing across the change (a caller not updated, a field not mapped in every layer, a migration without an entity change…), then deduplication.
6. **Final report**, ranked CRITICAL → NIT, in every `--lang` language.

**Checklist:** correctness · spec conformance · security (authorization, IDOR, injection, secrets) · data (migrations, DTO/entity/API consistency) · tests · project conventions.

## A cap on every check

A finding nobody can settle must not eat the run. Per finding:

| Depth | Allowed | Cap |
|---|---|---|
| `quick` | nothing beyond the review read | — |
| `normal` | reading code and history (`git show`, `git log -S`, `grep`, the repo's docs) | 5 tool calls |
| `deep` | also running a test, a build, or a query against an already running local DB | 10 tool calls |

No starting databases or writing throw-away scripts at `normal`; the same check failing twice stops. What cannot be settled goes to **Unverified**, with the exact command you can run to settle it.

## Passes and re-reviews

Every run writes a new numbered **pass**: `review-MR42-0.en.md`, `review-MR42-1.en.md`… An earlier pass is never overwritten (an old unnumbered `review-MR42.en.md` is renamed to `-0`).

A new pass on an MR that was reviewed before first re-checks the previous pass's findings against the new head (fixed / still open / changed), then reviews only the files changed since then.

An interrupted run on the same head resumes its pass from `review-progress.md`.

## Verifying the fixes

Once the author has pushed fixes, `--verify` answers two questions without reviewing everything again:

1. **Was each finding fixed?** Every finding of the earlier pass gets a status, with the new `path:line` as evidence: ✅ fixed, fixed differently, ⚠️ partly fixed, ❌ still open, moot (code removed on purpose), or unverified with the command that settles it. A changed line is not enough: the new code must handle the case the finding described, and a finding about a missing test needs that test.
2. **Did the fixes break anything?** Only the files whose MR diff changed since that pass are reviewed (so a rebase onto a newer base is not mistaken for new work), with the fix itself, the callers of changed code, removed behaviour and weakened or deleted tests checked first. New defects get ids after the earlier pass's (`F13`, `F14`…).

```text
Verdict: ❌ not ready — 2 findings still open, 1 regression
| #  | Severity | Title                                        | Now           | Evidence |
| F1 | HIGH     | Backfill writes codes the enum does not know | ✅ fixed       | 0042-backfill.sql:12 maps through ReportCode.of |
| F4 | MEDIUM   | Empty list returns null                      | ❌ still open  | ReportService.java:151 |
```

The verdict is ✅ only when every finding is fixed (or moot) and no new MEDIUM+ finding appeared. The result is a new pass file, `review-MR42-<n>.en.md`. With `--post`, the new findings and one summary comment are posted after your yes; earlier threads are never resolved.

## Posting

Nothing is posted without `--post` or `--post-from`. With it:

- **`--post` (inline)** — after each unit, a preview of that unit's comments and a question: **yes** · **no** (skip this batch) · **later** (one preview at the end) · **stop posting**. A yes covers that one batch. The summary comment comes at the end.
- **`--post=summary`** — one comment with the whole review, at the end, after one preview.
- **`--post-from=1|latest|<file>`** — posts a review that already exists. Findings fixed since are left out, moved lines are re-anchored, the rest goes into the summary; one preview.

Only verified findings are posted, as **comments only** — never an approval, a "request changes", a label, a resolved thread or a merge. Each posted finding is marked `posted <link>` in the file, so a later run never posts it twice. Right before sending, the MR's current head is re-read; if new commits arrived, the anchors are checked again first.

{: .tip }
**Leaving it running unattended?** Questions pause the run. Review without `--post`, then come back and run the same command with `--post`: it posts from the finished file without reviewing again.
