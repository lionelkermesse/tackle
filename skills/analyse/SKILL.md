---
name: analyse
description: Audit how complete and how correct a ticket's implementation is against its specification — runs the test pyramid, walks the app, reconstructs the ticket timeline, estimates remaining hours and lists PO/BA questions, writing analysis-report.md. Context-window aware (inline or subagents). Read-only on source and git history.
argument-hint: "<TICKET-REF e.g. PROJ-1234> [--ticket-dir=<path>] [--lang=<code>] [--base-branch=<branch>] [--levels=unit,it,ui] [--spec[=openspec|speckit]] [--context=<tokens>]"
---

# /tackle:analyse — Implementation audit for a ticket

You have been invoked with: **`$ARGUMENTS`** (alias: `/tackle:spec <REF> analyse` hands off here).

Something was (supposedly) built. The job is to determine **how complete and how correct it is against the specification** — not to guide new work. Deliverable: `<ticket-folder>/analysis-report.md`. No branch is created, nothing is edited or committed.

**Sibling files** (paths relative to this skill's directory — your runtime tells you where that is):
- `../spec/SKILL.md` — owns discovery, ticket-tracker and Figma fetch, rounds, symlink, DB inspection, attachment reading and markdown rules. It is a router: each phase lives in `../spec/phases/` (its phase table says which file) and Appendix A in `../spec/appendix-api.md`. This skill points at its phases; read **only** the file of the phase named.
- `../../references/worktree.md` — auditing a branch that is not checked out (Phase 3).
- `../../references/context-budget.md` — the inline-or-delegate decision. **Read it in full before Phase 5.**

**If that file cannot be read:** window `W` = `--context`, else what the runtime states, else `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, else **128000 — never assume more**. Inline only when the whole job fits in 60% of `W`.

AI-agnostic: *subagent* means whatever your runtime offers (Claude Code `Agent`, Codex sub-tasks, …); *browser tooling* means whatever drives a real browser (chrome-devtools or Playwright MCP, …), loaded per its own instructions. Without them, the matching fallbacks below apply.

---

## Parameters

Same parsing as tackle:spec (strip flags first, then the positional ref). Every parameter is optional except the ref.

| Parameter | Flag | Default |
|---|---|---|
| Ticket | positional | **required** |
| Ticket store | `--ticket-dir=` | per tackle:spec (flag → `$TICKET_DIR` → one prompt) |
| Tracker | `--tracker=` | detected per `references/trackers.md` §1 (as tackle:spec) |
| Language | `--lang=` | `en` — the whole report, per tackle:spec's language rules |
| Base branch | `--base-branch=` | tackle:spec Phase 1 step 6 detection |
| Test levels | `--levels=` | `unit,it,ui` — a level left out is reported `NOT RUN — excluded by --levels` |
| Spec engine | `--spec…` | off. When on, nothing is written into the engine: an `openspec/specs/` requirement backing a spec item is cited (`per openspec/specs/<capability>/spec.md — Requirement: …`); an earlier `speckit/` or repo `specs/*/` folder adds its `spec.md` acceptance scenarios as spec items and its unticked `tasks.md` items as ⚠️ coverage items. A ticket-vs-living-spec contradiction is a PO/BA question. |
| Window | `--context=` | measured per `context-budget.md` §1 |

## Hard rules

1. **Zero source edits, zero git mutations** beyond the checkout in Phase 3. No `checkout -b`, no commit, no push, no stash.
2. **Tracker and forge are read-only** — HTTP GET only, never a comment or status change.
3. **You may run** the project's existing test suites, start its local stack (tackle:spec Phase 4.5 — containers yes, deleting volumes/data no) and drive the app. Build output and test reports are acceptable side effects.
4. **Never scaffold test infrastructure into the repo.** A throwaway UI script, if genuinely useful, lives in a temp dir and dies there.
5. **Run, don't guess.** A spec item is ✅ only with **execution evidence from this run** (test output, screenshot, network capture). Code reading alone caps it at `⚠️ (unverified)`. A test level that did not run is `NOT RUN — <reason>`, never a remembered or invented result.
6. **Every hour claimed traces to a named ❌/⚠️ item** and its concrete gap.
7. **Permission checks: fail fast, never fight them.** Before any discovery, run the preflight of `../../references/permissions.md` §1 (relative to this skill's directory): one write probe and the forge's or tracker's check call. An action refused or not run by the agent's permission system is retried once at most, never routed around with another tool, and ends the run cleanly (§2).

---

## Phase 1 — Discover the project

Follow **tackle:spec Phase 1** steps 1–8 (input check, repo, stack, context references, build/test commands, base branch, commit convention, credentials). Step 9 only with `--spec`. Skip step 10 (commit guard — this run commits nothing). Write down the **exact** unit, integration and UI test commands found; they drive Phase 6.

## Phase 2 — Fetch the ticket

Follow **tackle:spec Phase 2** (always refresh the cache, round detection, related-ticket sweep, attachments). Mode is fixed to `analyse` — skip mode inference. Additionally fetch the **status history**:

with the **status history** call of the tracker's adapter in `../../references/trackers.md` §3 (same credentials and id handling as tackle:spec Phase 2; a 404/empty answer, or a `local` ticket with no history, is a `⚠️`, not an abort) and persist it as `<ticket-folder>/status-history.md` — one chronological line per status change: date · from → to · who · time spent in the previous status.

## Phase 3 — Check out what is audited

Never switch the branch of the user's directory and never stash, discard or commit their changes.

1. `git fetch`. The audited branch is **the ticket branch** (newest round, `<REF>` / `<REF>-v<N>`), local or `origin/<branch>`. No ticket branch anywhere → the work was presumably merged: audit `origin/<base-branch>`.
2. The user's directory is already on that branch with a clean tree → audit there. Otherwise (another branch checked out, or uncommitted changes) → audit in a **worktree** per `../../references/worktree.md` (an existing worktree of that branch is reused; for a merged ticket, a detached worktree on `origin/<base-branch>`). Every test run, build and app start of Phases 4–6 happens there.
3. Record `<branch>@<short-sha>` (and the worktree path, if any) — the report cites them.

## Phase 4 — Folder, symlink, database

Symlink per **tackle:spec Phase 4**. Database up and inspected per **tackle:spec Phase 4.5** — the test runs and the live walk need it. No DB reachable → say so; every DB-dependent verdict is capped at `⚠️`.

## Phase 5 — Specification, timeline, context plan

You do these two yourself (they need the whole picture):

1. **Specification extraction.** When the ticket folder already holds a `requirements.md` from tackle:spec, start from its `R<n>` list (keep the ids, add what changed since — comments newer than the file, new attachments). Otherwise, from the ticket body, acceptance criteria, attachments (read them per tackle:spec Phase 5 "Attachment pass" and Appendix A.2.1), related tickets and, with `--spec`, the living specs, distil a numbered list of **verifiable spec items** — each one a concrete behaviour that can be checked ("role X sees column Y", "status moves to Z when the feed delivers"). Ambiguous or untestable lines become PO/BA open questions, not silently dropped items. A comment that redefined the scope supersedes the body: judge against the **latest** agreed spec, and flag the item.
2. **Timeline reconstruction.** Merge `status-history.md` with the full comment thread into one chronological narrative: every status transition, every QA/PO/dev exchange, and what each one implied about scope or acceptance.

Too much ticket material to read inline (huge attachments)? Hand the documents to a subagent that returns a digest per document into `<folder>/attachments-digest.md`, and read the digest.

**Checkpoint** = `<folder>/analysis-progress.md`: the numbered spec items, then one `- [ ]` line per work unit of Phase 6. **Evidence store** = `<folder>/analysis-evidence.md`: every unit appends its results there, so nothing lives only in a context that can die. Existing checkpoint → resume at the first `- [ ]`.

**Context plan** per `context-budget.md`, with these unit costs: coverage tracing ≈ 6k per spec item; one test level ≈ 8k (log-filtered); one live UI scenario ≈ 15k (screenshots are expensive). Announce the plan.

## Phase 6 — Gather evidence (inline or one subagent per unit)

Units, in this order. Each worker brief is self-contained: repo path, `<branch>@<sha>`, the spec items it covers (number + text), the exact commands, the rules of Hard rule 5, and "append your result to `<abs path>/analysis-evidence.md` under `## <unit>` and return at most 6 lines".

1. **Coverage tracing** — batches of spec items. For each item: the implementing code (`path:line` + an excerpt of ≤ 6 lines) or the established absence; for a partial implementation the exact gap ("endpoint exists, role guard missing at `Controller.java:88`"); the **estimate inputs** (files to touch, tests to add, unknowns). Verdict from code alone: `⚠️ (unverified)` or `❌`.
2. **Unit tests**, then **integration tests** — one unit each. The project's own command from Phase 1; log rule from `context-budget.md` §4; record the command, the summary line (passed / failed / skipped), failing test names, and which spec items each relevant test exercises.
3. **UI** — the repo's Playwright/Cypress suite if it has one. Otherwise **walk the spec items live** with browser tooling: batches of scenarios per worker, each scenario = steps taken, observed vs expected, screenshot saved under `<folder>/attachments/analysis/`, key network calls. No browser tooling → `NOT RUN — no browser tooling in this runtime`.
4. **Seeds** — if exercising an item live needs rows the system does not have, write the seed pair per **tackle:spec Phase 7**, run it **before** the affected scenarios, and cite it in the report's Test evidence.

A suite that **cannot** run (env broken, DB down, no creds) is `NOT RUN — <reason>`, and every item that depended on it stays capped at `⚠️ partial (unverified)`.

Tick each unit in the checkpoint as its evidence lands. Then set each spec item's final verdict: ✅ only when evidence from items 2–3 confirms it.

## Phase 7 — Write `analysis-report.md`

Built from `analysis-evidence.md`, in the resolved `--lang`, citing `file.ext:line`, a test-run excerpt or a screenshot/network capture for every claim. Markdown rules of tackle:spec Phase 6 apply (`**` end-of-line trap, embedded images with paths relative to the ticket folder).

1. **Verdict & scorecard** — up front, one line: **`READY`** / **`NOT READY — ~<total>h remaining`**, then a scorecard table `Spec item | Status (✅/⚠️/❌) | Evidence | Est. remaining`. The reader gets the answer in ten seconds; everything below is justification.
2. **Ticket & specification** — the ticket goal in one paragraph, then the numbered verifiable spec items, flagging any item whose definition changed mid-thread ("per QA comment 2026-07-12, scope narrowed to role X").
3. **Timeline — statuses & exchanges** — chronological table `Date | Status / event | Who | What it meant for scope`. Close with time-in-status observations if telling (e.g. "3 weeks in `In Review` across two bounces").
4. **Coverage matrix (what's ready / partial / missing)** — one subsection per spec item: status, the implementing code (`path/File.ext:line` + short excerpt) or the absence, and the exact gap for ⚠️/❌ items.
5. **Test evidence** — one block per level, each with the exact command run and the captured result summary:
   - **Unit** — command, pass/fail counts, failing test names if any.
   - **Integration** — same.
   - **UI** — suite results, or the live walk: per scenario, steps taken, screenshot reference, key network calls observed, screenshots embedded with relative paths.
   - Any level `NOT RUN` states the reason and which verdicts it caps at `⚠️ (unverified)`.
6. **Remaining work & estimates** — numbered list of every ❌/⚠️ item: what's left concretely (files, tests, unknowns), estimate in **hours at 0.5h granularity** with a one-line justification each, then a total split **dev vs test/verification**. Add a ±risk note where an open question could swing the number.
7. **Open questions & clarifications for the PO / BA** — numbered, each with the question, *why it matters*, and a **recommended default**. Source from spec ambiguities, mid-thread contradictions, and anything the tests surfaced that the ticket never specified. "No open questions" is written explicitly if true.
8. **If work resumes** — one short paragraph: `<branch>@<short-sha>` audited, and the suggested next step (`/tackle:rework <REF>` for a fix guide covering the gaps, or ship as-is).

## Phase 7.5 — Self-audit gate (mandatory)

1. Every spec item in the scorecard appears in the coverage matrix and vice versa — same numbering, no orphans.
2. Every ✅ has execution evidence from this run. A ✅ backed only by code reading → downgrade to `⚠️ (unverified)` and say why.
3. Every test level is a real captured run or an explicit `NOT RUN — <reason>`.
4. Every ❌/⚠️ item has an estimate line, and the estimates sum to the total in the verdict.
5. The verdict agrees with the matrix — `READY` with any ❌, or a total that contradicts §6, is a defect.
6. tackle:spec Phase 6.5 checks 6–10 (images embedded, documents read, related tickets swept, `--lang` respected, markdown `**` hygiene), applied to this report.

State in one line that the gate passed. If it did not, you are not finished. Then delete `analysis-progress.md` (keep `analysis-evidence.md` beside the report as the raw evidence).

## Phase 8 — Summary (chat)

- Verdict line, spec items ✅/⚠️/❌ counts, test levels run vs `NOT RUN`.
- Audited `<branch>@<sha>` (no branch was created), context plan used.
- Count of PO/BA open questions; seeds written, if any.
- Pointer: *"Open `<folder>/analysis-report.md` — §1 has the verdict."*
- Nothing was edited, committed or posted.
