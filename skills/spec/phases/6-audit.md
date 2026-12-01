<!-- tackle:spec phase file — read it only when running Phase 6.5. The router (`SKILL.md`) holds the parameters, hard rules, checkpoint, context plan and anti-patterns. Paths here are relative to the skill directory (the folder holding `SKILL.md`, one level above this file); a bare `references/…` means `../../references/…`. -->

## Phase 6.5 — Self-audit gate (mandatory — do not skip)

Before moving on, **audit the guide you just assembled** against this checklist. Work **one part at a time** (`guide-parts/*.md`, read by offset/limit when large) so the audit itself fits a small window; the grep/awk checks run on the assembled `implementation-guide.md`. This exists because the single most common failure is emitting §5–§7 as prose bullets with no code.

**Record every result in `<ticket-folder>/audit.md`** — one line per check: `<n>. pass` or `<n>. FAIL — <part file> — <what>`. A failing check is fixed **in its part file** (inline, or a worker with the Phase 6 part brief plus `Fix: <the FAIL line>`), then `implementation-guide.md` is re-assembled and only the failed checks run again. After 3 rounds a check that still fails stays `FAIL` in `audit.md`, the line `P6.5` is ticked `— ⚠️ <n> checks failing`, and Phase 8 lists them. A resumed run re-runs only the `FAIL` lines of an existing `audit.md` — unless the router deleted it (invalidation or ticket delta), in which case every check runs.

1. **Every §5 and §6 step that changes code contains at least one fenced code block.** Scan each numbered step. A step whose `What:` is only bullets like *"Add field X to Y.java"* or *"Update the array to include…"* with **no ` ``` ` block** is a defect → rewrite it with the real before/after fenced diff. Grep-style self-check you can run:
   ```bash
   # count fenced blocks in the guide; if §5/§6 have steps but blocks are near zero, you failed
   grep -c '^```' "<tackle-folder>/implementation-guide.md"
   ```
2. **Every §7 test is a complete fenced code block, not a list of "cases".** If you see `Case 1: … → …` prose or a bulleted list of assertions instead of an actual `@Test`/`it(...)`/`def test_…` method body in a fenced block, rewrite it as real code.
3. **Every code block that edits an existing file has a `path/to/File.ext:line` header** and the line was re-read from disk this run (not from memory).
4. **New files show their full body** in a fenced block, not a description of what to implement.
5. **Rework mode:** §2 is filled (not the `N/A` placeholder) and §7 contains the regression test that reproduces the §2 defect. §2 carries its `Steps source:` provenance line — verbatim tester/BA steps, live-reproduced this run, or explicitly `⚠️ UNVERIFIED` with the matching §3 question. Steps inferred from code but presented without the `UNVERIFIED` marker fail this check.
6. **Every ticket image that informs a step is embedded** with a relative `![](attachments/<source>/<name>)` path.
7. **Every downloaded document was read, not just listed.** Each non-image attachment has a digest in `attachments.md`, or an explicit `⚠️ not parsed` note. A `.pdf`/`.docx`/`.xlsx` that informed a decision is cited where it's used.
8. **Referenced tickets were swept.** `related-tickets.md` exists (or you stated in one line that the ticket references none), and anything a related ticket contradicts appears as a §3 open question.
9. **The guide is written in the `--lang` language** (default `en`), while code, paths, `file.ext:line` citations, commands and the commit message stayed untranslated.
10. **Markdown `**` hygiene.** No line ends with a closing `**` while the next line carries content — that renders as one run-on paragraph. Self-check:
    ```bash
    # flag a line ending in ** whose next line is plain prose.
    # a following blank line, list item, table row, heading or fence is fine — only glued prose is a bug.
    awk '
      /^[[:space:]]*(```|~~~)/ { inblk = !inblk; prev = $(0); next }
      !inblk && prev ~ /\*\*$/ && $(0) !~ /^[[:space:]]*$/ \
        && $(0) !~ /^[[:space:]]*[-*|>#]/ && $(0) !~ /^[[:space:]]*[0-9]+\./ \
        { print FILENAME":"NR-1": glued bold label -> " prev }
      { prev = $(0) }' "<ticket-folder>/implementation-guide.md"
    ```
    Any hit → insert a blank line after the bold label (or pull the text up onto the same line) and re-run until it prints nothing.

11. **Requirement coverage.** Every `Status: clear` requirement of `requirements.md` (`dropped` ones are exempt) is served by at least one §5/§6 step **and** one §7 test — or the §4 coverage matrix says why not (`no code change — <reason>`, `covered by the manual test §9 #4 only — <reason>`). Every `open` requirement appears in §3 through its question. The §4 matrix matches what the parts really say:
    ```bash
    cd "<ticket-folder>"
    for r in $(grep -oE '^### R[0-9]+' requirements.md | cut -d' ' -f2); do
      s=$(find guide-parts -name '0[56]-*.md' -exec cat {} + | grep -cE "Covers:.*\b$r\b")
      k=$(find guide-parts -name '07-*.md' -exec cat {} + | grep -cE "Covers:.*\b$r\b")
      echo "$r steps=$s tests=$k"
    done
    ```
    A clear requirement with `steps=0` or `tests=0` and no reason in the matrix → FAIL on the matching part.
12. **Questions are consistent.** Every `Q<n>` of `questions.md` appears in §3 with the same number, and a filled `Answer:` is what the affected steps follow (its `Affects:` line names them) — no step still built on the default the user overruled.
13. **Nothing came from memory.** Every `file.ext:line` in §5–§7 is a site of `research/*.md` or was re-read this run, and every fact §1 states about the DB is in `db.md`.

State in one line that the audit passed (e.g. *"Self-audit: 14 fenced blocks across §5–§7, all edit steps carry file:line, tests are real code, 3 documents read, no glued bold labels — pass."*) before Phase 7. If it did not pass, you have not finished Phase 6. Tick `P6.5 audit → audit.md` only when every line of `audit.md` is `pass` (or after the third round, as described above).

Before ticking, also run the router's *Anti-patterns* list against the guide.
