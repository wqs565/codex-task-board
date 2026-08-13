---
name: codex-task-board
description: Inspect and manage local multi-worktree, multi-branch Codex development tasks with the codex-task-board CLI/dashboard. Use when the user asks which feature is on which branch, what worktrees exist, task status across concurrent agent threads, or wants a local board for active development worktrees.
---

# Codex Task Board

Use this skill when the user is juggling multiple git worktrees / branches / Codex threads and needs a clear map of:

- which feature lives on which branch
- which worktree path to `cd` into
- dirty / ahead-behind / stale state
- optional linked Codex thread metadata

## Prerequisites

The `codex-task-board` (or `ctb`) CLI should be installed and configured:

```bash
pip install -e .
ctb init-config
# edit ~/.config/codex-task-board/config.toml
```

If the CLI is unavailable in the current environment, work from the repository checkout:

```bash
python -m codex_task_board.cli status
```

## Workflow

### 1. Show the current board

```bash
ctb status
ctb status --repo sea-craft-next
ctb status --status active
ctb json --pretty
```

Summarize:
- active / dirty worktrees first
- detached HEAD or behind-upstream risks
- missing task registration

### 2. Inspect one feature

```bash
ctb show home-ui
ctb show sea-craft-next-home-ui
```

### 3. Register semantic task metadata

When the user confirms a feature mapping:

```bash
ctb register home-ui --title "Homepage redesign" --status active
ctb link-thread sea-craft-next-home-ui <thread-id>
ctb set-status sea-craft-next-home-ui review
```

### 4. Open the local dashboard

```bash
ctb serve
# or
ctb serve --port 8765 --no-open
```

## Response style

When answering the user:

1. Lead with a compact table or bullets:
   - feature / branch
   - repo
   - worktree path
   - status
   - dirty / ahead-behind
2. Call out risky states:
   - detached HEAD
   - heavily behind upstream
   - dirty abandoned worktrees
3. Suggest cleanup only when status is `done` or clearly stale and user asks.

## Safety

- Do not delete worktrees or branches unless the user explicitly asks.
- Do not print secrets from shell history or environment files.
- Prefer local scan results over guessing branch ownership.
