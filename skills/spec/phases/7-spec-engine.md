<!-- tackle:spec phase file — read it only when running Phase 6.7. The router (`SKILL.md`) holds the parameters, hard rules, checkpoint, context plan and anti-patterns. Paths here are relative to the skill directory (the folder holding `SKILL.md`, one level above this file); a bare `references/…` means `../../references/…`. -->

## Phase 6.7 — Spec-engine artifacts (only when Phase 1 step 9 succeeded)

Skip this phase entirely without a spec flag, or when step 9 recorded a `SPEC BLOCKER`. It turns the analysis you already did into the engine's artifacts. It adds **no new research** — everything comes from Phase 5 and the guide. Run 6.7a **or** 6.7b, never both.

### 6.7a — OpenSpec change

Once the ticket ships, its behaviour can be folded into the repo's living specs.

For `new` / `rework` modes:

1. **Change name** — the ticket folder's basename, **lowercased** (`PROJ-1234` → `proj-1234`, `PROJ-1234-v2` → `proj-1234-v2`); OpenSpec rejects uppercase. One change per round, same as the folder and the branch.
2. **Create it** from the repo root: `openspec new change "<change-name>"`. If the change already exists (re-run of the same round), reuse it and overwrite its artifacts — never touch another round's change, never touch `openspec/changes/archive/`.
3. **Write the artifacts the CLI asks for, in its order.** `openspec status --change "<change-name>" --json` lists them; for each one, `openspec instructions <artifact-id> --change "<change-name>" --json` gives the output path, the template and the rules — **follow that, not your memory of the format**. Content mapping:
   - **proposal** — the guide's `Ticket goal` + §1 "the change in one sentence" + the unresolved §3 questions.
   - **specs (deltas)** — one requirement per `R<n>` of `requirements.md`, its `Scenario:` lines as the scenarios: the behaviour the ticket adds, changes or removes, under the capability it belongs to. Reuse an existing capability from `openspec/specs/` when one fits; in rework mode the fixed defect is a `MODIFIED` requirement whose scenario is the §2 reproduction, now passing.
   - **design** — only if the CLI's instruction says it applies: the non-obvious decisions from the §5/§6 `Why:` paragraphs. Do not paste code.
   - **tasks** — one unchecked task per guide step, each pointing at it (`- [ ] 1.2 Add the score field — guide §5 step 1`), plus the §7 tests and the §9 manual pass. The **user** ticks them while applying the guide.
   - Artifacts follow `--lang` like the guide, except the structural keywords the validator parses (`## ADDED Requirements`, `### Requirement:`, `#### Scenario:`, `WHEN`/`THEN`, `SHALL`) which stay in English.
4. **Validate:** `openspec validate "<change-name>"`. Fix and re-run until it passes; a change that does not validate is not done.
5. **Hands off after that.** Never run `/opsx:apply` or the `openspec-apply-change` skill — they make the agent edit source files, which breaks Hard rule 1. Never run `openspec archive` either: the user runs `/opsx:archive` **after the ticket is merged**, and that is what merges the deltas into `openspec/specs/`.

### 6.7b — Spec Kit feature

Spec Kit has no living specs and no archive: a feature folder is a self-contained spec → plan → tasks set. Tackle writes it **inside the ticket folder**, so the repo gets nothing.

For `new` / `rework` modes:

1. **Folder** — `<ticket-folder>/speckit/`: a fixed path, no `NNN-` numbering, so a re-run of the same round overwrites it and a later round (`-v<N>`) gets its own. Export `SPECIFY_FEATURE_DIRECTORY=<ticket-folder>/speckit` for any Spec Kit command of the run. Never write `.specify/feature.json` or anything under `<repo>/specs/`.
2. **Templates** — follow the repo's own templates, not your memory of them: `specify preset resolve <name>` when the CLI has it, else `.specify/templates/<name>.md` (`spec-template`, `plan-template`, `tasks-template`). Keep their section order and mandatory sections.
3. **Content mapping:**
   - `spec.md` — the guide's `Ticket goal`, user stories with acceptance scenarios (Given/When/Then, from the `Scenario:` lines of `requirements.md`), functional requirements (`FR-001` … one per `R<n>`, keeping the `R<n>` id in brackets). Each unresolved §3 question appears as a `[NEEDS CLARIFICATION: …]` marker. In rework mode the §2 reproduction is an acceptance scenario, now expected to pass.
   - `plan.md` — technical context and the **Constitution Check** filled from Phase 5's scan (each principle: respected / conflict → §3), plus the non-obvious decisions from the §5/§6 `Why:` paragraphs. No code.
   - `data-model.md` / `contracts/` — only if the ticket adds or changes entities or API contracts. Skip `research.md` / `quickstart.md` unless the template marks them mandatory.
   - `tasks.md` — one `- [ ] T001 …` per guide step, each pointing at it (`- [ ] T001 Add the score field — guide §5 step 1`), plus the §7 tests and the §9 manual pass. The **user** ticks them while applying the guide.
   - Artifacts follow `--lang` like the guide, except template headings and the `[NEEDS CLARIFICATION]` / `T001` markers.
4. **Self-check** (no CLI validator exists): every mandatory template section is filled; every `[NEEDS CLARIFICATION]` matches a §3 question and vice versa; every task points at a guide step and every guide step has a task. Fix until all hold.
5. **Hands off after that.** Never run `/speckit.implement` (it edits source files — Hard rule 1), `/speckit.specify` (it branches and writes into `specs/`) or `/speckit.tasks`/`/speckit.plan` over your files. The user may run `/speckit.analyze` (read-only) themself.

Tick `P6.7 spec engine` once validated / self-checked.
