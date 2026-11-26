<!-- tackle:spec appendix — read it before the first download of Phase 2 (and when Phase 5 reads a document). -->

## Appendix A — API cookbook: pulling attachments out of the tracker and Figma

Phase 2 tells you *what* to download. This appendix (with the tracker's section of `references/trackers.md`) tells you *how*, because these APIs have quiet failure modes that produce a file on disk which is **not** what you asked for. It covers **every attachment type** — images, PDFs, Word/Excel documents, CSVs, archives — not just screenshots. **Every call here is a GET. Never POST/PUT/DELETE.**

### A.1 — Golden rule: verify every download

> **Maintainer note — never write a bare dollar-digit in this file.** The harness replaces dollar-zero, dollar-one, dollar-two… with the words typed after `/tackle:spec` before the agent reads it, which silently corrupts shell and awk snippets. Shell positionals are written in brace form (`${1:?…}`, `${3:-doc}`), awk's whole-record as `$(0)`.

A `curl` that exits `0` proves nothing. Trackers hand back an HTML login page and Figma hands back a JSON error body — both land as a "successful" file. After **every** download, check it. For images, assert the MIME type; for documents, assert it is non-empty and **not** an HTML error page:

```bash
verify_image() {                       # usage: verify_image <path>
  local f="${1:?path}"
  [ -s "$f" ] || { echo "⚠️  empty: $f"; rm -f "$f"; return 1; }
  case "$(file -b --mime-type "$f")" in
    image/*) return 0 ;;
    *) echo "⚠️  not an image ($(file -b --mime-type "$f")): $f"; head -c 200 "$f"; rm -f "$f"; return 1 ;;
  esac
}

verify_download() {                    # usage: verify_download <path>  — for PDFs, docx, xlsx, csv, ...
  local f="${1:?path}" mt
  [ -s "$f" ] || { echo "⚠️  empty: $f"; rm -f "$f"; return 1; }
  mt="$(file -b --mime-type "$f")"
  case "$mt" in
    text/html) echo "⚠️  got an HTML error page, not a file: $f"; head -c 200 "$f"; rm -f "$f"; return 1 ;;
    *) echo "ok: $f ($mt)"; return 0 ;;
  esac
}
```

A failed verification is a one-line `⚠️` warning and you move on. **A missing attachment never aborts the run** — the guide degrades to the `attachments.md` caption plus an explicit "not retrieved" note.

### A.2 — Tracker attachments (images **and** documents)

**Where attachments hide** and **how to download them** depend on the tracker — see its section of `references/trackers.md` (for example: ClickUp comment images exist only in the structured `comment[]` array, Jira inline images are `!name.png!` references to the attachment list, GitHub / GitLab / Linear files are links inside the markdown that need the token on private projects). Download with `dl_ticket_file` (`references/trackers.md` §5): it follows redirects, retries without the auth header for pre-signed URLs, and runs the A.1 verification.

- **Download every attachment, not just images.** A ticket's real spec is often a `.pdf`, `.docx`, `.xlsx`, or `.csv` — an acceptance matrix, a regulator's template, a mapping table. Skipping them means writing the guide blind. Route by `mimetype` / extension:
  - **Images** (`image/*`, `.png .jpg .jpeg .gif .webp .svg`) → `verify_image`, then embed in the guide.
  - **Documents** (`.pdf .docx .doc .odt .rtf .md .txt`) → download, then **extract the text and read it** (see A.2.1). Never rely on the filename alone.
  - **Spreadsheets / data** (`.xlsx .xls .ods .csv .tsv .json .xml`) → download, then read the sheet/rows. These usually hold the exact field mapping or status list the ticket references in passing.
  - **Archives** (`.zip`) → download, list the entries, and extract only what looks relevant (`unzip -l`, then `unzip -j`). Do not blindly expand a large archive.
  - **Anything else** (binaries, `.mp4`, unknown types) → download only if small, otherwise record the link in `attachments.md` and warn in one line.
- For a **document**, a thumbnail / preview URL is a picture, **not the file**. Always take the real file URL for non-images; previews are for screenshots only.
- **Name files `{id}_{name}`** (per the adapter) with spaces → underscores, preserving the original extension. The `id` prefix is what keeps two `screenshot.png` (or two `spec.pdf`) uploads from colliding.
- **A download that fails, or a document you cannot parse, is a `⚠️` warning — never an abort.** Say so explicitly in `attachments.md` (`⚠️ not parsed — read it manually`) so the user knows the guide was written without it.

### A.2.1 — Reading the documents you downloaded

Downloading is half the job: an unread PDF informs nothing. After each non-image download, extract its text with whatever the runtime has, and **fold the content into the Phase 5 analysis** exactly like ticket prose. Try in order and stop at the first that works — if none is available, say so rather than guessing at the content:

| Type | Extraction (first that works) |
|---|---|
| `.pdf` | your runtime's native PDF reader (Claude Code's `Read` handles PDFs directly) → `pdftotext -layout f.pdf -` → `python3 -c` with `pypdf` |
| `.docx` | `python3 -c` with `python-docx` → `unzip -p f.docx word/document.xml` then strip tags → `pandoc -t plain f.docx` |
| `.xlsx` / `.ods` | `python3 -c` with `openpyxl` → `in2csv` / `libreoffice --headless --convert-to csv` |
| `.csv` / `.tsv` | read directly; print the header row + a few rows so the columns are visible |
| `.doc` (legacy) | `antiword` → `libreoffice --headless --convert-to txt` |
| `.txt` / `.md` / `.json` / `.xml` | read directly |

Keep a **short digest** of each document in `attachments.md` under its table row — what it contains and what it settles (e.g. *"3-page PDF: the recipient matrix. Confirms `AUDITOR` also receives the report — the ticket body never says so."*). If a document **contradicts** the ticket body, that is a §3 open question, and you cite the document the way you cite code. Do not paste an entire document into the guide; cite it and quote the lines that matter.

**Errors you will actually see:** `401` → bad tracker credentials, stop and tell the user which variable to fix; `404` on a ticket that exists → no permission on its project, or a wrong id form (see the adapter's notes); `429` → back off (see A.4).

### A.3 — Figma renders

**Auth header is `X-Figma-Token`, never `Authorization`.** Getting this wrong returns `403` with a body that looks like a permissions problem.

**Step 1 — find the right node.** Never render a `CANVAS` (a page) or a frame that wraps the whole project: Figma flattens whatever node you name into **one** PNG, so a page-level id yields a huge, unreadable image. Walk the tree and pick the individual screen/component frames the ticket touches:

```bash
# list pages -> their child frames (id + name + type), depth 2 is enough
curl -s -H "X-Figma-Token: $FIGMA_PAT" \
  "https://api.figma.com/v1/files/<FILE_KEY>?depth=2" \
| python3 -c '
import json, sys
doc = json.load(sys.stdin)["document"]
for page in doc.get("children", []):                 # type == CANVAS
    print(f"# page: {page[\"name\"]}")
    for n in page.get("children", []):
        print(f"  {n[\"id\"]:<12} {n[\"type\"]:<10} {n[\"name\"]}")
'
```

Match frame **names** against the ticket's screen/feature. Take the 1–few matching `FRAME` ids. If nothing matches by name, render the plausible top-level frames **individually** — never their parent.

**Step 2 — node-id format.** A URL carries `node-id=1732-78594` (a **dash**). The REST API wants `1732:78594` (a **colon**). Convert it, or every call returns an empty `images` map with no error:

```bash
NODE="${URL_NODE//-/:}"     # 1732-78594 -> 1732:78594
```

**Step 3 — render, then download.** `/v1/images` does **not** return pixels; it returns short-lived URLs (they expire — download immediately, never cache the URL). Batch several ids in **one** call to stay under the rate limit:

```bash
IDS="1732:78594,1732:78600"                       # comma-separated, one call
curl -s -H "X-Figma-Token: $FIGMA_PAT" \
  "https://api.figma.com/v1/images/<FILE_KEY>?ids=$IDS&format=png&scale=2" \
| python3 -c '
import json, sys
r = json.load(sys.stdin)
if r.get("err"): sys.exit(f"figma error: {r[\"err\"]}")
for node, url in r["images"].items():
    if url: print(node.replace(":", "-"), url, sep="\t")   # null url == render failed for that node
' | while IFS=$'\t' read -r node url; do
      dest="<ticket-folder>/attachments/figma/<FILE_KEY>_${node}.png"
      [ -f "$dest" ] || { curl -sL -o "$dest" "$url"; verify_image "$dest"; }
  done
```

**`scale=2`** is the sweet spot for legibility (max is `4`). Use `format=png` for UI; `svg` only if the guide needs a vector.

**A `null` value in the `images` map** means Figma could not render *that* node (often a hidden layer) — skip it with a `⚠️`, don't retry in a loop.

**Errors:** `403` → bad/expired PAT, or the file is in an org the token can't reach. `404` → wrong `FILE_KEY`. `400` → malformed `ids` (almost always the dash-vs-colon bug). Any Figma failure is a `⚠️` warning, never an abort — Figma is a **secondary** source.

### A.4 — Rate limits and politeness

The tracker and Figma APIs return **`429 Too Many Requests`**. Retry at most **3** times with exponential backoff (1s, 2s, 4s) and honour a `Retry-After` header if present. Prefer **one batched call** (Figma: many `ids`; the tracker: one call returning many fields) over a loop of single calls. If a batch still 429s, degrade to recording links in `attachments.md` and warn — never spin.
