# tackle

A ticket workflow for AI coding agents, packaged as a Claude Code plugin. It turns a tracker ticket into an implementation guide, applies the guide, reviews the change, and audits an existing implementation against its specification.

The skills are plain Markdown and name no assistant-specific tool as a requirement, so other agents that read `SKILL.md` files can follow them too.

## Commands

| Command | What it does | Edits code? |
|---|---|---|
| `/tackle:spec <REF> [new\|review]` | Fetches the ticket, analyses the codebase and writes a step-by-step `implementation-guide.md` (Why → What, before/after code blocks, tests, manual test plan, commit message). Creates the ticket branch. | No |
| `/tackle:impl <REF>` | Applies that guide step by step, builds, runs the tests and reports what is left. Resumes from `progress.md` after a crash. | **Yes** — never commits |
| `/tackle:review <MR\|branch\|REF>` | Reviews a merge/pull request or branch against its ticket. Every finding comes with a fix snippet. Writes `review-MR<n>.<lang>.md`. Never posts to the forge. | No |
| `/tackle:analyse <REF>` | Audits how complete and correct an implementation is: spec items, timeline, test pyramid, live UI walk, hours remaining, open questions. Writes `analysis-report.md`. Also reached through `/tackle:spec <REF> analyse`. | No |

Typical flow: `spec` → `impl` → `review` → you commit. Use `analyse` when something already exists and you need to know where it stands.

## Context-window aware

`impl`, `review` and `analyse` measure the model's context window before the heavy work (from `--context=`, the runtime, or the env, defaulting to 128k) and estimate the size of the job. A job that fits runs in one pass. A bigger one is split across fresh subagents sized to the window, with checkpoints in the ticket folder so nothing is lost if one dies. The rules are in [`references/context-budget.md`](references/context-budget.md).

## Where things go

Everything for one ticket lives in one folder outside the repo, `$TICKET_DIR/<REF>` (default `~/Documents/clickUp/<REF>`), with `<REF>-v2`, `-v3`, … for later rounds. A symlink at `<repo>/.idea/tackle/<folder>` lets the IDE browse it. Nothing tackle writes is meant to be committed.

## Files

```
tackle/
├── README.md
├── install.sh                     (chmod +x after copying)
├── .claude-plugin/plugin.json
├── references/context-budget.md
└── skills/
    ├── spec/SKILL.md
    ├── impl/SKILL.md
    ├── review/SKILL.md
    └── analyse/SKILL.md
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

- **Claude Code** — links the folder as a plugin: `~/.claude/skills/tackle` → tackle home. Commands: `/tackle:spec`, `/tackle:impl`, `/tackle:review`, `/tackle:analyse`.
- **Every other agent** (Codex, Gemini CLI, Antigravity, Cursor, opencode, Copilot CLI, Windsurf, Qwen Code, Kiro, Amp, Goose, Droid, Crush, Devin, Mistral Vibe, Roo, Junie, and anything reading `~/.agents/skills`) — writes four small pointer skills, `tackle-spec`, `tackle-impl`, `tackle-review`, `tackle-analyse`, into that agent's global skills folder. Each one tells the agent to read the real `SKILL.md` in tackle home. Invoke them the way that agent invokes skills (e.g. `/tackle-spec PROJ-1234`, or "use tackle-spec for PROJ-1234").

Agents marked soft (Antigravity, Copilot, Roo, Junie, the shared `~/.agents/skills` folder) are shown but never pre-selected, because their presence can't be detected reliably. Pick them by number or `--only`.

The installer never overwrites a folder it did not create (it marks its own with `.tackle-shim`), and is safe to re-run. **Edit the real files in tackle home; every agent sees the change without reinstalling.** If you move tackle home, re-run the installer.

Manual alternative for Claude Code only: `ln -s ~/.local/share/tackle ~/.claude/skills/tackle`, then `claude plugin list | grep -A4 tackle` (expect `✔ loaded`). For one session without installing: `claude --plugin-dir ~/.local/share/tackle`.

Linux, macOS and WSL. Native Windows is not supported.

## Requirements

| What | Needed for | How |
|---|---|---|
| `CLICKUP_API_KEY`, `CLICKUP_TEAM_ID` | Fetching tickets (`spec`, `analyse`, and `review` for ticket context) | Personal ClickUp token, exported in your shell rc. The skill asks for it if missing. |
| `FIGMA_PAT` | Optional: design mockups attached to the guide | Figma personal access token. Decline once to skip Figma. |
| `FIGMA_FILE_<PROJECT>` | Optional: default Figma file per project | e.g. `export FIGMA_FILE_SHOP=<file-key>` |
| `TICKET_DIR` | Optional: where ticket folders live | Defaults to `~/Documents/clickUp` |
| `git` | Everything | — |
| `glab` or `gh` | `review` of an MR/PR by number | Read-only use only |
| Docker | Optional: local stack and DB for reproduction, seeds and test runs | — |
| Browser tooling | Optional: live UI checks in `analyse` (chrome-devtools or Playwright MCP) | Without it the UI level is reported `NOT RUN` |

Every call to ClickUp, Figma and the forge is read-only (HTTP GET). The skills never comment, approve, change a status or push.

## Common flags

| Flag | Skills | Meaning |
|---|---|---|
| `--ticket-dir=<path>` | all | Ticket store instead of `$TICKET_DIR` |
| `--lang=<code>` | spec, review, analyse | Language of the written documents (`review` accepts a list, e.g. `en,fr`) |
| `--base-branch=<branch>` / `--base=` | spec, analyse / review | Base branch instead of auto-detection |
| `--context=<tokens>` | impl, review, analyse | Override the measured window (`128k`, `1m`) |
| `--depth=quick\|normal\|deep` | review | How hard to verify findings |
| `--levels=unit,it,ui` | analyse | Which test levels to run |
| `--spec[=openspec\|speckit]` | spec, analyse | Use an OpenSpec / Spec Kit setup present in the repo |

See each `skills/*/SKILL.md` for the full parameter table.
