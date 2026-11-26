# Context budget — inline or delegate?

Shared by `tackle:spec`, `tackle:impl`, `tackle:review` and `tackle:analyse`. Decide **once, before the heavy work**, whether the job fits in your own context window or must be split across subagents. Never assume a fixed window size: measure it.

## 1. Find your window `W` (tokens)

Take the first source that answers:

1. `--context=<tokens>` flag on the invocation (`--context=1m`, `--context=128k` accepted).
2. What your runtime tells you about your own model — system prompt, model id (a `[1m]` / `-1m` suffix means 1,000,000), or a status/`/context` command.
3. Runtime env hints, if set: `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, `CLAUDE_CODE_MAX_CONTEXT_TOKENS` (Claude Code), or the equivalent of your agent.
4. Nothing known → `W = 128000`. Being wrong on the small side only costs extra subagents; being wrong on the big side crashes the run.

Subagents run the same model unless your runtime says otherwise, so a worker window `Ww = W`.

## 2. Estimate the work `E` (tokens)

Rough rule: **1 token ≈ 4 bytes** of code or markdown (`wc -c`).

| Job | Estimate |
|---|---|
| impl | bytes of the guide sections still to apply ÷ 4 **+ 4k per step** (source reads + edit) **+ 3k per build/test run** |
| spec | 30k for Phases 1–4.5 **+ 25k per research unit** **+ 8k per guide part + 2k per §5–§7 step** **+ 15k audit** (only the units still unticked) |
| review | bytes of `git diff -U10` ÷ 4 **+ 2k per changed file** (surrounding reads) **+ 1k per expected finding** (≈ 1 per 100 changed lines) |

Add what you already used `U` (your runtime may report it; otherwise assume 30k).

## 3. Decide

- **Inline** when `U + E ≤ 0.6 × W`. One pass, no subagents. The 40% headroom absorbs tool output, reasoning and a compaction.
- **Delegate** when it does not fit **and** your runtime can spawn subagents (Claude Code `Agent` tool, Codex sub-tasks, any equivalent). Cut the work into batches with `E_batch ≤ 0.45 × Ww − 30k` (30k = a worker's own startup). The orchestrator keeps only summaries.
- **Checkpointed inline** when it does not fit and there are no subagents: work inline, write the checkpoint after every unit, and when about 70% of `W` is used, tell the user to compact/reset and re-run the same command. It resumes from the checkpoint.

Announce the plan in one line before starting, e.g.
`Context plan: W=1M, E≈140k → inline.` or `Context plan: W=128k, E≈310k → delegate, 4 batches.`

## 4. Rules for every mode

- Never read a whole large file: search for the anchor (`grep -n`), then read ~40 lines around it.
- Never print raw build/test output. Redirect it to a log in a temp dir and show only the exit code plus matching error lines:
  `<cmd> > "$LOG" 2>&1; echo "exit=$?"; grep -nE 'ERROR|FAIL|error TS|Tests run:.*(Fail|Err)' "$LOG" | head -30`
- Do not re-read a file after a successful edit.
- A worker brief is self-contained (it knows nothing else): goal, exact scope, the files/sections to read, the rules that apply, the return format, and "return at most N lines, no file dumps".
- A worker that dies (context, crash) loses nothing if it checkpoints as it goes: re-spawn it on what is left. Two spawns in a row without progress → mark the unit BLOCKED and move on.
