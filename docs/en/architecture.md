# Architecture

## Goals

Codex Task Board is a **local-first visibility layer** for concurrent agent development.

It answers:

1. What worktrees exist right now?
2. Which branch / feature does each one represent?
3. What is the git health of each worktree?
4. Which Codex thread (if any) seems related?
5. What semantic status has the human assigned?

It is intentionally **not**:

- a cloud project manager
- a replacement for GitHub/GitLab issues
- an automatic branch deletion robot

## High-level components

```text
┌──────────────────────────────┐
│            CLI               │
│  status / show / register    │
└──────────────┬───────────────┘
               │
               v
┌──────────────────────────────┐     ┌─────────────────────────┐
│         Board Builder        │────>│   Local Task Registry   │
│  merge + infer + serialize   │     │  ~/.codex/task-board.json│
└───────┬──────────────┬───────┘     └─────────────────────────┘
        │              │
        v              v
┌───────────────┐  ┌──────────────────────┐
│  Git Scanner  │  │  Codex Metadata (opt)│
│ worktree list │  │  state_*.sqlite      │
└───────────────┘  └──────────────────────┘
        │
        v
┌──────────────────────────────┐
│     Local Web Dashboard      │
│   static UI + tiny HTTP API  │
└──────────────────────────────┘
```

## Data sources

### 1) Git worktrees

Primary source of truth for filesystem/branch reality.

For each discovered repository:

1. run `git worktree list --porcelain`
2. inspect each worktree with:
   - `git status --porcelain=v1 --branch`
   - `git log -1 ...`
3. derive:
   - branch / detached
   - dirty count
   - ahead/behind
   - last commit metadata

### 2) Local task registry

Human semantic layer:

- title
- notes
- tags
- explicit status
- linked thread id

This is a plain JSON file so it is easy to inspect, backup, and reset.

### 3) Optional Codex sqlite metadata

If enabled and present, the board reads local Codex thread rows and scores candidate matches against each worktree using:

- cwd proximity
- branch equality
- token overlap on title/preview/path/feature

Matching is best-effort. Manual `link-thread` always wins.

## Status model

| Status | Source | Meaning |
|---|---|---|
| `active` | manual or inferred (dirty) | Work is in progress |
| `blocked` | manual | Waiting on decision/dependency |
| `review` | manual or inferred (ahead>0, clean-ish) | Ready for review/PR |
| `done` | manual | Finished; candidate for cleanup |
| `stale` | inferred | No recent commits and not dirty |
| `unknown` | inferred | Insufficient signal |

Manual registry status overrides inference.

## Discovery strategy

Default discovery prefers linked worktrees and directories matching:

- `**/worktrees/*`
- `**/.worktrees/*`
- `**/wt/*`

Primary checkouts are hidden unless:

- `include_main_worktrees = true`, or
- the checkout itself lives under a worktrees-style folder

This keeps the board focused on concurrent feature work instead of every cloned repo.

## Web stack

The web UI is deliberately dependency-free:

- Python stdlib `ThreadingHTTPServer`
- static HTML/CSS/JS
- JSON APIs under `/api/*`

Why:

- zero frontend build step
- easy to audit
- fast to install

## Extension points

Future adapters can plug in beside Codex metadata:

- other agent session stores
- editor workspace files
- PR status providers

Keep adapters optional and local.

## Non-goals (for now)

- multi-user auth
- remote sync
- automatic destructive cleanup
- organization-wide analytics
