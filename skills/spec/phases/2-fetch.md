<!-- tackle:spec phase file — read it only when running Phase 2 (and the tracker / Figma prerequisite). The router (`SKILL.md`) holds the parameters, hard rules, checkpoint, context plan and anti-patterns. Paths here are relative to the skill directory (the folder holding `SKILL.md`, one level above this file); a bare `references/…` means `../../references/…`. -->

## Prerequisite — Connect to the ticket tracker & Figma (AI-agnostic, one-time setup)

**This skill is AI-agnostic.** It never depends on a specific assistant's built-in integrations, MCP servers, or proprietary tools. Both data sources are reached the same way **any** coding agent (Claude Code, Cursor, Codex, Gemini CLI, Copilot, …) can manage: **plain HTTPS calls via `curl` (or the tracker's official CLI, `gh` / `glab`), authenticated with a personal token kept in an environment variable.** If your runtime can (a) run shell commands, (b) read/write files, and (c) ask the user a question, it can run tackle end to end — no other capability is required. Wherever this doc names a Claude Code tool (`Read`, `AskUserQuestion`, the `Agent`/`Explore` subagents), treat it as *"whatever your runtime's equivalent primitive is"* — the named tool is only an example.

| | Ticket tracker | Figma |
|---|---|---|
| **Which** | ClickUp, Jira (Cloud / Data Center), GitHub Issues, GitLab Issues, Azure DevOps Boards, Linear, YouTrack — or `local` (a file / pasted text) | Figma |
| **Credentials** | per tracker — `references/trackers.md` §3 (e.g. `CLICKUP_API_KEY` + `CLICKUP_TEAM_ID`, `JIRA_BASE_URL` + `JIRA_EMAIL` + `JIRA_API_TOKEN`, a logged-in `gh` / `glab`, `AZURE_DEVOPS_PAT`, `LINEAR_API_KEY`) | `FIGMA_PAT` (header `X-Figma-Token`, base `https://api.figma.com/v1`, verify `GET /me`) |
| **Required?** | Yes — or `local`, when the tracker has no API access from this machine | Optional — secondary source (design mockups) |
| **If missing** | Ask the user, persist, verify (`references/trackers.md` §4) | Ask once; a decline = opt out of Figma entirely |
| **Access** | **Read-only** | **Read-only (GET only)** |

**Which tracker** is decided once per run by `references/trackers.md` §1 (`--tracker` → URL host → `$TACKLE_TRACKER` → ref shape → the one tracker with credentials → ask once). Say which one you use and why in the Phase 1 announcement. **Read `references/trackers.md` §1–§2, §4–§5 and the section of that tracker before Phase 2** — not the other trackers' sections.

> **Load the persisted tokens before checking.** Tokens are persisted to the user's shell rc files (`~/.zshenv`, `~/.zshrc`, `~/.bashrc`), but many runtimes run shell commands in a **non-interactive** shell that does not auto-source them — so a token can read empty even when it *is* persisted, causing a false "missing" and a needless re-ask. **Read the var first; only when it is empty, source the rc files and read it again** (sourcing by reflex looks risky to automatic permission checks — `references/permissions.md` §3), e.g.:
> ```bash
> for f in ~/.zshenv ~/.zshrc ~/.bashrc; do [ -f "$f" ] && . "$f"; done 2>/dev/null
> echo "PAT_LEN=${#FIGMA_PAT}"   # same idea for the tracker's variables
> ```
> Only treat a var as missing (and ask the user) if it is still empty **after** this.

### Figma (renders attached to the guide)

Figma is a **secondary** source: tackle still runs fully without it, but when configured it pulls the design mockups into `attachments/figma/`. Set it up the same way as the tracker — env vars, asked for when missing, persisted.

5. **Figma Personal Access Token — `$FIGMA_PAT`** (starts `figd_`, generated at https://www.figma.com/developers/api#access-tokens). Sent in the REST `X-Figma-Token` header, never `Authorization`.
   - **Check first (after sourcing the rc files per the note above):** `echo "PAT_LEN=${#FIGMA_PAT}"` — non-zero means already persisted (the `figma-connect` convention lives in `~/.zshenv`); use it, do **not** re-ask.
   - **If empty, ask the user once** (exactly as the tracker credentials are asked on demand): request the `figd_` token, warn it's plaintext-on-disk, then persist idempotently to both files and export for the current run:
     ```bash
     sed -i '/^export FIGMA_PAT=/d' ~/.zshenv ~/.bashrc 2>/dev/null
     printf "export FIGMA_PAT=%q\n" "$TOKEN" | tee -a ~/.zshenv >> ~/.bashrc
     export FIGMA_PAT="$TOKEN"
     ```
   - **A declined/empty PAT means the user does not want Figma.** Treat it as a clean opt-out: skip *all* Figma work for this run (no file-key resolution, no project/repo prompt, no `attachments/figma/`), note it in one line, and never re-ask later in the run. Tracker attachments are unaffected. Steps 6–7 below only apply once a PAT is present.
6. **Figma file key — by project name** *(only when a PAT is present).* A Figma file is identified by its `FILE_KEY`. Resolve it in this order:
   - If a Figma URL appears in the ticket body/comments, take `FILE_KEY` straight from the URL (segment after `/file/`, `/design/`, or `/proto/`).
   - Otherwise resolve **by project name** via the persisted aliases (`figma-connect`): `$FIGMA_FILE_<PROJECT>` (e.g. `$FIGMA_FILE_SHOP`, `$FIGMA_FILE_BILLING`). If the user names the project, use that alias.
   - **If the user doesn't know the project, guess from the repo** detected in Phase 1 — uppercase the repo/module name and try `$FIGMA_FILE_<REPO>` (e.g. repo `shop` → `$FIGMA_FILE_SHOP`). Only ask the user if that alias is unset or the guess is ambiguous. To add a new alias: `export FIGMA_FILE_<ALIAS>=<FILE_KEY>` in `~/.zshenv` + `~/.bashrc`.
7. **Verify the PAT works:** `curl -s -H "X-Figma-Token: $FIGMA_PAT" "https://api.figma.com/v1/me" | head -c 200` should return your Figma account JSON (a `403` means the token is bad — re-ask).

Figma reads are **GET-only** (REST + PAT), never a write — same read-only contract as the tracker side.

---

---

## Phase 2 — Fetch the ticket from its tracker (and persist it)

The ticket is fetched **directly from its tracker's API** (or official CLI), with the adapter of `references/trackers.md` §3 for the tracker resolved in Phase 1 — do **not** require the user to have a local dump first, and do **not** use an MCP server. The local folder is an output of this phase, not a precondition. Everything below is tracker-neutral: the adapter says *how* to get the body, the comments, the attachments, the links and the status history; this phase says *what* to do with them.

**Ticket store convention.** All fetched ticket content for a single ticket lives under `<ticket-store>/<KEY>/`. Resolve `<ticket-store>` **once**, in this precedence order, then stop:

1. **`--ticket-dir=<path>` flag** from the invocation (parsed in the header) — if present, use it and **skip the prompt**.
2. **`$TICKET_DIR` env var** — if set and non-empty, use it and **skip the prompt**.
3. **Otherwise prompt interactively** (your runtime's question primitive) with these options:
   - **Default** — `$HOME/Documents/tickets` (recommended; if only the legacy `$HOME/Documents/clickUp` exists, offer that one as the default instead).
   - **Custom** — the user **types an absolute path directly** (an "Other"/free-text answer, or a plain-text path if your primitive has no free-text option). Never silently fall back to the default when the user wants custom — take the typed path.

Treat the chosen value as the **parent**. **Detect the ticket's round before creating anything** — run the Phase 3 round scan now (`git fetch`, then list `<KEY>` / `<KEY>-v*` local + remote; highest pushed round N means this run is round N+1). The per-ticket folder mirrors the round: round 1 → `<value>/<KEY>/`, round N ≥ 2 → **`<value>/<KEY>-v<N>/`** — a fresh folder per round so the previous round's guide, report, and seeds are **never overwritten**; the old folder stays untouched as the audit trail. (In `analyse` mode, use the round of the branch being audited.) Resolve the final directory once (`realpath -m`, no `~`/`$HOME`/vars) and call it `<ticket-folder>` for the rest of the run. Phase 3 reuses this round decision — the branch and the folder always carry the **same** `-vN`.

**Before you download a single attachment, read Appendix A (API cookbook, `appendix-api.md`).** Together with the tracker's section of `references/trackers.md`, it carries the concrete recipes and the failure modes that silently write the wrong bytes to disk: attachments hidden where a naive read misses them (e.g. ClickUp images inside the comment `comment[]` array, Jira `!image.png!` references, GitLab `/uploads/` links), pre-signed URLs that reject the `Authorization` header, Figma's `X-Figma-Token` header, the `node-id` dash-vs-colon conversion, and the mandatory verification after every download. It also covers **non-image attachments** — PDFs, `.docx`, `.xlsx`, `.csv`, archives — which you must download **and read**, not merely link.

Steps:

1. **Always refresh the cache — every run, old ticket or new.** When the folder already holds a `spec-progress.md` **and** its recorded `ticket=` equals the hash of the current `ticket-fingerprint.txt` (the last delta finished — while a delta is pending they differ, and `.prev/` must keep the older copy), first copy the ticket-sourced files to `.prev/` (`mkdir -p .prev && cp -f <KEY>.md comments.md related-tickets.md ticket-fingerprint.txt .prev/ 2>/dev/null`) — the ticket delta (router §7) compares against them. A pre-existing `<ticket-folder>` is **never** grounds to skip fetching: the ticket may have gained comments, attachments, status changes, or an edited description since the last run, and a guide/report written from stale cache is wrong by construction. On every invocation, re-fetch the task body, the full comment thread, the attachment list (and, in analyse mode, the status history) fresh from the API and **overwrite the ticket-sourced cache files** (`<KEY>.md`, `comments.md`, `attachments.md`, `status-history.md`, `related-tickets.md`). Two guardrails:
   - **Generated artifacts are never clobbered by the refresh** — `implementation-guide.md`, `analysis-report.md`, `seed.sh`/`seed.sql` from a prior round stay untouched until their own phase rewrites them deliberately.
   - **Only if the API is unreachable this run** (network down, token invalid) may the stale cache be used as a fallback — and then every use of it is flagged: say so in chat and put a `⚠️ built from cached ticket data of <file mtime> — API unreachable` line at the top of the guide/report.
2. **Fetch from the tracker** with the adapter's calls (`references/trackers.md` §3 for this tracker):
   - **Body** — title, type, status, priority, assignees, labels, due date, URL, the full description (converted to markdown), custom fields that carry requirements (acceptance criteria, repro steps), the structured **links** (parent, children/sub-tasks, linked/related/blocked-by tickets — they feed the related-ticket sweep in step 6), and the **attachments** list (per attachment: id, name, URL, type, size — they feed step 3).
   - **Comments** — the full human comment thread (author, date, body), including the attachments and images that live **inside** comments. These often hold the real acceptance detail.
   - **Error handling** — follow the adapter's notes (e.g. ClickUp custom vs internal id retry). An authentication error means the credentials are bad: stop and tell the user which variable to fix (`references/trackers.md` §4). A ticket that cannot be fetched → step 4.
   - Parse the JSON with whatever's available (`python3 -c`, `jq`); don't hand the raw blob to the user.
3. **Persist what you fetched** into `<ticket-folder>/` (`mkdir -p` first). These are the **required ticket files**:
   - `<ticket-folder>/<KEY>.md` — **required.** Front-matter header (id, name, status, priority, assignees, due date, url) followed by the full description body in markdown.
   - `<ticket-folder>/comments.md` — **required if the task has any comments.** One block per comment: author · timestamp · body.
   - `<ticket-folder>/attachments/` + `<ticket-folder>/attachments.md` — **required if the ticket has any attachments or any Figma links.** Attachments are saved into **per-source subdirectories** so tracker uploads and Figma renders never collide: `attachments/<tracker>/` (e.g. `attachments/jira/`, `attachments/clickup/`) and `attachments/figma/`. Download everything, then write one combined markdown index.
     - **Tracker uploads** → `attachments/<tracker>/`. `mkdir -p <ticket-folder>/attachments/<tracker>/`. **Download every attachment regardless of type** — images *and* PDFs, `.docx`, `.xlsx`, `.csv`, archives — from the ticket **and** from its comments. Build a unique local name per the adapter (`{id}_{name}`, spaces → underscores, keep the extension). The attachment **list** always comes from this run's fresh fetch — never from the old `attachments.md` — so newly added uploads are always caught. Per file: if it already exists locally, **skip** the download (an attachment id never changes its bytes); a local file whose id no longer appears in the fresh list gets a `(no longer on ticket)` note in the index rather than deletion. Otherwise use `dl_ticket_file` (`references/trackers.md` §5) with the adapter's auth header — it follows redirects, retries without the header for pre-signed URLs, and verifies the result:
       ```bash
       dl_ticket_file "<url>" "<ticket-folder>/attachments/<tracker>/<name>" image "<auth header>"   # screenshots
       dl_ticket_file "<url>" "<ticket-folder>/attachments/<tracker>/<name>" doc   "<auth header>"   # pdf/docx/xlsx/csv
       ```
       A preview/thumbnail URL is fine for screenshots, never for documents — **documents always use the real file URL**. Then **read every document you downloaded** per Appendix A.2.1 and record its digest. A failed download or an unparseable document must **not** abort the run — log a one-line `⚠️` warning and continue.
     - **Figma renders** → `attachments/figma/`. First settle the **PAT** and the **file key** per the Prerequisite "Figma" section:
       - **PAT (gate):** if `$FIGMA_PAT` is empty, **ask the user once** (and persist it, exactly as the Prerequisite describes — same ask-on-demand treatment the tracker gets). **If the user declines, that is a deliberate opt-out of Figma** — skip the entire Figma sub-step here (no file-key resolution, no project/repo prompt, no `attachments/figma/`), note it in one line, and do not ask again. Everything below runs only with a PAT in hand.
       - **File key:** resolve in order — (1) a Figma URL in the ticket body/comments → take `FILE_KEY` (segment after `/file/`, `/design/`, or `/proto/`) and any `node-id`; (2) else a project the user named → `$FIGMA_FILE_<PROJECT>`; (3) else **guess from the Phase-1 repo** → `$FIGMA_FILE_<REPO>` (uppercased), asking only if that alias is unset/ambiguous.
       - **Render only the specific mockup(s) the ticket needs — never the whole file/page/canvas.** Figma renders any node id you give it into a *single* PNG; hand it a top-level page or a frame that wraps the entire project and the API downsamples that enormous canvas into one image, producing the pixelated, barely-readable output you must avoid. Always drill down to the **individual screen / component frame(s) that the ticket actually touches** (the screen named in the scope, the component being changed) and render *those* nodes one-by-one. A handful of tight, legible frames beats one giant blurry canvas every time. If unsure which frames map to the ticket, render the few candidate frames individually and keep the relevant ones — do not fall back to rendering their parent container.
       - With both in hand, `mkdir -p <ticket-folder>/attachments/figma/`. For each **target frame node**, convert the URL's `-` node separator to the REST `:` form (`1732-78594` → `1732:78594`) and render to PNG (PAT in `X-Figma-Token`, never `Authorization`):
         ```bash
         # 1) ask Figma for a render URL for the node
         IMG_URL=$(curl -s -H "X-Figma-Token: $FIGMA_PAT" \
           "https://api.figma.com/v1/images/<FILE_KEY>?ids=<NODE:ID>&format=png&scale=2" \
           | python3 -c "import json,sys;print(json.load(sys.stdin)['images'].get('<NODE:ID>','') or '')")
         # 2) download the rendered PNG — always overwrite: same node id can hold an updated design
         [ -n "$IMG_URL" ] && curl -s -o "<ticket-folder>/attachments/figma/<FILE_KEY>_<node>.png" "$IMG_URL"
         ```
       - No node-id (whole-file link or a project-alias key with no specific node): **do not render the top-level page/canvas.** Walk the tree to find the individual frames that match the ticket scope — `GET /v1/files/<FILE_KEY>?depth=2` lists pages → their child frames with `id` + `name`. Match frame `name`s against the ticket's screen/feature (e.g. a ticket about "Fund report" → the frame named `Fund report`, not its parent page), pick the 1–few matching frame ids, and render **each frame id individually** through the same `/v1/images` call above. If nothing matches by name, render the most plausible top-level *frames* (a frame is `type:"FRAME"`, not the `CANVAS`/page that holds them) individually, or just record the link in the index if no single frame is sensible — never collapse to one whole-canvas render. Any Figma failure (bad PAT → `403`, unknown key → `404`) is a one-line `⚠️` warning, never an abort.
     - `attachments.md` — a single table `| source | filename | type | local path | url | digest |` covering **both** tracker and Figma items (`source` = the tracker id, e.g. `jira`, or `figma`). Then, **below the table, embed every image** (mimetype contains `image`, or title ends in `.png/.jpg/.jpeg/.gif/.webp`, or any Figma render) with `![title](attachments/<source>/<name>)` so it renders in the editor.
       **Non-image attachments are downloaded too, never link-only.** PDFs, `.docx`, `.xlsx`, `.csv`, archives — pull them all down (see Appendix A.2), **extract their text** (Appendix A.2.1), and put a 1–2 sentence `digest` in the table row saying what the document contains and what it settles. A document you couldn't parse gets `⚠️ not parsed — read it manually` in its digest cell, so the user knows the guide was written without it.
   Write the raw ticket content faithfully; do not summarise or drop sections at this stage.
   - `<ticket-folder>/context.md` — move `${TMPDIR:-/tmp}/tackle-<KEY>-context.md` (Phase 1 step 11) here.
   - `<ticket-folder>/spec-progress.md` — **create the checkpoint now** on a fresh run (format: router *Checkpoint and resume* §3), with P1 ticked and the Decisions known so far. On a resume it already exists: keep it.
4. **Fallback only if the fetch fails or the ticket genuinely can't be fetched** (no API access from this machine, no credentials the user can give): switch to the `local` adapter of `references/trackers.md` — an existing `<ticket-folder>/<KEY>.md` or `.txt`, then `<ticket-store>/<KEY>.txt`, then ask the user to paste the ticket text or give a path — and still write it to `<ticket-folder>/<KEY>.md` so future runs are cached. Never invent ticket content.
5. Read the persisted text — enough to decide the mode (step 7). The full extraction (goal, scope, acceptance criteria, edge cases, recipients, deadlines) is Phase 5's `requirements.md`; do not keep it only in context.
6. **Sweep the referenced tickets.** A ticket rarely stands alone: the real acceptance detail, the original spec, or the bug that caused this bounce-back often lives in a *sibling* ticket. Collect every reference, fetch each one **read-only**, and mine it for context the current ticket assumes but never states.

   **a. Collect the references** from four places:
   - **Structured tracker links** — the links the adapter returned in step 2: parent, children / sub-tasks, linked, related, blocking / blocked-by, duplicates.
   - **Ticket IDs in prose** — scan the description **and every comment** for the same ID shape as `<KEY>`. A generic regex that catches key-style trackers (ClickUp custom ids, Jira, Linear, YouTrack): `\b[A-Z][A-Z0-9]+-[0-9]+\b` (e.g. `PROJ-1234`, `ENG-42`); for GitHub / GitLab also `#<n>` and `<owner>/<repo>#<n>`; for Azure DevOps `#<n>` and `AB#<n>`. Derive the prefix from `<KEY>` itself when it has one, but do not *restrict* to that prefix — cross-project references are exactly the ones worth reading.
   - **Ticket URLs** of the tracker (the URL shapes of `references/trackers.md` §1) — take the ticket they point to.
   - **Never** follow a reference that is obviously not a ticket (a commit SHA, a version tag like `V2-1`, a date). When unsure, fetch it — a 404 is cheap and non-fatal.

   **b. Deduplicate and bound the sweep.** Drop `<KEY>` itself and anything already fetched. Follow references **one level deep only** — read the tickets this ticket names, but do **not** recurse into *their* references (that explodes fast and drifts off-topic). Cap at **10** related tickets; if there are more, fetch the ones cited in the *comments* first (freshest signal), then those in the description, and **log a one-line `⚠️` naming the refs you skipped** — never silently truncate.

   **c. Fetch each one** with the same read-only adapter calls as step 2 (body + comments), with the same id handling. **A failed fetch is a `⚠️` warning, never an abort** — a referenced ticket may be in a project or workspace the token can't see.

   **d. Persist a digest,** not the raw dumps: write `<ticket-folder>/related-tickets.md` with one section per related ticket — `### <REF> — <name>` then a `Status · Relation · Why it matters here` line and a **short** summary (goal, and specifically what it tells us that `<KEY>` leaves unsaid). `Relation` is how you found it: `linked` / `dependency` / `parent` / `subtask` / `mentioned in description` / `mentioned in comment by <user>`. Keep each section tight — this is context, not an archive. Do not download the related tickets' attachments.

   **e. Feed it forward.** Use what you learned in the Phase 5 analysis and cite it in the guide the same way you cite code: name the ticket (`PROJ-1199 says the feed only delivers EXPECTED`). Anything a related ticket **contradicts** in the current ticket becomes a §3 open question. If a related ticket is the one that *caused* this review-failed ticket, its content is prime material for the §2 reproduction.

   If there are no references at all, write nothing and say so in one line.
7. **Determine the ticket mode** (`new` vs `rework` — `analyse` was handed off at parse time). If the user passed an explicit mode token, honour it and skip inference. Otherwise (mode `auto`) infer it — **weight the comments heaviest**, they carry the real bounce-back signal:
   - **`rework` signals:** a status like `Reopened` / `In Review` / `QA Failed` / `Rejected`; comments describing what is *still wrong* after a prior delivery ("this is still broken", "doesn't work on role X", "regression", QA screenshots of a failure, a reviewer requesting changes); the body referencing an earlier PR / commit / build that was rejected.
   - **`new` signals:** first-time `Open` / `To Do` status, a spec/acceptance-criteria body with no prior-delivery references, an empty or purely-clarifying comment thread.
   - **Record the outcome** in the checkpoint `Decisions` (`mode=rework (QA comment 2026-11-20)`) and state `Mode: rework (inferred from comments — QA bounced build #123)` or `Mode: new (explicit)` etc. in the Phase 1 announcement, and carry the mode forward — it decides whether Phase 6 emits the **§2 Reproduction** section and the reproduce-then-confirm manual checks.
   - If the signals genuinely conflict and no token was given, default to `rework` (reproducing a non-bug is cheap; missing a real defect is not) and flag the ambiguity as a §3 open question.

8. **Finish the phase — the fingerprint.** Write `<ticket-folder>/ticket-fingerprint.txt` **by script from the API JSON** of steps 2 and 6, never from the markdown you wrote (that text is re-worded on every run, so its hash would always differ). One line each, sorted: `body <sha256 of the raw description field>`, `comment <id> <created-or-updated timestamp>`, `attachment <id>`, `link <ref>`. Then hash it:
   ```bash
   cd "<ticket-folder>" && sha256sum ticket-fingerprint.txt | cut -c1-16
   ```
   Fresh run → record it as `ticket=` and tick `P2`. Resume → compare it with the recorded one; differs → the router's *ticket delta* (§7), never a full redo. **On every resume this phase runs again** (steps 1–3, 6 and 8 — downloads already on disk are skipped); steps 4, 5 and 7 are skipped when the mode is already recorded.
