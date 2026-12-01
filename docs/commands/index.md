---
title: Commands
nav_order: 3
has_children: true
---

# Commands

| Command | Input | Output | Edits code? |
|---|---|---|---|
| [`/tackle:tickets`](tickets.md) | nothing | your assigned tickets, their tackle state and next command | No |
| [`/tackle:spec`](spec.md) | ticket ref | `implementation-guide.md`, ticket branch, optional seed files | No |
| [`/tackle:rework`](rework.md) | ticket ref | same as spec, on the next round branch, defect reproduced first | No |
| [`/tackle:impl`](impl.md) | ticket ref or folder | the code changes, built and tested | **Yes** — never commits |
| [`/tackle:review`](review.md) | MR/PR number or URL, branch, ticket ref, or nothing (current branch) | `review-MR<n>-<pass>.<lang>.md`, optional MR/PR comments | No |
| [`/tackle:analyse`](analyse.md) | ticket ref | `analysis-report.md` | No |
| [`/tackle:secaudit`](secaudit.md) | git URL, path, or nothing (current repo) | security report, remediation checklist, evidence | No |

**Naming per agent.** In Claude Code the commands are `/tackle:<name>`. In other agents the installer adds skills named `tackle-<name>`; call them the way that agent calls skills (`/tackle-spec PROJ-1234`, `$tackle-spec`, or *"use tackle-spec for PROJ-1234"*).

**Shared behaviour.** Every command measures the model's context window ([guide](../guides/context-window.md)), saves its progress in the ticket folder ([guide](../guides/resume.md)), and is read-only on your tracker and forge ([guide](../guides/safety.md)). All flags: [reference](../reference/flags.md).
