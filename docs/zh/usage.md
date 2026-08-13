# 使用指南

## 推荐工作流

### 每天开工

```bash
ctb status
```

重点看：

- 忘记的 `dirty` 工作区
- `detached` HEAD
- 落后上游的分支
- 可能该清理的 `stale`

### 开始 / 继续一个功能

1. 照常创建或进入 worktree
2. 注册一次语义信息：

```bash
ctb register home-ui --title "首页改版" --status active
```

3. 可选：绑定 Codex 线程

```bash
ctb link-thread sea-craft-next-home-ui <thread-id>
```

### 开发过程中

```bash
ctb show home-ui
ctb status --status active
```

或者一直挂着网页：

```bash
ctb serve
```

### 准备提审

```bash
ctb set-status sea-craft-next-home-ui review
```

### 完成后

```bash
ctb set-status sea-craft-next-home-ui done
```

然后自行清理 git worktree（后续可加安全清理向导）。

## 查询技巧

`ctb show` 支持：

- 分支名：`home-ui`
- 功能片段：`credit-membership`
- 路径片段：`sea-craft-next-home-ui`
- 任务 id：`sea-craft-next-home-ui`

如果匹配到多个，请用更具体的关键词。

## 强烈建议的命名约定

### Worktree 目录

```text
<repo>-<feature>
```

例如：

- `sea-craft-next-home-ui`
- `ai-video-api-cn-watermark-unified-download`

### 分支

优先：

- `home-ui`
- `feat/home-ui`
- `feature/home-ui`

### Codex 线程标题

带上功能关键词：

```text
[sea-craft-next] 首页改版 (home-ui)
```

命名越好，自动匹配越准。

## 配合 Codex skill

安装 skill 后可以直接问：

- “总结我现在 active 的 worktree”
- “会员积分 UI 的目录在哪？”
- “把水印下载任务标成 blocked，备注等 API review”

skill 应该调用 `ctb`，而不是猜。

## JSON 集成

```bash
ctb json --pretty > board.json
```

可接入脚本、自定义 UI 或内部工具。

## 常用配方

### 只扫某个 monorepo 的 worktrees 目录

```toml
scan_roots = ["~/code/seaflow/worktrees"]
include_main_worktrees = false
```

```bash
ctb status
```

### 同时包含主 checkout

```toml
include_main_worktrees = true
```

### 共享机器上关闭 Codex 匹配

```toml
enable_codex = false
```

## 排障

```bash
ctb init-config --path /tmp/ctb-test.toml
ctb json --pretty | head
ctb show <feature>
```

如果结果为空，多半是 `scan_roots` 没覆盖到你的 worktree 目录。
