# 发布到 GitHub

## 1. 创建空的公开仓库

在 GitHub：

1. New repository
2. 名称：`codex-task-board`
3. Public
4. **不要**勾选自动生成 README（本项目已自带）

## 2. 推送本项目

```bash
cd /path/to/codex-task-board
git add .
git commit -m "feat: initial public release of codex-task-board"
git remote add origin git@github.com:YOUR_GITHUB_USERNAME/codex-task-board.git
git push -u origin main
```

## 3. 替换占位符

全局搜索：

```text
YOUR_GITHUB_USERNAME
```

并更新：

- `README.md`
- `README.zh-CN.md`
- `pyproject.toml`
- 文档中的 clone URL

## 4. 建议的仓库设置

- 打开 Issues
- 可选打开 Discussions
- 添加 topics：`codex`、`git-worktree`、`developer-tools`、`cli`、`dashboard`
- 如果会接受外部 PR，可保护 `main`

## 5. 不要提交的内容

- 带私有绝对路径的本机配置
- 真实 task registry 内容
- `.venv/`
- secrets / tokens

可以提交：

- 源码
- 文档
- 示例
- skill 包
- 测试

## 6. 首发检查清单

- [ ] `pytest` 通过
- [ ] 干净机器上按示例配置能跑 `ctb status`
- [ ] README 快速开始可用
- [ ] 中英文文档互链完整
- [ ] 有 LICENSE
- [ ] 有 Issue 模板
