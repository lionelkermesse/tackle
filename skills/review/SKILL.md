---
name: review
description: Review a merge/pull request or a branch against its ticket, locally and read-only — works unit by unit and writes every finding to the ticket folder the moment it is verified, so the report grows while you watch and an interrupted run resumes. Sized to the model's context window (inline or subagents), every finding verified against the code with a fix snippet, a time cap on every check. `--verify` re-checks an earlier pass: is each finding fixed, and did the new commits introduce a regression. Posts to the MR/PR only with `--post`, batch by batch, each batch shown and confirmed first. This is a code review — not the `rework` mode of tackle:spec, which writes a fix guide for a ticket QA sent back.
argument-hint: "[MR/PR number | URL | branch | TICKET-REF] [--base=<branch>] [--ticket=<REF>] [--ticket-dir=<path>] [--lang=en[,fr,…]] [--depth=quick|normal|deep] [--build] [--post[=summary|inline]] [--post-from=<pass|file>] [--verify[=<pass|latest|file>]] [--fresh] [--context=<tokens>]"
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
| Target | positional | MR/PR number (`12`, `!12`, `#12`), its URL, a branch name, or a ticket ref (its newest round branch). **Absent → the current branch** (`git branch --show-current`), and its open MR/PR if the forge has one for it. |
| Base branch | `--base=` | the MR/PR target branch; for a branch target, tackle:spec Phase 1 step 6 detection |
| Ticket | `--ticket=` | the ticket id in the **branch name** (first `[A-Z][A-Z0-9]+-[0-9]+`, e.g. `PROJ-1234` in `PROJ-1234-v2`), else in the MR title, else in the MR description. None anywhere → review **without a ticket** (Phase 1 step 5) — a missing ticket is never a reason to stop or to ask. |
| Ticket store | `--ticket-dir=` | `$TICKET_DIR`, else `$HOME/Documents/tickets` (or the legacy `$HOME/Documents/clickUp` when only that one exists) |
| Languages | `--lang=` | `en` only. `--lang=<code>[,<code>…]` (e.g. `--lang=fr`, `--lang=en,fr`) writes **exactly** one file per listed language, same content — no more, no fewer. Never add a language that was not passed. |
| Depth | `--depth=` | `normal`. `quick` = HIGH+ only, no verify pass. `deep` = every finding verified by a second reader, runtime checks allowed, plus `--build`. |
| Build | `--build` | off — when on, compile and run the tests touched by the diff (log rule) |
| Window | `--context=` | measured per `context-budget.md` §1 |
| Post | `--post[=summary\|inline]` | **off — the review is only written to file.** `--post` = `--post=inline`: verified findings are published on the MR/PR **batch by batch while the review runs** (Phase 7), each batch after its own preview and yes — the run **waits** at each question, so use it when you are watching. Left alone? Run without `--post`, then re-run with `--post` later: it posts from the finished file without reviewing again. `summary` = one comment holding the whole review, posted at the end. Only for an MR/PR target. |
| Post from file | `--post-from=<pass\|file>` | off — post an **existing** review file to the MR/PR without reviewing again: a pass number (`--post-from=1` → `review-MR<n>-1.<first --lang>.md`), `latest`, or a path to any review file in the ticket folder (legacy unnumbered files too). Implies `--post` (`inline` unless `--post=summary` is also given). Phase 1 step 7 and Phase 7. |
| Verify | `--verify[=<pass\|latest\|file>]` | off — do not review again: check that every finding of an earlier pass (default: the latest) is **fixed** in the current head, and review **only what changed since that pass** for regressions. Writes a new pass with a verdict. Instructions: `verify.md` in this skill's directory — read it only when this flag is given. |
| Fresh | `--fresh` | off — ignore an unfinished `review-progress.md` and start over (findings already posted stay posted and are not posted again) |

## Hard rules

1. **Read-only everywhere.** No source edits, no `git add/commit/push/checkout/rebase`. Fetching (`git fetch`) is fine. Review the diff through `origin/...` refs, never by switching the user's branch.
2. **Never write to the forge or the tracker — except comments under `--post`.** Without `--post`: no MR/PR comment, note, approval, label, thread resolution, ticket comment or status change; read-only CLI/API calls only (`glab mr view`, `gh pr view`, HTTP GET). With `--post`: comments on that one MR/PR only, each batch after explicit confirmation of its exact preview (Phase 7) — still never an approval, a "request changes", a label, a thread resolution, a merge, or anything on the ticket tracker.
3. **Every finding carries a fix.** Cite `path:line`, explain the defect in 1–3 sentences (what breaks, for whom), and give a concrete before/after snippet or diff of the fix, read from the real code. A finding without a fix is not finished.
4. **Only verified findings are reported as findings.** Anything you could not confirm in the code goes under "Unverified" with what would confirm it.
5. **Code, paths, identifiers stay untranslated** in every language file. Prose is natural in each language (no mixed-language sentences).
6. **Write as you go — nothing lives only in your context.** Every finding is written to the report file the moment it is verified (Phase 4), and the checkpoint is ticked after every unit. If the run stops at any point, the file already holds every finding verified so far.
7. **Every check has a budget** (Phase 5). A finding you cannot settle within it goes to "Unverified" with the command that would settle it — never chase it further.
8. **Permission checks: fail fast, never fight them.** Before any discovery, run the preflight of `../../references/permissions.md` §1 (relative to this skill's directory): one write probe and the forge's or tracker's check call. An action refused or not run by the agent's permission system is retried once at most, never routed around with another tool, and ends the run cleanly (§2).

---

## Phase 1 — Resolve the target, find the checkpoint

1. **MR/PR number or URL** → read its metadata read-only (`glab mr view <n> -F json`, or `gh pr view <n> --json …`, or the forge's GET API): source branch, target branch, title, description, head sha. `git fetch origin <source> <target>`. Source branch deleted (merged/closed MR) → use the head sha from the metadata (`diff_refs` / `headRefOid`): `git fetch origin <sha>`, or the forge's read-only ref (`refs/merge-requests/<n>/head`, `refs/pull/<n>/head`), and review `<base-sha>...<head-sha>`.
2. **Branch** → `git fetch origin <branch>`; base from `--base` or detection.
3. **Ticket ref** → the highest round branch `<REF>` / `<REF>-v<N>` that exists (round convention: tackle:spec Phase 2).
4. Diff range = `origin/<base>...origin/<source>` (three dots: only the branch's own changes). Record base sha and head sha.
5. **Ticket** — `--ticket`, else the id in the source branch name, else in the MR title or description. Found → say `Ticket: <REF> (from branch name)` in one line and go on; **do not ask the user to confirm it**. None → `Ticket: none — spec conformance from the MR description only`, the folder is `<store>/<branch name, / replaced by ->` and step 8 is skipped. Never stop the review for a missing ticket.
   **Ticket folder** = `<store>/<REF>` for round 1, `<store>/<REF>-v<N>` when the branch is round N. Create it if missing, and its in-repo symlink exactly per tackle:spec Phase 4 (ignore check first, never overwrite). In a worktree, the symlink goes in the worktree you are running in.
6. **Passes — every review run gets its own numbered file, never an overwrite.** Report files are `<folder>/review-MR<n>-<pass>.<lang>.md` (MR/PR target) or `<folder>/review-<branch>-<pass>.<lang>.md`, `<pass>` counting from `0`: the first review of that MR is pass 0, the next one pass 1, and so on. List what exists first:
   ```bash
   ls "<folder>"/review-MR<n>-*.*.md 2>/dev/null     # existing passes
   ```
   - **Legacy file** without a pass number (`review-MR<n>.<lang>.md`, from older tackle versions) and no `-0` yet → rename it to `review-MR<n>-0.<lang>.md` (each language), say so in one line. It is pass 0.
   - **Latest pass** = the highest number found. **Next pass** = latest + 1, or `0` when none exists.
   - The **first** `--lang` language is the *live* file of the pass, written during the run; the others are written in Phase 6.
7. **Which pass this run works on** — decide in this order (the checkpoint `<folder>/review-progress.md` records `pass=`):
   - `--verify` given → **verify run**: read `verify.md` (this skill's directory) and follow it from V1; an unfinished checkpoint with `kind=verify` and the same `new=` head resumes it. Steps 8–9 below still apply; Phases 2–6 are replaced by verify.md V2–V4.
   - `--post-from` given → **post-from run**: no review, no new pass. Resolve the file (pass number, `latest`, or path); it must exist and its title must name **this** MR/PR (otherwise stop and say which MR it belongs to). Read its findings — new format `### F<n> · SEVERITY — title`, or the legacy `### <n>. SEVERITY — title` with its `path:line` line and fix block. Then **re-anchor** each finding on the current head before Phase 7:
     - Its title names the current head → anchors unchanged.
     - Older head → for each finding, look for its cited code in the current head (`git show origin/<source>:<path>`, `grep -n` of the first "before" or cited line, same check budget as Phase 5). Found → anchor on the new line. Gone, or the "after" code is already there → **not posted**, listed as `fixed since <old short sha>` in the preview. Not found either way → goes into the summary comment, flagged `line moved — not anchored`.
     - Only findings of the file's **Findings** section are posted — never its "Unverified" section, never a finding already marked `posted` (a re-run of `--post-from` posts only what is left).
     - Then Phase 7 with all of them as **one** preview. The posted marks (`Status: … posted <url>`) are the only change ever written to an earlier pass file.
   - With `--post`, the **latest pass** is finished (its status line no longer says `⏳`, or its checkpoint has every unit at `- [r]` or later) **and** its title names the current head → **post-only run** on that pass: no review at all, no new file, go straight to Phase 7 with every verified finding not yet `posted`, as **one** preview. This is how an unattended review gets posted afterwards: run it without `--post`, come back, run the same command with `--post`.
   - The checkpoint exists, is unfinished, its `head=` is the current head sha, and no `--fresh` → **resume** the pass it records: skip every ticked line, continue. Say `Resuming review pass <pass> at <line>` in one line. The live file already holds the findings of the ticked units — do not review them again.
   - Otherwise → **new pass** (next pass number; `--fresh` also starts a new pass). When an earlier pass exists, this is a **re-review**: its findings are checked against the current head first (Phase 3), and — when the earlier pass names an older head — only the files changed since that head are reviewed again. Earlier pass files are never modified (the one exception: the `posted` marks of a `--post-from` run).
8. **Ticket context** (feeds spec-conformance): `<folder>/<REF>.md`, `comments.md`, `requirements.md` (numbered `R<n>` with scenarios — check the diff against them) and `implementation-guide.md` if present. Missing and the tracker is reachable → fetch read-only per tackle:spec Phase 2. Unreachable, or the ticket cannot be fetched → continue with the MR description, and say so in the report header. Never stop for it.
9. **Previous round:** a `review-*.md` in an earlier round folder → its findings are checked like a re-review's (Phase 3).

## Phase 2 — Inventory, brief, live report

```bash
git diff --numstat <range>          # per-file added/removed
git diff -U10 <range> | wc -c       # size for the context plan
```

Classify files: **review** (source, tests, config, migrations, templates) vs **skim** (lockfiles, generated code, snapshots, binaries, vendored code — check only that they are expected).

Write `<folder>/review-brief.md` (≤ 1 page, reused by every unit and every resume): ticket goal and acceptance criteria (or the `R<n>` list), MR title/description, project conventions found in the repo (CONTRIBUTING, conventions docs, lint configs, agent instruction files), the full file list with stats.

**Start the live report now** (first `--lang` language), so the file exists from the first minutes of the run:

~~~markdown
# Review — MR !<n> pass <pass> — `<source>` → `<target>` (<depth>)

<MR title> — head `<short sha>`, base `<short sha>`, <date>
Ticket: <REF> (<context used>) · Plan: <filled in Phase 3>
Status: ⏳ in progress — unit 0/<N> · 0 findings so far

## Findings
~~~

## Phase 3 — Context plan and units

Apply `context-budget.md`: measure `W`, estimate `E` for the review files, decide inline / delegate / checkpointed-inline, announce it.

**Always cut units**, inline too — they are the checkpoint grain and the posting batches. Group files by module and layer (controller + service + DTO together; a test with the code it tests; a frontend feature folder together), at most ~600 changed lines per unit, fewer when the context plan says so. A single file too large for one unit is split by hunks.

**Re-review** (Phase 1 step 7 or 9): the first unit is `previous findings` — one line per finding of the latest earlier pass (or of the previous round's last pass), each checked against the new head (cheap: the cited lines in `git show origin/<source>:<path>`, nothing else), recorded as `fixed` / `still open` / `changed`. Then units only for the files the author changed between the old head and the new one (`git diff --name-only <old-head> <new-head>`, with `<old-head>` from the earlier pass's title line, kept to the files of the MR range). Files unchanged since the old review are not reviewed again.

Write the checkpoint:

```markdown
# review MR!<n> progress
pass=<pass> head=<sha> base=<sha> range=<range> depth=<depth> lang=<codes> post=<off|inline|summary>
Plan: <context plan line>
- [ ] unit 1: <files> (<lines> lines)
- [ ] unit 2: …
- [ ] cross-cutting
- [ ] final report
```

A unit line goes `- [ ]` → `- [r]` once it is reviewed and verified (its findings are in the live report) → `- [x]` once its batch is posted with `--post=inline`, or straight to `- [x]` without it.

## Phase 4 — Review → verify → write, one unit at a time

For each unit, in order (inline), or one subagent per unit (read-only, so units may run in parallel; you verify and write as each one returns):

1. **Review** the unit against the checklist below. Self-contained worker brief:

   > Review this part of a change. Repo: `<abs repo>`. Range: `<range>`. Your files: `<list>`. Brief: `<abs folder>/review-brief.md`. Read the diff of your files with `git diff -U10 <range> -- <files>`; read more of a file only around a hunk (search, then ~40 lines). Check the list in `<abs path to this file>` Phase 4, within the check budget of its Phase 5. For each finding return: `SEVERITY | path:line | title | why (1–3 sentences) | fix (before/after snippet)`. Severity: CRITICAL / HIGH / MEDIUM / LOW / NIT. Also return one line per cross-file question you could not settle from your files. No praise, no restating the diff, nothing outside your files. At most 40 lines.

2. **Verify** the unit's findings right away (Phase 5).
3. **Append** each verified finding to the live report under `## Findings`, numbered in discovery order (`F1`, `F2`, … — the numbers never change afterwards):

   ~~~markdown
   ### F4 · HIGH — Backfill writes codes the enum does not know
   `src/main/resources/db/changelog/0042-backfill.sql:12` (+ `ReportService.java:147`)
   Status: verified · unit 2

   <why: 1–3 sentences>

   ```sql
   -- before
   …
   -- after
   …
   ```
   ~~~

   A finding the budget could not settle is appended with `Status: unverified — confirm with <command>`; a dropped one is not written. Cross-file questions go into the checkpoint as `- [ ] question: …` lines for the cross-cutting pass.
4. **Update the status line** of the live report (`Status: ⏳ in progress — unit 2/5 · 7 findings so far`), tick the unit `- [r]`, and tell the user in one line: `Unit 2/5 done — 3 findings (1 HIGH) written to <live file>`.
5. With `--post=inline`: **post this unit's batch now** (Phase 7), then tick `- [x]`. Without it, tick `- [x]`.

**Checklist** (each unit, in this order):
1. **Correctness** — logic errors, null/empty/edge cases, off-by-one, wrong comparisons, broken error handling, swallowed exceptions, resource leaks, concurrency.
2. **Spec conformance** — does it do what the ticket and acceptance criteria say; anything missing or extra; mismatch with the guide's §3 decisions if a guide exists.
3. **Security** — authorization on every new/changed endpoint (role and ownership, IDOR), input validation at trust boundaries, injection, secrets or tokens in code/logs.
4. **Data** — migrations (reversible, safe on existing rows), DTO ↔ entity ↔ API consistency, values the client must not be trusted with.
5. **Tests** — every behaviour change covered; tests that assert nothing; expectations changed without reason.
6. **Conventions** — the project's own rules from the brief, compile/lint warnings, dead code, copy-paste leftovers (wrong names, wrong constants).

## Phase 5 — Verify rules and the check budget

**Verify** every finding (all of them at `deep`, HIGH+ at `normal`, none at `quick`): re-read the cited lines in the head version (`git show origin/<source>:<path>`, ~20 lines around), confirm the defect is real and the fix fits the code. Wrong → drop it. Not provable → "Unverified". At `deep`, a fresh subagent re-checks each unit's findings so the check is not anchored on the first read.

**The check budget, per finding:**

| Depth | Allowed | Cap |
|---|---|---|
| `quick` | nothing beyond the review read | — |
| `normal` | reading code and history: `git show`, `git log -S`, `grep`, the repo's own docs and configs | **5 tool calls** |
| `deep` | the above, plus running something: a test, a build, a query against an **already running** local DB or container | **10 tool calls** |

- **Never build tooling to verify a finding** at `quick` or `normal`: no starting databases or containers, no scratch clusters, no throw-away scripts, no fighting a CLI wrapper or shell quoting. At `deep`, one attempt; a failed setup is not retried.
- **The same check failing twice → stop.** Record `Status: unverified — confirm with <exact command or query>` and move on. The user can run that line in seconds.
- Library or SQL semantics you are unsure of (does `jsonb_agg` accept `text`?) → the library's docs or an existing use in the repo, never an experiment, and `unverified` if neither settles it.

## Phase 6 — Cross-cutting pass, then the final report

1. **Cross-cutting** (you, from the live report, the open `question:` lines and the file list): settle the questions with targeted searches (same budget); look for what is **missing** across the change — API changed but caller not updated, new field not mapped in every layer, migration without entity change, no test for a new endpoint, translations missing in one locale. New findings are verified and appended like any other (with `--post=inline`, posted as one last batch). Tick `cross-cutting`.
2. **Deduplicate**: same root cause found in several units → keep the first id, list every location under it, and set the later ones to `Status: duplicate of F<n>` (an already-posted duplicate stays posted; say so).
3. `--build` / `deep`: compile and run the tests of the touched modules (log rule); a failure is a finding.
4. **Finalize** — rewrite the live report once into its final shape (ids unchanged), then write the other `--lang` files with the same content:

~~~markdown
# Review — MR !<n> pass <pass> — `<source>` → `<target>` (<depth>)

<MR title> — head `<short sha>`, base `<short sha>`, <date>
Ticket: <REF> (<context used>) · Plan: <context plan line>

## Summary
| # | Severity | Title | Location | Posted |
|---|---|---|---|---|

## Findings
### F<n> · <SEVERITY> — <title>
…

## Previous pass / previous round (only if one exists)
Pass <k-1> (`review-MR<n>-<k-1>.<lang>.md`, head `<sha>`) →
| Finding | Now |

## Unverified
- <claim> — confirm with: `<command>`

## Checked and fine
<one line per area that was reviewed and holds, so the reader knows it was looked at>

## Not covered
<skimmed files, things not run (build/tests/UI), anything out of scope>
~~~

Summary rows are ranked CRITICAL → NIT. Mirror the tone and layout of an earlier `review-*.md` in the ticket store if one exists.

5. Tick `final report`. Then in chat: the summary table, the file paths, and the snippet of each CRITICAL/HIGH finding. Delete `review-progress.md` and `review-brief.md` once everything is ticked. Without `--post`, remind the user nothing was posted and stop here.

## Phase 7 — Post to the MR/PR (`--post` only)

Skipped without `--post`, or when the target is a branch or ticket with no open MR/PR (say so).

1. **Language** — post the content of the **first** `--lang` language (default `en`); with `--post-from=<file>`, the language of that file.
2. **When:**
   - `--post=inline` (what `--post` means) — **one batch per unit**, posted as soon as that unit is verified (Phase 4 step 5), one more after the cross-cutting pass, and the **summary comment at the end** (title, summary table, findings that could not be anchored, "Not covered"). The first comments reach the MR within minutes, not at the end.
   - `--post=summary` — one comment with the whole final report, after Phase 6.
3. **What** — only verified findings (never "Unverified"), each with its severity, `path:line`, the why and the fix snippet. A finding whose line is **not part of the diff** cannot be anchored: it waits for the summary comment. A batch with no verified finding is skipped silently.
4. **Preview and confirm — every batch.** Show the user the exact comments of this batch (count, target MR/PR with its URL, each anchored `path:line` and its body) and ask for an explicit answer with your runtime's question primitive: **yes** (post this batch), **no** (skip this batch, keep reviewing), **later** (no more questions during the run — every remaining verified finding gets one preview at the end) or **stop posting** (finish the review file-only; a later `--post` run can still post it). The question blocks the run until answered, so ask it right after the unit, never in the middle of one. A yes covers that one batch only — never the next ones. A confirmation from an earlier run, an earlier MR or a subagent does not count. While the question is open, nothing is posted.
5. **Post** with the forge CLI of the target, as **comments only**:
   - **GitHub** — inline batch: one review with event `COMMENT` (never `APPROVE` / `REQUEST_CHANGES`): `gh api repos/<o>/<r>/pulls/<n>/reviews -X POST --input <json>` with `{"commit_id": "<head sha>", "event": "COMMENT", "body": "Review batch <k>/<N>", "comments": [{"path": "...", "line": <n>, "side": "RIGHT", "body": "..."}]}`. Summary: `gh pr comment <n> --body-file <file>`.
   - **GitLab** — inline: one discussion per finding, `POST projects/<id>/merge_requests/<iid>/discussions` with `body` and `position` = `{position_type: "text", base_sha, start_sha, head_sha, old_path, new_path, new_line}`. Summary: `POST …/notes` with `{body}`. Build each body with `jq -n --rawfile body <file> …` (never by hand — quotes and newlines break it) and send it **with the JSON content type**, or GitLab answers `The provided content-type '' is not supported`:
     ```bash
     glab api "projects/<id>/merge_requests/<iid>/discussions" -X POST -H "Content-Type: application/json" --input <json>
     ```
     Read the answer as text first and only then try `jq` on it: an error is plain text, not JSON. **Success = the answer has an `id`** (`.notes[0].id` for a discussion, `.id` for a note) — GitLab notes carry no `web_url`, so build the link as `<MR web_url>#note_<note id>`; never treat a missing `web_url` as a failure, or a re-run posts everything twice. Run `glab` from inside the repo (or pass `--hostname`): outside it, glab talks to its default host and gets `401`.
   - **Other forges** — `summary` through their CLI/API comment call if one exists; otherwise tell the user it is not supported and keep the file.
6. **Right before sending**, re-read the MR's `diff_refs` / head sha (GET). Use those shas — never ones you remembered from Phase 1 — for the positions. Head moved since the review → stop posting, say so, and re-anchor first exactly like a `--post-from` run on an older head (Phase 1 step 7): unchanged files keep their anchors, a finding the new commits fixed is dropped from the batch, and the user sees the new preview.
7. **If your runtime will not let you run the post commands** (a permission or classifier block): write one script that does the whole batch — reads the head and `diff_refs`, stops if the head moved, sends each comment with the content type, skips what its own `posted.txt` log already lists, prints one `ok <url>` / `FAIL <reason>` line per comment — then ask the user to run it themselves (`! bash <script>`). Never loop retrying a blocked call. Copy the `ok` URLs into the report's `posted` marks afterwards.
8. **Record** each posted comment in the live report (`Status: verified · posted <url>`), then tick the unit `- [x]`. **Never post a finding whose status already says `posted`** — that is what keeps a resumed or `--fresh` run from posting twice. A failed inline anchor falls back into the summary comment; never retry in a loop.
9. **Report** — the URL of each posted comment or review and anything that failed. Never edit or delete comments afterwards unless the user asks.
