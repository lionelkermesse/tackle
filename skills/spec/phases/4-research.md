<!-- tackle:spec phase file — read it only when running Phase 5 / 5.5. The router (`SKILL.md`) holds the parameters, hard rules, checkpoint, context plan and anti-patterns. Paths here are relative to the skill directory (the folder holding `SKILL.md`, one level above this file); a bare `references/…` means `../../references/…`. -->

## Phase 5 — Deep analysis → research files

Everything this phase learns goes **into files** under `<ticket-folder>`; Phase 6 is written from those files only. A research result that exists only in your context is lost at the next compaction, and the guide then falls back to prose — the #1 failure mode.

### Units

Write the unit lines into `spec-progress.md` (router §3) before starting. Each one is a fresh worker when the context plan says *delegate*, otherwise inline. **Order:** `requirements` first; then `backend`, `frontend`, `tests+reuse` (these three may run in parallel); then `conflicts` and `repro`, which read the others.

| Unit | Reads | Writes | Gate (tick only when it holds) |
|---|---|---|---|
| requirements | `<KEY>.md`, `comments.md`, `related-tickets.md`, every file under `attachments/` (attachment pass below), living specs (spec flag) | `requirements.md`, the `digest` cells of `attachments.md` | ≥ 1 requirement; each has `Source:` and at least one `Scenario:`; every attachment row has a digest or `⚠️ not parsed` |
| backend | `context.md`, `requirements.md`, the code | `research/backend.md` | every edit site has `path:line` + a verbatim fenced excerpt + `Covers:` |
| frontend | same | `research/frontend.md` | same — or the one line `N/A — no frontend` |
| tests+reuse | `context.md`, `requirements.md`, the code, the template guide, the previous round's folder | `research/tests.md`, `research/reuse.md` | `tests.md` quotes one sibling test of each kind (unit, integration) in full |
| conflicts | `requirements.md`, `research/*.md` so far, `db.md` | `research/conflicts.md` | every item has evidence and a recommended default |
| delta *(ticket delta only, router §7)* | `ticket-delta.md`, `requirements.md`, `context.md`, the code, the research files (by heading) | `requirements.md` and `ticket-delta.md` updated in place; new `S<n>` sites appended to `research/*.md`; `questions.md` updated | every id has a verdict; every `changed`/`new` requirement has its sites (or `no code change — <reason>`) |
| repro *(rework mode)* | `<KEY>.md`, `comments.md`, `requirements.md`, `research/backend.md`, `db.md` | `research/repro.md` | carries one `Steps source:` line (three sources below) |

**Worker brief** (self-contained — a worker knows nothing else):

> You run one research unit of a ticket analysis. Ticket folder: `<abs folder>`. Unit: `<unit>`. Instructions: the *Units* table and the section for this unit in `<abs path to this file>`, §4 of `<abs path to context-budget.md>`, and — for `requirements` — Appendix A.2.1 of `<abs path to appendix-api.md>`. Read only the files that table lists for your unit. Write `<output file(s)>`, nothing else — never edit source files, never touch git. When the gate holds, tick your line in `<abs folder>/spec-progress.md` (the `delta` unit never ticks — see its section). Return at most 5 lines: file written, item count, blockers.

A unit whose worker died with its line unticked is re-spawned on the same unit; its output file is rewritten from scratch. Two spawns in a row with no tick → `— BLOCKED: no progress`, and the guide marks the matching sections `⚠️ incomplete research`.

### `requirements.md` — what the ticket asks for, numbered

One block per verifiable behaviour, built from the ticket body, the acceptance criteria, the comments (a later comment that redefines scope wins — say so), the documents and screenshots under `attachments/`, the related tickets and, with a spec flag, the living specs. Write it in the `--lang` language; `GIVEN`/`WHEN`/`THEN` stay in English.

```markdown
### R1 — Auditor receives the yearly report
Source: <KEY>.md "Acceptance criteria" #2; attachments/jira/8f2_recipients.pdf p.3
Status: clear            (or: open → Q2 — the ticket and the PDF disagree)
Scenario: GIVEN a fund in status SUBMITTED WHEN the report is sent THEN the AUDITOR role is among the recipients
Scenario: GIVEN … WHEN … THEN …
```

- Rework mode: the rejected behaviour is its own requirement (`R1 — <defect> no longer happens`), with the QA comment as `Source:`.
- Nothing is invented: a behaviour the ticket only implies is `Status: open → Q<n>` with the inference spelled out.
- Non-functional demands (performance, audit trail, permissions, i18n) are requirements too.
- Every later file cites requirements by id (`Covers: R1, R3`); the audit checks the coverage (Phase 6.5 check 11).

**The `delta` unit** (ticket delta, router §7; checkpoint line `P5 delta (<date>) → requirements.md, research/*.md`, inserted after the last ticked `P5` line): read `ticket-delta.md` and `requirements.md`, read any new attachment (attachment pass below), then edit `requirements.md` in place — reword a changed requirement under its existing id, append new ones after the last id, set a dropped one to `Status: dropped — <reason>` (never delete it). Record each id's verdict (`unchanged` / `changed` / `new` / `dropped`) in `ticket-delta.md`. A comment that only acknowledges, chats or restates changes nothing. For each `changed`/`new` requirement, trace and quote its edit sites exactly like the code units, appending them as the next `S<n>` (never renumber); a site the change makes obsolete gets `~~superseded by S<m>~~` in its heading. Finally update `questions.md` (Phase 5.5 update mode). Return the verdict list in at most 5 lines. **The delta worker does not tick its line** — the router ticks it after unticking the affected parts (router §7 step 5). A re-run of an interrupted delta keeps the verdicts and the `S<n>` sites already written and does only what is missing.

### Research files — the format every code unit follows

Per edit site:

````markdown
#### S3 — Recipient list built without the auditor role
Site: app-service/src/main/java/com/example/report/RecipientResolver.java:88
Covers: R1
Change: add AUDITOR to the role filter (one line)
```java
<verbatim lines 82–96, re-read from disk this run>
```
Callers: ReportSender.java:41, ReminderJob.java:57 (both go through resolve())
````

`research/tests.md` holds the test setup (framework, layout, naming, fixtures, the exact commands) and the **full text** of one sibling test per kind, so §7 can mirror its imports and idiom. `research/reuse.md` holds the patterns to lean on, the template's tone notes and, on a round ≥ 2, what the previous round planned and delivered.

### What the code units trace

1. **Backend / domain trace** — trace from the entry points (HTTP controllers, RPC listeners, message handlers, CLI commands — whichever the project uses) down through services, repositories, domain entities, and security guards, for the entities/screens the ticket touches. Return file paths + line numbers + relationships.
2. **Frontend trace** — only if the project has a frontend. Identify the right SPA/app, the affected routes, the React/Vue/Svelte components, the API client functions, and any role-gated UI branches. If the project has no frontend, skip this pass.
3. **Reuse + tone scan** — look for existing patterns to lean on (email templates, notification triggers, similar past tickets, shared utilities) AND read the most recent `implementation-guide.md` under `<ticket-store>/*/` (or the legacy `$HOME/Documents/tackle/*/`) cover-to-cover to absorb its tone, depth, and section conventions. **On a round ≥ 2, additionally read the previous round's folder for this very ticket** (`<KEY>` / `<KEY>-v<N-1>`) — its guide shows exactly what was planned and delivered last time, which is prime material for the §2 reproduction and for explaining what changed between rounds.

**Conflict & clarification scan → `research/conflicts.md` (feeds §3 via `questions.md`).** As you synthesise the passes, actively reconcile the **ticket** against the **code** and note every gap — do not silently "fix" the ticket's intent for it. Capture, with file:line evidence: (a) **ticket-vs-code conflicts** — the ticket asserts behaviour the code contradicts (e.g. "we read it live" when the code already stores it); (b) **missing / ambiguous acceptance criteria** — unstated roles, edge cases, recipients, deadlines, or *which* of two similarly-named screens is meant; (c) **decisions needing product/compliance sign-off** — data migrations / backfills, removing a field other teams may consume, anything touching money- or regulator-facing records; (d) **upstream dependencies** — work another team must land or confirm first; (e) **spec-engine conflicts** *(only when Phase 1 step 9 succeeded)* — the ticket contradicts an OpenSpec living spec, or a planned step would break a Spec Kit constitution principle (cite `constitution.md` + the principle). Also surface the project's own test setup here (framework, where tests live, fixture style) so §6 can mirror it. Each finding is written as `C<n> — <one line> · Evidence: <file:line / ticket quote> · Recommended default: <…> · Impact: <which R / which section>` and becomes a question in Phase 5.5 — and a real conflict may mean the rest of the guide is smaller or different than the ticket's literal wording suggests, so resolve it *before* writing §4+.

**Reproduction pass → `research/repro.md` (rework mode only).** If the ticket mode is `rework`, additionally reconstruct **how to reproduce the reported defect** — this feeds Phase 6 §2. From the comments/body/QA screenshots, pull: the exact route/action/role/data that triggers the failure, the **observed wrong behaviour**, and the **expected** behaviour. Trace the current code path (file:line) that produces the wrong result so §4/§5 edits and the reproduction line up. If manual reproduction needs specific DB rows that the live/local system won't already have, note it here so Phase 7 seed can be scheduled **before** the reproduction step (see Phase 7 timing). If the defect genuinely can't be reproduced from the available info, say so and make "how do we reproduce this?" the first §3 open question.

**Reproduction steps are never guessed — they come from exactly one of these sources, checked in order:**

1. **Tester/BA steps in the ticket.** If the ticket body, a QA comment, or an attached test report gives explicit numbered reproduction steps, use them **verbatim** and cite the source (`per QA comment 2026-07-12` / `per attachments/<tracker>/qa_report.pdf`). Do not "improve" or reorder them.
2. **You reproduced it yourself.** Otherwise, before writing any step, **actually execute the reproduction** with whatever the environment allows — run the app/stack, drive the UI (browser tooling if available), curl the endpoint with a real token, or run the failing test — and **observe the wrong behaviour first-hand**. Only steps you have watched fail go in §2, each backed by what you observed (response body, screenshot, log line).
3. **Neither is possible.** No explicit tester/BA steps AND you cannot execute (no runnable env, missing creds, seed data unavailable this run): say so plainly, mark the §2 steps **`⚠️ UNVERIFIED — reconstructed from code reading, not executed`**, and make "confirm these reproduction steps with QA/BA" the first §3 open question.

Reading the code and inferring "this is probably how it fails" is **not** reproduction — code-derived steps presented without the `UNVERIFIED` marker are a defect. Record which source applied as the `Steps source:` line of `research/repro.md`, with the evidence (response body, screenshot path under the ticket folder, log line); Phase 6 §2 copies it as its provenance line.

**Attachment pass — actually read everything you downloaded (part of the `requirements` unit).** Before the code units, go through **every file** under `<ticket-folder>/attachments/` — **recurse into both `<tracker>/` and `figma/`**. An attachment that was downloaded but never opened contributed nothing.

- **Images** — open each one with whatever image-viewing primitive your runtime offers (Claude Code's `Read`, Cursor's image preview, etc.) so you actually *see* them. Tracker uploads are usually annotated screenshots / error states; Figma renders are usually the target-UI mockup. If your runtime **cannot** render images, say so and fall back to the `attachments.md` captions + any alt text — don't pretend to have seen them.
- **Documents** (`.pdf`, `.docx`, `.xlsx`, `.csv`, `.txt`, …) — extract and read their text per **Appendix A.2.1**. These carry the detail the ticket body only gestures at: the recipient matrix, the field mapping, the regulator's template, the acceptance grid. Treat a document's content with the **same weight as the ticket description** — and when it contradicts the ticket, that's a §3 open question, not something you silently reconcile.

Update each attachment's `digest` cell in `attachments.md` with what you saw or read, and turn what it demands into requirements. Phase 6 uses those digests to ground the Mental model (§1), the §2 reproduction, and the step-by-step edits. When a screenshot, a Figma mockup, or a document drives a decision, **say so explicitly and cite it** (`per attachments/<tracker>/8f2_recipients.pdf, p.3`) exactly as you'd cite `file.ext:line`. If a document couldn't be parsed, state that in the guide rather than writing around the gap.

**Capture the actual code, not just coordinates.** Returning `File.java:64` is not enough — §5–§7 need the *text* of the lines that change. For every edit site the ticket will touch, the research pass (or you, directly) must **read and quote the surrounding source lines verbatim** so Phase 6 can paste them into a real before/after fenced block. A research file that holds only paths + line numbers fails its gate: it must also hold the code excerpt at each site (a few lines of context each side) and, for tests, the excerpt of an existing sibling test to mirror its imports/fixtures/idiom. If you reach Phase 6 without the actual source text in the research files, you will be forced to write prose bullets — which are rejected (see the Code-block mandate). Go read the files first.

When delegating, you (the orchestrator) do not read the code or the research files yourself — wait for the replies, check the ticks, move on. Inline, write each research file as soon as its unit is done and drop the detail from your working memory: the file holds it now.

---

## Phase 5.5 — Questions → `questions.md`

Built from `research/conflicts.md`, the `Status: open` requirements and (rework mode) an unverifiable reproduction. One block per question, most blocking first, in the `--lang` language:

```markdown
### Q1 — Does the auditor also get the reminder e-mail?
Why it matters: R1 says "the report"; ReminderJob.java:57 sends a second mail with the same recipients.
Recommended default: yes — same recipient list (smallest change, matches the PDF)
Affects: R1, §5 step 3, §7 test 2
Answer:
```

- **Update mode** (ticket delta, `delta` unit): add questions raised by the new comments; a comment that answers a question fills its `Answer:` (quote it, `per comment by <author> <date>`).
- **Re-run of the phase:** keep every `Answer:` the user already filled in; add new questions after the existing ones, never renumber.
- **`--clarify`:** ask the user the first 5 unanswered questions with your runtime's question primitive (default offered as the first, recommended option) and write the answers into `Answer:`. Without the flag, ask nothing.
- **Answers win.** Phase 6 uses `Answer:` when it is filled, otherwise the recommended default, and §3 lists each question with what was used (`answered 2026-11-26: yes` / `default used — confirm`).
- The user may also fill `Answer:` lines by hand and re-run `/tackle:spec <KEY>`: the changed `questions` hash rewrites only the guide parts named in the `Affects:` of the changed answers, plus the overview and closing parts (router §5) — the research is not redone.
- No question at all → write `questions.md` with the one line `No open questions — ticket is unambiguous and matches the code.`

Compute the `questions` hash (`grep '^Answer:' questions.md | sha256sum | cut -c1-16`), record it, and tick `P5.5`.
