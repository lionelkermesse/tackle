---
title: Local and small models
parent: Guides
nav_order: 1
---

# Local and small models
{: .no_toc }

tackle runs on frontier and local models alike. Every command sizes its work to the window it actually has, so a 128k-token local model finishes a long ticket instead of dying halfway with *"Context limit reached"*, and a 1M-token model runs it in one pass.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

---

## How the window is found

The first source that answers wins:

1. the `--context=<tokens>` flag (`128k`, `200000`, `1m`);
2. what the agent says about its own model (a `[1m]` / `-1m` model suffix means 1,000,000);
3. agent environment hints such as `CLAUDE_CODE_AUTO_COMPACT_WINDOW`;
4. nothing known → **128,000**. Guessing too small only costs a few extra subagents; guessing too big crashes the run.

## The decision

```mermaid
flowchart LR
    E["estimate the work E<br/>(bytes ÷ 4 + per-step costs)"] --> D{"used + E ≤ 60% of W?"}
    D -- yes --> IN["inline: one pass"]
    D -- "no, subagents available" --> DL["delegate: fresh workers,<br/>each batch ≤ 45% of W − 30k"]
    D -- "no subagents" --> CP["checkpointed inline:<br/>stop at ~70%, re-run resumes"]
```

The 40% headroom absorbs tool output, reasoning and one compaction. When delegating, the orchestrator keeps only the checkpoint and the workers' five-line replies; each worker gets a self-contained brief and reads the files it needs — never the orchestrator's memory.

Every command announces its plan in one line, e.g. `Context plan: W=128k, E≈190k → delegate (research 5 workers, guide 6 parts)`.

## Rules that keep the context small

- Large files are never read whole: search for the anchor, then read about 40 lines around it.
- Build and test output goes to a log file; only the exit code and the matching error lines are shown.
- A finished phase is written to a file and dropped from working memory: the file holds it now.
- `/tackle:spec` loads a small router plus the instructions of the phase it is running (about 10–14k tokens at a time), not the whole ~36k-token skill.

## Setting up a local model behind an Anthropic-compatible gateway

For Claude Code pointed at a local or self-hosted model (vLLM, LiteLLM, Ollama…), tell the agent the **real** window the backend serves — gateways often advertise more than the model actually accepts. A typical wrapper:

```bash
claude-local() {
  ANTHROPIC_BASE_URL="https://llm-gateway.example.com" \
  ANTHROPIC_AUTH_TOKEN="$LLM_GATEWAY_KEY" \
  ANTHROPIC_DEFAULT_OPUS_MODEL="qwen3-coder" \
  ANTHROPIC_DEFAULT_SONNET_MODEL="qwen3-coder" \
  ANTHROPIC_DEFAULT_HAIKU_MODEL="qwen3-coder" \
  CLAUDE_CODE_DISABLE_1M_CONTEXT=1 \
  CLAUDE_CODE_AUTO_COMPACT_WINDOW=112000 \
  CLAUDE_CODE_MAX_OUTPUT_TOKENS=16000 \
  BASH_MAX_OUTPUT_LENGTH=12000 \
  CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS=10000 \
    claude "$@"
}
```

- **Prompt + output must fit the backend's limit**: with a 128k backend, a 112k compaction window plus 16k output tokens leaves no request over 128k.
- Cap tool output (`BASH_MAX_OUTPUT_LENGTH`, `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS`) so a single command cannot flood the window.
- Do not put `#` comment lines inside the backslash-continued block: a comment ends the command early, the variables are never set, and the agent silently talks to its default model.
- tackle reads `CLAUDE_CODE_AUTO_COMPACT_WINDOW` as the window, so no `--context` flag is needed with this wrapper.

## When a run still stops

Run the same command again. Every command resumes from its checkpoint in the ticket folder — see [Resume and checkpoints](resume.md).
