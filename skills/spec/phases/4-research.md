<!-- tackle:spec phase file — read it only when running Phase 6. The router (`SKILL.md`) holds the parameters, hard rules, checkpoint, context plan and anti-patterns. Paths here are relative to the skill directory (the folder holding `SKILL.md`, one level above this file); a bare `references/…` means `../../references/…`. -->

## ⛔ CODE-BLOCK MANDATE — read this twice (the #1 failure mode)

The most common way this command fails is a guide that **describes** edits in prose bullets instead of **showing** them as code. A guide that says *"Add `Integer totalScore` to `Report.java`"* is **WRONG and REJECTED**. That is a description, not an edit. The implementer is a novice — they cannot turn your prose into code. **You must show the code.**

**The rule — non-negotiable, applies to §5, §6, and §7:**

> **Every implementation step that changes code MUST contain at least one fenced code block (` ```java `, ` ```tsx `, ` ```sql `, etc.). A step that changes code and has no fenced code block is a defect — do not emit it.**

What "show the code" means concretely:

- **§5 / §6 (backend / frontend edits):** every numbered step ends with a **fenced before/after diff** of the *actual* file, with the real `path/to/File.ext:line` above it (line re-read from disk in Phase 5). New files: show the **entire new file body** in a fenced block, not a bullet list of "implement a method that…".
- **§7 (tests):** every test is a **complete, copy-pasteable fenced code block** in the project's real framework — imports, fixture setup, the `@Test`/`it(...)`/`def test_…`, arrange-act-assert body, concrete assertions. **`Case 1: … → Score = 0` prose is FORBIDDEN.** That is the single most common defect; if you catch yourself writing a bulleted list of "cases", stop and write the actual test method instead.

**Forbidden vs required — internalise this contrast:**

❌ **FORBIDDEN (prose bullets, no code — this is what a weak model emits and it is a reject):**
```
### Step 1: Update Domain Entities
What:
*   Add `Integer totalScore` to `Report.java`.
*   Add `String flag` to `Delegate.java`.
```

✅ **REQUIRED (real file, real line, real before/after fenced diff):**
~~~
### Step 1: Add the score field to Report

**Why:** the transition guard in §Step 3 reads `report.getTotalScore()`; the column must exist and persist, so it needs the JPA mapping the sibling `version` field already uses.

**What —** `app-service/src/main/java/com/example/app/domain/Report.java:64`

Before:
```java
@Column(name = "status", nullable = false)
private ReportStatus status;
```
After:
```java
@Column(name = "status", nullable = false)
private ReportStatus status;

@Column(name = "total_score")
private Integer totalScore;
```
~~~

**Self-check before you finish Phase 6 (mandatory gate — see Phase 6.5).** If any §5/§6 step lacks a fenced block, or any §7 test is prose, the guide is not done — rewrite it. Reading the actual file contents in Phase 5 is what makes real snippets possible; if you skipped that, you cannot write §5–§7 correctly. Go back.

**Weak-model note.** This command is run by many agents, some small and easily distracted by the surrounding prose. Treat the fenced-code requirement as the highest-priority instruction in this whole file — above section counts, above tone, above everything except the "never edit source" safety rule. When in doubt, show more code.

---

## Phase 6 — Write the implementation guide

**Target path:** `<tackle-folder>/implementation-guide.md`
(default real path: `<ticket-store>/<folder-name>/implementation-guide.md`, the store being `$TICKET_DIR`, else `$HOME/Documents/tickets` (or the legacy `$HOME/Documents/clickUp` when it exists and `$HOME/Documents/tickets` does not) — `<folder-name>` = `<KEY>` or `<KEY>-v<N>` per the round; visible inside the repo via the symlink at `<repo>/<anchor>/tackle/<folder-name>/implementation-guide.md`)

**Written in parts, from files.** The guide is never produced in one go. Each part below is a file in `<ticket-folder>/guide-parts/`, written from the files it lists — **not from what you remember of Phase 5**. Write its line into `spec-progress.md`, write the part, check it, tick it. A part left unticked (interrupt, dead worker) is rewritten from scratch on the next run; ticked parts are never touched again unless the invalidation table says so.

| Part file | Sections | Reads |
|---|---|---|
| `01-04-overview.md` | header, §1, §2, §3, §4 | `context.md`, `requirements.md`, `questions.md`, `attachments.md`, `related-tickets.md`, `db.md`, `research/repro.md`, and of the other research files only their index: `grep -hE '^#### \|^(Site\|Covers\|Change):' research/*.md` |
| `05-backend-01.md`, `-02`, … | §5, a batch of sites | its sites in `research/backend.md` (read by heading, offset/limit), `requirements.md`, `questions.md`, the build command of `context.md` |
| `06-frontend-01.md`, … | §6, a batch of sites | same with `research/frontend.md` — no part when it says `N/A` |
| `07-tests-01.md`, `-02`, … | §7 | `research/tests.md`, `requirements.md`, `research/repro.md`, the step headings + `Covers:` lines of the 05/06 parts (`grep -nE '^### \|^Covers:'`) |
| `08-11-closing.md` | §8, §9, §10, §11, footer | `db.md`, `requirements.md`, `questions.md`, `research/repro.md`, `context.md`, the §4 list and the step headings of parts 05–07 |

- **Batches.** At most 6 sites per §5/§6 part, fewer when the context plan says so. The first part of a section carries the `## 5.` heading; a later batch continues the step numbering — read the last `### Step` heading of the previous part with `grep`. Record the site range on the checkpoint line (`P6 §5 batch 02 (S7–S12) → guide-parts/05-backend-02.md`); on a resume that range is the batch — never re-cut ticked work. The last batch ends with the section's build/sanity command.
- **Re-read before quoting.** For each site, `grep -n` the excerpt's first lines in the source right before writing the step: the line may have moved since Phase 5. Moved → use the new line; gone → say so in the step and add it to §11.
- **`Covers:` on every step and every test** — the requirement ids it serves (`Covers: R1, R3`), on its own line right after `Why:`. A step that serves no requirement is either support work (`Covers: — supports Step 4`) or does not belong in the guide.
- **Answers before defaults.** Wherever a question of `questions.md` affects a step, follow its `Answer:` when filled, otherwise its recommended default, and say which in the step (`per Q1 — default, confirm with the PO`).
- **Assemble** once every part is ticked — names sort in guide order:
  ```bash
  cd "<ticket-folder>" && cat guide-parts/*.md > implementation-guide.md && grep -c '^```' implementation-guide.md
  ```
  Tick `P6 assemble`. An audit fix (Phase 6.5) edits the **part**, then re-assembles; never edit `implementation-guide.md` directly.

**Worker brief** (when the context plan says *delegate*; one part per worker, run one after another):

> You write one part of an implementation guide. Ticket folder: `<abs folder>`. Part: `guide-parts/<file>` = `<sections / sites S4–S9>`. Instructions: the Code-block mandate and Phase 6 of `<abs path to this file>` (section structure, header extras, language `<code>`, markdown hygiene, tone), and §4 of `<abs path to context-budget.md>`. Read only the files the parts table lists for your part. Never edit source files, never touch git. Write the part, then tick its line in `<abs folder>/spec-progress.md`. Return at most 5 lines: steps written, fenced blocks count, anything you could not ground in the research files.

**Section structure** — mirror the discovered template if one exists; otherwise use this 11-section skeleton:

1. **Mental model** — domain glossary, role/realm/module split if any, current code paths, *"the change in one sentence"*, then a **Local login credentials** table (username · password · email · group · realm · used-for). If you couldn't discover creds in Phase 1, put a `TODO` table with the columns and tell the user to fill it.
2. **Reproduce the defect first (review mode only)** — **keep this heading in every guide so the §3–§11 numbering stays stable, but fill it only for `review` mode. For `new` tickets, the whole section is one line: `N/A — new implementation, no prior defect to reproduce.`** In review mode, this is the step that makes a bounce-back ticket verifiable: the implementer must *see the bug before touching code* so §9 can prove it's gone afterward. Give a numbered `# | Login as (role) | Route / action | Seed needed? | Observed (wrong) | Expected` table built from Phase 5's reproduction pass. Start with `Why:` — the exact defect the reviewer/QA rejected, quoting the comment. **Immediately after `Why:`, add a `Steps source:` provenance line** stating which Phase 5 source produced the steps — one of: `Steps source: tester/BA steps quoted verbatim from <comment/report>`, `Steps source: reproduced live this run (<env/route>, observed <failing evidence>)`, or `Steps source: ⚠️ UNVERIFIED — reconstructed from code reading, not executed; confirm with QA/BA (see §3)`. A §2 with no provenance line, or with guessed steps presented as verified, is a defect — rewrite it. Then the reproduction steps, each tied to the current code path (`path/to/file.ext:line`) that produces the wrong result. **If reproduction needs seed data, say so here and point at §8, and state explicitly that the seed must run BEFORE these steps** (see Phase 7 timing). Close with: *"Capture the failing state (screenshot / response body) now — §9 re-runs these exact steps after the fix and they must pass."* If the bug can't be reproduced, this section says so and defers to the §3 open question.
3. **Open questions & clarifications for the PO / BA** — taken from `questions.md` (same numbering `Q1…`; each line says whether its `Answer:` or the recommended default was used). A numbered list of everything the implementer should confirm with the Product Owner / Business Analyst **before or during** the work. Each item: the question, *why it matters* (the ambiguity / risk), and your **recommended default** so work isn't blocked. Source them from `questions.md` (built from Phase 5's conflict scan) — include: (a) **ticket-vs-code conflicts** (the ticket asserts X but the code shows Y), (b) **missing/ambiguous acceptance criteria** (unstated roles, edge cases, recipients, deadlines), (c) **decisions with product/compliance impact** (data migrations / backfills, removing a field other teams may read, anything touching money- or regulator-facing records), and (d) **upstream dependencies** (another team must deliver/confirm something — e.g. a feed exposing a field). If there are genuinely none, write "No open questions — ticket is unambiguous and matches the code" rather than deleting the section. Put this section early on purpose: a blocker found here can save the whole implementation.
4. **What we're going to edit (overview)** — per-module file count, then a 1-line description of each edit. This is the table of contents for the next two sections. End it with the **coverage matrix** `| Requirement | Steps (§5/§6) | Tests (§7) |` — one row per `R<n>` of `requirements.md`, filled from the `Covers:` lines (part `01-04` is written first, so fill it from the research `Covers:` index and let the audit correct it after assembly). An `open` requirement shows its question (`open → Q2`).
5. **Backend, step by step** — one numbered step per edit. **Each step starts with `Why:`**, then `Covers: R<n>`, then `What:` with the `path/to/File.ext:line` header and the exact before/after snippet **inside fenced code blocks** (a few lines of context each side; language-tagged — ` ```java `, ` ```go `, etc.). A brand-new file shows its **entire body** in one fenced block. **No step that changes code may be prose-only — see the Code-block mandate.** End the section with the project's standard build/sanity command (e.g. `./mvnw compile`, `npm run typecheck`, `go build ./...`).
6. **Frontend, step by step** — same shape as §5, same fenced before/after requirement (` ```tsx `, ` ```vue `, etc.). End with the project's frontend sanity command (e.g. `yarn build`). **Skip this section entirely if the project has no frontend.**
7. **Automated tests (unit + integration)** — **always include this section; the change is not done until it is covered.** Mirror the project's existing test setup discovered in Phase 1 (framework, directory layout, naming, fixtures — e.g. JUnit + Failsafe ITs with Testcontainers, Jest/RTL, pytest, Go `_test.go`). For **each** behavioural change in §5/§6, give a numbered test step with `Why:` (what regression it locks down), `Covers: R<n>`, then `What:`: the exact test file path to add or extend (`src/test/...`, `*.test.tsx`, etc.) **and a complete, copy-pasteable test code block** — not a prose description of "the cases to assert". Write the actual test in the project's real framework/idiom (imports, fixture setup, `@Test`/`it(...)`/`def test_...`, the arrange-act-assert body, the concrete assertions), including the edge case that motivated the ticket. In **review mode**, one of these tests must be the **regression test that reproduces the §2 defect** — it fails against the old code and passes after §5/§6. Cover **unit** tests (the changed unit in isolation, mocked deps) AND, where the project has them, **integration** tests (the wired path — repository against a real migrated DB, controller/endpoint, RPC listener), each with its own code block. If a change alters an existing test's expectation, show the exact before/after of that test. End with the exact command that runs them (e.g. `./mvnw test`, `./mvnw verify`, `yarn test --watchAll=false`). If the project has **no** test harness at all, say so explicitly and state what you'd add — do not silently omit tests.
8. **Seed data** — only if a manual test **or the §2 reproduction** needs DB data the live/local system doesn't already have. Explain *why* the live tables don't already contain what's needed (e.g. an upstream feed only delivers a baseline status), then point at the two seed files Phase 7 will write. **State plainly WHEN to run the seed relative to implementation** — pick from the ticket context and say which applies and why:
   - **Before starting** — the change/reproduction can't even be exercised without the rows (review-mode reproduction that needs specific data; a feature whose very first manual step reads seeded rows). This is the common case.
   - **Between** (after the backend lands, before frontend/manual verification) — the seed depends on a new column/table/migration the implementer adds in §5, so it can only be applied once that migration exists.
   - **After implementation** — the seed only supports the final §9 manual pass and would be disturbed by intermediate work.
   Make it an explicit one-liner in the guide, e.g. *"Run `seed.sh` **before** §2 reproduction — the failing state needs a fund still in `EXPECTED` status."*
9. **Manual test plan** — a numbered table per role with columns `# | Route / action | Expected`. Cover the golden path AND the regression checks for the other role(s). **In review mode, the first block re-runs the §2 reproduction steps verbatim and asserts the bug is now gone** (observed == expected) — this is the proof the bounce-back is fixed; note where the pre-fix failing capture should match against. Add a DevTools-network check (which endpoints should/shouldn't be hit) and direct API checks with a Keycloak/OAuth/etc. token if the project uses one. If §8 scheduled a seed, restate its timing here. End with the project's `test` command.
10. **Commit & PR** — exact commit message in the project's detected convention. One-line PR description. List anything the PR description should call out (removed endpoints, removed query params, kept behaviour), and **any unresolved §3 questions the reviewer/PO still needs to answer**.
11. **If you get stuck** — `| Symptom | Likely cause | Fix |` table covering the realistic failure modes for the edits in §5, §6 and §7.

**Header / footer extras** (always include):
- A top-of-file `Ticket goal` paragraph in plain English.
- A `Mode:` line — `new` or `review` — right under the goal, with a one-clause reason if it was inferred (e.g. `Mode: review — QA bounced build #123, see comment thread`). This tells the implementer up front whether §2 reproduction applies.
- The branch name (`Branch: <branch>` — the `branch=` of the checkpoint `Decisions`) right under it.
- Suggested commit message right under that. **If Phase 1 step 9 recorded a `SPEC BLOCKER`**, replace it (here and in §10) with `⛔ Do not commit yet — SPEC BLOCKER: <check> → <fix>. Fix it, re-run /tackle:spec with the same flags, then commit.`
- A bottom-of-file note: *"Once the ticket is merged you can delete the whole `<ticket-store>/<folder-name>/` folder (and the `<anchor>/tackle/<folder-name>` symlink inside the repo) — it's a working doc, not a permanent artifact."*

**Language.** Write the entire guide in the language resolved from `--lang` (default `en`) — headings, prose, `Why:`/`What:` labels, table headers, manual-test steps, and the `seed.sh` / `seed.sql` comments. Leave untranslated: code, file paths, `file.ext:line` citations, identifiers, CLI commands, SQL, env-var names, branch names, the commit message (it follows the repo's convention), and quoted ticket comment text (quote the original, gloss it after if useful). Section numbers stay numeric (§1…§11). `related-tickets.md` and the `attachments.md` digests follow `--lang` too.

**Markdown hygiene — the `**` end-of-line trap.** A line that **ends** with a closing `**` and is followed immediately by another line gets glued into the *same paragraph* when rendered, so a bold label swallows the text under it. Whenever a line ends with `**`, put a **blank line** after it before the next content:

```markdown
<!-- WRONG — renders as one run-on paragraph -->
**Why:**
The feed only delivers a baseline status.

<!-- RIGHT — blank line after the bold label -->
**Why:**

The feed only delivers a baseline status.
```

The same applies to a bold label that opens a list item or precedes a fenced block: close the bold, add a blank line, then the block. (If you want the text on the same visual line instead, keep it on the *same* line — `**Why:** The feed only…` — never split it across two adjacent lines.)

**Tone & style:**
- WHY before WHAT in every step. The Why is not a sentence — it's a short paragraph that names the constraint, the gotcha, or the reason the obvious shortcut doesn't work.
- Always cite `path/to/file.ext:line`. Re-read the file right before writing the snippet to confirm the line number.
- Match the depth of the discovered template (typically 500+ lines). Don't compress.
- **Embed every ticket image that informs a step** (a Figma target-UI mockup beside the frontend steps, an annotated tracker screenshot or error state in §1, a flow diagram in the mental model). The guide and the attachments live in the **same folder**, so reference them with a path **relative to `<ticket-folder>`** that keeps the source subdir — e.g. `![caption](attachments/figma/<name>)` or `![caption](attachments/<tracker>/<name>)`. That resolves both on disk and in the IDE through the symlink. Do not leave images download-only: if the ticket had at least one image (tracker upload or Figma render), at least the most relevant one must appear in the guide. The only images you may skip are ones with no bearing on any step (e.g. a decorative logo).
- **Cite the documents too.** A `.pdf` / `.docx` / `.xlsx` that informed a step gets named where it's used (`per attachments/<tracker>/8f2_recipients.pdf, p.3`), with the sentence or row that mattered quoted inline. Don't paste whole documents into the guide.
