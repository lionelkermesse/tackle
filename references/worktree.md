# Worktree — work on another branch without touching the user's checkout

Shared by `tackle:impl`, `tackle:spec` (Phase 3) and `tackle:analyse` (Phase 3). Use it whenever the branch a skill must work on is **not** the branch checked out in the user's current directory. Never `git checkout` / `git switch` the user's directory away from what they have there, and never stop just because another branch is checked out: give the work its own worktree.

1. **Already checked out somewhere?**
   ```bash
   git worktree list --porcelain | awk '/^worktree /{w=substr($0,10)} /^branch /{print substr($0,8), w}' | grep "^refs/heads/<branch> "
   ```
   A hit → use that directory as-is (it may be the user's own worktree: do not touch its uncommitted changes, just work there).
2. **Otherwise create one** at `<main repo>/.worktrees/<branch>` (the main repo is the first line of `git worktree list`):
   - Make sure it can never be committed: `git check-ignore -q .worktrees/x` from the main repo. Not ignored → append `/.worktrees/` to `<main repo>/.git/info/exclude` (never to the tracked `.gitignore`).
   - Branch exists locally → `git worktree add <path> <branch>`.
   - Only on the remote → `git fetch origin <branch>` then `git worktree add --track -b <branch> <path> origin/<branch>`.
   - New branch (tackle:spec only) → `git worktree add -b <branch> <path> <base>`.
   - No branch to sit on (tackle:analyse auditing merged work) → `git worktree add --detach <path> origin/<base>` at `<main repo>/.worktrees/audit-<KEY>`.
   - `<path>` already exists but is not a worktree → stop and ask; never delete it.
3. **From here on, run every command in that directory** (`git -C <path>`, `cd <path> && …`). Source edits, builds and tests happen there; the ticket folder and its checkpoint stay where they are.
4. **Make it usable** like the user's checkout:
   - The in-repo symlinks the run needs (`<anchor>/tackle/<folder-name>`, and `openspec` when that repo uses one) are recreated inside the worktree per tackle:spec Phase 4 — ignore check first, never overwrite.
   - A fresh worktree has no installed dependencies or build output. Before the first build line, run the project's install step from `context.md` / the conventions file (log rule of `context-budget.md` §4). Then check `git -C <path> config --local core.hooksPath`: an install step (husky, lefthook…) may have set it, which turns off the global AI commit guard — say so in the report.
5. **Announce it** in one line — `Working in worktree <path> (branch <branch>) — your checkout on <current branch> is untouched` — and repeat the path in the final report, since that is where the user commits. Never remove a worktree; the user does `git worktree remove <path>` when done.
