# Codex Task Board

**Stop losing track of multi-agent, multi-worktree work.**

When you develop with Codex / coding agents across many branches and worktrees, the hard part is no longer writing code — it’s remembering:

> Which feature is on which branch?  
> Which worktree should I `cd` into?  
> Is this dirty, stale, blocked, or ready for review?  
> Which chat thread owns this work?

**Codex Task Board** is a local-first CLI + web dashboard that rebuilds that map in seconds.

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-green.svg)
![Local-first](https://img.shields.io/badge/local--first-yes-brightgreen.svg)
![Open Source](https://img.shields.io/badge/open%20source-GitHub-black.svg)

> 中文文档：[README.zh-CN.md](./README.zh-CN.md)

---

## Why this exists

A modern AI coding day often looks like this:

| Feature | Branch | Worktree | Thread |
|---|---|---|---|
| Homepage redesign | `home-ui` | `.../worktrees/sea-craft-next-home-ui` | Codex thread A |
| Membership UI | `credit-membership-ui` | `.../worktrees/...-credit-membership-ui` | Codex thread B |
| Watermark download | `feat/watermark-unified-download` | `.../worktrees/...-watermark-...` | Codex thread C |

Without a board, you rediscover this map every day.

Codex Task Board gives you one local view of:

- worktrees
- branches
- dirty / ahead-behind status
- inferred or manual task status
- optional Codex thread matches

No cloud account. No telemetry. Your code stays on your machine.

---

## Demo (terminal)

```text
$ ctb status
STATUS    REPO                     BRANCH                       DIRTY   A/B     PATH
------------------------------------------------------------------------------------------------------------------------
active    sea-craft-next           home-ui                      -       -/-     /.../worktrees/sea-craft-next-home-ui
active    sea-craft-next-cn        credit-membership-ui         11      -/-     /.../worktrees/...-credit-membership-ui
unknown   ai-video-api             feat/watermark-unified-downl -       -/19    /.../worktrees/...-watermark-...
active    ai-video-manager         feat/home-ui                 -       -/-     /.../worktrees/ai-video-manager-feat-home-ui
------------------------------------------------------------------------------------------------------------------------
summary: total=12 dirty=4 active=7 review=0 blocked=0 done=0 stale=0 threads=on
```

```text
$ ctb show sea-craft-next-home-ui
path:        /.../worktrees/sea-craft-next-home-ui
repo:        sea-craft-next
branch:      home-ui
status:      active
dirty:       False (0 files)
upstream:    origin/home-ui
task:
  id:        sea-craft-next-home-ui
  title:     Homepage redesign
  status:    active
thread matches:
  - 019fe0d2-...  score=10.5  home-ui branch setup...
```

Web UI:

```bash
ctb serve
# open http://127.0.0.1:8765
```

---

## Who is this for?

**Great fit if you:**
- run many git worktrees
- juggle multiple feature branches in parallel
- use Codex / other coding agents heavily
- forget which feature lives where by Thursday

**Not needed if you:**
- always work on one branch
- never use worktrees
- only want a cloud issue tracker

Humans use the board for decisions.  
Agents can query the same CLI/skill for fast answers.

---

## Features

- Scan local git worktrees under configurable roots
- Show branch / dirty files / ahead-behind / last commit
- Infer status: `active`, `review`, `stale`, `unknown`
- Manually mark: `blocked`, `done`, notes, tags
- Optional Codex metadata matching from local `state_*.sqlite`
- Local task registry (JSON)
- Terminal CLI (`ctb`)
- Local web dashboard (`ctb serve`)
- Optional Codex skill package
- Bilingual docs (English / 中文)

---

## Core view

Task-first, not flat worktrees:

```text
home-ui
  - ai-video-api        feat/home-ui     active
  - ai-video-manager    feat/home-ui     active
  - sea-craft-next      home-ui          active
```

Each task shows: related projects, branches, status, and dirty work.

## Quick start

### 1) Install

```bash
git clone https://github.com/wqs565/codex-task-board.git
cd codex-task-board
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
```

### 2) Configure

```bash
ctb init-config
# writes ~/.config/codex-task-board/config.toml
```

Edit scan roots for your machine:

```toml
scan_roots = [
  "~/code",
  "~/code/my-monorepo/worktrees",
]
```

### 3) Use it

```bash
ctb status
ctb show home-ui
ctb register home-ui --title "Homepage redesign" --status active
ctb serve
```

---

## CLI cheat sheet

| Command | Description |
|---|---|
| `ctb status` | List worktrees + inferred statuses |
| `ctb show <query>` | Inspect one worktree/task |
| `ctb register <query>` | Register semantic task metadata |
| `ctb set-status <id> <status>` | Update status |
| `ctb link-thread <id> <thread_id>` | Link Codex thread id |
| `ctb tasks` | List registered tasks |
| `ctb delete-task <id>` | Remove registry entry |
| `ctb serve` | Start local web UI |
| `ctb init-config` | Write example config |
| `ctb json` | Dump full snapshot JSON |

### Examples

```bash
ctb status --repo sea-craft-next
ctb status --status stale

ctb register home-ui \
  --title "Homepage redesign" \
  --status active \
  --notes "Global + CN follow-up"

ctb set-status sea-craft-next-home-ui review
ctb link-thread sea-craft-next-home-ui 019fe0d2-6a42-70b2-93b2-902dd39bdc21
```

---

## Web dashboard

```bash
ctb serve --host 127.0.0.1 --port 8765
```

Includes:

- summary cards
- search / status / repo filters
- dirty-only filter
- copy path / copy `cd`
- edit task metadata (status, notes, thread id)

Defaults to localhost only. No auth layer — keep it local.

---

## Configuration

Config search order:

1. `--config /path/to/config.toml`
2. `./codex-task-board.toml`
3. `./config.toml`
4. `~/.config/codex-task-board/config.toml`
5. `~/.codex/task-board.toml`

Full example: [`examples/config.example.toml`](./examples/config.example.toml)

| Key | Meaning |
|---|---|
| `scan_roots` | Where to discover repos/worktrees |
| `include_main_worktrees` | Include primary checkouts too |
| `enable_codex` | Read local Codex thread metadata |
| `codex_state_db` | Path to Codex sqlite state db |
| `registry_path` | Local task registry JSON |
| `stale_after_days` | Auto-mark inactive clean worktrees as stale |

Env overrides:

- `CTB_SCAN_ROOTS`
- `CTB_REGISTRY_PATH`
- `CTB_CODEX_STATE_DB`
- `CTB_ENABLE_CODEX`

---

## Task registry

Manual metadata lives in local JSON (default `~/.codex/task-board.json`):

- stable task id
- title / notes / tags
- linked worktree path
- linked Codex thread id
- explicit status

Example: [`examples/registry.example.json`](./examples/registry.example.json)

---

## Codex skill (optional)

```bash
mkdir -p ~/.codex/skills
cp -R skill/codex-task-board ~/.codex/skills/
```

Then ask Codex:

- “Summarize my active worktrees”
- “Where is the credit membership UI worktree?”
- “Mark watermark download as blocked”

Skill source: [`skill/codex-task-board/SKILL.md`](./skill/codex-task-board/SKILL.md)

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
  - [发布到 GitHub](./docs/zh/publishing.md)

---

## Safety model

- Runs entirely locally
- Reads git metadata + optional local Codex sqlite
- Never requires uploading source code
- Does not auto-delete branches/worktrees
- Web server defaults to `127.0.0.1`

Redact absolute internal paths before sharing screenshots if needed.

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
- [x] Bilingual docs
- [ ] One-click open in editor / terminal profile
- [ ] Safer guided cleanup for `done` worktrees
- [ ] Optional adapters for other agent tools
- [ ] Packaging polish (`pipx` / Homebrew docs)

---

## Contributing / Issues

Issues and PRs are welcome.

When filing a bug, include:

1. OS + Python version
2. install method
3. redacted config snippet
4. command + expected/actual behavior
5. whether Codex matching is enabled

See [Contributing](./docs/en/contributing.md).

If this tool saves you from one “wait, which branch was that on?” moment, star the repo and tell other multi-agent developers.

---

## License

MIT — see [LICENSE](./LICENSE).
