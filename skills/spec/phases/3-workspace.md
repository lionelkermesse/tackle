<!-- tackle:spec phase file — read it only when running Phases 3, 4 and 4.5. The router (`SKILL.md`) holds the parameters, hard rules, checkpoint, context plan and anti-patterns. Paths here are relative to the skill directory (the folder holding `SKILL.md`, one level above this file); a bare `references/…` means `../../references/…`. -->

## Phase 3 — Branch setup


1. Run `git status` and `git branch --show-current`. If there are **uncommitted changes** (`git status --short`), do not ask and do not stop: leave that directory exactly as it is and run this phase in a **worktree** per `../../references/worktree.md`. The branch commands of step 3 become their worktree forms — `git worktree add -b <branch> <path> <base>` instead of `git checkout -b`, a worktree on the existing branch instead of `git checkout <latest>` — and step 4's rebase runs inside the worktree. Record `worktree=<path>` in the checkpoint `Decisions`; Phase 4 puts the symlink in that worktree. Never stash, discard or commit the user's changes. A clean tree → plain checkout as below.
2. `git fetch`, then **detect the ticket's round**. List every branch for this ticket, local and remote: the plain name plus versioned ones (`git branch --list "<KEY>" "<KEY>-v*"` and `git branch -r --list "origin/<KEY>" "origin/<KEY>-v*"`). The plain branch counts as round 1; `-v<N>` is round N. Call the highest round found `<latest>` (e.g. `PROJ-1234-v2`), and note whether `origin/<latest>` exists — **a remote copy means `<latest>` was pushed at least once**.
3. **Pick the working branch by case:**
   - **No branch for the ticket anywhere** → fresh start: `git checkout <base-branch>` → `git pull --rebase` → `git checkout -b <KEY>`.
   - **`<latest>` exists but was never pushed** (no `origin/<latest>`) → the previous round was never delivered; **reuse it as-is**: `git checkout <latest>` and continue. No suffix bump.
   - **`<latest>` exists and was pushed at least once** → a delivered round is being reopened; **never reuse the pushed branch directly**. Create the next round branch **from `<latest>`'s tip** so the prior work carries forward: `git checkout -b <KEY>-v<N+1> <latest>` (plain `<KEY>` pushed → `-v2`; `-v2` pushed → `-v3`, and so on). If only the remote copy exists locally-untracked, branch from it directly: `git checkout -b <KEY>-v<N+1> origin/<latest>`. If local `<latest>` and `origin/<latest>` have **diverged**, ask the user which tip to base on — never guess, never reset either side. The round was already computed in Phase 2 (the ticket folder carries the same `-v<N+1>` suffix); if what you find here contradicts Phase 2's scan (e.g. a branch appeared meanwhile), stop and reconcile before creating anything.
   - **Current branch is already the correct target** (the reusable unpushed `<latest>`, or an already-created next-round branch) → announce that, then still run step 4.
4. **Rebase onto the base branch — always.** Whichever case applied, the working branch must end this phase sitting on the **up-to-date** base branch (`--base-branch` / Phase 1 auto-detection — `dev{x}`, `valid`, …): with the working branch checked out, `git rebase origin/<base-branch>` (fetch already ran in step 2). A branch just created from the freshly-pulled base tip is already up to date — say so instead of rebasing. This is safe because every branch this phase lands on is unpushed (pushed rounds are never reused — a new `-vN` is cut instead). If the rebase hits **conflicts**, run `git rebase --abort`, report the conflicting files, and ask the user how to proceed — never resolve conflicts on their behalf, never force anything.
5. Announce the outcome in one line — e.g. `Branch: PROJ-1234-v2 (round 2 — PROJ-1234 was pushed, branched from its tip at <short-sha>, rebased on origin/dev4)` — and use this branch name everywhere the ticket branch is referenced downstream (Phase 8 summary, commit/PR wording). The ticket **folder** carries the same round suffix as the branch (`<parent>/<KEY>-v<N>/` — resolved in Phase 2), so every round's guide and seeds live side by side and nothing from a previous round is ever overwritten.
6. Never `--force`, never `reset --hard`, never delete or rename an existing round branch, never touch the base branch's history.

Record `base=` and `branch=` in the checkpoint `Decisions`, then tick `P3`.

---

## Phase 4 — Make the in-repo symlink (no second location prompt)

This phase runs **after** the ticket branch is checked out so any filesystem changes happen on the right branch and don't pollute the dirty-tree check.

**There is only one real folder, and it was already chosen in Phase 2.** The ticket cache, the implementation guide, and the seed files all live together in `<ticket-folder>` (default `<ticket-store>/<KEY>/`, or whatever the Phase 2 flag/env/prompt resolved). **Do not ask the user for a location again** — reuse `<ticket-folder>`. From here on it is also referred to as `<tackle-folder>`; they are the **same directory**. Guide and seed files are written there with simple names: `implementation-guide.md` (or `analysis-report.md` in analyse mode), `seed.sh`, `seed.sql` (the enclosing folder already identifies the ticket).

The only new artifact this phase creates is the **in-repo symlink** so the IDE can browse the folder: `<repo>/<anchor>/tackle/<folder-name>` → `<ticket-folder>`, where `<folder-name>` is the ticket folder's basename — `<KEY>` on round 1, `<KEY>-v<N>` on later rounds (so each round's symlink coexists with the previous ones) — and `<anchor>` is `.idea/` by default. (`tackle/` here is just the symlink's directory name inside the anchor — the historical convention — not a separate real folder.)

Steps:

1. Confirm `<ticket-folder>` already exists from Phase 2 (it was created when the ticket was persisted). No `mkdir`, no prompt.
2. Pick the **in-repo anchor** for the symlink. Default to `.idea` if `<repo>/.idea/` already exists or the user uses a JetBrains IDE. Otherwise ask: `.idea/`, `.vscode/`, or `.tackle/` at repo root. Create the anchor (`mkdir -p <repo>/<anchor>/tackle/`).
3. **Enforce gitignore for the anchor.** Run `git -C <repo> check-ignore -q <anchor>/tackle/<folder-name>`. If it returns non-zero (path is **not** ignored), stop and tell the user exactly which line to add to `.gitignore` (e.g. `.idea/tackle/`). Do not write to `.gitignore` yourself; do not create the symlink until the user confirms gitignore is fixed and re-runs `/tackle:spec`.
4. Create the symlink with the **fully resolved absolute** `<ticket-folder>` path as target (resolve once with `realpath -m` / `readlink -f`):
   - If it already exists as a **symlink pointing at the right target**, leave it alone.
   - If it exists as a **symlink pointing somewhere else**, surface the mismatch and ask before overwriting.
   - If it exists as a regular file or regular directory, **stop and ask** — never delete it silently (it may be the user's in-progress work).
   - Otherwise: `ln -s <resolved-absolute-ticket-folder> <repo>/<anchor>/tackle/<folder-name>`.
5. The symlink is purely a convenience for the IDE; every subsequent write happens inside the real `<ticket-folder>`, not through the symlink. Because the attachments downloaded in Phase 2 already live under `<ticket-folder>/attachments/` — the **same tree** the guide is written into — a relative `![](attachments/...)` reference resolves directly. **No attachment copy is needed** (the old two-tree copy step is gone).

**Platform note:** `ln -s` and `chmod +x` are Unix-only. On native Windows (without WSL) this phase will not work as-is — either skip the symlink step or have the user run inside WSL.

Announce `<ticket-folder>` and the chosen symlink path in one short line before continuing.

Record `anchor=` in the checkpoint `Decisions`, then tick `P4`.

---

## Phase 4.5 — Database up & inspected (all modes)

Every mode needs eyes on the **real** database before analysing: seed decisions (§8 / Phase 7) must be grounded in what the tables actually contain, rework-mode reproduction and analyse-mode test runs need a live DB, and a guide written against an imagined schema is guesswork. So before Phase 5:

1. **Find the stack definition.** Look for `docker-compose.yml` / `compose.yaml` / `docker-compose.*.yml` at the repo root and in the usual spots (`deploy/`, `docker/`, `dev/`), plus what the repo's conventions file (`CLAUDE.md` / `AGENTS.md` / README) says about local setup. Multiple candidate files or required profiles/env you can't resolve → ask the user which to use rather than picking one.
2. **Check whether it's already running:** `docker compose ps` (in the compose file's directory) — look for the DB service in `running`/`healthy` state. Also fine: the DB is reachable without compose (externally managed) — test the connection directly with the creds discovered from `.env` / compose / conventions.
3. **Not running → start it or ask.** Default: start it yourself, detached — `docker compose up -d` (scoped to the needed services if the file defines many, e.g. `docker compose up -d db keycloak`). Ask the user instead when starting is not obviously safe: secrets/vault values are required and absent, the compose file mutates data on boot, ports conflict with something already running, or `docker` isn't available in this session (then have the user run it: suggest `! docker compose up -d`). If the start fails, report the exact error and ask — never loop retrying.
4. **Verify DB access, then inspect the real state — and write it to `<ticket-folder>/db.md`** (connection used, schema of the touched tables, row counts, value distributions, the queries you ran). Phase 7 and the guide read that file, not your memory. Connect with the project's client (`psql`, `mysql`, container-exec fallback) and capture what later phases need: the relevant tables' schema, row counts, and the actual status/value distributions for the entities the ticket touches (e.g. `SELECT status, count(*) …`). This snapshot is what §8/Phase 7 seed logic and the analyse coverage verdicts reason from — **real rows, not assumptions**.
5. **No DB reachable at all** (user declined, docker absent, external DB down): do not fabricate DB facts. Write `db.md` with the one line `⚠️ no DB reachable — <reason>`, state it in chat, carry on with the static analysis, and mark every DB-dependent claim accordingly — seeds become `⚠️ unvalidated against live DB`, analyse-mode items capped at `⚠️ (unverified)`, rework-mode reproduction falls to its `UNVERIFIED` path.

Never `docker compose down -v`, never drop/truncate/volume-wipe anything — starting services is the only stack mutation allowed.

Tick `P4.5 db → db.md`.
