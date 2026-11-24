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

## Install

The plugin must keep this layout:

```
tackle/
├── .claude-plugin/plugin.json
├── references/context-budget.md
└── skills/
    ├── spec/SKILL.md
    ├── impl/SKILL.md
    ├── review/SKILL.md
    └── analyse/SKILL.md
```

1. Put the folder at `~/.agents/skills/tackle` (any path works).
2. Link it into Claude Code's skills folder. Claude Code loads any folder there that has `.claude-plugin/plugin.json` as a plugin, so there is no marketplace or install command:
   ```bash
   mkdir -p ~/.claude/skills
   ln -s ~/.agents/skills/tackle ~/.claude/skills/tackle
   ```
3. Check it loaded:
   ```bash
   claude plugin list | grep -A4 tackle      # expect: ✔ loaded
   ```

After editing a `SKILL.md`, start a new session or run `/reload-plugins`. For one session only, without the link: `claude --plugin-dir ~/.agents/skills/tackle`.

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
