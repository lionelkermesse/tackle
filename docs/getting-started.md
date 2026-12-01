---
title: Getting started
nav_order: 2
---

# Getting started
{: .no_toc }

From zero to your first implementation guide and your first review in about ten minutes.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

---

## Requirements

- **Linux, macOS or WSL** (native Windows is not supported: the skills use `ln -s`, `bash` and POSIX tools).
- **git**, and one **AI coding agent** that can run shell commands and read/write files — Claude Code, Codex CLI, Gemini CLI, Cursor, opencode, Copilot CLI… ([full list](reference/layout.md#supported-agents)).
- **Access to your ticket tracker** — an API token or a logged-in CLI. tackle asks for what is missing on first use. → [Trackers and credentials](guides/trackers.md)
- Optional: **`gh`** or **`glab`** to review MRs/PRs by number, **Docker** for the local database, a **Figma** token for mockups, browser tooling (chrome-devtools or Playwright MCP) for live UI checks in `analyse`.

## 1. Get tackle

Clone it into a permanent folder — **not** inside an agent's skills folder. `~/.local/share/tackle` is the convention:

```bash
git clone https://github.com/lionelkermesse/tackle.git ~/.local/share/tackle
```

No git? Download the latest release archive from the [releases page](https://github.com/lionelkermesse/tackle/releases) and unpack it there.

## 2. Install it for your agents

```bash
cd ~/.local/share/tackle
./install.sh             # detects your agents, shows a list, you pick
```

| Option | Effect |
|---|---|
| `--list` | Supported agents and which were detected |
| `--only codex,gemini` | Just those agents (ids from `--list`) |
| `-y` | No prompt: every detected agent |
| `--all` | Every agent in the list |
| `--dry-run` | Show what would change, change nothing |
| `--uninstall` | Remove tackle from the selected agents (the real files stay) |

What it does:

- **Claude Code** — links the folder as a plugin: `~/.claude/skills/tackle` → tackle home. The commands are `/tackle:spec`, `/tackle:rework`, `/tackle:impl`, `/tackle:review`, `/tackle:analyse`, `/tackle:secaudit`.
- **Every other agent** — writes small pointer skills (`tackle-spec`, `tackle-rework`, `tackle-impl`, `tackle-review`, `tackle-analyse`, `tackle-secaudit`) into that agent's global skills folder. Each one tells the agent to read the real `SKILL.md` in tackle home.

The installer never overwrites a folder it did not create (it marks its own with `.tackle-shim`) and is safe to re-run. **Edit or update the real files in tackle home; every agent sees the change without reinstalling.** If you move tackle home, re-run the installer.

{: .note }
Agents whose presence cannot be detected reliably (Antigravity, Copilot, Roo, Junie, the shared `~/.agents/skills` folder) are listed but never pre-selected. Pick them by number or with `--only`.

### Claude Code in one step

Claude Code 2.1.275 or later can install tackle straight from this repository's marketplace — no clone, no installer:

```text
/plugin install tackle --marketplace lionelkermesse/tackle
```

This covers Claude Code only; use the clone and `./install.sh` for the other agents.

### Claude Code without the installer

```bash
ln -s ~/.local/share/tackle ~/.claude/skills/tackle      # permanent
claude --plugin-dir ~/.local/share/tackle                  # one session only
```

### opencode

opencode asks before reading files outside the project, so the first `tackle-*` call prompts for access. To allow tackle home and your ticket folder once and for all, add to `~/.config/opencode/opencode.json`:

```json
"permission": {
  "external_directory": {
    "~/.local/share/tackle/**": "allow",
    "~/Documents/tickets/**": "allow"
  }
}
```

opencode also loads skills from `~/.claude/skills`, so with the Claude Code plugin installed it lists tackle twice. Both work; `export OPENCODE_DISABLE_CLAUDE_CODE_SKILLS=1` keeps only the `tackle-*` ones (and hides every other Claude Code skill from opencode).

## 3. Your first guide

Open your agent **inside the repository the ticket is about**, then:

```text
/tackle:spec PROJ-1234
```

(In other agents: `/tackle-spec PROJ-1234`, or *"use tackle-spec for PROJ-1234"*.)

What happens:

1. **Discover** — the repo's stack, build and test commands, base branch, commit convention, local credentials.
2. **Fetch** — the ticket, its comments, every attachment (read, not just downloaded), linked tickets, Figma mockups. The first time, it asks where ticket folders live (default `~/Documents/tickets`) and for missing credentials.
3. **Branch** — creates `PROJ-1234` from the up-to-date base branch (or `PROJ-1234-v2` if round 1 was already pushed). With uncommitted changes in your directory, it does this in a git worktree instead.
4. **Database** — starts the local stack if needed and looks at the real tables.
5. **Research** — numbered requirements, then the exact code at every edit site.
6. **Guide** — written part by part, then audited: every code step has a real before/after block, every requirement is covered by a step and a test.

Open the result in your IDE at `.idea/tackle/PROJ-1234/implementation-guide.md` (a symlink to the ticket folder), or apply it:

```text
/tackle:impl PROJ-1234
```

## 4. Your first review

```text
/tackle:review 42            # MR/PR !42 / #42
/tackle:review               # the branch you are on
```

The findings appear in `~/Documents/tickets/PROJ-1234/review-MR42-0.en.md` while the review runs. Nothing is posted unless you add `--post` — and even then, you confirm each batch.

## Next steps

- [Commands](commands/index.md) — every flag and example
- [Local and small models](guides/context-window.md) — if you run a 128k model
- [Resume and checkpoints](guides/resume.md) — what to do when a run stops
