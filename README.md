# tackle

A ticket workflow for AI coding agents, packaged as a Claude Code plugin. It turns a tracker ticket into an implementation guide, applies the guide, reviews the change, and audits an existing implementation against its specification.

The skills are plain Markdown and name no assistant-specific tool as a requirement, so other agents that read `SKILL.md` files can follow them too.

## Commands

| Command | What it does | Edits code? |
|---|---|---|
| `/tackle:spec <REF> [new\|rework]` | Fetches the ticket from its tracker (ClickUp, Jira, GitHub, GitLab, Azure DevOps, Linear, YouTrack, or a local file), analyses the codebase and writes a step-by-step `implementation-guide.md` (Why → What, before/after code blocks, tests, manual test plan, commit message), plus numbered `requirements.md` and `questions.md`. Creates the ticket branch. Resumes from `spec-progress.md` after an interrupt or a compaction. | No |
| `/tackle:rework <REF>` | For a ticket QA, review or the PO sent back: reproduces the defect first, then writes the guide for the fix on the next round branch (`-v2`, `-v3`…). Same as `/tackle:spec <REF> rework`. Not a code review. | No |
| `/tackle:impl <REF>` | Applies that guide step by step, builds, runs the tests and reports what is left. Resumes from `progress.md` after a crash. | **Yes** — never commits |
| `/tackle:review <MR\|branch\|REF>` | Reviews a merge/pull request or branch against its ticket. Every finding comes with a fix snippet. Writes `review-MR<n>-<pass>.<lang>.md` as it goes (a new numbered pass on each run — `-0`, `-1`, … — never overwriting an earlier one): each finding lands in the file as soon as it is verified, and an interrupted run resumes. Every check has a cap, so one doubtful finding cannot eat the run. Writes to file by default; `--post` also publishes the findings on the MR/PR batch by batch while the review runs, each batch after a preview and your confirmation (the run waits for your answer — for an unattended run, skip `--post` and re-run with it afterwards: it posts from the file without reviewing again). | No |
| `/tackle:analyse <REF>` | Audits how complete and correct an implementation is: spec items, timeline, test pyramid, live UI walk, hours remaining, open questions. Writes `analysis-report.md`. Also reached through `/tackle:spec <REF> analyse`. | No |
| `/tackle:secaudit [repo] [-b branch]` | Security audit of a repository of any stack (Java/Kotlin, Node/TypeScript, Python, .NET, Go, Ruby, PHP; React/Angular/Vue/Svelte; any OAuth/OIDC identity provider) against 155 controls mapped to OWASP Top 10, OWASP API Security Top 10, ASVS and CWE: attack-surface inventory, test runs, optional live probing, a report with a fix and a test per flaw, and `--verify` to re-check a fix branch. | No |

Typical flow: `spec` → `impl` → `review` → you commit. Do not confuse `/tackle:review` (a **code review** of a branch or MR) with `/tackle:rework <REF>` (= `/tackle:spec <REF> rework`: a ticket QA sent back — reproduce the defect, then a new guide for the fix). Use `analyse` when something already exists and you need to know where it stands, and `secaudit` for a security audit of a whole repository.

## Context-window aware

`spec`, `impl`, `review`, `analyse` and `secaudit` measure the model's context window before the heavy work (from `--context=`, the runtime, or the env, defaulting to 128k) and estimate the size of the job. A job that fits runs in one pass. A bigger one is split across fresh subagents sized to the window, with checkpoints in the ticket folder so nothing is lost if one dies. The rules are in [`references/context-budget.md`](references/context-budget.md).

## Resuming `spec`

`spec` writes each phase's result to the ticket folder before going on, the way OpenSpec and Spec Kit keep their state in files: `context.md`, `db.md`, `requirements.md` (R1…Rn with GIVEN/WHEN/THEN), `research/*.md` (verbatim code at every edit site), `questions.md`, then the guide one part at a time in `guide-parts/` and the check results in `audit.md`. `spec-progress.md` ticks each one. Interrupt it, compact, or let a worker die, then run the same command again: it continues at the first unticked line without asking again what it already decided.

- A new comment or attachment does not restart the work: the requirements are updated in place, and only the guide parts that cover a changed requirement are rewritten.
- Fill the `Answer:` lines of `questions.md` and re-run to update the guide with your answers. `--clarify` asks the top 5 questions up front instead.
- `--redo=<phase>` redoes one phase onward; `--restart` redoes everything (the downloaded ticket is kept).
- Every guide step and test carries `Covers: R<n>`; the audit fails when a requirement has no step or no test. `impl`, `review` and `analyse` read `requirements.md` too.

## Where things go

Everything for one ticket lives in one folder outside the repo, `$TICKET_DIR/<REF>` (default `~/Documents/tickets/<REF>`; an existing `~/Documents/clickUp` keeps being used), with `<REF>-v2`, `-v3`, … for later rounds. A symlink at `<repo>/.idea/tackle/<folder>` lets the IDE browse it. Nothing tackle writes is meant to be committed.

## Files

```
tackle/
├── README.md
├── install.sh                     (chmod +x after copying)
├── .claude-plugin/plugin.json
├── references/
│   ├── context-budget.md
│   ├── worktree.md
│   └── trackers.md
└── skills/
    ├── rework/SKILL.md        (routes to spec with mode rework)
    ├── spec/                  SKILL.md (router), appendix-api.md,
    │                          phases/01-discover … 08-finish.md (8 files)
    ├── impl/SKILL.md
    ├── review/SKILL.md
    ├── analyse/SKILL.md
    └── secaudit/              SKILL.md + GUIDE.md, checklist.md, fix-templates.md,
                               state.py, probe.sh, jwt_scan.py
```

## Install

Put the tackle folder somewhere permanent — recommended `~/.local/share/tackle` (not inside an agent's skills folder) — then run its installer from there:

```bash
cd ~/.local/share/tackle
./install.sh             # detects your agents, shows a list, you pick
```

```
tackle — choose the agents to install for (✓ = detected on this machine):
   1) [✓] claude       Claude Code              → ~/.claude/skills
   2) [ ] codex        Codex CLI                → ~/.agents/skills
   3) [ ] gemini       Gemini CLI               → ~/.gemini/skills
   …
Enter = detected (1 6)  ·  numbers e.g. 1 3 5  ·  a = all  ·  q = quit
```

| Option | Effect |
|---|---|
| `--list` | Supported agents and which were detected |
| `--only codex,gemini` | Just those agents (ids from `--list`) |
| `-y` | No prompt: every detected agent |
| `--all` | Every agent in the list |
| `--dry-run` | Show what would change, change nothing |
| `--uninstall` | Remove tackle from the selected agents (the real files stay) |

What it does per agent:

- **Claude Code** — links the folder as a plugin: `~/.claude/skills/tackle` → tackle home. Commands: `/tackle:spec`, `/tackle:rework`, `/tackle:impl`, `/tackle:review`, `/tackle:analyse`, `/tackle:secaudit`.
- **Every other agent** (Codex, Gemini CLI, Antigravity, Cursor, opencode, Copilot CLI, Windsurf, Qwen Code, Kiro, Amp, Goose, Droid, Crush, Devin, Mistral Vibe, Roo, Junie, and anything reading `~/.agents/skills`) — writes small pointer skills, `tackle-spec`, `tackle-rework`, `tackle-impl`, `tackle-review`, `tackle-analyse`, `tackle-secaudit`, into that agent's global skills folder. Each one tells the agent to read the real `SKILL.md` in tackle home. Invoke them the way that agent invokes skills (e.g. `/tackle-spec PROJ-1234`, or "use tackle-spec for PROJ-1234").

Agents marked soft (Antigravity, Copilot, Roo, Junie, the shared `~/.agents/skills` folder) are shown but never pre-selected, because their presence can't be detected reliably. Pick them by number or `--only`.

The installer never overwrites a folder it did not create (it marks its own with `.tackle-shim`), and is safe to re-run. **Edit the real files in tackle home; every agent sees the change without reinstalling.** If you move tackle home, re-run the installer.

Manual alternative for Claude Code only: `ln -s ~/.local/share/tackle ~/.claude/skills/tackle`, then `claude plugin list | grep -A4 tackle` (expect `✔ loaded`). For one session without installing: `claude --plugin-dir ~/.local/share/tackle`.

**opencode** asks before reading files outside the project, so the first `tackle-*` call prompts for access to tackle home (and the ticket folder). To allow them once and for all, add to `~/.config/opencode/opencode.json`:

```json
"permission": {
  "external_directory": {
    "~/.local/share/tackle/**": "allow",
    "~/Documents/tickets/**": "allow"
  }
}
```

opencode also loads skills from `~/.claude/skills`, so with the Claude Code plugin installed it lists tackle twice (`spec`, `impl`… and `tackle-spec`, `tackle-impl`…). Both work. To keep only the `tackle-*` ones, set `export OPENCODE_DISABLE_CLAUDE_CODE_SKILLS=1` — note that it hides every Claude Code skill from opencode.

Linux, macOS and WSL. Native Windows is not supported.

## Requirements

| What | Needed for | How |
|---|---|---|
| Ticket tracker credentials | Fetching tickets (`spec`, `analyse`, and `review` for ticket context) | One tracker: **ClickUp** `CLICKUP_API_KEY` + `CLICKUP_TEAM_ID` · **Jira** `JIRA_BASE_URL` + `JIRA_EMAIL` + `JIRA_API_TOKEN` (Data Center: PAT in `JIRA_API_TOKEN`) · **GitHub** logged-in `gh` · **GitLab** logged-in `glab` · **Azure DevOps** `AZURE_DEVOPS_ORG` + `AZURE_DEVOPS_PROJECT` + `AZURE_DEVOPS_PAT` · **Linear** `LINEAR_API_KEY` · **YouTrack** `YOUTRACK_BASE_URL` + `YOUTRACK_TOKEN` — or `--tracker=local` to read a file / pasted text. The skill asks for what is missing. Details: [`references/trackers.md`](references/trackers.md). |
| `TACKLE_TRACKER` | Optional: default tracker when the ref does not say (e.g. `jira`) | Otherwise detected from the ref, a URL, or the one tracker with credentials |
| `FIGMA_PAT` | Optional: design mockups attached to the guide | Figma personal access token. Decline once to skip Figma. |
| `FIGMA_FILE_<PROJECT>` | Optional: default Figma file per project | e.g. `export FIGMA_FILE_SHOP=<file-key>` |
| `TICKET_DIR` | Optional: where ticket folders live | Defaults to `~/Documents/tickets` (or an existing `~/Documents/clickUp`) |
| `git` | Everything | — |
| `glab` or `gh` | `review` of an MR/PR by number | Read-only use only |
| Docker | Optional: local stack and DB for reproduction, seeds and test runs | — |
| Browser tooling | Optional: live UI checks in `analyse` (chrome-devtools or Playwright MCP) | Without it the UI level is reported `NOT RUN` |

Every call to the ticket tracker, Figma and the forge is read-only (HTTP GET; for Linear's GraphQL API, queries only). The skills never comment, approve, change a status or push.

## Common flags

| Flag | Skills | Meaning |
|---|---|---|
| `--ticket-dir=<path>` | all | Ticket store instead of `$TICKET_DIR` |
| `--tracker=<id>` | spec, analyse | `clickup`, `jira`, `github`, `gitlab`, `azure`, `linear`, `youtrack` or `local`, when the ref alone does not say |
| `--lang=<code>` | spec, review, analyse | Language of the written documents (`review` accepts a list, e.g. `en,fr`) |
| `--base-branch=<branch>` / `--base=` | spec, analyse / review | Base branch instead of auto-detection |
| `--context=<tokens>` | spec, impl, review, analyse, secaudit | Override the measured window (`128k`, `1m`) |
| `--depth=quick\|normal\|deep` | review | How hard to verify findings |
| `--post[=summary\|inline]` | review | Also publish the review on the MR/PR (comments only, never approve): `inline` posts one batch per reviewed unit as it goes, each previewed and confirmed; `summary` one comment at the end. Default: file only |
| `--post-from=<pass\|file>` | review | Post an existing review file (pass number, `latest` or path) to the MR/PR without reviewing again; findings fixed since are skipped, moved lines re-anchored, one preview + confirmation |
| `--fresh` | review | Ignore an unfinished review checkpoint and start over (nothing is posted twice) |
| `--levels=unit,it,ui` | analyse | Which test levels to run |
| `--spec[=openspec\|speckit]` | spec, analyse | Use an OpenSpec / Spec Kit setup present in the repo |
| `--clarify` | spec | Ask the top open questions before writing the guide |
| `--restart` / `--redo=<phase>` | spec | Ignore the checkpoint / redo one phase onward |

See each `skills/*/SKILL.md` for the full parameter table.
