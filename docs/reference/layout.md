---
title: Project layout
parent: Reference
nav_order: 2
---

# Project layout
{: .no_toc }

1. TOC
{:toc}

---

## This repository

```text
tackle/
├── .claude-plugin/plugin.json      Claude Code plugin manifest (name, version)
├── .claude-plugin/marketplace.json one-step install: /plugin install tackle --marketplace lionelkermesse/tackle
├── install.sh                      the installer for every agent
├── skills/                         one folder per command — each SKILL.md is self-contained
│   ├── spec/                       SKILL.md is a router; one file per phase, read only when run
│   │   ├── SKILL.md
│   │   ├── appendix-api.md         download and Figma recipes
│   │   └── phases/01-discover.md … 08-finish.md
│   ├── rework/SKILL.md             routes to spec with mode rework
│   ├── tickets/SKILL.md            lists the tickets assigned to you
│   ├── impl/SKILL.md
│   ├── review/SKILL.md · verify.md  verify.md is read only with --verify
│   ├── analyse/SKILL.md
│   └── secaudit/                   SKILL.md, GUIDE.md, checklist.md (155 controls),
│                                   fix-templates.md, state.py, probe.sh, jwt_scan.py
├── references/                     shared by several skills
│   ├── context-budget.md           the inline-or-delegate rule
│   ├── permissions.md              preflight and what to do when an action is refused
│   ├── trackers.md                 one read-only adapter per tracker
│   └── worktree.md                 working on another branch without touching yours
├── docs/                           this documentation site (GitHub Pages)
├── assets/                         logo and graphics
├── README.md (+ .fr, .de, .es)
├── CHANGELOG.md · CONTRIBUTING.md · LICENSE
```

The skills are plain Markdown and name no assistant-specific tool as a requirement: where a skill says *subagent*, it means whatever the agent offers (Claude Code's `Agent`, Codex sub-tasks…), and without one the checkpointed-inline mode applies.

## Supported agents

`./install.sh --list` shows this list and what it detected on your machine.

| Id | Agent | Installs into | Invoked as |
|---|---|---|---|
| `claude` | Claude Code | `~/.claude/skills/tackle` (plugin link) | `/tackle:spec` |
| `codex` | Codex CLI | `~/.agents/skills` | `tackle-spec` |
| `gemini` | Gemini CLI | `~/.gemini/skills` | `tackle-spec` |
| `antigravity` | Google Antigravity | `~/.gemini/config/skills` | `tackle-spec` |
| `cursor` | Cursor | `~/.cursor/skills` | `tackle-spec` |
| `opencode` | opencode | `~/.config/opencode/skills` | `tackle-spec` |
| `copilot` | GitHub Copilot CLI | `~/.copilot/skills` | `tackle-spec` |
| `windsurf` | Windsurf | `~/.codeium/windsurf/skills` | `tackle-spec` |
| `qwen` | Qwen Code | `~/.qwen/skills` | `tackle-spec` |
| `kiro` | Kiro CLI | `~/.kiro/skills` | `tackle-spec` |
| `amp` | Sourcegraph Amp | `~/.config/agents/skills` | `tackle-spec` |
| `goose` | Block Goose | `~/.config/goose/skills` | `tackle-spec` |
| `droid` | Factory Droid | `~/.factory/skills` | `tackle-spec` |
| `crush` | Crush | `~/.config/crush/skills` | `tackle-spec` |
| `devin` | Devin (terminal) | `~/.config/devin/skills` | `tackle-spec` |
| `vibe` | Mistral Vibe | `~/.vibe/skills` | `tackle-spec` |
| `roo` | Roo Code | `~/.roo/skills` | `tackle-spec` |
| `junie` | JetBrains Junie | `~/.junie/skills` | `tackle-spec` |
| `universal` | Other agents reading `~/.agents/skills` (Cline, Warp, Zed, Pi…) | `~/.agents/skills` | `tackle-spec` |

Every non-Claude install is a set of seven small pointer skills (`tackle-tickets`, `tackle-spec`, `tackle-rework`, `tackle-impl`, `tackle-review`, `tackle-analyse`, `tackle-secaudit`) that tell the agent to read the real `SKILL.md` in tackle home — so an update of tackle home reaches every agent at once.

## A ticket folder

```text
~/Documents/tickets/PROJ-1234-v2/
├── PROJ-1234.md · comments.md · related-tickets.md · ticket-fingerprint.txt
├── attachments/<tracker>/ · attachments/figma/ · attachments.md
├── spec-progress.md · context.md · db.md
├── requirements.md · questions.md · ticket-delta.md
├── research/backend.md · frontend.md · tests.md · reuse.md · conflicts.md · repro.md
├── guide-parts/ · implementation-guide.md · audit.md
├── seed.sh · seed.sql
├── progress.md                                  /tackle:impl
├── review-MR42-0.en.md · review-MR42-1.en.md    /tackle:review
└── analysis-report.md · analysis-evidence.md    /tackle:analyse
```

Delete the folder once the ticket is merged — it is a working space, not an archive.
