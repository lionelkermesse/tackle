---
title: Trackers and credentials
parent: Guides
nav_order: 3
---

# Trackers and credentials
{: .no_toc }

tackle reads tickets straight from the tracker's API or official CLI with a personal token — no MCP server, no manual export. Every call is **read-only**.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

---

## Credentials per tracker

| Tracker | What tackle needs | Where to get it |
|---|---|---|
| **Jira Cloud** | `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN` | id.atlassian.com → Security → API tokens |
| **Jira Data Center / Server** | `JIRA_BASE_URL`, a personal access token in `JIRA_API_TOKEN` | your Jira profile → Personal Access Tokens |
| **GitHub Issues** | a logged-in `gh` (`gh auth status`), or `GH_TOKEN`; `GH_HOST` for Enterprise | `gh auth login` |
| **GitLab Issues** | a logged-in `glab` (`glab auth status`), or `GITLAB_TOKEN` (+ `GITLAB_HOST` self-managed) | `glab auth login` |
| **Azure DevOps Boards** | `AZURE_DEVOPS_ORG`, `AZURE_DEVOPS_PROJECT`, `AZURE_DEVOPS_PAT` (Work Items: Read) | User settings → Personal access tokens |
| **Linear** | `LINEAR_API_KEY` | Settings → Security & access → Personal API keys |
| **ClickUp** | `CLICKUP_API_KEY` (`pk_…`), `CLICKUP_TEAM_ID` | Settings → Apps → API Token; the team id is the number in `app.clickup.com/<id>/…` |
| **YouTrack** | `YOUTRACK_BASE_URL`, `YOUTRACK_TOKEN` | your YouTrack profile → permanent tokens |
| **Local** | nothing | `--tracker=local`: an existing `<KEY>.md` / `.txt` in the ticket folder, a path, or text you paste |

**You do not have to set anything up front.** When a variable is missing, tackle asks for it once, warns that it is stored in plain text in your shell profile (`~/.zshenv`, `~/.bashrc`), saves it there, checks it with one read-only call, and never asks again.

### Optional

| Variable | Purpose |
|---|---|
| `TACKLE_TRACKER` | Default tracker when the ref alone does not say (`jira`, `linear`…) |
| `TICKET_DIR` | Where ticket folders live (default `~/Documents/tickets`) |
| `FIGMA_PAT` | Figma personal access token (`figd_…`): the mockups the ticket links to are rendered into the guide. Decline once to skip Figma for that run. |
| `FIGMA_FILE_<PROJECT>` | Default Figma file per project, e.g. `export FIGMA_FILE_SHOP=<file-key>` |

## Which tracker a ref goes to

First match wins, and tackle says which rule decided:

1. `--tracker=<id>` on the command line.
2. **A URL** — its host decides: `*.atlassian.net` or `/browse/` → Jira, `/issues/<n>` → GitHub, `/-/issues/<n>` → GitLab, `dev.azure.com` → Azure DevOps, `linear.app` → Linear, `app.clickup.com` → ClickUp, `youtrack` → YouTrack.
3. `$TACKLE_TRACKER`.
4. **The ref's shape** — `owner/repo#123` or `#123` → GitHub or GitLab (whichever hosts your `origin`); `AB#123` → Azure DevOps.
5. **The only tracker with credentials set.**
6. Otherwise it asks once, and offers to save the answer as `TACKLE_TRACKER`.

`ABC-123` fits Jira, Linear, YouTrack and ClickUp alike — that is why rules 3–6 exist. tackle never guesses between two configured trackers.

## Ticket key and folder names

| Ref | Folder / branch name |
|---|---|
| `ABC-123` | `ABC-123` |
| `owner/shop#42`, a GitHub/GitLab issue URL | `shop-42` |
| `AB#123`, an Azure DevOps work-item URL | `AB-123` |

Later rounds add `-v2`, `-v3`… to both the folder and the branch.

## What is fetched

Body, custom fields that carry requirements, **every comment**, **every attachment** — images *and* documents (PDF, Word, Excel, CSV, archives), from the ticket and from its comments, each downloaded, verified (an HTML login page saved as `spec.pdf` is caught) and **read** — the linked tickets one level deep (parent, sub-tasks, related, blockers, references in comments; at most 10), and for `analyse` the status history.

The cache is refreshed on every run; a stale copy is used only if the tracker is unreachable, and the guide then says so at the top.

## Read-only, always

HTTP GET only (Linear: GraphQL queries only, never a mutation). tackle never creates, edits, comments on, assigns, moves or closes a ticket.
