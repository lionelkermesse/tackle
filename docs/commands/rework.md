---
title: /tackle:rework
parent: Commands
nav_order: 2
---

# `/tackle:rework` — a ticket that came back
{: .no_toc }

For a ticket that was delivered and then rejected by QA, a reviewer or the PO. It reproduces the reported defect first, then writes the guide for the fix on the next round branch.
{: .fs-6 .fw-300 }

## Usage

```text
/tackle:rework <TICKET-REF> [flags]
```

```text
/tackle:rework PROJ-1234
/tackle:rework PROJ-1234 --lang=fr --clarify
```

`/tackle:rework PROJ-1234` is exactly `/tackle:spec PROJ-1234 rework`: the same phases, flags, checkpoint and resume. A run started with one can be resumed with the other. See [`/tackle:spec`](spec.md) for every flag.

{: .warning }
This is **not a code review**. To review a branch or an MR/PR, use [`/tackle:review`](review.md). If you ask `rework` to review code, it stops and tells you so.

## What is different from a new ticket

| | New ticket | Rework |
|---|---|---|
| Branch | `PROJ-1234` | the next round, `PROJ-1234-v2` (or `-v3`…), branched from the previous round's tip — the pushed round is never reused |
| Ticket folder | `PROJ-1234/` | `PROJ-1234-v2/` — the previous round's guide stays untouched |
| Requirements | from the ticket | plus `R1 — <defect> no longer happens`, sourced from the QA comment |
| §2 Reproduce | `N/A` | filled: a table of role, route, seed needed, observed, expected |
| §7 Tests | covering the change | the **regression test** that fails on the old code comes first |
| §9 Manual test | the golden path | starts by re-running §2 and expecting it to pass |

## Where the reproduction steps come from

Never guessed. Exactly one source, checked in this order, and named in the guide's `Steps source:` line:

1. **The tester's steps**, quoted verbatim from the ticket, a comment or an attached test report.
2. **A reproduction tackle ran itself** this time — app, browser, API call or failing test — with what it observed.
3. **Neither possible** → the steps are marked `⚠️ UNVERIFIED — reconstructed from code reading`, and *"confirm these steps with QA"* becomes the first open question.

If the ticket shows no sign of a rejected delivery, rework still runs, but says so as the first open question.
