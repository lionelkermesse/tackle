# Changelog

All notable changes to tackle. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/). The version lives in `.claude-plugin/plugin.json`.

## [1.17.0] — 2026-12-07

### Added
- `review --verify[=<pass>]`: after the author pushed fixes, checks every finding of an earlier review pass (fixed, fixed differently, partly fixed, still open) with the new line as evidence, and reviews only what changed since for regressions — callers of changed code, lost behaviour, weakened tests. Ends with a verdict; works on rebased branches.

## [1.16.0] — 2026-12-01

### Added
- `/tackle:tickets`: the tickets assigned to you, newest update first, with where each stands in tackle and the command to run next. Read-only, on every supported tracker.

### Changed
- Every command probes a write and the tracker before any discovery, so a setup whose permission checks block it stops in seconds instead of after minutes of lost work; a refused action is retried once at most and never routed around (`references/permissions.md`).
- Credentials are read from the environment first; the shell rc files are sourced only when a variable is empty.
- Docs: how to allow tackle's actions so Claude Code's auto-mode check (a model call, slow on a local gateway) is not needed.
- README and docs present tackle as working with any model, frontier or local; small local windows are one setting it handles, not the only one.

## [1.15.0] — 2026-12-01

### Added
- New README in English, French, German and Spanish, with logo, badges, examples, workflow diagrams and FAQ.
- Documentation site under `docs/` (GitHub Pages): getting started, one page per command, guides for local models, resume, trackers and safety, and a full flag reference.
- `CHANGELOG.md`, `CONTRIBUTING.md`, MIT `LICENSE`.
- `.claude-plugin/marketplace.json`: Claude Code users can install in one step with `/plugin install tackle --marketplace lionelkermesse/tackle`.
- Plugin manifest gains author, homepage, repository, license and keywords.

### Changed
- `analyse` audits the ticket branch in a git worktree when another branch is checked out or the tree has uncommitted changes, instead of checking it out in your directory.
- `analyse` suggests `/tackle:rework` for a fix guide covering the gaps.

## [1.14.0] — 2026-12-01

### Added
- `/tackle:rework <REF>`: a command of its own for tickets sent back by QA (same engine as `/tackle:spec <REF> rework`).

## [1.13.0] — 2026-12-01

### Changed
- `impl` and `spec` no longer stop when another branch is checked out or the tree has uncommitted changes: they work in a git worktree of the ticket's branch (`references/worktree.md`).
- `review` takes the ticket from the branch name, then the MR title and description, and still runs when there is none; with no target it reviews the current branch.
- The spec mode for tickets sent back by QA is renamed `rework` (the old `review` token still works), so it is no longer confused with the code review command.

## [1.12.2] — 2026-11-27

### Fixed
- `review --post` on GitLab: an accepted comment was reported as failed because the API answer has no web link, which could lead to posting twice.

## [1.12.1] — 2026-11-27

### Fixed
- `review --post` on GitLab: comments are sent with the JSON content type GitLab requires, and the MR's current head is re-read right before posting so comments never land on lines that moved after a new push.

## [1.12.0] — 2026-11-27

### Added
- `review --post-from=<pass|latest|file>`: post an existing review file without reviewing again; findings fixed since are left out and moved lines re-anchored.

## [1.11.0] — 2026-11-27

### Changed
- Each review run writes a new numbered pass (`review-MR<n>-<pass>.<lang>.md`) instead of overwriting the previous review; a new pass re-checks the previous pass's findings first.

## [1.10.1] — 2026-11-27

### Added
- A finished review can be posted later by re-running with `--post`; the batch question gains a **later** option.

## [1.10.0] — 2026-11-27

### Changed
- `review` writes each finding to the report as soon as it is verified and resumes an interrupted run.
- Every review check has a cap (5 tool calls at `normal`, 10 at `deep`); unsettled findings go to *Unverified* with the command that settles them.
- `review --post` posts batch by batch while the review runs, each batch confirmed first.

## [1.9.0] — 2026-11-26

### Added
- `spec` is resumable: `spec-progress.md` checkpoint, every phase writes its result to the ticket folder, the guide is written part by part.
- Numbered requirements (`requirements.md`, GIVEN/WHEN/THEN) with `Covers:` on every guide step and test, and a coverage check in the audit.
- `questions.md` with recommended defaults; answers filled later rewrite only the affected guide parts; `--clarify` asks them up front.
- `--restart`, `--redo=<phase>`, `--context` for `spec`.

### Changed
- `spec` is split into a small router and one file per phase, loaded only when that phase runs.
- A changed ticket updates only the requirements it touches and rewrites only the guide parts that cover them.

## [1.8.0] — 2026-11-25

### Added
- `review --post[=inline|summary]`: post the review on the MR/PR after a preview and explicit confirmation.
- `review --lang` writes exactly the listed languages (default English only).

### Earlier
- `spec`, `impl`, `review`, `analyse` and `secaudit` as one plugin; context-window aware inline-or-delegate planning; tracker adapters for Jira, GitHub, GitLab, Azure DevOps, Linear, ClickUp, YouTrack and local files; an installer for 19 agents; a security audit generalised to any stack against 155 controls.

[1.17.0]: https://github.com/lionelkermesse/tackle/releases/tag/v1.17.0
[1.16.0]: https://github.com/lionelkermesse/tackle/releases/tag/v1.16.0
[1.15.0]: https://github.com/lionelkermesse/tackle/releases/tag/v1.15.0
[1.14.0]: https://github.com/lionelkermesse/tackle/releases/tag/v1.14.0
[1.13.0]: https://github.com/lionelkermesse/tackle/releases/tag/v1.13.0
[1.12.2]: https://github.com/lionelkermesse/tackle/releases/tag/v1.12.2
[1.12.1]: https://github.com/lionelkermesse/tackle/releases/tag/v1.12.1
[1.12.0]: https://github.com/lionelkermesse/tackle/releases/tag/v1.12.0
[1.11.0]: https://github.com/lionelkermesse/tackle/releases/tag/v1.11.0
[1.10.1]: https://github.com/lionelkermesse/tackle/releases/tag/v1.10.1
[1.10.0]: https://github.com/lionelkermesse/tackle/releases/tag/v1.10.0
[1.9.0]: https://github.com/lionelkermesse/tackle/releases/tag/v1.9.0
[1.8.0]: https://github.com/lionelkermesse/tackle/releases/tag/v1.8.0
