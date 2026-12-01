# Ticket trackers — one contract, one adapter per tracker

Shared by `tackle:spec`, `tackle:analyse`, `tackle:review` and `tackle:tickets`. Those skills talk about "the tracker" and "the ticket"; this file says how to reach each tracker. **Every call is read-only**: HTTP `GET` only — two exceptions, both pure queries sent as `POST`: Linear's GraphQL API (only `query` operations, never a `mutation`) and Azure DevOps' WIQL search (§6). Never create, edit, comment on, assign, move or close anything.

> **Maintainer note — never write a bare dollar-digit in this file** (see tackle:spec Appendix A.1, `skills/spec/appendix-api.md`): shell positionals are written `${1:?…}`.

---

## 1. Which tracker

Resolve once per run, first match wins, and say which one was used and why:

1. **`--tracker=<id>`** on the invocation (`clickup`, `jira`, `github`, `gitlab`, `azure`, `linear`, `youtrack`, `local`).
2. **The ref is a URL** → its host and path decide:

   | URL shape | Tracker |
   |---|---|
   | `app.clickup.com/t/…` | `clickup` |
   | `…/browse/ABC-123`, `*.atlassian.net/…` | `jira` |
   | `<host>/<owner>/<repo>/issues/<n>` (github.com or a GitHub Enterprise host) | `github` |
   | `<host>/<group>/<project>/-/issues/<n>` | `gitlab` |
   | `dev.azure.com/<org>/<project>/_workitems/edit/<n>`, `<org>.visualstudio.com/…` | `azure` |
   | `linear.app/<team>/issue/ENG-123/…` | `linear` |
   | `…/youtrack/issue/ABC-123`, `*.youtrack.cloud/issue/…` | `youtrack` |
3. **`$TACKLE_TRACKER`** env var.
4. **The ref's shape:** `owner/repo#123` or `#123` → `github` or `gitlab`, whichever hosts the repo's `origin` remote; `AB#123` → `azure`.
5. **Credentials present:** exactly one of the trackers in §3 has its credentials set (after sourcing the rc files, see §4) → that one.
6. **Otherwise ask once** (list the trackers, plus `local`) and offer to persist the answer: `export TACKLE_TRACKER=<id>` in the shell rc files.

A ref like `ABC-123` fits Jira, Linear, YouTrack and ClickUp custom ids alike, which is why steps 3–6 exist. Never guess between two configured trackers: ask.

## 2. Ticket key — the name used for folders and branches

The ticket **key** names the ticket folder and the branch, so it must match `^[A-Za-z0-9._-]+$`:

| Ref given | Key |
|---|---|
| `ABC-123` (Jira, Linear, YouTrack, ClickUp custom id) | `ABC-123` |
| ClickUp internal id `86c1abcde` | `86c1abcde` |
| `#123` / `owner/repo#123` / issue URL (GitHub, GitLab) | `<repo>-123` (e.g. `shop-123`) |
| `AB#123` / work-item URL (Azure DevOps) | `AB-123` |
| A URL of any tracker | the key of the ticket it points to |

Keep the original ref (for API calls) next to the key; never put `/` or `#` in a path or branch name.

## 3. Adapters

Each adapter gives: credentials, the check call, then how to fetch the **body**, **comments**, **attachments**, **links** (for the related-ticket sweep), **status history** (for `tackle:analyse`), and the pitfalls. Parse JSON with `python3 -c` or `jq`; never hand raw blobs to the user.

### ClickUp

- **Credentials:** `CLICKUP_API_KEY` (Settings → Apps → API Token, starts `pk_`), `CLICKUP_TEAM_ID` (the number in `app.clickup.com/<TEAM_ID>/…`). Header `Authorization: $CLICKUP_API_KEY`. Base `https://api.clickup.com/api/v2`.
- **Check:** `curl -s -H "Authorization: $CLICKUP_API_KEY" https://api.clickup.com/api/v2/team`
- **Body:** a ref like `ABC-123` is a **custom** task id, so pass `custom_task_ids=true&team_id=$CLICKUP_TEAM_ID` (without them the API reads the segment as an internal id and 404s):
  ```bash
  curl -s -H "Authorization: $CLICKUP_API_KEY" \
    "https://api.clickup.com/api/v2/task/<REF>?custom_task_ids=true&team_id=$CLICKUP_TEAM_ID&include_markdown_description=true&include_subtasks=true"
  ```
  Take `name`, `status.status`, `priority.priority`, `assignees[].username`, `due_date`, the body (`markdown_description`, else `description`, else `text_content`), `custom_fields`, `attachments[]` (`id`, `title`, `url`, `thumbnail_large`, `mimetype`, `size`). An `err` field such as `Task not found` → retry once **without** `custom_task_ids` / `team_id` (the ref may be an internal id).
- **Comments:** `GET /task/<REF>/comment?custom_task_ids=true&team_id=$CLICKUP_TEAM_ID` → `comments[]` (`user.username`, `date`, `comment_text`). **Images in comments are not in `comment_text`** (a flattened string that drops them): read the structured `comment[]` blocks and take each `attachment.url`:
  ```bash
  … | python3 -c '
  import json, sys
  for c in json.load(sys.stdin).get("comments", []):
      for blk in c.get("comment", []):
          att = blk.get("attachment") or {}
          if att.get("url"):
              print(c["user"]["username"], att.get("id",""), att.get("title",""), att["url"], sep="\t")
  '
  ```
- **Attachments:** `url` / `thumbnail_large` are pre-signed storage links: follow redirects, send the token first and **retry without it** (some pre-signed URLs reject an unexpected `Authorization` header with `403 SignatureDoesNotMatch`). `thumbnail_large` is fine for screenshots, never for documents. Local name `{id}_{title}`.
- **Links:** `linked_tasks[]`, `dependencies[]`, `parent`, `subtasks[]`; URLs `app.clickup.com/t/<id>` or `/t/<team>/<CUSTOM-ID>` (take the last path segment).
- **Status history:** `GET /task/<id>/time_in_status` (same id handling; 404/empty is a warning, not an abort).
- **Errors:** `401` / `OAUTH_*` → bad token: stop and say so.

### Jira (Cloud and Data Center / Server)

- **Credentials:** `JIRA_BASE_URL` (e.g. `https://yourcompany.atlassian.net`). Cloud: `JIRA_EMAIL` + `JIRA_API_TOKEN` (id.atlassian.com → Security → API tokens), sent as basic auth `-u "$JIRA_EMAIL:$JIRA_API_TOKEN"`. Data Center / Server: a personal access token sent as `-H "Authorization: Bearer $JIRA_API_TOKEN"` (leave `JIRA_EMAIL` unset). Below, `$JIRA_AUTH` stands for whichever applies.
- **Check:** `curl -s $JIRA_AUTH "$JIRA_BASE_URL/rest/api/2/myself"`
- **Body:** API v2 returns the description as plain wiki-markup text (v3 returns Atlassian Document Format JSON — avoid it for reading):
  ```bash
  curl -s $JIRA_AUTH "$JIRA_BASE_URL/rest/api/2/issue/<KEY>?fields=summary,status,priority,assignee,reporter,duedate,labels,components,fixVersions,description,attachment,issuelinks,parent,subtasks,issuetype&expand=renderedFields"
  ```
  Take `fields.summary`, `status.name`, `priority.name`, `assignee.displayName`, `duedate`, `labels`, `description` (or `renderedFields.description` as HTML). Custom fields (acceptance criteria, story points) appear as `customfield_NNNNN`; their names come from `GET /rest/api/2/field`.
- **Comments:** `GET /rest/api/2/issue/<KEY>/comment?startAt=0&maxResults=100&orderBy=created` → `comments[]` (`author.displayName`, `created`, `body`); page with `startAt` until `total` is reached.
- **Attachments:** `fields.attachment[]` (`id`, `filename`, `mimeType`, `size`, `content`). Download `content` with the same auth and `-L`. Images inline in the description or comments appear as `!filename.png!` — they are the same attachments. Local name `{id}_{filename}`.
- **Links:** `fields.issuelinks[]` (`type.name` + `inwardIssue.key` / `outwardIssue.key`), `fields.parent.key`, `fields.subtasks[].key`; epics: the parent, or `customfield` "Epic Link" on older instances; URLs `…/browse/<KEY>`.
- **Status history:** `GET /rest/api/2/issue/<KEY>?expand=changelog` (Data Center) or `GET /rest/api/3/issue/<KEY>/changelog` (Cloud, paginated) → items with `field == "status"` (`fromString` → `toString`, `created`, `author`).
- **Errors:** `401` → bad credentials; `404` with a valid key → no permission on that project (say so, never retry endlessly).

### GitHub Issues

- **Credentials:** the `gh` CLI logged in (`gh auth status`), or `GH_TOKEN` / `GITHUB_TOKEN`. GitHub Enterprise: `GH_HOST`.
- **Check:** `gh auth status`
- **Body + comments:**
  ```bash
  gh issue view <n> -R <owner>/<repo> --json number,title,state,stateReason,body,labels,assignees,milestone,author,createdAt,closedAt,url,comments
  ```
  `owner/repo` comes from the ref, else from the `origin` remote. Statuses are `state` + labels (+ a Projects field, if the team uses one: `gh project item-list` is out of scope unless asked).
- **Attachments:** files and images are links inside the body/comments markdown (`https://github.com/user-attachments/assets/…`, `user-images.githubusercontent.com/…`, `…/files/…`). Download with `curl -sL -H "Authorization: Bearer $(gh auth token)"` (private repositories need the token). Local name `{n}_{basename}`.
- **Links:** `#<n>` and `<owner>/<repo>#<n>` in body and comments; sub-issues `gh api repos/<o>/<r>/issues/<n>/sub_issues`; cross-references `gh api repos/<o>/<r>/issues/<n>/timeline` (events `cross-referenced`, `connected`).
- **Status history:** `gh api repos/<o>/<r>/issues/<n>/timeline --paginate` → `closed`, `reopened`, `labeled`, `unlabeled` events with `created_at` and `actor.login`.
- **Pull requests** are issues too: an MR/PR number given to `tackle:spec` is read the same way, but `tackle:review` reads PRs through its own flow.

### GitLab Issues

- **Credentials:** the `glab` CLI logged in (`glab auth status`), or `GITLAB_TOKEN` (+ `GITLAB_HOST` for self-managed). Header `PRIVATE-TOKEN: $GITLAB_TOKEN` for raw `curl`.
- **Check:** `glab auth status`
- **Body:** `glab api "projects/<url-encoded group%2Fproject>/issues/<iid>"` → `title`, `state`, `labels`, `assignees`, `milestone`, `due_date`, `description`, `web_url`. Workflow status usually lives in scoped labels (`workflow::in review`).
- **Comments:** `glab api "projects/<id>/issues/<iid>/notes?sort=asc&per_page=100" --paginate` → skip `system: true` notes for the comment thread (keep them for the status history).
- **Attachments:** markdown links `/uploads/<secret>/<file>` are relative to the project: download `<project web_url>/uploads/<secret>/<file>` with `-H "PRIVATE-TOKEN: $GITLAB_TOKEN"` and `-L`. Local name `{secret-prefix}_{file}`.
- **Links:** `glab api "projects/<id>/issues/<iid>/links"` (linked issues with `link_type`), `#<iid>`, `group/project#<iid>`, epics on Premium (`epic` field).
- **Status history:** `resource_state_events` and `resource_label_events` under the issue (`…/issues/<iid>/resource_state_events`, `…/resource_label_events`).

### Azure DevOps Boards

- **Credentials:** `AZURE_DEVOPS_ORG` (the `<org>` of `dev.azure.com/<org>`), `AZURE_DEVOPS_PROJECT`, `AZURE_DEVOPS_PAT` (Work Items: Read scope), sent as basic auth with an empty user `-u ":$AZURE_DEVOPS_PAT"`. Base `https://dev.azure.com/$AZURE_DEVOPS_ORG/$AZURE_DEVOPS_PROJECT/_apis`.
- **Check:** `curl -s -u ":$AZURE_DEVOPS_PAT" "https://dev.azure.com/$AZURE_DEVOPS_ORG/_apis/projects?api-version=7.1"`
- **Body:** write `$expand` URL-encoded so the shell does not eat it:
  ```bash
  curl -s -u ":$AZURE_DEVOPS_PAT" "$BASE/wit/workitems/<id>?%24expand=all&api-version=7.1"
  ```
  `fields["System.Title"]`, `System.State`, `System.WorkItemType`, `System.AssignedTo.displayName`, `Microsoft.VSTS.Common.Priority`, `System.Description` (HTML), `Microsoft.VSTS.Common.AcceptanceCriteria`, `Microsoft.VSTS.TCM.ReproSteps` (bugs), `System.Tags`. Convert HTML to text/markdown before saving.
- **Comments:** `GET $BASE/wit/workItems/<id>/comments?api-version=7.1-preview.4` → `comments[]` (`createdBy.displayName`, `createdDate`, `text` HTML).
- **Attachments:** `relations[]` with `rel == "AttachedFile"` → `url` (+ `attributes.name`); download with the same auth. Inline images in HTML fields point to `_apis/wit/attachments/<guid>` — same download.
- **Links:** `relations[]` — `System.LinkTypes.Hierarchy-Reverse` (parent), `-Forward` (children), `System.LinkTypes.Related`, `Dependency-*`; the id is the last segment of `url`. `AB#<n>` mentions in commits/PRs also point to work items.
- **Status history:** `GET $BASE/wit/workItems/<id>/updates?api-version=7.1` → updates whose `fields["System.State"]` has `oldValue` → `newValue`, with `revisedDate` and `revisedBy`.

### Linear

- **Credentials:** `LINEAR_API_KEY` (Settings → Security & access → Personal API keys). Header `Authorization: $LINEAR_API_KEY`. Endpoint `https://api.linear.app/graphql` — `POST` with a **`query` only**, never a `mutation`.
- **Check:** `curl -s -X POST https://api.linear.app/graphql -H "Authorization: $LINEAR_API_KEY" -H 'Content-Type: application/json' -d '{"query":"{ viewer { name } }"}'`
- **Body, comments, attachments, links, history** in one query (`issue(id:)` accepts the identifier such as `ENG-123`):
  ```bash
  curl -s -X POST https://api.linear.app/graphql -H "Authorization: $LINEAR_API_KEY" -H 'Content-Type: application/json' \
    -d '{"query":"{ issue(id: \"<KEY>\") { identifier title description url priorityLabel dueDate state { name } assignee { name } labels { nodes { name } } comments { nodes { body createdAt user { name } } } attachments { nodes { title url } } parent { identifier } children { nodes { identifier } } relations { nodes { type relatedIssue { identifier } } } history { nodes { createdAt fromState { name } toState { name } actor { name } } } } }"}'
  ```
- **Attachments:** files uploaded into descriptions/comments are `uploads.linear.app/…` links in the markdown; download them with the same `Authorization` header. `attachments` nodes are mostly external links (PRs, docs): record them, fetch only documents.
- **Pagination:** connections return the first 50 nodes; add `(first: 100)` and page with `pageInfo { hasNextPage endCursor }` when a thread is longer.

### YouTrack

- **Credentials:** `YOUTRACK_BASE_URL` (e.g. `https://yourcompany.youtrack.cloud`), `YOUTRACK_TOKEN` (permanent token). Header `Authorization: Bearer $YOUTRACK_TOKEN`, `Accept: application/json`.
- **Check:** `curl -s -H "Authorization: Bearer $YOUTRACK_TOKEN" "$YOUTRACK_BASE_URL/api/users/me?fields=login"`
- **Body, comments, attachments, links:**
  ```bash
  curl -s -H "Authorization: Bearer $YOUTRACK_TOKEN" -H 'Accept: application/json' \
    "$YOUTRACK_BASE_URL/api/issues/<KEY>?fields=idReadable,summary,description,created,customFields(name,value(name)),comments(text,created,author(login)),attachments(name,url,mimeType,size),links(direction,linkType(name),issues(idReadable)),parent(issues(idReadable)),subtasks(issues(idReadable))"
  ```
  State, priority and assignee are entries of `customFields`. Attachment `url` is relative: download `$YOUTRACK_BASE_URL<url>` with the same header.
- **Status history:** `GET /api/issues/<KEY>/activities?categories=CustomFieldCategory&fields=timestamp,author(login),field(name),added(name),removed(name)` → entries whose `field.name` is the state field.

### Local (no tracker access)

Use when the tracker has no API access from this machine, or the user prefers to paste. Accept, in order: `<ticket-folder>/<KEY>.md` or `.txt` already there; a file path the user gives; text the user pastes. Write it to `<ticket-folder>/<KEY>.md` (and `comments.md` if comments were pasted) so the next run is cached. Attachments: files the user drops into `<ticket-folder>/attachments/local/`. No status history (say so in `tackle:analyse`). Never invent ticket content.

## 4. Credentials — check, ask, persist

1. **Read the variable first** (`[ -n "$CLICKUP_API_KEY" ] && echo set`) — never print it. The agent's shell usually has it already. **Only when it is empty**, source the rc files (non-interactive shells may not load them) and read it again:
   ```bash
   for f in ~/.zshenv ~/.zshrc ~/.bashrc; do [ -f "$f" ] && . "$f"; done 2>/dev/null
   ```
2. A required variable still empty → **ask the user** with your runtime's question primitive (never just tell them to edit their rc files), then persist it idempotently and export it for this run:
   ```bash
   VAR=JIRA_API_TOKEN   # the variable being set; VALUE = what the user typed
   sed -i "/^export $VAR=/d" ~/.zshrc ~/.bashrc 2>/dev/null
   printf "export %s=%q\n" "$VAR" "$VALUE" | tee -a ~/.zshrc >> ~/.bashrc
   export "$VAR=$VALUE"
   ```
3. Run the adapter's **check** call. Failing → ask again or let the user switch to `local`. The tracker is required for `tackle:spec` and `tackle:analyse` (or `local`); `tackle:review` continues without it.
4. **Security:** these tokens usually grant broad read access. Never echo them, never write them into the ticket folder, a guide, a commit or a chat message; suggest rotation if one leaks.

## 5. What every adapter writes (the cache contract)

Whatever the tracker, the ticket folder ends up with the same files, so the rest of the skills never care which tracker it was:

| File | Content |
|---|---|
| `<KEY>.md` | front-matter (`id`, `tracker`, `name`, `type`, `status`, `priority`, `assignees`, `labels`, `due`, `url`) + the full description converted to markdown (HTML/wiki markup converted; nothing summarised) |
| `comments.md` | one block per human comment: author · timestamp · body (system/bot notes left out) |
| `attachments/<tracker>/` | every attachment of the ticket and its comments, downloaded and verified (tackle:spec Appendix A) |
| `attachments.md` | index `| source | filename | type | local path | url | digest |` + embedded images |
| `related-tickets.md` | digest of the related tickets (tackle:spec Phase 2 step 6) |
| `status-history.md` | `tackle:analyse` only — one chronological line per status change: date · from → to · who · time spent |

**Downloading:** use tackle:spec Appendix A's `verify_image` / `verify_download` after every file, with this generic downloader (the header is the adapter's auth header, empty when the URL is pre-signed):

```bash
dl_ticket_file() {                      # usage: dl_ticket_file <url> <dest> [image|doc] [auth-header]
  local url="${1:?url}" dest="${2:?dest}" kind="${3:-doc}" hdr="${4:-}" check
  [ "$kind" = image ] && check=verify_image || check=verify_download
  [ -f "$dest" ] && return 0            # idempotent: an attachment id never changes its bytes
  if [ -n "$hdr" ]; then curl -sL -H "$hdr" -o "$dest" "$url" && "$check" "$dest" && return 0; fi
  curl -sL -o "$dest" "$url" && "$check" "$dest" && return 0        # retry without auth (pre-signed URLs)
  echo "⚠️  download failed: $url"; return 1
}
```

Basic-auth adapters (Jira Cloud, Azure DevOps) pass the header as `"Authorization: Basic $(printf '%s' "$JIRA_EMAIL:$JIRA_API_TOKEN" | base64 -w0)"` (Azure: `printf ':%s' "$AZURE_DEVOPS_PAT"`).

**Rate limits:** every tracker answers `429` when pushed; retry at most 3 times with exponential backoff (1 s, 2 s, 4 s), honour `Retry-After`, and prefer one call that returns many fields over many small ones.

## 6. Tickets assigned to me (`tackle:tickets`)

One call per tracker returns the open tickets assigned to the token's owner, most recently updated first. Normalise each row to: **key** (§2), **title**, **status**, **priority**, **due**, **updated**, **url**. `--all` drops the open-only filter; `--limit=<n>` (default 50) caps the rows.

| Tracker | Query |
|---|---|
| ClickUp | Me: `GET /user` → `user.id`. Then `GET /team/$CLICKUP_TEAM_ID/task?assignees%5B%5D=<user.id>&subtasks=true&include_closed=false&order_by=updated&page=0` (100 per page; sort by `date_updated` yourself; `include_closed=true` for `--all`). Key = `custom_id`, else `id`; `status.status`, `priority.priority`, `due_date`/`date_updated` are epoch ms. |
| Jira Cloud | `GET /rest/api/3/search/jql?jql=<urlencoded>&fields=summary,status,priority,duedate,updated&maxResults=<n>` with JQL `assignee = currentUser() AND statusCategory != Done ORDER BY updated DESC` (drop the `statusCategory` clause for `--all`). The old `/rest/api/2/search` is removed on Cloud. |
| Jira Data Center | Same JQL on `GET /rest/api/2/search?jql=<urlencoded>&fields=…&maxResults=<n>`. |
| GitHub | `gh search issues --assignee=@me --state=open --sort=updated --limit <n> --json number,title,repository,state,labels,updatedAt,url` (`--state` left out for `--all`). Key = `<repo>-<number>`; status = `state` + labels. |
| GitLab | `glab api "issues?scope=assigned_to_me&state=opened&order_by=updated_at&per_page=<n>"` (`state=all` for `--all`). Key = `<project path's last segment>-<iid>` from `references.full`; status = `state` + scoped labels. |
| Azure DevOps | `POST $BASE/wit/wiql?api-version=7.1` with `{"query":"SELECT [System.Id] FROM WorkItems WHERE [System.AssignedTo] = @Me AND [System.State] NOT IN ('Closed','Done','Removed') ORDER BY [System.ChangedDate] DESC"}` (no `State` clause for `--all`) — a read-only query, the only `POST` allowed here. Then `GET $BASE/wit/workitems?ids=<id,id…>&fields=System.Title,System.State,Microsoft.VSTS.Common.Priority,Microsoft.VSTS.Scheduling.DueDate,System.ChangedDate&api-version=7.1` (≤200 ids per call). Key = `AB-<id>`. |
| Linear | `{ viewer { assignedIssues(first: <n>, orderBy: updatedAt, filter: { state: { type: { nin: ["completed", "canceled"] } } }) { nodes { identifier title url priorityLabel dueDate updatedAt state { name } } } } }` (no `filter` for `--all`). |
| YouTrack | `GET $YOUTRACK_BASE_URL/api/issues?query=for%3A%20me%20%23Unresolved%20sort%20by%3A%20updated%20desc&fields=idReadable,summary,updated,customFields(name,value(name))&%24top=<n>` (drop `%20%23Unresolved` for `--all`); state, priority and due date are `customFields`. |
| Local | No assignment data: list the ticket folders of the store instead and say so. |
