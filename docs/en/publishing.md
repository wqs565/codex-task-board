# Publishing to GitHub

## 1. Create an empty public repository

On GitHub:

1. New repository
2. Name: `codex-task-board`
3. Public
4. Do **not** initialize with README (this project already has one)

## 2. Push this project

```bash
cd /path/to/codex-task-board
git add .
git commit -m "feat: initial public release of codex-task-board"
git remote add origin git@github.com:YOUR_GITHUB_USERNAME/codex-task-board.git
git push -u origin main
```

## 3. Replace placeholders

Search for:

```text
YOUR_GITHUB_USERNAME
```

Update:

- `README.md`
- `README.zh-CN.md`
- `pyproject.toml`
- docs that mention the clone URL

## 4. Recommended GitHub settings

- Enable Issues
- Enable Discussions (optional)
- Add topics: `codex`, `git-worktree`, `developer-tools`, `cli`, `dashboard`
- Protect `main` if you expect external PRs

## 5. What not to commit

- machine-local config with private absolute paths
- real task registry contents
- `.venv/`
- secrets / tokens

Safe to commit:

- source
- docs
- examples
- skill package
- tests

## 6. First release checklist

- [ ] `pytest` passes
- [ ] `ctb status` works on a clean machine with sample config
- [ ] README quick start works
- [ ] EN + ZH docs are linked
- [ ] LICENSE present
- [ ] Issue templates present
