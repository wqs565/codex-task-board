# Codex Task Board

面向「多 Agent 并发 + 多 git worktree + 多分支」开发场景的**本地 CLI + 网页看板**。

如果你经常这样工作：

- 一个功能一个 worktree
- 同时推进多条分支
- 同时开多个 Codex 对话线程

就很容易迷失：

> 这个功能在哪个分支？  
> worktree 目录在哪？  
> 现在是脏工作区、过期、阻塞，还是可提审？

**Codex Task Board** 帮你在本地把这张地图重新画出来。

> English docs: [README.md](./README.md)

---

## 功能特性

- 扫描可配置目录下的 git worktree
- 展示分支 / 脏文件数 / ahead-behind / 最近提交
- 推断状态：`active`、`review`、`stale`、`unknown`（也可手动标记 `blocked` / `done`）
- 可选读取本机 Codex `state_*.sqlite` 做线程匹配
- 本地任务注册表：备注、标签、thread 关联
- 终端 CLI（`ctb` / `codex-task-board`）
- 本地网页看板（`ctb serve`）
- 可选 Codex skill

不需要云账号，不上传代码，数据只留在本机。

---

## 快速开始

### 1) 安装

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/codex-task-board.git
cd codex-task-board
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 2) 初始化配置

```bash
ctb init-config
# 默认写入 ~/.config/codex-task-board/config.toml
```

按你的机器修改扫描目录：

```toml
scan_roots = [
  "~/code",
  "~/code/seaflow/worktrees",
]
```

### 3) 查看状态

```bash
ctb status
ctb show home-ui
ctb json --pretty
```

### 4) 打开网页看板

```bash
ctb serve
# 浏览器打开 http://127.0.0.1:8765
```

---

## 它解决什么问题

以前：

- 一个仓库
- 一个分支
- 一个 IDE 窗口

现在更常见的是：

| 功能 | 分支 | Worktree | 对话线程 |
|---|---|---|---|
| 首页改版 | `home-ui` | `.../worktrees/sea-craft-next-home-ui` | Codex 线程 A |
| 会员积分 UI | `credit-membership-ui` | `.../worktrees/...-credit-membership-ui` | Codex 线程 B |
| 水印下载统一 | `feat/watermark-unified-download` | `.../worktrees/...-watermark-...` | Codex 线程 C |

没有统一看板时，每天都在重新“找现场”。

---

## CLI 命令

| 命令 | 作用 |
|---|---|
| `ctb status` | 列出 worktree 与状态 |
| `ctb show <query>` | 查看单个任务/目录 |
| `ctb register <query>` | 注册任务语义信息 |
| `ctb set-status <id> <status>` | 更新状态 |
| `ctb link-thread <id> <thread_id>` | 关联 Codex 线程 |
| `ctb tasks` | 查看已注册任务 |
| `ctb delete-task <id>` | 删除注册项 |
| `ctb serve` | 启动网页看板 |
| `ctb init-config` | 生成配置模板 |
| `ctb json` | 导出完整 JSON |

### 示例

```bash
ctb status --repo sea-craft-next
ctb status --status stale

ctb register home-ui \
  --title "首页改版" \
  --status active \
  --notes "外服 + 国服都要跟"

ctb set-status sea-craft-next-home-ui review
ctb link-thread sea-craft-next-home-ui 019fe0d2-6a42-70b2-93b2-902dd39bdc21
```

---

## 网页看板

```bash
ctb serve --host 127.0.0.1 --port 8765
```

支持：

- 汇总卡片
- 搜索 / 状态 / 仓库筛选
- 仅看脏工作区
- 复制路径 / 复制 `cd`
- 编辑任务元数据（状态、备注、thread id）

---

## 配置

查找顺序：

1. `--config /path/to/config.toml`
2. `./codex-task-board.toml`
3. `./config.toml`
4. `~/.config/codex-task-board/config.toml`
5. `~/.codex/task-board.toml`

完整示例见：[`examples/config.example.toml`](./examples/config.example.toml)

### 关键字段

| 字段 | 含义 |
|---|---|
| `scan_roots` | 扫描根目录 |
| `include_main_worktrees` | 是否包含主 checkout |
| `enable_codex` | 是否读取 Codex 本地元数据 |
| `codex_state_db` | Codex sqlite 路径 |
| `registry_path` | 任务注册表路径 |
| `stale_after_days` | 多久未更新视为 stale |

环境变量：

- `CTB_SCAN_ROOTS`
- `CTB_REGISTRY_PATH`
- `CTB_CODEX_STATE_DB`
- `CTB_ENABLE_CODEX`

---

## 任务注册表

默认写入 `~/.codex/task-board.json`。

它保存你真正关心的“语义层”信息：

- 稳定任务 ID
- 标题 / 备注 / 标签
- worktree 路径
- Codex thread id
- 明确状态

示例：[`examples/registry.example.json`](./examples/registry.example.json)

---

## 可选：安装 Codex skill

仓库内置：

```text
skill/codex-task-board/SKILL.md
```

安装：

```bash
mkdir -p ~/.codex/skills
cp -R skill/codex-task-board ~/.codex/skills/
```

之后可以直接让 Codex：

- “现在有哪些 active worktree？”
- “home-ui 在哪个目录？”
- “把 credit-membership-ui 标成 review”

---

## 文档索引

- 中文
  - [架构说明](./docs/zh/architecture.md)
  - [使用指南](./docs/zh/usage.md)
  - [配置说明](./docs/zh/configuration.md)
  - [安全与隐私](./docs/zh/security.md)
  - [贡献指南](./docs/zh/contributing.md)
  - [常见问题](./docs/zh/faq.md)
  - [发布到 GitHub](./docs/zh/publishing.md)
- English
  - [Architecture](./docs/en/architecture.md)
  - [Usage guide](./docs/en/usage.md)
  - [Configuration](./docs/en/configuration.md)
  - [Security & privacy](./docs/en/security.md)
  - [Contributing](./docs/en/contributing.md)
  - [FAQ](./docs/en/faq.md)

---

## 安全模型

- 纯本地运行
- 只读取 git 元数据 + 可选 Codex 本地数据库
- 不要求上传源码
- 不会自动删除分支 / worktree
- Web 默认只监听 `127.0.0.1`

发截图前可按需打码绝对路径。

---

## 开发

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
python -m codex_task_board.cli status
```

---

## 路线图

- [x] worktree 扫描 + CLI
- [x] 本地网页看板
- [x] 任务注册表
- [x] 可选 Codex 线程匹配
- [x] Codex skill
- [ ] 一键打开编辑器 / 终端配置
- [ ] 对 `done` worktree 的安全清理向导
- [ ] 其他 Agent 工具适配
- [ ] Homebrew / pipx 安装体验优化

---

## 反馈与贡献

这个仓库就是为了公开到 GitHub、接受 issue 而设计的。

提 issue 时建议附上：

1. 操作系统
2. Python 版本
3. `ctb status` 输出（可打码）
4. 配置片段（可打码）
5. 是否开启了 Codex 匹配

PR 欢迎，见 [贡献指南](./docs/zh/contributing.md)。

---

## License

MIT，详见 [LICENSE](./LICENSE)。
