# Configuration

## Config file locations

Search order:

1. CLI flag: `--config /path/to/file.toml`
2. `./codex-task-board.toml`
3. `./config.toml`
4. `~/.config/codex-task-board/config.toml`
5. `~/.codex/task-board.toml`

Generate a starter file:

```bash
ctb init-config
ctb init-config --path ./codex-task-board.toml
```

## Full example

```toml
scan_roots = [
  "~/code",
  "~/code/seaflow/worktrees",
]

include_main_worktrees = false
include_bare_repos = false

enable_codex = true
codex_state_db = "~/.codex/state_5.sqlite"

registry_path = "~/.codex/task-board.json"
stale_after_days = 14
max_thread_matches = 3

host = "127.0.0.1"
port = 8765

path_globs = [
  "**/worktrees/*",
  "**/.worktrees/*",
  "**/wt/*",
]

ignore_path_substrings = [
  "/node_modules/",
  "/.venv/",
  "/venv/",
  "/dist/",
  "/build/",
]
```

## Field reference

### `scan_roots`

List of directories to scan.

Tips:

- Prefer the parent folder that contains many repos
- Or point directly at a `worktrees` folder for a monorepo workflow

### `include_main_worktrees`

- `false` (default): focus on linked/feature worktrees
- `true`: also include primary checkouts

### `enable_codex` / `codex_state_db`

Optional. When enabled, board attempts to read local Codex thread metadata.

If the database path does not exist, a warning is shown and the board still works.

### `registry_path`

Where manual task metadata is stored.

### `stale_after_days`

If a worktree:

- has no manual active/blocked/review/done override
- is clean
- and last commit is older than N days

it is marked `stale`.

### `path_globs`

Extra path patterns used to find worktree directories under scan roots.

### `ignore_path_substrings`

Skip heavy or irrelevant subtrees while walking.

### `host` / `port`

Local dashboard bind address.

Keep `127.0.0.1` unless you intentionally expose it on a trusted network.

## Environment variables

| Variable | Purpose |
|---|---|
| `CTB_SCAN_ROOTS` | Override scan roots (`:`/`;` separated by OS pathsep) |
| `CTB_REGISTRY_PATH` | Override registry path |
| `CTB_CODEX_STATE_DB` | Override Codex db path |
| `CTB_ENABLE_CODEX` | `true` / `false` |

## Recommended profiles

### Solo monorepo power user

```toml
scan_roots = ["~/code/seaflow/worktrees"]
include_main_worktrees = false
enable_codex = true
```

### Multi-project machine

```toml
scan_roots = ["~/code", "~/work"]
include_main_worktrees = false
```

### CI-less shared build machine

```toml
enable_codex = false
include_main_worktrees = true
```
