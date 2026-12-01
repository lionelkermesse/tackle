---
title: Home
layout: home
nav_order: 1
description: "tackle — from ticket to merged code, with any AI coding agent, even a local model with a 128k context window."
---

<p align="center"><img src="assets/logo-light.svg" alt="tackle" width="420"></p>

# From ticket to merged code
{: .fs-9 }

Seven plain-Markdown skills that turn a tracker ticket into a step-by-step implementation guide, apply it, review the change and audit it — with any AI coding agent, **including a local model with a 128k context window**.
{: .fs-6 .fw-300 }

[Get started](getting-started.md){: .btn .btn-primary .fs-5 .mb-4 .mb-md-0 .mr-2 }
[View on GitHub](https://github.com/lionelkermesse/tackle){: .btn .fs-5 .mb-4 .mb-md-0 }

---

![Example session: /tackle:spec runs, is interrupted, and resumes where it stopped](assets/demo.svg)

## The seven commands

| Command | What you get |
|---|---|
| [`/tackle:tickets`](commands/tickets.md) | The tickets assigned to you, with where each stands in tackle and the next command. |
| [`/tackle:spec`](commands/spec.md) | A novice-friendly implementation guide — why each change, then the exact before/after code, tests, manual test plan, commit message — plus the ticket branch. |
| [`/tackle:rework`](commands/rework.md) | For a ticket QA sent back: reproduce the defect first, then a guide for the fix on the next round branch. |
| [`/tackle:impl`](commands/impl.md) | The guide applied step by step, built and tested. Never commits. |
| [`/tackle:review`](commands/review.md) | A code review of an MR/PR or branch, every finding verified with a fix snippet; optionally posted as comments. |
| [`/tackle:analyse`](commands/analyse.md) | An implementation audit: done, missing, tests, timeline, hours left. |
| [`/tackle:secaudit`](commands/secaudit.md) | A security audit against 155 controls (OWASP Top 10, API Top 10, ASVS, CWE). |

```mermaid
flowchart LR
    T[("Ticket")] --> S["/tackle:spec"]
    S --> G["implementation-guide.md + branch"]
    G --> I["/tackle:impl"]
    I --> C["code changes"]
    C --> R["/tackle:review"]
    R --> Y(["you commit"])
    Q{{"QA sends it back"}} --> RW["/tackle:rework"]
    RW --> G
    C -. "where does it stand?" .-> A["/tackle:analyse"]
```

## Built for real constraints

- **Any model, any window.** Frontier models (Claude, GPT, Gemini) and local ones such as a 128k-token Qwen3-Coder served by vLLM. Each skill measures the window and either works in one pass or splits the job across fresh subagents sized to it; instructions are loaded one phase at a time; what the model learns is written to files before a compaction can erase it. On a 1M frontier model the same skills simply run in one pass. → [Local and small models](guides/context-window.md)
- **Everything resumes.** Each phase writes its result to the ticket folder before the next one starts; run the same command again after any interruption. → [Resume and checkpoints](guides/resume.md)
- **Read-only where it matters.** Tracker, Figma and forge are only read; nothing is committed or pushed; reviews are posted only on request, after a preview. → [Safety model](guides/safety.md)
- **No AI trace in your repo.** Ticket folders live outside the repo, and a global git hook refuses commits that stage AI files.
- **Any agent.** Claude Code, Codex, Gemini CLI, Cursor, opencode, Copilot CLI and 13 more, from one installer.
