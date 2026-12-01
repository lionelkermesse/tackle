# Permission checks — fail fast, never fight them

Shared by every tackle skill. Agents can gate actions behind a permission system: a prompt, an allowlist, or an automatic check that is itself a model call (and can time out on a slow or local model). tackle cannot make a refused action succeed, but it must not lose work or time to one.

> **Maintainer note — never write a bare dollar-digit in this file** (see tackle:spec Appendix A.1).

## 1. Preflight — before any discovery

Run these two probes first, before reading the codebase. They take seconds and catch a blocked setup before minutes of work are spent:

1. **Write probe:** with the agent's file-write tool, write one line to `${TMPDIR:-/tmp}/tackle-<KEY>-probe` (`<KEY>` = the ticket key, or the command name when there is none).
2. **Network probe** (only for a skill that calls the tracker or forge): the tracker's *Check* call from `references/trackers.md` §3, with `--max-time 20`.

An HTTP error (401, 404…) is a tracker problem: follow trackers.md §4. A call **refused or not run by the agent's permission system** is a setup problem: apply §2 now.

## 2. A refused call

- **Retry the same call once at most.** A refusal is not a flaky network: the second identical attempt rarely differs, and each one can cost minutes.
- **Never route around the check.** Do not redo a refused write with another tool (a shell heredoc instead of the write tool, `tee`, a script), do not split or disguise the command. The user's permission setup decides; tackle obeys it.
- **Stop cleanly**, in this order:
  1. if anything is still only in your context and a write *does* work, save it to the ticket folder (or the temp file the phase names) so the re-run resumes;
  2. tell the user, in a few lines: which action was refused (tool + target, e.g. `Write /tmp/tackle-PROJ-1234-context.md`, `curl api.example.com`), what is already on disk, and that re-running the same command resumes;
  3. point to the setup that avoids it: [Permissions](https://lionelkermesse.github.io/tackle/guides/context-window.html#permission-checks) — allow writes to the ticket store and temp dir, and the tracker's API host.

## 3. Commands that pass checks

Automatic checks judge each command on its face. Keep every command plainly what it is:

- **Do not source shell rc files by reflex.** Read the variable first (`[ -n "$CLICKUP_API_KEY" ]`); the agent's shell usually already has it. Source the rc files only when it is empty (trackers.md §4).
- **Never print or grep for a token**, not even masked: test that it is set, never what it is.
- **One purpose per command.** Do not chain a write, a network call and a file search in one line; split them, so a check on one does not block the others.
- **Bound every network call** with `--max-time` (curl) or the CLI's timeout, so a hung call ends.
- **Write files with the file-write tool**, not shell redirection, where the agent has one.
