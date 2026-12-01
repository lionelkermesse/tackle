# Contributing to tackle

Thanks for helping. tackle is a set of plain-Markdown skills read by many different AI agents — some of them small local models — so a few rules matter more than usual.

## Reporting a problem

Open an issue with:

- the command and flags you ran, and the agent and model (e.g. *Claude Code + Qwen3-Coder 128k via vLLM*);
- what happened, with the last lines of the agent's output;
- the relevant checkpoint file from the ticket folder (`spec-progress.md`, `progress.md`, `review-progress.md`) if the run stopped.

Remove ticket content, tokens, internal URLs and anything private before posting.

## Rules for skill files

1. **Agent-agnostic.** Never require an assistant-specific tool. Name the capability (*"read the file"*, *"spawn a subagent"*) and, at most, give one tool as an example.
2. **Small-window first.** A skill must work on a 128k-token model. Keep `SKILL.md` files lean; put detail that only one phase needs into a file loaded by that phase (see `skills/spec/phases/`). Never ask the model to read a large file whole.
3. **State in files.** Anything a later step needs must be written to the ticket folder before the step that produced it ends. Checkpoints are ticked only after their file exists and passes its check.
4. **Read-only by default.** No write to a tracker or forge, no commit, no push. Posting review comments is the single, explicit, confirmed exception.
5. **No bare dollar-digit** (a dollar sign followed by a digit) in a `SKILL.md`: some agents substitute it with the command arguments before the model reads it. Write shell positionals as `${1:?…}` and awk's whole record as `$(0)`.
6. **Examples are generic.** Use `PROJ-1234`, `acme/shop`, `example.com` — never a real company, ticket or person.
7. **Keep cross-references valid.** Phase numbers (`Phase 4.5`, `Phase 6.5`) are cited by other skills; renumbering means updating every reference (`grep -rn "Phase" skills references`).

## Making a change

1. Edit the files in your tackle home (e.g. `~/.local/share/tackle`) — every installed agent sees the change immediately, no reinstall.
2. Try it on a real ticket with at least one small-window model (`--context=128k`).
3. Bump the version in `.claude-plugin/plugin.json` (patch: fix · minor: new behaviour or flag · major: breaking change) and add an entry to `CHANGELOG.md`.
4. Update the README (all languages if the change is visible there) and the matching page under `docs/`.
5. Open a pull request describing what changed for the user, not the file list.

## Releasing

1. Make sure `.claude-plugin/plugin.json`, `CHANGELOG.md` and the docs agree on the version.
2. On GitHub: **Releases → Draft a new release**, tag `v<version>` (e.g. `v1.15.0`), title `tackle <version>`, and paste that version's CHANGELOG section as the notes.
3. GitHub attaches the source archives automatically; users can download one instead of cloning.

## Documentation site

The site is built by GitHub Pages from the `docs/` folder (theme: Just the Docs, loaded remotely — no local build needed). To enable it: **Settings → Pages → Build and deployment → Deploy from a branch → `main` / `/docs`**. It is then served at `https://lionelkermesse.github.io/tackle/`.

To preview locally (optional): `cd docs && bundle exec jekyll serve` with the `github-pages` gem installed.
