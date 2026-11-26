<!-- tackle:spec phase file — read it only when running Phase 1. The router (`SKILL.md`) holds the parameters, hard rules, checkpoint, context plan and anti-patterns. Paths here are relative to the skill directory (the folder holding `SKILL.md`, one level above this file); a bare `references/…` means `../../references/…`. -->

## Phase 1 — Validate input and discover the project

1. If the invocation has no ticket-ref token (nothing left after stripping flags and the mode): stop and tell the user `Usage: /tackle:spec <TICKET-REF> [new|review|auto]`. Do not proceed.
2. Resolve the **tracker** (`references/trackers.md` §1) and turn the ticket reference (the first token, after stripping any mode token) into the **ticket key** (§2) — `ABC-123` stays `ABC-123`, `owner/repo#42` becomes `repo-42`, `AB#7` becomes `AB-7`, a URL becomes the key of the ticket it points to. The key must match `^[A-Za-z0-9._-]+$` (no slashes, no `#`, no `..`, no whitespace); if it cannot be derived, stop with a clear error — the key is used both as a directory name and as a branch name. Keep the original ref for the API calls. **From here on, every `<KEY>` in a path or branch name means this ticket key, never the raw invocation string.**
3. Get the repo root: `git rev-parse --show-toplevel`. If the command fails, stop and tell the user this command requires a git repo.
4. Read context references in parallel (skip ones that don't exist). These names vary by agent; check whichever apply to your runtime:
   - **Repo-level conventions file** at `<repo>/` — commonly `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursorrules`, `.github/copilot-instructions.md`, or similar. Covers module layout, ports, base branch, build commands.
   - **Global personal rules file** for the agent in use — e.g. `~/.claude/CLAUDE.md` (Claude Code), `~/.config/cursor/instructions.md` (Cursor), or whatever the runtime supports. Covers commit format, naming conventions, etc.
   - **Project-scoped memory store** for the agent in use — e.g. `~/.claude/projects/<encoded-repo-path>/memory/MEMORY.md` (Claude Code), or the runtime's equivalent. Holds durable context the user has built up about this repo.
5. Detect the **structural template**: pick the most recently modified `implementation-guide.md` under the ticket store (`$TICKET_DIR`, else `$HOME/Documents/tickets` (or the legacy `$HOME/Documents/clickUp` when it exists and `$HOME/Documents/tickets` does not)) `*/`, the legacy `$HOME/Documents/tackle/*/`, or `<repo>/.idea/tackle/*/`. If none exists, fall back to the most recent legacy `<repo>/.run/*-implementation-guide.md` (or `*-guide.md`, `*-runbook.md`). If absent everywhere, use the 11-section skeleton of `phases/05-guide.md`. When a template is found, mirror its section order, headings, table shapes, and depth.
6. Detect the **base branch**:
   - **If `--base-branch=<branch>` was passed, use it and skip the rest of this step.** Verify it resolves (`git rev-parse --verify --quiet <branch>` or `origin/<branch>` after a `git fetch`); if it doesn't, stop and tell the user rather than falling back.
   - Otherwise try `git symbolic-ref refs/remotes/origin/HEAD` → strip `refs/remotes/origin/`.
   - If that fails, look for hints in the repo-level conventions file (`CLAUDE.md` / `AGENTS.md` / etc., whichever applies — see step 4) — e.g. `dev4`, `develop`, `main`.
   - As a last resort, ask the user which branch to base the ticket branch on.
7. Detect the **commit-message convention**: `git log --oneline -n 30 <base-branch>`. Pick up patterns like `[TYPE] TICKET : ...`, Conventional Commits (`feat(scope): ...`), Gitmoji, etc. Reuse whatever you find.
8. Detect **login credentials / seed setup**: scan `local-scripts/**`, `seed*`, `users.json`, `bootstrap*`, `docker-compose*.yml`, `.env*` for usernames/passwords/realms/DB connection details. Note what you found; if nothing, leave a `TODO` placeholder in the guide.
9. **Spec-engine pre-check (only with a spec flag — no flag = skip this step entirely, run no detection).**

   **Resolve the engine.** `--spec=openspec`/`--openspec` → OpenSpec; `--spec=speckit`/`--speckit` → Spec Kit; bare `--spec` → `<repo>/openspec` exists → OpenSpec, `<repo>/.specify` exists → Spec Kit, both → ask once, neither → **spec failure** (`no spec engine found`).

   **Check the engine.** Every check must hold — never run `openspec init` / `specify init`, never create `openspec/` / `.specify/`, never write to `.gitignore` or `.git/info/exclude` yourself:

   | Check | OpenSpec | Spec Kit |
   |---|---|---|
   | CLI installed | `openspec --version` | `specify --version` (or `uvx --from git+https://github.com/github/spec-kit.git specify --version`) |
   | Repo has a root | `<repo>/openspec` exists (a symlink outside the repo is the expected setup) | `<repo>/.specify` exists |
   | **Can never be committed** | `git -C <repo> check-ignore -q openspec` returns 0 **and** `git -C <repo> ls-files openspec` prints nothing | same with `.specify`; also `git -C <repo> ls-files .claude/commands \| grep speckit` prints nothing |
   | Fix to tell the user | add `/openspec` (no trailing slash — it may be a symlink) to `<repo>/.git/info/exclude` | add `/.specify` to `<repo>/.git/info/exclude` (or `~/.gitignore_global`) |

   **On any failed check → warn, continue, commit-block.** Tell the user in one line which check failed and its fix, then run the rest of tackle exactly as without a spec flag: no spec context read, Phase 6.7 skipped, guide/report/seeds/branch/symlink all produced normally. Record the failure as **`SPEC BLOCKER: <check> → <fix>`** — it is carried into the guide's header and §10, and into Phase 8, which **withholds the suggested commit message** until it is fixed. A failed ignore check is the most serious one: AI files would land in git.

   **On success, read the engine's context** — a second source beside the code:
   - **OpenSpec:** `openspec list --specs`, and every `openspec/specs/<capability>/spec.md` that touches the ticket's area — **documented current behaviour**, built up by earlier tickets. Prefix every `openspec` command of the run with `OPENSPEC_TELEMETRY=0`.
   - **Spec Kit:** `.specify/memory/constitution.md` — the project's **principles**, which every guide step must respect (Phase 5) — plus any `specs/*/spec.md` (or earlier `<ticket-store>/*/speckit/spec.md`) that touches the ticket's area. **Never run `.specify/scripts/*/create-new-feature.*`, `/speckit.specify`, or the Spec Kit git extension** — they create their own `NNN-name` branch and write into `specs/`; tackle owns the branch (Phase 3) and the folder.

10. **AI commit guard (every mode, every run, with or without a spec flag).** Tackle always creates `.idea/tackle/` and may touch spec folders, so make sure git refuses to commit them. The guard is a global hook dispatcher: `~/.config/git/hooks/dispatch` (+ one symlink per hook name), wired with `git config --global core.hooksPath`. It blocks commits that stage AI paths, then chains to the repo's own `.git/hooks/<name>`.

    Resolve the state, then act — **never overwrite anything that isn't tackle's own guard**:

    | State | Action |
    |---|---|
    | `git config --global core.hooksPath` resolves to `~/.config/git/hooks` **and** `dispatch` is executable **and** contains `# tackle-ai-guard v1` | ✓ nothing to do |
    | `core.hooksPath` unset **and** `~/.config/git/hooks/dispatch` absent | **install** (below), then re-check |
    | `dispatch` present with an **older** `tackle-ai-guard v<N>` marker | **install** (overwrite — it is tackle's own file), then re-check |
    | `core.hooksPath` points elsewhere, or `dispatch` exists **without** the marker (user's own) | do **not** touch; warn `⚠️ AI commit guard not installed: global core.hooksPath already set to <value>` |
    | `git -C <repo> config --local core.hooksPath` is set (husky v9, lefthook…) | the global guard does **not** run in this repo; warn `⚠️ repo overrides core.hooksPath (<value>) — AI commit guard inactive here, .gitignore_global still applies`. Never edit the repo's hooks (they are tracked files). |

    **Install** — run this block exactly as written, from column 0 (the heredoc `EOF` and the shebang must not be indented). It writes only under `~/.config/git/hooks/` + one global git setting:

```bash
hooks="$HOME/.config/git/hooks"
mkdir -p "$hooks"
cat > "$hooks/dispatch" <<'EOF'
#!/usr/bin/env bash
# tackle-ai-guard v1
# Global hook (core.hooksPath): blocks staged AI files, then chains to the repo's own .git/hooks/<name>.
set -u
name=$(basename "$0")

if [ "$name" = pre-commit ] || [ "$name" = pre-merge-commit ]; then
  ai='(^|/)(openspec|\.specify|\.claude|\.playwright-mcp|\.cursor|\.codex|\.gemini|\.serena|\.aider[^/]*)(/|$)'
  ai+='|(^|/)(CLAUDE(\.local)?\.md|AGENTS\.md|GEMINI\.md|\.mcp\.json|\.cursorrules|\.windsurfrules)$'
  ai+='|(^|/)\.github/copilot-instructions\.md$|(^|/)\.idea/tackle(/|$)'
  blocked=$(git diff --cached --name-only --diff-filter=ACMR | grep -E "$ai")
  if [ -n "$blocked" ]; then
    echo "⛔ Commit refused: AI tooling files are staged:" >&2
    echo "$blocked" | sed 's/^/   /' >&2
    echo "Unstage them: git restore --staged <path>" >&2
    exit 1
  fi
fi

repo_hook="$(git rev-parse --git-common-dir)/hooks/$name"
[ -x "$repo_hook" ] && exec "$repo_hook" "$@"
exit 0
EOF
chmod +x "$hooks/dispatch"
for h in applypatch-msg pre-applypatch post-applypatch pre-commit pre-merge-commit prepare-commit-msg commit-msg post-commit pre-rebase post-checkout post-merge pre-push post-rewrite push-to-checkout pre-auto-gc sendemail-validate post-index-change; do
  [ -e "$hooks/$h" ] && [ ! -L "$hooks/$h" ] && continue   # never replace a real file
  ln -sf dispatch "$hooks/$h"
done
git config --global core.hooksPath "$hooks"
```

    Before installing, check `<repo>/.git/hooks/` for executable hooks: the dispatcher chains to them, so they keep running — say so in the announcement. After installing, **prove it works** in a throwaway repo in the scratchpad (`git init`, `git add -f .claude/x`, `git commit` must exit non-zero with `⛔ Commit refused`), then delete that repo. A guard you did not watch refuse a commit is not installed. Guard warnings go into Phase 8; they do **not** withhold the commit message (only a `SPEC BLOCKER` does).

11. **Write the findings to `context.md` now** — never keep them only in context. The ticket folder does not exist yet (Phase 2 creates it), so write `${TMPDIR:-/tmp}/tackle-<KEY>-context.md`; Phase 2 step 3 moves it into the folder. Format — short, facts only, every command exact:

    ```markdown
    # <KEY> project context
    - repo: <abs path> · modules: <list> · stack: <languages, frameworks, versions>
    - base branch: <branch> (<flag|origin/HEAD|conventions file|asked>) · commit convention: <pattern + one real example>
    - build: <backend cmd> · <frontend cmd> · test: <unit cmd> · <integration cmd> · <ui cmd>
    - test setup: <framework, where tests live, naming, fixture style, one sibling test path>
    - template guide: <path or "none — 11-section skeleton">
    - spec engine: <off | openspec ok | speckit ok | SPEC BLOCKER: …> · AI commit guard: <state>
    ## Local credentials
    | username | password | email | group | realm | used for |
    ```


Announce briefly to the user what you discovered (one short paragraph) before going further.
