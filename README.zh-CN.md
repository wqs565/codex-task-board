# Codex Task Board

**别再把多 Agent、多 worktree 的开发现场搞丢了。**

当你用 Codex / 编程 Agent 同时推进多个分支、多个 worktree 时，真正耗神的往往不是写代码，而是：

> 这个功能在哪个分支？  
> worktree 目录在哪？  
> 现在是脏工作区、过期、阻塞，还是可提审？  
> 对应的是哪个对话线程？

**Codex Task Board** 是一个本地优先的 CLI + 网页看板，几秒帮你重建这张地图。

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-green.svg)
![Local-first](https://img.shields.io/badge/local--first-yes-brightgreen.svg)
![Open Source](https://img.shields.io/badge/open%20source-GitHub-black.svg)

> English docs: [README.md](./README.md)

---

## 为什么需要它

现在的 AI 编程日常经常是这样：

| 功能 | 分支 | Worktree | 对话线程 |
|---|---|---|---|
| 首页改版 | `home-ui` | `.../worktrees/sea-craft-next-home-ui` | Codex 线程 A |
| 会员积分 UI | `credit-membership-ui` | `.../worktrees/...-credit-membership-ui` | Codex 线程 B |
| 水印下载统一 | `feat/watermark-unified-download` | `.../worktrees/...-watermark-...` | Codex 线程 C |

没有看板时，每天都在重新“找现场”。

Codex Task Board 在本地给你一张总览：

- worktree
- 分支
- dirty / ahead-behind
- 自动推断或手动任务状态
- 可选 Codex 线程匹配

不需要云账号，不上传代码，数据只留本机。

---

## 演示（终端）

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
  title:     首页改版
  status:    active
thread matches:
  - 019fe0d2-...  score=10.5  home-ui 分支准备...
```

网页：

```bash
ctb serve
# 打开 http://127.0.0.1:8765
```

---

## 适合谁？

**很适合：**
- 同时维护很多 git worktree
- 多功能分支并行开发
- 重度使用 Codex / 其他 coding agent
- 经常忘“这个功能在哪”

**不太需要：**
- 永远只在一个分支上开发
- 不用 worktree
- 只想要云端项目管理工具

人负责看全局和做决策。  
AI 可以通过 CLI / skill 快速查询和更新状态。

---

## 功能特性

- 扫描可配置目录下的 git worktree
- 展示分支 / 脏文件数 / ahead-behind / 最近提交
- 推断状态：`active`、`review`、`stale`、`unknown`
- 手动标记：`blocked`、`done`、备注、标签
- 可选读取本机 Codex `state_*.sqlite` 做线程匹配
- 本地任务注册表（JSON）
- 终端 CLI（`ctb`）
- 本地网页看板（`ctb serve`）
- 可选 Codex skill
- 中英文文档

---

## 现在的核心视图

按 **任务** 聚合，而不是平铺 worktree：

```text
home-ui
  - ai-video-api        feat/home-ui     active
  - ai-video-manager    feat/home-ui     active
  - sea-craft-next      home-ui          active
```

一条任务里能看到：涉及哪些项目、什么分支、什么状态、有没有脏文件。

## 快速开始

### 1) 安装

```bash
git clone https://github.com/wqs565/codex-task-board.git
cd codex-task-board
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
```

### 2) 配置

```bash
ctb init-config
# 默认写入 ~/.config/codex-task-board/config.toml
```

按你的机器修改扫描目录：

```toml
scan_roots = [
  "~/code",
  "~/code/my-monorepo/worktrees",
]
```

### 3) 使用

```bash
ctb status
ctb show home-ui
ctb register home-ui --title "首页改版" --status active
ctb serve
```

---

## CLI 速查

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
- 编辑任务元数据

默认只监听本机。当前没有鉴权，请保持本地使用。

---

## 配置

查找顺序：

1. `--config /path/to/config.toml`
2. `./codex-task-board.toml`
3. `./config.toml`
4. `~/.config/codex-task-board/config.toml`
5. `~/.codex/task-board.toml`

完整示例：[`examples/config.example.toml`](./examples/config.example.toml)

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

默认写入 `~/.codex/task-board.json`，保存语义层信息：

- 稳定任务 ID
- 标题 / 备注 / 标签
- worktree 路径
- Codex thread id
- 明确状态

示例：[`examples/registry.example.json`](./examples/registry.example.json)

---

## 可选：安装 Codex skill

```bash
mkdir -p ~/.codex/skills
cp -R skill/codex-task-board ~/.codex/skills/
```

之后可以直接问 Codex：

- “总结我现在 active 的 worktree”
- “会员积分 UI 的目录在哪？”
- “把水印下载任务标成 blocked”

skill 源文件：[`skill/codex-task-board/SKILL.md`](./skill/codex-task-board/SKILL.md)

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
  - [Publishing to GitHub](./docs/en/publishing.md)

---

## 安全模型

- 纯本地运行
- 读取 git 元数据 + 可选 Codex 本地数据库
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
- [x] 中英文文档
- [ ] 一键打开编辑器 / 终端配置
- [ ] 对 `done` worktree 的安全清理向导
- [ ] 其他 Agent 工具适配
- [ ] 安装体验优化（pipx / Homebrew 文档）

---

## 反馈与贡献

欢迎 issue 和 PR。

提 bug 时建议附上：

1. 操作系统 + Python 版本
2. 安装方式
3. 打码后的配置片段
4. 命令 + 期望/实际行为
5. 是否开启了 Codex 匹配

详见 [贡献指南](./docs/zh/contributing.md)。

如果它帮你少问了一次“这个功能到底在哪个分支”，欢迎 star，也欢迎分享给其他多 Agent 开发者。

---

## License

MIT，详见 [LICENSE](./LICENSE)。
