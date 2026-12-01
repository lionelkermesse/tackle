---
title: /tackle:tickets
parent: Commands
nav_order: 1
---

# `/tackle:tickets` — what is on my plate
{: .no_toc }

The tickets assigned to you in your tracker, most recently updated first, with where each one stands in tackle and the command to run next. Read-only.
{: .fs-6 .fw-300 }

## Usage

```text
/tackle:tickets [--tracker=<id>] [--all] [--limit=<n>] [--ticket-dir=<path>]
```

```text
/tackle:tickets
/tackle:tickets --tracker=jira --all
```

## What you get

```text
Jira — 3 open tickets assigned to you
| Key       | Title                  | Status      | Prio   | Due        | Updated    | tackle      | Next                     |
| PROJ-1234 | Export invoices as PDF | In progress | High   | 2026-12-05 | 2026-12-01 | guide ready | /tackle:impl PROJ-1234   |
| PROJ-1240 | Login page typo        | Reopened    | Low    |            | 2026-11-30 | reviewed    | /tackle:rework PROJ-1240 |
| PROJ-1251 | Monthly usage report   | To do       | Medium | 2026-12-12 | 2026-11-28 | —           | /tackle:spec PROJ-1251   |
```

The **tackle** column comes from the ticket folder in your ticket store: no folder, spec running, guide ready, impl started or reviewed. A ticket that is back in a *reopened* / *rejected* status while a folder exists gets `/tackle:rework` as its next command.

## Which tracker

`--tracker`, then `$TACKLE_TRACKER`, then **every** tracker whose credentials work (one table each). With none configured it asks once and saves the credentials as described in [Trackers](../guides/trackers.md).

| Tracker | "Assigned to me" means |
|---|---|
| Jira | `assignee = currentUser()`, status category not Done |
| GitHub | `gh search issues --assignee=@me`, open |
| GitLab | issues with `scope=assigned_to_me`, opened |
| Azure DevOps | WIQL `[System.AssignedTo] = @Me`, not Closed / Done / Removed |
| Linear | `viewer.assignedIssues`, not completed or canceled |
| ClickUp | tasks of your workspace with you as assignee, not closed |
| YouTrack | `for: me #Unresolved` |
| Local | no assignment data — lists the folders of your ticket store |

`--all` includes closed tickets. Nothing is written: not to the tracker, not to the ticket store.
