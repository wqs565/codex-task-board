# Contributing

Thanks for contributing!

## Development setup

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/codex-task-board.git
cd codex-task-board
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Project layout

```text
src/codex_task_board/
  cli.py            # CLI entry
  board.py          # merge/infer snapshot
  git_scan.py       # worktree discovery + inspection
  registry.py       # local task JSON store
  codex_meta.py     # optional Codex matching
  web/              # local dashboard
docs/en docs/zh     # bilingual docs
skill/              # Codex skill package
examples/           # sample config/registry
```

## Design principles

1. Local-first
2. Zero required cloud services
3. Useful defaults for worktree-heavy workflows
4. Safe by default (no destructive cleanup)
5. Docs in both English and Chinese when behavior changes

## Pull requests

Please:

- keep changes focused
- add/adjust tests when practical
- update both EN and ZH docs for user-facing changes
- avoid committing machine-specific absolute paths

## Issue templates (suggested content)

When filing an issue, include:

- OS / Python version
- install method
- relevant config snippet
- command that failed
- expected vs actual behavior
- redacted `ctb status` or `ctb json` output

## Feature ideas that fit well

- better matching heuristics
- guided cleanup for `done` worktrees
- editor deep links
- adapters for other local agent tools
- packaging improvements (pipx/Homebrew docs)

## Feature ideas that need caution

- remote sync
- always-on background daemon with broad FS access
- automatic hard deletion of branches/worktrees
