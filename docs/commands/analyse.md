---
title: /tackle:analyse
parent: Commands
nav_order: 6
---

# `/tackle:analyse` — implementation audit
{: .no_toc }

Something was built. How complete and how correct is it, against the specification? `analyse` answers with evidence — test runs, a live walk of the app, the ticket's history — and an estimate of what is left.
{: .fs-6 .fw-300 }

## Usage

```text
/tackle:analyse <TICKET-REF> [flags]
/tackle:spec <TICKET-REF> analyse            # same thing
```

```text
/tackle:analyse PROJ-1234
/tackle:analyse PROJ-1234 --levels=unit,it   # skip the UI level
/tackle:analyse PROJ-1234 --lang=fr
```

| Flag | Default | Meaning |
|---|---|---|
| `--levels=unit,it,ui` | all three | Test levels to run; a level left out is reported `NOT RUN` |
| `--lang=<code>` | `en` | Language of the report |
| `--base-branch=<branch>` | detected | Base branch |
| `--tracker=<id>` | detected | Force the tracker |
| `--spec[=openspec\|speckit]` | off | Cite living specs as evidence (nothing is written into the engine) |
| `--context=<tokens>` | measured | Override the context window |

Read-only on source and git history. It may run the project's test suites, start its local stack and drive the app in a browser.

## The report — `analysis-report.md`

1. **Verdict & scorecard** — `READY` or `NOT READY — ~<n>h remaining`, then `Spec item | ✅/⚠️/❌ | Evidence | Estimate`.
2. **Ticket & specification** — the goal and the numbered, verifiable spec items (from `requirements.md` when spec already wrote one).
3. **Timeline** — every status change and the exchanges that changed the scope.
4. **Coverage matrix** — per item: the implementing code, or the exact gap.
5. **Test evidence** — unit, integration, UI: the command, the result, screenshots of the live walk.
6. **Remaining work & estimates** — in hours, split dev vs. test, with the risk.
7. **Open questions for the PO / BA** — each with a recommended default.
8. **If work resumes** — the audited commit and the suggested next step (often [`/tackle:rework`](rework.md)).

Every claim cites a `file:line`, a test-run excerpt or a screenshot. A level that could not run caps the verdicts it would have proven at `⚠️ unverified`.
