<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="tackle" width="420">
  </picture>
</p>

<p align="center">
  <b>From ticket to merged code — with any AI coding agent, even a local model with a 128k context window.</b><br>
  Turn a tracker ticket into a step-by-step implementation guide, apply it, review the change and audit it.<br>
  Plain-Markdown skills. Resumable. Read-only on your tracker. Nothing AI-related ever reaches your git history.
</p>

<p align="center">
  <a href="https://github.com/lionelkermesse/tackle/releases"><img alt="Release" src="https://img.shields.io/github/v/release/lionelkermesse/tackle?color=6366F1&label=release"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-14B8A6"></a>
  <a href="https://github.com/lionelkermesse/tackle/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/lionelkermesse/tackle?color=FBBF24"></a>
  <a href="https://github.com/lionelkermesse/tackle/commits"><img alt="Last commit" src="https://img.shields.io/github/last-commit/lionelkermesse/tackle?color=64748B"></a>
  <img alt="Agents" src="https://img.shields.io/badge/agents-19%2B-6366F1">
  <img alt="Trackers" src="https://img.shields.io/badge/trackers-8-14B8A6">
  <img alt="Runs on local models" src="https://img.shields.io/badge/runs%20on-local%20LLMs-22C55E">
  <img alt="Context" src="https://img.shields.io/badge/context-128k%20→%201M-0EA5E9">
  <a href="https://lionelkermesse.github.io/tackle/"><img alt="Docs" src="https://img.shields.io/badge/docs-online-0F172A"></a>
</p>

<p align="center">
  <b>English</b> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.es.md">Español</a>
</p>

<p align="center">
  <a href="#-quick-start">Quick start</a> ·
  <a href="#-commands">Commands</a> ·
  <a href="#%EF%B8%8F-how-it-works">How it works</a> ·
  <a href="#-also-runs-on-local-models-with-a-small-context">Local models</a> ·
  <a href="https://lionelkermesse.github.io/tackle/">Documentation</a> ·
  <a href="CHANGELOG.md">Changelog</a> ·
  <a href="#-faq">FAQ</a>
</p>

<p align="center">
  <img src="assets/demo.svg" alt="Example session: /tackle:spec runs, is interrupted, and resumes where it stopped" width="860">
</p>

---

## ✨ What is tackle?

**tackle** is a set of seven skills that take a ticket from your tracker all the way to reviewed code:

| | Command | What you get |
|---|---|---|
| 📋 | `/tackle:tickets` | The **tickets assigned to you**, with where each stands in tackle and the command to run next. |
| 📝 | `/tackle:spec PROJ-1234` | A novice-friendly **implementation guide**: why each change, then the exact before/after code, tests, a manual test plan and the commit message. Plus the ticket branch. |
| 🔁 | `/tackle:rework PROJ-1234` | For a ticket QA sent back: **reproduce the defect first**, then a guide for the fix on the next round branch (`-v2`, `-v3`…). |
| 🛠️ | `/tackle:impl PROJ-1234` | The guide **applied** step by step, built and tested. Never commits. |
| 🔍 | `/tackle:review 42` | A **code review** of an MR/PR or branch: every finding verified, each with a fix snippet. Optionally posted as comments. |
| 📊 | `/tackle:analyse PROJ-1234` | An **implementation audit**: what is done, what is missing, test pyramid, timeline, hours left. |
| 🛡️ | `/tackle:secaudit ./repo` | A **security audit** against 155 controls (OWASP Top 10, API Top 10, ASVS, CWE) with a fix and a test per flaw. |

It works with whatever model your agent runs — Claude, GPT, Gemini or a local model — and holds up under real-world constraints: context windows as small as 128k tokens, long tickets with attachments, sessions that get interrupted, and workplaces where **no AI file may ever be committed**.

### 🏠 Also runs on local models with a small context

tackle works with frontier and local models alike. Where most agent workflows need a frontier model's huge window, tackle also runs well on a **128k-token Qwen3-Coder served by vLLM** — a model that used to die halfway through a long ticket with *"Context limit reached"*. Everything in tackle is designed so that does not happen:

| Problem on a small window | What tackle does |
|---|---|
| The instructions alone eat the window | `spec` is a small router plus one file per phase, loaded only when that phase runs (about 10–14k tokens at a time instead of ~36k for the whole skill) |
| One big job does not fit | Each command measures the window, estimates the work, and splits it across **fresh subagents sized to the window** — or works in one pass when it fits |
| A compaction wipes what the model learned | Research, requirements, findings and progress are **written to files as they are produced**; later steps read the files, not the model's memory |
| The session dies anyway | Run the same command again: it **resumes at the first unfinished step** |
| One rabbit hole burns the whole budget | Every check has a **cap** (e.g. 5 tool calls per review finding); what cannot be settled is reported with the command to settle it |
| Build and test logs flood the context | Output goes to a log file; only the exit code and the error lines are read |

The same skills scale up untouched: on a 1M-token frontier model they simply run in one pass. → [Local and small models](docs/guides/context-window.md)

### Why tackle?

- 🏠 **Any model, any window.** A frontier model or a 128k-token local one: every skill measures the window and either works in one pass or splits the job across fresh subagents. No more *"Context limit reached"* halfway through — and on a 1M frontier model it just runs in one pass.
- 💾 **Everything is a file, so everything resumes.** Each phase writes its result to the ticket folder before the next starts. Interrupt, compact or crash — run the same command again and it continues at the first unfinished step.
- 🧾 **Code, not prose.** Guides show real before/after code read from your files, and real test code — never *"add a field to X"*. A self-audit gate rejects a guide that does not.
- 🎯 **Traceable.** Requirements are numbered (`R1…Rn`, GIVEN/WHEN/THEN); every guide step and test says which one it `Covers:`, and the audit fails if a requirement has no step or no test.
- 🔒 **Safe by default.** Read-only on the tracker, Figma and the forge. Never commits, never pushes. Reviews post comments only when you pass `--post` and say yes to the preview.
- 🙈 **No AI trace in your repo.** Ticket folders live outside the repo (symlinked into the IDE), and a global git hook refuses any commit that stages an AI file.
- 🤝 **Agent-agnostic.** Plain Markdown that names no assistant-specific tool. One installer wires it into Claude Code, Codex, Gemini CLI, Cursor, opencode, Copilot CLI and [13 more](#-works-with).

---

## 🚀 Quick start

**1. Get it** — any permanent folder works; `~/.local/share/tackle` is the convention:

```bash
git clone https://github.com/lionelkermesse/tackle.git ~/.local/share/tackle
```

**2. Install it** for the agents on your machine — the installer detects them and lets you pick:

```bash
cd ~/.local/share/tackle && ./install.sh
```

```text
tackle — choose the agents to install for (✓ = detected on this machine):
   1) [✓] claude       Claude Code              → ~/.claude/skills
   2) [ ] codex        Codex CLI                → ~/.agents/skills
   6) [✓] opencode     opencode                 → ~/.config/opencode/skills
   …
Enter = detected (1 6)  ·  numbers e.g. 1 3 5  ·  a = all  ·  q = quit
```

> [!NOTE]
> **Claude Code only?** Install it in one step, without cloning:
>
> ```text
> /plugin install tackle --marketplace lionelkermesse/tackle
> ```
>
> The clone + installer above also covers every other agent.

**3. Use it** — in Claude Code:

```text
/tackle:spec PROJ-1234
```

In other agents, call the `tackle-spec` skill the way that agent calls skills (`/tackle-spec PROJ-1234`, or *"use tackle-spec for PROJ-1234"*).

The first run asks for your tracker credentials if they are missing, keeps them in your shell profile, and never asks again. **Update** later with `git pull` — every agent sees the change without reinstalling.

> [!TIP]
> Running a local model? Tell tackle its real window once — `--context=128k` — or let it read it from your agent. See [Local and small models](docs/guides/context-window.md).

---

## 🔄 The workflow

```mermaid
flowchart LR
    T[("🎫 Ticket")] --> S["/tackle:spec"]
    S --> G["📄 implementation-guide.md<br/>+ branch"]
    G --> I["/tackle:impl"]
    I --> C["💻 code changes"]
    C --> R["/tackle:review"]
    R --> Y(["✅ you commit"])
    Q{{"QA sends it back"}} --> RW["/tackle:rework"]
    RW --> G
    C -. "where does it stand?" .-> A["/tackle:analyse"]
```

Use `analyse` when something already exists and you need to know where it stands, and `secaudit` for a security audit of a whole repository.

> [!IMPORTANT]
> `/tackle:review` is a **code review** of a branch or MR/PR. `/tackle:rework` is for a **ticket** QA sent back: it reproduces the defect and writes a new guide for the fix. They are different jobs.

---

## 🧭 Commands

### `/tackle:spec` — ticket → implementation guide

```text
/tackle:spec PROJ-1234                      # detects new vs. rework from the comments
/tackle:spec PROJ-1234 --lang=fr            # write the guide in French
/tackle:spec PROJ-1234 --clarify            # ask me the top open questions first
/tackle:spec PROJ-1234 --base-branch=develop
/tackle:spec PROJ-1234 --redo=guide         # keep the research, rewrite the guide
```

Fetches the ticket with its comments, attachments (PDF, Word, Excel, screenshots), linked tickets and Figma mockups; inspects the codebase and the local database; then writes an 11-section guide: mental model · reproduction (rework) · open questions · overview with a requirement coverage matrix · backend steps · frontend steps · automated tests · seed data · manual test plan · commit & PR · troubleshooting. → [Full reference](docs/commands/spec.md)

### `/tackle:rework` — a ticket that came back

```text
/tackle:rework PROJ-1234
```

Same engine as `spec`, mode fixed to rework: the defect is reproduced from the tester's steps (or live, or explicitly marked *unverified*), the regression test comes first, and the guide lands on the next round branch so the previous round stays untouched. → [Reference](docs/commands/rework.md)

### `/tackle:impl` — apply the guide

```text
/tackle:impl PROJ-1234
/tackle:impl PROJ-1234 --only=§5           # backend only
```

Applies every step, runs the build lines and the tests, ticks a checkpoint after each step, and reports what is left for you (manual tests, seeds, open questions). If another branch is checked out, it works in a **git worktree** instead of switching yours. → [Reference](docs/commands/impl.md)

### `/tackle:review` — code review

```text
/tackle:review 42                           # MR/PR number (or its URL)
/tackle:review                              # the current branch
/tackle:review 42 --lang=en,fr --depth=deep
/tackle:review 42 --post                    # also post the findings, batch by batch, after a preview
/tackle:review 42 --post-from=latest        # post an existing review file, no new review
/tackle:review 42 --verify                  # were the findings fixed? any regression?
```

Reviews unit by unit and writes each finding to `review-MR42-<pass>.en.md` **as soon as it is verified** — the file grows while you watch. Every check has a cap, so one doubtful finding cannot stall the run. Each re-run is a new numbered pass; the previous pass's findings are re-checked first. → [Reference](docs/commands/review.md)

### `/tackle:analyse` — implementation audit

```text
/tackle:analyse PROJ-1234 --levels=unit,it,ui
```

Distils the spec into verifiable items, runs the test pyramid, walks the live UI, rebuilds the ticket's status timeline, and estimates the hours left plus the questions for the PO/BA. → [Reference](docs/commands/analyse.md)

### `/tackle:secaudit` — security audit

```text
/tackle:secaudit https://github.com/acme/shop.git -b main
/tackle:secaudit ./shop --live              # also probe a locally running instance
/tackle:secaudit ./shop --verify            # re-check whether the findings are fixed
```

Any stack (Java/Kotlin, Node/TypeScript, Python, .NET, Go, Ruby, PHP; React, Angular, Vue, Svelte), any OAuth/OIDC identity provider. Every finding gets the attack it enables, a before/after fix, a regression test and an executable check. → [Reference](docs/commands/secaudit.md)

---

## 🧩 Works with

<table>
<tr><td valign="top" width="50%">

**AI agents** — one installer, auto-detected

| Agent | Installed as |
|---|---|
| Claude Code | native plugin (`/tackle:spec`) |
| Codex CLI · Gemini CLI · Antigravity | `tackle-*` skills |
| Cursor · Windsurf · Roo Code | `tackle-*` skills |
| opencode · Crush · Goose · Amp | `tackle-*` skills |
| GitHub Copilot CLI · JetBrains Junie | `tackle-*` skills |
| Qwen Code · Kiro · Factory Droid | `tackle-*` skills |
| Devin (terminal) · Mistral Vibe | `tackle-*` skills |
| Anything reading `~/.agents/skills` | Cline, Warp, Zed, Pi… |

</td><td valign="top" width="50%">

**Ticket trackers** — read-only

| Tracker | Access |
|---|---|
| Jira | Cloud and Data Center |
| GitHub Issues | via `gh` |
| GitLab Issues | via `glab` |
| Azure DevOps Boards | PAT |
| Linear | GraphQL, queries only |
| ClickUp | API token |
| YouTrack | token |
| Local file / pasted text | `--tracker=local` |

**Also:** Figma (mockups) · GitHub and GitLab MRs/PRs · OpenSpec and Spec Kit (optional).

</td></tr>
</table>

Linux, macOS and WSL. Native Windows is not supported.

---

## ⚙️ How it works

### Everything is a file

One folder per ticket **round**, outside the repo, symlinked into your IDE at `<repo>/.idea/tackle/<folder>`:

```text
~/Documents/tickets/PROJ-1234-v2/
├── PROJ-1234.md · comments.md · related-tickets.md     ticket cache (refreshed every run)
├── attachments/{jira,figma}/ · attachments.md           every file downloaded and read
├── spec-progress.md                                     checkpoint: what is done, what was decided
├── context.md · db.md                                   project and database facts
├── requirements.md · questions.md                       R1…Rn with scenarios · Q1…Qn with defaults
├── research/backend.md · frontend.md · tests.md …       the exact code at every edit site
├── guide-parts/ → implementation-guide.md · audit.md    the guide, written part by part, then checked
├── progress.md                                          impl checkpoint
└── review-MR42-0.en.md · review-MR42-1.en.md            one file per review pass
```

That is what makes every run **resumable**: a phase is done only when its file exists and passes its check. A new comment on the ticket updates only the requirements it touches and rewrites only the guide parts that cover them. Fill an `Answer:` line in `questions.md`, re-run, and only the affected parts change.

### Context-window aware

```mermaid
flowchart LR
    W["measure window W<br/>--context → agent → env → 128k"] --> E["estimate the work E"]
    E --> D{"fits in 60% of W?"}
    D -- yes --> IN["one pass, inline"]
    D -- "no, subagents available" --> DL["fresh subagents,<br/>batches sized to W"]
    D -- "no subagents" --> CP["checkpointed inline:<br/>stop at ~70%, re-run resumes"]
```

The orchestrator keeps only the checkpoint and the workers' five-line replies; the workers read files, never the orchestrator's memory. Details: [references/context-budget.md](references/context-budget.md).

### Safety

| Area | Rule |
|---|---|
| Tracker, Figma, forge | **read-only** — HTTP GET (Linear: GraphQL queries only) |
| Your git history | tackle never commits, pushes, force-pushes or rebases a published branch |
| Your checkout | never switched: another branch is handled in a git worktree |
| Posting reviews | only with `--post` / `--post-from`, comments only, after you confirm the exact preview |
| AI files | kept outside the repo; a global pre-commit hook refuses commits that stage them |
| Database | containers may be started; volumes and data are never deleted |

---

## 🔧 Configuration

| Variable | Purpose |
|---|---|
| `TICKET_DIR` | Where ticket folders live (default `~/Documents/tickets`) |
| `TACKLE_TRACKER` | Default tracker when the ref does not say (`jira`, `github`…) |
| Tracker credentials | e.g. `JIRA_BASE_URL` + `JIRA_EMAIL` + `JIRA_API_TOKEN`, a logged-in `gh` / `glab`, `LINEAR_API_KEY`… — asked for on first use. [All trackers](docs/guides/trackers.md) |
| `FIGMA_PAT`, `FIGMA_FILE_<PROJECT>` | Optional: design mockups in the guide |

| Common flag | Commands | Meaning |
|---|---|---|
| `--lang=<code>` | spec, rework, review, analyse | Language of the documents (`review` takes a list: `en,fr`) |
| `--context=<tokens>` | all | Override the measured window (`128k`, `1m`) |
| `--ticket-dir=<path>` | all | Ticket store for this run |
| `--tracker=<id>` | spec, rework, analyse | Force the tracker |
| `--base-branch=<branch>` | spec, rework, analyse | Base branch instead of detection |
| `--spec[=openspec\|speckit]` | spec, rework, analyse | Also write OpenSpec / Spec Kit artifacts |
| `--restart`, `--redo=<phase>` | spec, rework | Ignore the checkpoint / redo one phase onward |

Every flag of every command: [docs/reference/flags.md](docs/reference/flags.md).

---

## 🧱 Works alongside OpenSpec and Spec Kit

tackle borrows ideas from spec-driven tools — state kept in files, numbered requirements with GIVEN/WHEN/THEN scenarios, a clarify step — and adds what a ticket-driven team needs on top: the tracker ticket as the starting point (comments, attachments, linked tickets), real before/after code in the guide, code review and audits, and a hard budget for small context windows.

If your repo already uses [OpenSpec](https://github.com/Fission-AI/OpenSpec) or [Spec Kit](https://github.com/github/spec-kit), pass `--spec=openspec` or `--spec=speckit`: tackle also writes the change or feature folder in that tool's own format, validated with its own CLI, and never runs its apply or implement commands for you.

---

## ❓ FAQ

<details>
<summary><b>Does tackle edit my code?</b></summary>

Only `/tackle:impl` does, and only what the guide says. It never stages, commits or pushes — you review the diff and commit. Every other command is read-only on your source.
</details>

<details>
<summary><b>My local model keeps hitting "Context limit reached". Will tackle help?</b></summary>

Yes. Pass `--context=128k` (or let tackle read your agent's window): long jobs are split across subagents or checkpointed. If a run still stops, run the same command again and it resumes. See [Local and small models](docs/guides/context-window.md).
</details>

<details>
<summary><b>Can it post on my merge request without asking?</b></summary>

No. Posting needs `--post` or `--post-from` on the command line **and** your yes to the exact preview, batch by batch. It posts comments only — never an approval, a label, a resolved thread or a merge.
</details>

<details>
<summary><b>Will AI files end up in my repository?</b></summary>

No. Ticket folders live outside the repo and are only symlinked under an ignored path. `/tackle:spec` installs a global pre-commit guard that refuses any commit staging `.claude/`, `CLAUDE.md`, `AGENTS.md`, `openspec/`, `.idea/tackle/` and similar paths.
</details>

<details>
<summary><b>Which language are the guides written in?</b></summary>

English by default; any language with `--lang` (`--lang=fr`, `--lang=de`…). Code, paths, commands and commit messages are never translated.
</details>

<details>
<summary><b>How do I update or uninstall?</b></summary>

Update: `git pull` in the tackle folder. Uninstall: `./install.sh --uninstall` — the real files stay where they are.
</details>

More in the [documentation](https://lionelkermesse.github.io/tackle/).

---

## 📚 Documentation

| Page | What it covers |
|---|---|
| [Getting started](docs/getting-started.md) | Install, first ticket, first review |
| [Commands](docs/commands/index.md) | One page per command, every flag, worked examples |
| [Local and small models](docs/guides/context-window.md) | Running tackle on a 128k local model |
| [Resume and checkpoints](docs/guides/resume.md) | What is saved where, and how a run continues |
| [Trackers and credentials](docs/guides/trackers.md) | Setting up Jira, GitHub, GitLab, Linear… |
| [Safety model](docs/guides/safety.md) | What tackle will and will not touch |
| [Flags](docs/reference/flags.md) · [Project layout](docs/reference/layout.md) | Every flag · every file of this repository |

## 🤝 Contributing

Issues and pull requests are welcome — read [CONTRIBUTING.md](CONTRIBUTING.md) first: the skills are plain Markdown, and a few rules keep them working on every agent.

## 📜 License

[MIT](LICENSE) — use it, change it, ship it.

## ⭐ Star history

<a href="https://star-history.com/#lionelkermesse/tackle&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=lionelkermesse/tackle&type=Date&theme=dark">
    <img alt="Star history" src="https://api.star-history.com/svg?repos=lionelkermesse/tackle&type=Date" width="600">
  </picture>
</a>

<p align="center"><sub>If tackle saves you time, a ⭐ helps others find it.</sub></p>
