# 常见问题

## 这个工具只能配合 Codex 用吗？

不是。Git worktree 扫描适用于任何本地工作流。

Codex 线程匹配只是可选项。

## 为什么我看不到仓库？

常见原因：

1. `scan_roots` 没覆盖到父目录
2. `include_main_worktrees = false`，而你只有主 checkout
3. 目录本身不是 git worktree/repo

可以先：

```bash
ctb status
# 然后扩大 scan_roots，或打开 include_main_worktrees
```

## 为什么 Codex 匹配是空的？

- `enable_codex = false`
- `codex_state_db` 路径不对
- 线程标题/分支与 worktree 关键词重合度低
- 线程 cwd 在 monorepo 根目录，实际工作却在嵌套 worktree

可手动绑定：

```bash
ctb link-thread <task-id> <thread-id>
```

## 可以发到公开 GitHub 吗？

可以。仓库已按开源项目结构组织：

- MIT 协议
- 中英文文档
- 无密钥示例配置
- 不依赖写死的私有路径

发布截图/日志前，可按需打码内部路径。

## 网页 UI 需要 Node.js 吗？

不需要。就是 Python 托管的静态页面。

## 它会删除我的 worktree 吗？

v0.1 不会。没有自动清理动作。

## 多人可以共享一个看板吗？

它不是托管型多用户应用。每个人在自己机器上本地运行。

## 支持哪些 Python 版本？

Python 3.10+。
