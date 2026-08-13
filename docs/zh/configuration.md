# 配置说明

## 配置文件位置

查找顺序：

1. CLI 参数：`--config /path/to/file.toml`
2. `./codex-task-board.toml`
3. `./config.toml`
4. `~/.config/codex-task-board/config.toml`
5. `~/.codex/task-board.toml`

生成模板：

```bash
ctb init-config
ctb init-config --path ./codex-task-board.toml
```

## 完整示例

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

## 字段说明

### `scan_roots`

要扫描的根目录列表。

建议：

- 可以填包含多个仓库的父目录
- 也可以直接填某个 monorepo 的 `worktrees` 目录

### `include_main_worktrees`

- `false`（默认）：聚焦链接 worktree / 功能目录
- `true`：连主 checkout 一起显示

### `enable_codex` / `codex_state_db`

可选。开启后尝试读取本机 Codex 线程元数据。

若数据库不存在，只提示 warning，不影响主功能。

### `registry_path`

手动任务元数据保存位置。

### `stale_after_days`

当 worktree：

- 没有手动状态覆盖
- 工作区干净
- 最近提交超过 N 天

会被标成 `stale`。

### `path_globs`

在扫描根下额外匹配 worktree 目录的模式。

### `ignore_path_substrings`

遍历时跳过的噪音目录。

### `host` / `port`

本地网页服务绑定地址。

默认请保持 `127.0.0.1`。

## 环境变量

| 变量 | 作用 |
|---|---|
| `CTB_SCAN_ROOTS` | 覆盖扫描目录（按系统 pathsep 分隔） |
| `CTB_REGISTRY_PATH` | 覆盖注册表路径 |
| `CTB_CODEX_STATE_DB` | 覆盖 Codex 数据库路径 |
| `CTB_ENABLE_CODEX` | `true` / `false` |

## 推荐配置组合

### 单 monorepo 重度用户

```toml
scan_roots = ["~/code/seaflow/worktrees"]
include_main_worktrees = false
enable_codex = true
```

### 多项目机器

```toml
scan_roots = ["~/code", "~/work"]
include_main_worktrees = false
```

### 共享构建机

```toml
enable_codex = false
include_main_worktrees = true
```
