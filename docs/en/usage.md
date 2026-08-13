# Usage Guide

## Recommended workflow

### Day start

```bash
ctb status
```

Look for:

- `dirty` worktrees you forgot
- `detached` HEAD
- `behind` upstream
- `stale` candidates

### Start / continue a feature

1. Create or enter a worktree as usual.
2. Register semantic metadata once:

```bash
ctb register home-ui --title "Homepage redesign" --status active
```

3. Optionally link the Codex thread:

```bash
ctb link-thread sea-craft-next-home-ui <thread-id>
```

### During work

```bash
ctb show home-ui
ctb status --status active
```

Or keep the dashboard open:

```bash
ctb serve
```

### Ready for review

```bash
ctb set-status sea-craft-next-home-ui review
```

### Finished

```bash
ctb set-status sea-craft-next-home-ui done
```

Then clean git worktrees yourself (or later with a guided cleanup feature).

## Query tips

`ctb show` accepts:

- branch name: `home-ui`
- feature fragment: `credit-membership`
- path fragment: `sea-craft-next-home-ui`
- task id: `sea-craft-next-home-ui`

If multiple matches exist, narrow with a more specific token.

## Naming conventions that help a lot

### Worktree directory

```text
<repo>-<feature>
```

Examples:

- `sea-craft-next-home-ui`
- `ai-video-api-cn-watermark-unified-download`

### Branch

Prefer one of:

- `home-ui`
- `feat/home-ui`
- `feature/home-ui`

### Codex thread title

Include feature keyword:

```text
[sea-craft-next] homepage redesign (home-ui)
```

Good naming dramatically improves automatic matching.

## Using with Codex skill

After installing the skill package, ask:

- “Summarize my active worktrees”
- “Where is the credit membership UI worktree?”
- “Mark watermark download as blocked and note waiting for API review”

The skill should call `ctb` instead of guessing.

## JSON integrations

```bash
ctb json --pretty > board.json
```

You can feed this into scripts, custom UIs, or internal tooling.

## Common command recipes

### Only one monorepo worktrees folder

```toml
scan_roots = ["~/code/seaflow/worktrees"]
include_main_worktrees = false
```

```bash
ctb status
```

### Include primary checkouts too

```toml
include_main_worktrees = true
```

### Disable Codex matching on shared machines

```toml
enable_codex = false
```

## Troubleshooting quick checks

```bash
# config loaded?
ctb init-config --path /tmp/ctb-test.toml

# raw snapshot
ctb json --pretty | head

# one item
ctb show <feature>
```

If nothing appears, your `scan_roots` probably do not contain the worktrees.
