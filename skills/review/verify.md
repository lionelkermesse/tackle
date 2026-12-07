# /tackle:review --verify — were the findings fixed, and did the fix break anything?

Read only when the invocation has `--verify[=<pass|latest|file>]`. Paths are relative to this skill's directory. Everything in `SKILL.md` still holds — hard rules, check budget (Phase 5), live report, checkpoint, `--lang`, `--post` — except where this file says otherwise.

> **Maintainer note — never write a bare dollar-digit in this file** (see tackle:spec Appendix A.1).

A verify run does **not** review the whole change again. It answers two questions about one earlier pass:

1. **Fixed?** — for every finding of that pass: is the defect gone in the current head?
2. **Regression?** — did the commits pushed since that pass break something?

## V1. Resolve the pass being verified

After `SKILL.md` Phase 1 steps 1–6 (target, range, ticket, folder, passes):

1. **The verified pass** — `--verify` alone or `--verify=latest` → the latest finished pass (a verify pass too: step 2 follows it back to the original findings); `--verify=<n>` → pass `n`; `--verify=<path>` → that file (it must name this MR/branch, as for `--post-from`). No pass exists → stop: `Nothing to verify — no review of <target> yet. Run /tackle:review <target> first.`
2. **Its findings** — every `### F<n>` of its **Findings** section (legacy `### <n>.` too) plus its **Unverified** list, with each one's `path:line`, the *before* code and the *after* code of its fix. A verified pass that already verified an earlier one carries a status table: take its findings that are not `fixed` from there, so verifying the verify of a verify still lands on the original ids.
3. **Old head / new head** — old head and old base = the `head` and `base` shas in the verified pass's title line; new head and new base = the current ones (Phase 1). A title without a base (older files) → old base = `git merge-base <old> origin/<target>`. Same sha → no new commits: say so, write nothing, stop.
4. **Get the old shas** — `git cat-file -e <old>^{commit}` (and the old base); missing → `git fetch origin <sha>` (GitHub keeps pushed commits fetchable by sha; GitLab: the MR's versions API, `GET projects/<id>/merge_requests/<iid>/versions`, gives every pushed `head_commit_sha` and `base_commit_sha`). Still missing → **no old head**: V3 then reviews the whole current diff for regressions, and the report says why.
5. The run is a **new pass** (next number). The checkpoint records `kind=verify of=<verified pass> old=<sha> old-base=<sha> new=<sha>` and its lines are `- [ ] findings 1–10`, `- [ ] findings 11–20`…, then one `- [ ] delta unit <k>: <files>` per V3 unit, then `- [ ] final report` — ticked as in `SKILL.md` Phase 3. Start the live report (V4 header, `Verdict: ⏳ in progress`) before the first batch.

## V2. Fixed? — one line per finding

Unit `findings`, cut into batches of ~10 findings. For each finding, within the Phase 5 budget:

1. **Find its code in the new head.** Same `path` → read ~20 lines around the cited line (`git show origin/<source>:<path>`). Line moved → `grep -n` the first cited *before* line. File renamed → `git diff -M --name-status <old> <new>`. File deleted → search the new diff for where the logic went.
2. **Decide**, and always cite the new `path:line` as evidence:

   | Status | When |
   |---|---|
   | `fixed` | the defect is gone — the suggested fix or an equivalent one |
   | `fixed differently` | the defect is gone by another approach: say which, and check it in V3 like any other change |
   | `partly fixed` | some of the listed locations, or some of the cases — say which remain |
   | `still open` | the defect is still there (the *before* code, or the same behaviour under other code) |
   | `moot` | the code was removed and its behaviour with it, on purpose (the ticket or MR says so) |
   | `unverified` | the budget could not settle it — `confirm with <command>` |

   "The line changed" is not "fixed": read what the new code does for the case the finding described. When the finding named a missing test, `fixed` needs that test to exist and to assert the case.
3. **Append** to the live report's status table at once (one row per finding), update the status line, tick the batch.

## V3. Regression? — review only what changed since the old head

1. **Delta files** — the MR files whose change differs between the two heads, measured on the **MR's own diff**, so a rebase onto a newer base is not mistaken for new work:
   ```bash
   git diff --name-only <old-base>...<old>    # files of the MR then
   git diff --name-only <new-base>...<new>    # files of the MR now
   ```
   For each file in either list: `git diff <old-base>...<old> -- <f>` and `git diff <new-base>...<new> -- <f>` differ (compare their `sha1sum`, ignoring the `index` lines) → delta file. A file only in the old list → **dropped from the MR**: check that was intended. No old head (V1 step 4) → every file of the current MR is a delta file.
2. **Units** — the delta files, cut as `SKILL.md` Phase 3 says, each reviewed with the delta hunks first: `git diff <old> <new> -- <files>` when the old head is an ancestor of the new one (`git merge-base --is-ancestor <old> <new>`), else the file's whole current MR diff.
3. **What to look for** — the Phase 4 checklist, with these first:
   - **The fix itself** — does each `fixed` / `fixed differently` change handle the edge cases of the finding (null, empty, the other branch of the `if`, every caller)?
   - **Callers** — every function, endpoint, DTO field, column or event whose signature or meaning changed in the delta: `grep` its callers in the new head (budget: 5 calls per symbol) and check they still match.
   - **Lost behaviour** — removed lines that were not part of a fix: a deleted check, branch, mapping, translation or test assertion.
   - **Tests** — tests deleted or weakened (assertion removed, expectation edited to match new output, `@Disabled` / `skip`), and whether each fix got a test.
   - Anything new in the delta that the earlier pass never saw — reviewed like a normal unit.
4. **Write** each verified regression or new defect to the live report under `## New findings`, numbered after the highest id of the verified pass (`F13`, `F14` …) so ids never clash, with `Status: verified · new in pass <p>` and a fix snippet as usual (hard rule 3).
5. `--build` or `--depth=deep` → also compile and run the tests of the delta's modules (log rule); a failing test is a finding, a test that now passes because its assertion was removed is a finding too.

## V4. The verify report

Same file naming as any pass: `review-MR<n>-<pass>.<lang>.md`.

~~~markdown
# Verification — MR !<n> pass <pass> (verifies pass <k>) — `<source>` → `<target>`

<MR title> — head `<new short sha>` (was `<old short sha>` in pass <k>), <date>
Ticket: <REF> · Plan: <context plan line>

**Verdict: ❌ not ready — 2 findings still open, 1 regression**
<or: ✅ every finding fixed, no regression found>

## Findings of pass <k>
| # | Severity | Title | Now | Evidence |
|---|---|---|---|---|
| F1 | HIGH | Backfill writes codes the enum does not know | ✅ fixed | `0042-backfill.sql:12` maps through `ReportCode.of` |
| F4 | MEDIUM | … | ❌ still open | `ReportService.java:151` still returns `null` for an empty list |

## New findings
### F13 · HIGH — <title>
…

## Unverified
## Checked and fine
## Not covered
~~~

- The verdict is ✅ only when every finding is `fixed`, `fixed differently` or `moot` **and** there is no new finding of severity MEDIUM or above. LOW/NIT new findings are listed but do not block.
- Rank `still open` and `partly fixed` rows first, then new findings by severity.
- In chat: the verdict line, the status table, and the snippet of each still-open or new HIGH+ finding.

## V5. Posting a verify pass (`--post` only)

Everything in `SKILL.md` Phase 7 applies (preview, explicit yes per batch, comments only). What is posted:
- **New findings** — inline, like a normal batch.
- **One summary comment** — the verdict and the status table.

Never resolve, edit or reply-resolve the earlier discussions, even for a `fixed` finding: closing a thread is the author's or reviewer's call, and tackle only comments.
