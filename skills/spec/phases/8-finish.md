<!-- tackle:spec phase file — read it only when running Phases 7 and 8. The router (`SKILL.md`) holds the parameters, hard rules, checkpoint, context plan and anti-patterns. Paths here are relative to the skill directory (the folder holding `SKILL.md`, one level above this file); a bare `references/…` means `../../references/…`. -->

## Phase 7 — Seed files (conditional)

Write seed files **only if the guide's §8 concludes that a manual test — or the §2 review-mode reproduction — needs DB data the live/local system doesn't already have**. Otherwise skip this phase.

**Carry the run-timing decision from §8 into the seed files themselves.** Whatever §8 decided (run **before** starting / **between** backend and manual / **after** implementation), echo it as a header comment at the top of `seed.sh` (e.g. `# Run BEFORE §2 reproduction — needs a fund still in EXPECTED status`) so the user can't run it at the wrong moment. If the seed depends on a migration the implementer adds in §5 (the "between" case), the comment must say which migration must exist first.

**Ground the seed in the Phase 4.5 DB snapshot.** Before writing a single `INSERT`/`UPDATE`, re-check the live tables: which required rows already exist (don't re-seed them), which statuses/values the data actually holds (target those, not assumed ones), and real FK values to reference. A seed written without looking at the running database is guesswork — if Phase 4.5 ended with no DB access, the seed files carry a `# ⚠️ unvalidated against live DB` header instead of silently pretending.

Mirror the shape of the most recent `seed.{sh,sql}` pair found under any existing ticket folder (`<ticket-store>/*/`, or the legacy `$HOME/Documents/tackle/*/`) if one exists. Otherwise:

- `<tackle-folder>/seed.sh`:
  - `#!/usr/bin/env bash` + `set -euo pipefail`.
  - Export `PGHOST/PGPORT/PGUSER/PGPASSWORD/PGDATABASE` defaults discoverable from the repo-level conventions file (`CLAUDE.md` / `AGENTS.md` / etc.) / docker-compose / `.env`; allow env-var override.
  - If `psql` is missing, print a clear fallback that runs the same SQL inside the project's DB container.
  - End with `psql -v ON_ERROR_STOP=1 -f seed.sql`.
  - Adapt to the project's DB engine if it's not Postgres (MySQL → `mysql`, MSSQL → `sqlcmd`, etc.).
- `<tackle-folder>/seed.sql`:
  - Wrapped in `BEGIN; … COMMIT;`.
  - Each `UPDATE` targets *the next row still in `<baseline status>`* (e.g. `WHERE id = (SELECT id FROM t WHERE status = 'EXPECTED' ORDER BY id LIMIT 1)`) so re-running the file is safe and never overwrites a manually-changed row.
  - End with `\echo` + `SELECT … GROUP BY status` summary blocks so the user gets a clear "what's now in the DB" recap.

Mark the shell script executable: `chmod +x <tackle-folder>/seed.sh`.

The live-table facts come from `db.md` (re-query only what it lacks). Tick `P7 seeds` — or `— skipped: no seed needed` when §8 needs none.

---

## Phase 8 — Final summary

Print a tight summary to the user:

- ✓ Mode: `new` | `review` (and, if inferred, the one-line reason — e.g. "review, from QA-bounce comment").
- ✓ Language: the resolved `--lang` code, and the base branch used (plus whether it came from `--base-branch` or auto-detection).
- ✓ Related tickets swept (count + refs), and attachments retrieved (images / documents), with any `⚠️` that were skipped.
- ✓ Branch you're on (`<KEY>` or the round branch `<KEY>-v<N>`, its origin — base branch or previous round's tip — and confirmation it's rebased on `origin/<base-branch>` at `<short-sha>`).
- ✓ Ticket folder: `<ticket-folder>` (absolute path — holds the ticket cache, the guide, and any seed files).
- ✓ Symlink: `<repo>/<anchor>/tackle/<folder-name>` → the ticket folder.
- ✓ Files created (absolute paths under the ticket folder).
- ✓ **Only with a spec flag** (no flag → print nothing about spec engines):
  - OpenSpec: the change `openspec/changes/<change-name>/`, its validation result, and the reminder *"tick `tasks.md` as you apply the guide; after the merge run `/opsx:archive` to fold it into the living specs."*
  - Spec Kit: the folder `<ticket-folder>/speckit/`, its self-check result, and the reminder *"tick `speckit/tasks.md` as you apply the guide."*
  - Spec failure: `⚠️ SPEC BLOCKER: <check> → <fix>` — the guide was produced, the spec artifacts were not.
- ✓ AI commit guard: `already active` | `installed (verified)` | `⚠️ <warning from Phase 1 step 10>`.
- ✓ Suggested commit message (one line, project convention). **With a `SPEC BLOCKER`, print instead:** `⛔ Commit blocked — fix the spec setup first: <check> → <fix>, then re-run /tackle:spec with the same flags.` Never offer a commit message while the blocker stands, and if asked to commit anyway, refuse and repeat the fix.
- ✓ Requirements: `<n>` (`<n>` open), all covered per §4 — or the uncovered ones. Questions: `<n>` answered / `<n>` on default — *"fill `Answer:` lines in `questions.md` and re-run `/tackle:spec <KEY>` to update the guide; research is not redone."* Audit: `pass` or the `FAIL` lines of `audit.md`.
- → Pointer: *"Open `<tackle-folder>/implementation-guide.md` (or, in the IDE, `<anchor>/tackle/<folder-name>/implementation-guide.md`) and start at §1 — Mental model."* New/review mode also add: *"Or let an agent apply it: `/tackle:impl <folder-name>`."*

Tick `P8 summary`. Leave `spec-progress.md` and the phase files in the ticket folder: they let a later run resume or update the guide, and `tackle:impl` / `tackle:analyse` read `requirements.md`.

Do **NOT** apply edits to any source file. Do **NOT** `git add`, `git commit`, or `git push`. The user takes it from here in their IDE.
