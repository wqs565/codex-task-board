# 架构说明

## 目标

Codex Task Board 是一个**本地优先**的可见性工具，用来管理多 Agent 并发开发中的 worktree / 分支 / 任务状态。

它回答：

1. 现在本机有哪些 worktree？
2. 每个 worktree 对应哪个分支 / 功能？
3. 每个目录的 git 健康度如何？
4. 是否有相关的 Codex 线程？
5. 人给它标记了什么状态？

它**不是**：

- 云端项目管理软件
- GitHub/GitLab Issue 替代品
- 自动删分支机器人

## 组件结构

```text
┌──────────────────────────────┐
│            CLI               │
│  status / show / register    │
└──────────────┬───────────────┘
               │
               v
┌──────────────────────────────┐     ┌─────────────────────────┐
│         Board Builder        │────>│   本地任务注册表         │
│  合并 + 推断 + 序列化         │     │  ~/.codex/task-board.json│
└───────┬──────────────┬───────┘     └─────────────────────────┘
        │              │
        v              v
┌───────────────┐  ┌──────────────────────┐
│  Git 扫描器    │  │  Codex 元数据（可选） │
│ worktree list │  │  state_*.sqlite      │
└───────────────┘  └──────────────────────┘
        │
        v
┌──────────────────────────────┐
│       本地网页看板            │
│   静态页面 + 轻量 HTTP API    │
└──────────────────────────────┘
```

## 数据源

### 1) Git worktrees

文件系统与分支现实情况的主要真相来源。

对每个仓库：

1. 执行 `git worktree list --porcelain`
2. 对每个 worktree 检查：
   - `git status --porcelain=v1 --branch`
   - `git log -1 ...`
3. 提取：
   - 分支 / detached
   - 脏文件数
   - ahead/behind
   - 最近提交信息

### 2) 本地任务注册表

人工语义层：

- 标题
- 备注
- 标签
- 明确状态
- 关联 thread id

使用纯 JSON，方便查看、备份、重置。

### 3) 可选 Codex sqlite 元数据

若开启且文件存在，会读取本机 Codex threads，并按以下信号打分匹配：

- cwd 接近程度
- 分支名相等
- title/preview/path/feature 的 token 重叠

匹配是“尽力而为”。手动 `link-thread` 优先级最高。

## 状态模型

| 状态 | 来源 | 含义 |
|---|---|---|
| `active` | 手动，或因 dirty 推断 | 正在推进 |
| `blocked` | 手动 | 卡在依赖 / 决策 |
| `review` | 手动，或 ahead>0 推断 | 可提审 / 可开 PR |
| `done` | 手动 | 已完成，可考虑清理 |
| `stale` | 推断 | 长期无提交且不脏 |
| `unknown` | 推断 | 信号不足 |

注册表中的手动状态会覆盖自动推断。

## 发现策略

默认更关注“并发功能工作区”，优先：

- 链接 worktree
- `worktrees` / `.worktrees` / `wt` 目录下的 checkout

主仓库 checkout 默认隐藏，除非：

- `include_main_worktrees = true`
- 或者它本身就在 worktrees 风格目录中

## Web 技术选型

网页端刻意零构建：

- Python 标准库 HTTP server
- 静态 HTML/CSS/JS
- `/api/*` JSON 接口

优点：

- 无需前端打包
- 容易审计
- 安装成本低

## 扩展点

后续可在 Codex 适配器旁增加：

- 其他 Agent 会话存储
- 编辑器工作区信息
- PR 状态提供方

原则：可选、本地、可关闭。

## 当前非目标

- 多用户账号体系
- 云端同步
- 自动破坏性清理
- 组织级分析报表
