# FAQ

## Does this only work with Codex?

No. Git worktree scanning works for any local workflow.

Codex thread matching is optional.

## Why don’t I see my repositories?

Common causes:

1. `scan_roots` does not include the parent directory
2. `include_main_worktrees = false` and you only have primary checkouts
3. the directory is not a git worktree/repo

Try:

```bash
ctb status
# then broaden scan_roots or set include_main_worktrees = true
```

## Why is Codex matching empty?

- `enable_codex = false`
- `codex_state_db` path is wrong
- threads do not share branch/path keywords with worktrees
- thread cwd points at monorepo root while work happens in nested worktrees

Use manual linking:

```bash
ctb link-thread <task-id> <thread-id>
```

## Can I publish this on GitHub?

Yes. The repository is structured for public open source:

- MIT license
- bilingual docs
- example configs without secrets
- no hardcoded private machine paths required

Before publishing screenshots/logs, redact internal paths if needed.

## Does the web UI require Node.js?

No. It is static files served by Python.

## Will it delete my worktrees?

Not in v0.1. There is no automatic cleanup action.

## Can multiple people share one board?

Not as a hosted multi-user app. Each person runs it locally against their own machine state.

## What Python versions are supported?

Python 3.10+.
