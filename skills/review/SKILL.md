---
name: review
description: Review a merge/pull request or a branch against its ticket, locally and read-only — splits large diffs into shards sized to the model's context window (inline or subagents), verifies every finding against the code, and writes the review with a fix snippet per finding into the ticket folder. Posts to the MR/PR only with `--post`, after showing what will be posted and getting the user's confirmation.
argument-hint: "<MR/PR number | branch | TICKET-REF> [--base=<branch>] [--ticket=<REF>] [--ticket-dir=<path>] [--lang=en[,fr,…]] [--depth=quick|normal|deep] [--build] [--post[=summary|inline]] [--context=<tokens>]"
---

# /tackle:review — Local, context-safe code review

You have been invoked with: **`$ARGUMENTS`**

Reviews code that someone (often `tackle:impl`, or a colleague) wrote for a ticket. The result is a **local file** the user reads; what gets posted, if anything, is the user's decision.

**Sibling files** (paths relative to this skill's directory — your runtime tells you where that is):
- `../spec/SKILL.md` — ticket-folder, round, symlink and ticket-fetch conventions (the tracker adapters are in `../../references/trackers.md`). It is a router: the phase this file points at lives in `../spec/phases/` (its phase table says which file). Read only that file.
- `../../references/context-budget.md` — the inline-or-delegate decision. **Read it in full before Phase 3.**

**If that file cannot be read:** window `W` = `--context`, else what the runtime states, else `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, else **128000 — never assume more**. Inline only when the whole job fits in 60% of `W`.

AI-agnostic: *subagent* means whatever your runtime offers (Claude Code `Agent`, Codex sub-tasks, …); without one, the checkpointed-inline mode applies.

---

## Parameters

| Parameter | Flag | Default |
|---|---|---|
| Target | positional | **required** — MR/PR number (`12`, `!12`, `#12`), a branch name, or a ticket ref (its newest round branch) |
| Base branch | `--base=` | the MR/PR target branch; for a branch target, tackle:spec Phase 1 step 6 detection |
| Ticket | `--ticket=` | first `[A-Z][A-Z0-9]+-[0-9]+` in the branch name, else in the MR title |
| Ticket store | `--ticket-dir=` | `$TICKET_DIR`, else `$HOME/Documents/tickets` (or the legacy `$HOME/Documents/clickUp` when only that one exists) |
| Languages | `--lang=` | `en` only. `--lang=<code>[,<code>…]` (e.g. `--lang=fr`, `--lang=en,fr`) writes **exactly** one file per listed language, same content — no more, no fewer. Never add a language that was not passed. |
| Depth | `--depth=` | `normal`. `quick` = HIGH+ only, no verify pass. `deep` = every finding verified by a second reader, plus `--build`. |
| Build | `--build` | off — when on, compile and run the tests touched by the diff (log rule) |
| Window | `--context=` | measured per `context-budget.md` §1 |
| Post | `--post[=summary\|inline]` | **off — the review is only written to file.** `--post` = `--post=inline`: after the file is written, also publish the review on the MR/PR (Phase 7). `summary` = one comment holding the whole review; `inline` = one comment per finding on its line, plus a summary comment. Only for an MR/PR target. |

## Hard rules

1. **Read-only everywhere.** No source edits, no `git add/commit/push/checkout/rebase`. Fetching (`git fetch`) is fine. Review the diff through `origin/...` refs, never by switching the user's branch.
2. **Never write to the forge or the tracker — except comments under `--post`.** Without `--post`: no MR/PR comment, note, approval, label, thread resolution, ticket comment or status change; read-only CLI/API calls only (`glab mr view`, `gh pr view`, HTTP GET). With `--post`: comments on that one MR/PR only, after explicit confirmation (Phase 7) — still never an approval, a "request changes", a label, a thread resolution, a merge, or anything on the ticket tracker.
3. **Every finding carries a fix.** Cite `path:line`, explain the defect in 1–3 sentences (what breaks, for whom), and give a concrete before/after snippet or diff of the fix, read from the real code. A finding without a fix is not finished.
4. **Only verified findings are reported as findings.** Anything you could not confirm in the code goes under "Unverified" with what would confirm it.
5. **Code, paths, identifiers stay untranslated** in every language file. Prose is natural in each language (no mixed-language sentences).

---

## Phase 1 — Resolve the target

1. **MR/PR number** → read its metadata read-only (`glab mr view <n> -F json`, or `gh pr view <n> --json …`, or the forge's GET API): source branch, target branch, title, description, head sha. `git fetch origin <source> <target>`. Source branch deleted (merged/closed MR) → use the head sha from the metadata (`diff_refs` / `headRefOid`): `git fetch origin <sha>`, or the forge's read-only ref (`refs/merge-requests/<n>/head`, `refs/pull/<n>/head`), and review `<base-sha>...<head-sha>`.
2. **Branch** → `git fetch origin <branch>`; base from `--base` or detection.
3. **Ticket ref** → the highest round branch `<REF>` / `<REF>-v<N>` that exists (round convention: tackle:spec Phase 2).
4. Diff range = `origin/<base>...origin/<source>` (three dots: only the branch's own changes). Record base sha and head sha.
5. **Ticket folder** = `<store>/<REF>` for round 1, `<store>/<REF>-v<N>` when the branch is round N. Create it if missing, and its in-repo symlink exactly per tackle:spec Phase 4 (ignore check first, never overwrite).
6. **Ticket context** (feeds spec-conformance): use `<folder>/<REF>.md`, `comments.md`, `requirements.md` (numbered `R<n>` with scenarios — check the diff against them) and `implementation-guide.md` if present. Missing and the tracker is reachable → fetch read-only per tackle:spec Phase 2. Unreachable → continue with the MR description, and say so in the report header.
7. **Previous round:** a `review-*.md` in an earlier round folder → read its findings; the report states for each whether it is now fixed.

Output file, one per `--lang` language: `<folder>/review-MR<n>.<lang>.md` (MR/PR target) or `<folder>/review-<branch>.<lang>.md`. Without `--lang`, only the `.en.md` file is written.

## Phase 2 — Inventory

```bash
git diff --numstat <range>          # per-file added/removed
git diff -U10 <range> | wc -c       # size for the context plan
```

Classify files: **review** (source, tests, config, migrations, templates) vs **skim** (lockfiles, generated code, snapshots, binaries, vendored code — check only that they are expected). Write the **brief** (≤ 1 page, reused by every shard): ticket goal and acceptance criteria, MR title/description, project conventions found in the repo (CONTRIBUTING, conventions docs, lint configs, agent instruction files), and the full file list with stats.

## Phase 3 — Context plan and shards

Apply `context-budget.md`: measure `W`, estimate `E` for the review files, decide inline / delegate / checkpointed-inline, announce it.

When not inline, cut **shards**: group files by module and layer (controller + service + DTO together; a test with the code it tests; a frontend feature folder together), each shard within the batch budget. A single file too large for one shard is split by hunks. Checkpoint = `<folder>/review-progress.md`, one `- [ ] shard N: <files>` line each, so a re-run resumes.

## Phase 4 — Review each shard

Inline, or one subagent per shard (read-only, so shards may run in parallel). Self-contained worker brief:

> Review this part of a change. Repo: `<abs repo>`. Range: `<range>`. Your files: `<list>`. Brief: `<the Phase 2 brief>`. Read the diff of your files with `git diff -U10 <range> -- <files>`; read more of a file only around a hunk (search, then ~40 lines). Check the list below. For each finding return: `SEVERITY | path:line | title | why (1–3 sentences) | fix (before/after snippet)`. Severity: CRITICAL / HIGH / MEDIUM / LOW / NIT. Also return one line per cross-file question you could not settle from your files (e.g. "is X still called from the frontend?"). No praise, no restating the diff, nothing outside your files. At most 40 lines.

**Checklist** (each shard, in this order):
1. **Correctness** — logic errors, null/empty/edge cases, off-by-one, wrong comparisons, broken error handling, swallowed exceptions, resource leaks, concurrency.
2. **Spec conformance** — does it do what the ticket and acceptance criteria say; anything missing or extra; mismatch with the guide's §3 decisions if a guide exists.
3. **Security** — authorization on every new/changed endpoint (role and ownership, IDOR), input validation at trust boundaries, injection, secrets or tokens in code/logs.
4. **Data** — migrations (reversible, safe on existing rows), DTO ↔ entity ↔ API consistency, values the client must not be trusted with.
5. **Tests** — every behaviour change covered; tests that assert nothing; expectations changed without reason.
6. **Conventions** — the project's own rules from the brief, compile/lint warnings, dead code, copy-paste leftovers (wrong names, wrong constants).

Tick the shard in `review-progress.md` when its results are stored. Keep worker results in `<folder>/review-shards.md` (appended per shard), not only in your context.

## Phase 5 — Cross-cutting pass, then verify

1. **Cross-cutting** (you, from the shard results and the file list): settle the shards' open questions with targeted searches; look for what is **missing** across the change — API changed but caller not updated, new field not mapped in every layer, migration without entity change, no test for a new endpoint, translations missing in one locale.
2. **Verify** every finding (all of them at `deep`, HIGH+ at `normal`, none at `quick`): re-read the cited lines in the head version (`git show origin/<source>:<path>`, ~20 lines around), confirm the defect is real and the fix compiles in context. Wrong → drop it. Not provable → move it to "Unverified". At `deep`, use a fresh subagent per batch of findings so the check is not anchored on the first read.
3. Deduplicate (same root cause in several files = one finding listing every location). Rank CRITICAL → NIT.
4. `--build` / `deep`: compile and run the tests of the touched modules (log rule); a failure is a finding.

## Phase 6 — Write the review

Exactly one file per language of `--lang` (default: only `review-….en.md`), same content in each. Mirror an earlier `review-*.md` in the ticket store if one exists (tone and layout); otherwise:

~~~markdown
# Review — MR !<n> `<source>` → `<target>` (<depth>)

<MR title> — head `<short sha>`, base `<short sha>`, <date>
Ticket: <REF> (<context used: ticket cache / MR description only>) · Plan: <context plan line>

## Summary
| # | Severity | Title | Location |
|---|---|---|---|

## Findings
### 1. <SEVERITY> — <title>
`path:line` (+ other locations)

<why: 1–3 sentences>

```<lang>
// before
…
// after
…
```

## Previous round (only if one exists)
| Finding | Now |

## Unverified
- <claim> — <what would confirm it>

## Checked and fine
<one line per area that was reviewed and holds, so the reader knows it was looked at>

## Not covered
<skimmed files, things not run (build/tests/UI), anything out of scope>
~~~

Then in chat: the summary table, the file paths, and the snippet of each CRITICAL/HIGH finding. Delete `review-progress.md` and `review-shards.md` once the report is written. Without `--post`, remind the user nothing was posted and stop here.

## Phase 7 — Post to the MR/PR (`--post` only)

Skipped without `--post`, or when the target is a branch or ticket with no open MR/PR (say so).

1. **Language** — post the content of the **first** `--lang` language (default `en`).
2. **What gets posted** — only verified findings (never the "Unverified" section), each with its severity, `path:line`, the why and the fix snippet. `summary`: one comment = the report's title line, summary table, findings and "Not covered". `inline`: one comment per finding anchored on its line, plus one summary comment (title, table, findings that could not be anchored, "Not covered"). A finding whose line is **not part of the diff** cannot be anchored: it goes into the summary comment.
3. **Preview and confirm — every time.** Show the user the exact comments that will be posted (count, target MR/PR with its URL, the anchored `path:line` list, the summary body) and ask for an explicit yes with your runtime's question primitive. No yes → post nothing and stop. A confirmation from an earlier run, an earlier MR or a subagent does not count.
4. **Post** with the forge CLI of the target, as **comments only**:
   - **GitHub** — summary: `gh pr comment <n> --body-file <file>`. Inline: one review with event `COMMENT` (never `APPROVE` / `REQUEST_CHANGES`): `gh api repos/<o>/<r>/pulls/<n>/reviews -X POST --input <json>` with `{"commit_id": "<head sha>", "event": "COMMENT", "body": "<summary>", "comments": [{"path": "...", "line": <n>, "side": "RIGHT", "body": "..."}]}`.
   - **GitLab** — summary: `glab mr note <n> --message "$(cat <file>)"`. Inline: one discussion per finding, `glab api projects/<id>/merge_requests/<iid>/discussions -X POST` with `body` and `position[position_type]=text`, `position[base_sha]`, `position[start_sha]`, `position[head_sha]` (from the MR's `diff_refs`), `position[new_path]`, `position[new_line]`.
   - **Other forges** — `summary` through their CLI/API comment call if one exists; otherwise tell the user it is not supported and keep the file.
5. **Report** — the URL of each posted comment or review, and anything that failed (a failed inline anchor falls back into the summary comment; never retry in a loop). Never edit or delete comments afterwards unless the user asks.

