from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from . import __version__
from .board import build_board, find_task_group, find_worktree, find_worktree_matches
from .config import DEFAULT_CONFIG_PATH, load_config, write_example_config
from .models import VALID_STATUSES
from .registry import TaskRegistry, slugify
from .web.server import serve_board


def _short(value: Optional[str], limit: int = 120) -> str:
    text = value or "-"
    text = " ".join(str(text).split())
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def _print_table(board, *, status: Optional[str] = None, repo: Optional[str] = None, flat: bool = False) -> None:
    if flat:
        rows = board.worktrees
        if status:
            rows = [w for w in rows if w.inferred_status == status]
        if repo:
            rows = [w for w in rows if w.repo == repo or repo.lower() in w.repo.lower()]

        if not rows:
            print("No worktrees matched.")
            return

        print(
            f"{'STATUS':<9} {'REPO':<24} {'BRANCH':<28} {'DIRTY':<7} {'A/B':<7} {'PATH'}"
        )
        print("-" * 120)
        for item in rows:
            ahead = item.ahead if item.ahead is not None else "-"
            behind = item.behind if item.behind is not None else "-"
            ab = f"{ahead}/{behind}"
            dirty = str(item.dirty_count) if item.dirty else "-"
            branch = item.branch + ("*" if item.detached else "")
            print(
                f"{item.inferred_status:<9} {item.repo[:24]:<24} {branch[:28]:<28} {dirty:<7} {ab:<7} {item.path}"
            )
    else:
        groups = board.tasks
        if status:
            groups = [g for g in groups if g.status == status]
        if repo:
            groups = [g for g in groups if any(repo == r or repo.lower() in r.lower() for r in g.repos)]

        if not groups:
            print("No tasks matched.")
            return

        print(f"{'STATUS':<9} {'TASK':<28} {'REPOS':<6} {'DIRTY':<7} BRANCHES / PROJECTS")
        print("-" * 120)
        for group in groups:
            branch_preview = ", ".join(group.branches[:3])
            if len(group.branches) > 3:
                branch_preview += f" +{len(group.branches) - 3}"
            print(
                f"{group.status:<9} {group.title[:28]:<28} {group.worktree_count:<6} {group.dirty_count:<7} {branch_preview}"
            )
            for item in group.worktrees:
                ahead = item.ahead if item.ahead is not None else "-"
                behind = item.behind if item.behind is not None else "-"
                dirty = str(item.dirty_count) if item.dirty else "-"
                branch = item.branch + ("*" if item.detached else "")
                print(
                    f"          - {item.repo[:20]:<20} {branch[:24]:<24} dirty={dirty:<4} a/b={ahead}/{behind}  {Path(item.path).name}"
                )
            if group.thread_matches:
                top = group.thread_matches[0]
                print(f"          thread: {top.id[:12]}  {_short(top.title, 80)}")

    summary = board.to_dict()["summary"]
    print("-" * 120)
    print(
        "summary:",
        f"tasks={summary.get('tasks', len(board.tasks))}",
        f"worktrees={summary['total']}",
        f"dirty={summary['dirty']}",
        f"active={summary.get('task_active', summary['active'])}",
        f"review={summary.get('task_review', summary['review'])}",
        f"blocked={summary.get('task_blocked', summary['blocked'])}",
        f"done={summary.get('task_done', summary['done'])}",
        f"stale={summary.get('task_stale', summary['stale'])}",
        f"threads={'on' if board.codex_enabled else 'off'}",
    )
    if board.warnings:
        print("warnings:")
        for warning in board.warnings:
            print(f"  - {warning}")


def _print_show(item) -> None:
    print(f"path:        {item.path}")
    print(f"repo:        {item.repo}")
    print(f"repo_root:   {item.repo_root}")
    print(f"branch:      {item.branch}{' (detached)' if item.detached else ''}")
    print(f"feature:     {item.feature_guess or '-'}")
    print(f"status:      {item.inferred_status}")
    print(f"dirty:       {item.dirty} ({item.dirty_count} files)")
    print(f"upstream:    {item.upstream or '-'}")
    print(f"ahead/behind:{item.ahead}/{item.behind}")
    print(f"last commit: {item.last_commit_hash[:10] if item.last_commit_hash else '-'}")
    print(f"subject:     {_short(item.last_commit_subject)}")
    print(f"when:        {item.last_commit_time or '-'}")
    print(f"author:      {item.last_commit_author or '-'}")
    if item.task:
        print("task:")
        print(f"  id:        {item.task.id}")
        print(f"  title:     {_short(item.task.title)}")
        print(f"  status:    {item.task.status}")
        print(f"  thread_id: {item.task.thread_id or '-'}")
        print(f"  notes:     {_short(item.task.notes, 200)}")
    if item.thread_matches:
        print("thread matches:")
        for match in item.thread_matches:
            print(f"  - {match.id}  score={match.score}  {_short(match.title, 100)}")


def _print_task_group(group) -> None:
    print(f"task:        {group.title}")
    print(f"id:          {group.id}")
    print(f"status:      {group.status}")
    print(f"feature:     {group.feature_key}")
    print(f"repos:       {', '.join(group.repos) if group.repos else '-'}")
    print(f"branches:    {', '.join(group.branches) if group.branches else '-'}")
    print(f"worktrees:   {group.worktree_count}")
    print(f"dirty files: {group.dirty_count}")
    if group.notes:
        print(f"notes:       {_short(group.notes, 200)}")
    print("projects:")
    for item in group.worktrees:
        ahead = item.ahead if item.ahead is not None else "-"
        behind = item.behind if item.behind is not None else "-"
        dirty = item.dirty_count if item.dirty else 0
        print(
            f"  - [{item.inferred_status}] {item.repo} | {item.branch}"
            f"{' *' if item.detached else ''} | dirty={dirty} | a/b={ahead}/{behind}"
        )
        print(f"    path: {item.path}")
        if item.last_commit_subject:
            print(f"    last: {_short(item.last_commit_subject, 100)}")
    if group.thread_matches:
        print("thread matches:")
        for match in group.thread_matches:
            print(f"  - {match.id}  score={match.score}  {_short(match.title, 100)}")


def cmd_status(args: argparse.Namespace) -> int:
    config, _ = load_config(args.config)
    board = build_board(config)
    if args.json:
        print(json.dumps(board.to_dict(), ensure_ascii=False, indent=2))
        return 0
    _print_table(board, status=args.status, repo=args.repo, flat=bool(getattr(args, "flat", False)))
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    config, _ = load_config(args.config)
    board = build_board(config)

    group = find_task_group(board, query=args.query)
    item = find_worktree(board, query=args.query)
    q = args.query.strip().lower()

    # If query looks like a feature name, prefer the task-group view.
    feature_groups = [
        g for g in board.tasks
        if g.feature_key.lower() == q or g.id.lower() == q or g.title.lower() == q
    ]
    if group is None and len(feature_groups) == 1:
        group = feature_groups[0]

    prefer_group = False
    if group is not None:
        if item is None:
            prefer_group = True
        elif group.worktree_count > 1:
            prefer_group = True
        elif group.id.lower() == q or group.feature_key.lower() == q or group.title.lower() == q:
            prefer_group = True
        elif any(w.feature_guess.lower() == q for w in group.worktrees):
            prefer_group = True

    if prefer_group and group is not None:
        if args.json:
            print(json.dumps(group.to_dict(), ensure_ascii=False, indent=2))
            return 0
        _print_task_group(group)
        return 0

    if item is None:
        matches = find_worktree_matches(board, query=args.query)
        group_matches = [
            g
            for g in board.tasks
            if q in (g.id + " " + g.title + " " + g.feature_key + " " + " ".join(g.repos)).lower()
        ]
        if group_matches and len(group_matches) > 1:
            print(f"Query is ambiguous: {args.query}", file=sys.stderr)
            for match in group_matches:
                print(
                    f"  - task {match.id} | {match.title} | repos={','.join(match.repos)}",
                    file=sys.stderr,
                )
            return 1
        if matches:
            print(f"Query is ambiguous: {args.query}", file=sys.stderr)
            for match in matches:
                print(f"  - {match.repo} | {match.branch} | {match.path}", file=sys.stderr)
            print("Use a more specific path/task id, e.g. sea-craft-next-home-ui", file=sys.stderr)
        else:
            print(f"No task/worktree matched query: {args.query}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(item.to_dict(), ensure_ascii=False, indent=2))
        return 0
    _print_show(item)
    return 0


def cmd_register(args: argparse.Namespace) -> int:
    config, _ = load_config(args.config)
    board = build_board(config)
    item = find_worktree(board, query=args.query)
    if item is None and not args.path:
        matches = find_worktree_matches(board, query=args.query)
        if matches:
            print(f"Query is ambiguous: {args.query}", file=sys.stderr)
            for match in matches:
                print(f"  - {match.repo} | {match.branch} | {match.path}", file=sys.stderr)
        print(
            "Could not uniquely resolve worktree from query. "
            "Pass a unique path/task id or --path/--repo/--branch.",
            file=sys.stderr,
        )
        return 1

    path = args.path or (item.path if item else "")
    repo = args.repo or (item.repo if item else "")
    branch = args.branch or (item.branch if item else "")
    title = args.title or (item.feature_guess if item else args.query)
    task_id = args.id or slugify(f"{repo}-{branch or title}")
    registry = TaskRegistry(config.expanded_registry_path())
    entry = registry.upsert(
        task_id=task_id,
        title=title,
        repo=repo,
        branch=branch,
        path=path,
        status=args.status,
        notes=args.notes or "",
        thread_id=args.thread_id,
        tags=args.tag or [],
    )
    print(json.dumps(entry.to_dict(), ensure_ascii=False, indent=2))
    return 0


def cmd_set_status(args: argparse.Namespace) -> int:
    config, _ = load_config(args.config)
    registry = TaskRegistry(config.expanded_registry_path())
    try:
        entry = registry.set_status(args.task_id, args.status)
    except (KeyError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(entry.to_dict(), ensure_ascii=False, indent=2))
    return 0


def cmd_link_thread(args: argparse.Namespace) -> int:
    config, _ = load_config(args.config)
    registry = TaskRegistry(config.expanded_registry_path())
    try:
        entry = registry.link_thread(args.task_id, args.thread_id)
    except KeyError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(entry.to_dict(), ensure_ascii=False, indent=2))
    return 0


def cmd_tasks(args: argparse.Namespace) -> int:
    config, _ = load_config(args.config)
    registry = TaskRegistry(config.expanded_registry_path())
    tasks = registry.list_tasks()
    if args.json:
        print(json.dumps([t.to_dict() for t in tasks], ensure_ascii=False, indent=2))
        return 0
    if not tasks:
        print("No registered tasks yet. Use: ctb register <query>")
        return 0
    print(f"{'ID':<28} {'STATUS':<9} {'REPO':<20} {'BRANCH':<24} TITLE")
    print("-" * 110)
    for task in tasks:
        print(
            f"{task.id[:28]:<28} {task.status:<9} {task.repo[:20]:<20} {task.branch[:24]:<24} {task.title}"
        )
    return 0


def cmd_delete_task(args: argparse.Namespace) -> int:
    config, _ = load_config(args.config)
    registry = TaskRegistry(config.expanded_registry_path())
    try:
        registry.delete(args.task_id)
    except KeyError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"Deleted task: {args.task_id}")
    return 0


def cmd_init_config(args: argparse.Namespace) -> int:
    path = Path(args.path).expanduser() if args.path else Path(DEFAULT_CONFIG_PATH).expanduser()
    if path.exists() and not args.force:
        print(f"Config already exists: {path} (use --force to overwrite)", file=sys.stderr)
        return 1
    write_example_config(path)
    print(f"Wrote config: {path}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    config, cfg_path = load_config(args.config)
    host = args.host or config.host
    port = args.port or config.port
    open_browser = not args.no_open
    print(f"Codex Task Board v{__version__}")
    if cfg_path:
        print(f"config: {cfg_path}")
    print(f"scan roots: {', '.join(str(p) for p in config.expanded_scan_roots()) or '(none)'}")
    print(f"serving on http://{host}:{port}")
    serve_board(config, host=host, port=port, open_browser=open_browser)
    return 0


def cmd_json(args: argparse.Namespace) -> int:
    config, _ = load_config(args.config)
    board = build_board(config)
    print(json.dumps(board.to_dict(), ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codex-task-board",
        description="Local multi-worktree / multi-branch / multi-agent task board",
    )
    parser.add_argument("--version", action="version", version=f"codex-task-board {__version__}")
    parser.add_argument(
        "--config",
        help="Path to config.toml (defaults to ./codex-task-board.toml or ~/.config/codex-task-board/config.toml)",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Show tasks grouped by feature, with repos/branches/status")
    p_status.add_argument("--json", action="store_true")
    p_status.add_argument("--status", choices=VALID_STATUSES)
    p_status.add_argument("--repo")
    p_status.add_argument("--flat", action="store_true", help="Show flat worktree list instead of task groups")
    p_status.set_defaults(func=cmd_status)

    p_show = sub.add_parser("show", help="Show one task (preferred) or worktree by query")
    p_show.add_argument("query", help="branch, feature, path fragment, or task id")
    p_show.add_argument("--json", action="store_true")
    p_show.set_defaults(func=cmd_show)

    p_reg = sub.add_parser("register", help="Register or update a task for a worktree")
    p_reg.add_argument("query", help="branch/path/feature query used to find the worktree")
    p_reg.add_argument("--id")
    p_reg.add_argument("--title")
    p_reg.add_argument("--repo")
    p_reg.add_argument("--branch")
    p_reg.add_argument("--path")
    p_reg.add_argument("--status", default="active", choices=VALID_STATUSES)
    p_reg.add_argument("--notes", default="")
    p_reg.add_argument("--thread-id")
    p_reg.add_argument("--tag", action="append")
    p_reg.set_defaults(func=cmd_register)

    p_set = sub.add_parser("set-status", help="Update status for a registered task")
    p_set.add_argument("task_id")
    p_set.add_argument("status", choices=VALID_STATUSES)
    p_set.set_defaults(func=cmd_set_status)

    p_link = sub.add_parser("link-thread", help="Link a Codex thread id to a task")
    p_link.add_argument("task_id")
    p_link.add_argument("thread_id")
    p_link.set_defaults(func=cmd_link_thread)

    p_tasks = sub.add_parser("tasks", help="List registered tasks")
    p_tasks.add_argument("--json", action="store_true")
    p_tasks.set_defaults(func=cmd_tasks)

    p_del = sub.add_parser("delete-task", help="Delete a registered task")
    p_del.add_argument("task_id")
    p_del.set_defaults(func=cmd_delete_task)

    p_init = sub.add_parser("init-config", help="Write an example config file")
    p_init.add_argument("--path", help=f"Defaults to {DEFAULT_CONFIG_PATH}")
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init_config)

    p_serve = sub.add_parser("serve", help="Start local web dashboard")
    p_serve.add_argument("--host")
    p_serve.add_argument("--port", type=int)
    p_serve.add_argument("--no-open", action="store_true", help="Do not open browser")
    p_serve.set_defaults(func=cmd_serve)

    p_json = sub.add_parser("json", help="Print full board snapshot as JSON")
    p_json.add_argument("--pretty", action="store_true")
    p_json.set_defaults(func=cmd_json)

    return parser


def main(argv: Optional[list[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    code = args.func(args)
    raise SystemExit(code)


if __name__ == "__main__":
    main()
