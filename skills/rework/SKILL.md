---
name: rework
description: A ticket QA, review or the PO sent back after delivery — reproduce the reported defect first, then write the implementation guide for the fix on the next round branch (-v2, -v3…). Shortcut for `tackle:spec <REF> rework`; same phases, checkpoint and resume. Not a code review: to review a branch or MR/PR, use tackle:review.
argument-hint: "<TICKET-REF e.g. PROJ-1234> [--ticket-dir=<path>] [--lang=<code>] [--base-branch=<branch>] [--spec[=openspec|speckit]] [--clarify] [--restart | --redo=<phase>] [--context=<tokens>]"
---

# /tackle:rework — Fix guide for a ticket that was sent back

You have been invoked with: **`$ARGUMENTS`**

This command is `tackle:spec` with its mode fixed to `rework`. There is one set of instructions, owned by tackle:spec — this file only routes to it.

1. **Not a code review.** If the request is to review a branch, a commit range or an MR/PR, stop and point to `/tackle:review` instead.
2. **The invocation for tackle:spec** is the ticket ref, then the mode token `rework`, then every flag of the invocation above, unchanged — e.g. `PROJ-1234 --lang=fr` becomes `PROJ-1234 rework --lang=fr`.
   - No ticket ref → stop with `Usage: /tackle:rework <TICKET-REF> [flags]`.
   - A second mode token (`new`, `analyse`, `auto`) → stop and say which command fits: `/tackle:spec <REF>` for a new implementation or to let it decide, `/tackle:analyse <REF>` for an audit.
3. **Read `../spec/SKILL.md`** (relative to this skill's directory — your runtime tells you where that is) and follow it exactly. Wherever that file says `$ARGUMENTS` or "the invocation", use the string built in step 2: it was not substituted for you. Its phase files, `references/` and the checkpoint `spec-progress.md` work as they do for `/tackle:spec`, so a run started here resumes with either command.
4. **Mode is explicit:** skip spec's mode inference (Phase 2 step 7) and record `mode=rework (explicit — /tackle:rework)`. If the ticket shows no sign of a delivered and rejected implementation (no earlier round branch, no QA/review comment, first-time `Open` status), still run in `rework` mode, but put that doubt as the first §3 open question.
