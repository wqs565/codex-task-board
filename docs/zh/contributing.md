# 贡献指南

欢迎贡献！

## 开发环境

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/codex-task-board.git
cd codex-task-board
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## 目录结构

```text
src/codex_task_board/
  cli.py            # CLI 入口
  board.py          # 合并/推断快照
  git_scan.py       # worktree 发现与检查
  registry.py       # 本地任务 JSON
  codex_meta.py     # 可选 Codex 匹配
  web/              # 本地看板
docs/en docs/zh     # 中英文文档
skill/              # Codex skill 包
examples/           # 示例配置/注册表
```

## 设计原则

1. 本地优先
2. 不依赖云服务
3. 对 worktree 重度工作流友好
4. 默认安全（不做破坏性清理）
5. 用户可见行为变更时，尽量同步更新中英文文档

## PR 建议

- 改动尽量聚焦
- 能加测试就加
- 用户可见变更请同时更新 EN / ZH 文档
- 不要提交本机绝对路径或私有配置

## 提 Issue 建议附带

- 操作系统 / Python 版本
- 安装方式
- 相关配置片段
- 失败命令
- 期望行为 vs 实际行为
- 打码后的 `ctb status` 或 `ctb json` 输出

## 很适合做的方向

- 更聪明的匹配启发式
- `done` worktree 安全清理向导
- 编辑器深链
- 其他本地 Agent 适配器
- 安装体验优化（pipx / Homebrew 文档）

## 需要谨慎的方向

- 远程同步
- 权限很宽的常驻后台扫描
- 自动强删分支 / worktree
