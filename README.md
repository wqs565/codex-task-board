# Codex Task Board

Local CLI + web dashboard for developers who run **many concurrent agent tasks** across **many git worktrees and branches**.

If you use Codex (or any coding agent) like this:

- one feature per worktree
- multiple branches in flight
- multiple chat threads at once

…it becomes hard to answer:

> Which feature is on which branch?  
> Where is that worktree?  
> Is it dirty, stale, blocked, or ready for review?

**Codex Task Board** answers those questions from your local machine.

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-green.svg)
![Local-first](https://img.shields.io/badge/local--first-yes-brightgreen.svg)

> 中文文档见 [README.zh-CN.md](./README.zh-CN.md)

---

## Features

- Scan local git worktrees under configurable roots
- Show branch / dirty files / ahead-behind / last commit
- Infer status: `active`, `review`, `stale`, `unknown` (plus manual `blocked` / `done`)
- Optional Codex metadata matching from local `state_*.sqlite`
- Local task registry for notes, tags, thread links
- Terminal CLI (`ctb` / `codex-task-board`)
- Local web dashboard (`ctb serve`)
- Optional Codex skill package

No cloud account. No telemetry. Your code stays on your machine.

---

## Quick start

### 1) Install

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/codex-task-board.git
cd codex-task-board
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 2) Create config

```bash
ctb init-config
# writes ~/.config/codex-task-board/config.toml
```

Edit scan roots for your machine:

```toml
scan_roots = [
  "~/code",
  "~/code/seaflow/worktrees",
]
```

### 3) Inspect status

```bash
ctb status
ctb show home-ui
ctb json --pretty
```

### 4) Open dashboard

```bash
ctb serve
# open http://127.0.0.1:8765
```

---

## Why this exists

Modern agent workflows break the old mental model of “one checkout, one branch, one IDE window”.

A realistic day looks like:

| Feature | Branch | Worktree | Thread |
|---|---|---|---|
| Homepage redesign | `home-ui` | `.../worktrees/sea-craft-next-home-ui` | Codex thread A |
| Credit membership UI | `credit-membership-ui` | `.../worktrees/sea-craft-next-cn-credit-membership-ui` | Codex thread B |
| Watermark download | `feat/watermark-unified-download` | `.../worktrees/ai-video-api-cn-watermark-unified-download` | Codex thread C |

Without a board, you re-discover this map every day.

---

## CLI

| Command | Description |
|---|---|
| `ctb status` | List scanned worktrees and inferred statuses |
| `ctb show <query>` | Show one worktree/task |
| `ctb register <query>` | Register semantic task metadata |
| `ctb set-status <id> <status>` | Update task status |
| `ctb link-thread <id> <thread_id>` | Link Codex thread id |
| `ctb tasks` | List registered tasks |
| `ctb delete-task <id>` | Remove registry entry |
| `ctb serve` | Start local web UI |
| `ctb init-config` | Write example config |
| `ctb json` | Dump full snapshot JSON |

### Examples

```bash
# filter
ctb status --repo sea-craft-next
ctb status --status stale

# register a task
ctb register home-ui \
  --title "Homepage redesign" \
  --status active \
  --notes "Global + CN follow-up"

# mark ready for review
ctb set-status sea-craft-next-home-ui review

# link a Codex thread
ctb link-thread sea-craft-next-home-ui 019fe0d2-6a42-70b2-93b2-902dd39bdc21
```

---

## Web dashboard

```bash
ctb serve --host 127.0.0.1 --port 8765
```

The dashboard supports:

- summary cards
- search / status / repo filters
- dirty-only filter
- copy path / copy `cd` command
- edit task metadata (status, notes, thread id)

---

## Configuration

Config search order:

1. `--config /path/to/config.toml`
2. `./codex-task-board.toml`
3. `./config.toml`
4. `~/.config/codex-task-board/config.toml`
5. `~/.codex/task-board.toml`

See full example: [`examples/config.example.toml`](./examples/config.example.toml)

### Important keys

| Key | Meaning |
|---|---|
| `scan_roots` | Where to discover repos/worktrees |
| `include_main_worktrees` | Include primary checkouts, not only linked worktrees |
| `enable_codex` | Try reading local Codex thread metadata |
| `codex_state_db` | Path to Codex sqlite state db |
| `registry_path` | Local task registry JSON |
| `stale_after_days` | Auto-mark inactive clean worktrees as stale |

Environment overrides:

- `CTB_SCAN_ROOTS` (pathsep-separated)
- `CTB_REGISTRY_PATH`
- `CTB_CODEX_STATE_DB`
- `CTB_ENABLE_CODEX`

---

## Task registry

Manual metadata lives in a local JSON file (default `~/.codex/task-board.json`).

This is intentionally simple and git-ignorable. It stores:

- stable task id
- title / notes / tags
- linked worktree path
- linked Codex thread id
- explicit status (`active` / `blocked` / `review` / `done` ...)

Example: [`examples/registry.example.json`](./examples/registry.example.json)

---

## Codex skill (optional)

This repo includes a skill package:

```text
skill/codex-task-board/SKILL.md
```

Install into your Codex skills directory:

```bash
mkdir -p ~/.codex/skills
cp -R skill/codex-task-board ~/.codex/skills/
```

Then ask Codex things like:

- “现在有哪些 active worktree？”
- “home-ui 在哪个目录？”
- “帮我把 credit-membership-ui 标记为 review”

---

## Documentation

- English
  - [Architecture](./docs/en/architecture.md)
  - [Usage guide](./docs/en/usage.md)
  - [Configuration](./docs/en/configuration.md)
  - [Security & privacy](./docs/en/security.md)
  - [Contributing](./docs/en/contributing.md)
  - [FAQ](./docs/en/faq.md)
  - [Publishing to GitHub](./docs/en/publishing.md)
- 中文
  - [架构说明](./docs/zh/architecture.md)
  - [使用指南](./docs/zh/usage.md)
  - [配置说明](./docs/zh/configuration.md)
  - [安全与隐私](./docs/zh/security.md)
  - [贡献指南](./docs/zh/contributing.md)
  - [常见问题](./docs/zh/faq.md)

---

## Safety model

- Runs entirely locally
- Reads git metadata and optional local Codex sqlite db
- Never requires uploading source code
- Does not auto-delete branches/worktrees
- Web server defaults to `127.0.0.1`

If you publish screenshots, scrub absolute internal paths if needed.

---

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
python -m codex_task_board.cli status
```

---

## Roadmap

- [x] Worktree scan + CLI
- [x] Local web dashboard
- [x] Task registry
- [x] Optional Codex thread matching
- [x] Codex skill package
- [ ] One-click open in editor / terminal profile
- [ ] Safer guided cleanup for `done` worktrees
- [ ] Optional adapters for other agent tools
- [ ] Packaging via Homebrew / pipx docs polish

---

## Contributing / Issues

This project is designed for public GitHub usage.

If you hit a bug:

1. Open an issue with:
   - OS
   - Python version
   - `ctb status` output (redact secrets/paths if needed)
   - config snippet (redact private roots if needed)
2. Mention whether Codex matching is enabled

PRs welcome. See [Contributing](./docs/en/contributing.md).

---

## License

MIT — see [LICENSE](./LICENSE).

---

## Acknowledgements

Inspired by real multi-agent development workflows using git worktrees and Codex concurrent threads.
