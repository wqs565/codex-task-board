from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from .codex_meta import load_codex_threads, match_threads_for_worktree
from .config import AppConfig
from .git_scan import parse_commit_time, scan_worktrees
from .models import STATUS_RANK, BoardSnapshot, TaskGroup, ThreadMatch, WorktreeSnapshot
from .registry import TaskRegistry, slugify


def infer_status(snap: WorktreeSnapshot, stale_after_days: int) -> str:
    if snap.task and snap.task.status:
        return snap.task.status

    commit_dt = parse_commit_time(snap.last_commit_time)
    if commit_dt is not None:
        age = datetime.now(timezone.utc) - commit_dt.astimezone(timezone.utc)
        if age > timedelta(days=stale_after_days) and not snap.dirty:
            return "stale"

    if snap.dirty:
        return "active"
    if (snap.ahead or 0) > 0:
        return "review"
    return "unknown"


def _task_group_key(snap: WorktreeSnapshot) -> str:
    """Group primarily by feature/branch so multi-repo tasks stay together.

    Registered task metadata enriches the group later; it should not split a
    feature like home-ui into one card per registered worktree.
    """
    feature = (snap.feature_guess or "").strip()
    if feature and feature.upper() != "HEAD":
        return f"feature:{feature.lower()}"
    branch = (snap.branch or "").strip()
    if branch and branch.upper() != "HEAD":
        # strip common prefixes for grouping consistency
        lowered = branch.lower()
        for prefix in ("feat/", "feature/", "fix/", "bugfix/", "hotfix/", "merge/"):
            if lowered.startswith(prefix):
                lowered = lowered[len(prefix):]
                break
        return f"feature:{lowered}"
    return f"path:{Path(snap.path).name.lower()}"


def _pick_group_status(statuses: list[str]) -> str:
    if not statuses:
        return "unknown"
    return sorted(statuses, key=lambda s: STATUS_RANK.get(s, 99))[0]


def _dedupe_threads(matches: list[ThreadMatch], limit: int = 5) -> list[ThreadMatch]:
    seen: set[str] = set()
    out: list[ThreadMatch] = []
    for match in sorted(matches, key=lambda m: m.score, reverse=True):
        if match.id in seen:
            continue
        seen.add(match.id)
        out.append(match)
        if len(out) >= limit:
            break
    return out


def group_worktrees(worktrees: list[WorktreeSnapshot]) -> list[TaskGroup]:
    buckets: dict[str, list[WorktreeSnapshot]] = {}
    for snap in worktrees:
        buckets.setdefault(_task_group_key(snap), []).append(snap)

    groups: list[TaskGroup] = []
    for key, items in buckets.items():
        items = sorted(items, key=lambda s: (s.repo.lower(), s.branch.lower(), s.path.lower()))
        registered_list = [s.task for s in items if s.task is not None]
        registered = registered_list[0] if registered_list else None
        # Prefer human title from registry, but keep feature-centric id/key.
        raw_feature = items[0].feature_guess or items[0].branch or Path(items[0].path).name
        feature_key = str(raw_feature)
        # If all registered tasks share one title, use it; else feature name.
        titles = [t.title for t in registered_list if t and t.title]
        if titles and len(set(titles)) == 1:
            title = titles[0]
        elif registered and registered.title and len(items) == 1:
            title = registered.title
        else:
            title = feature_key
        # Group status: prefer explicit registry statuses if present, else inferred.
        if registered_list:
            status = _pick_group_status([t.status for t in registered_list if t.status])
        else:
            status = _pick_group_status([s.inferred_status for s in items])
        notes = " | ".join(t.notes for t in registered_list if t.notes) if registered_list else ""
        tags = sorted({tag for t in registered_list for tag in (t.tags or [])})
        thread_matches = _dedupe_threads([m for s in items for m in s.thread_matches])
        repos = sorted({s.repo for s in items if s.repo})
        branches = sorted({s.branch for s in items if s.branch})
        dirty_count = sum(s.dirty_count for s in items)
        group_id = slugify(str(feature_key))
        groups.append(
            TaskGroup(
                id=group_id,
                title=title,
                status=status,
                feature_key=str(feature_key),
                worktrees=items,
                repos=repos,
                branches=branches,
                notes=notes,
                tags=tags,
                thread_matches=thread_matches,
                dirty_count=dirty_count,
                worktree_count=len(items),
            )
        )

    groups.sort(
        key=lambda g: (
            STATUS_RANK.get(g.status, 99),
            -g.worktree_count,
            -g.dirty_count,
            g.title.lower(),
        )
    )
    return groups


def build_board(config: AppConfig) -> BoardSnapshot:
    warnings: list[str] = []
    worktrees, scan_warnings = scan_worktrees(config)
    warnings.extend(scan_warnings)

    registry = TaskRegistry(config.expanded_registry_path())
    threads = []
    codex_enabled = False
    db_path = config.expanded_codex_db()
    if config.enable_codex:
        if db_path is None:
            warnings.append(
                "Codex metadata enabled but state database was not found. "
                "Set codex_state_db or disable enable_codex."
            )
        else:
            threads = load_codex_threads(db_path)
            codex_enabled = True
            if not threads:
                warnings.append(f"No threads loaded from {db_path}")

    for snap in worktrees:
        snap.task = registry.match_for_worktree(
            path=snap.path,
            repo=snap.repo,
            branch=snap.branch,
        )
        if threads:
            snap.thread_matches = match_threads_for_worktree(
                snap,
                threads,
                limit=config.max_thread_matches,
            )
            if snap.task and snap.task.thread_id:
                explicit = next((t for t in threads if t.id == snap.task.thread_id), None)
                if explicit is not None:
                    pinned = ThreadMatch(
                        id=explicit.id,
                        title=explicit.title or explicit.id,
                        cwd=explicit.cwd,
                        git_branch=explicit.git_branch,
                        updated_at=explicit.updated_at,
                        model=explicit.model,
                        score=99.0,
                        archived=explicit.archived,
                    )
                    others = [m for m in snap.thread_matches if m.id != pinned.id]
                    snap.thread_matches = [pinned, *others][: config.max_thread_matches]
        snap.inferred_status = infer_status(snap, config.stale_after_days)

    tasks = group_worktrees(worktrees)

    return BoardSnapshot(
        generated_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        scan_roots=[str(p) for p in config.expanded_scan_roots()],
        worktrees=worktrees,
        tasks=tasks,
        registry_path=str(config.expanded_registry_path()),
        codex_enabled=codex_enabled,
        warnings=warnings,
    )


def find_worktree(
    board: BoardSnapshot,
    *,
    query: str,
) -> Optional[WorktreeSnapshot]:
    q = query.strip().lower()
    if not q:
        return None

    def basename(path: str) -> str:
        return Path(path).name.lower()

    for snap in board.worktrees:
        if snap.path.lower() == q:
            return snap
        if snap.task and snap.task.id.lower() == q:
            return snap
        if basename(snap.path) == q:
            return snap

    branch_matches = [s for s in board.worktrees if s.branch.lower() == q]
    if len(branch_matches) == 1:
        return branch_matches[0]

    feature_matches = [s for s in board.worktrees if s.feature_guess.lower() == q]
    if len(feature_matches) == 1:
        return feature_matches[0]

    matches = []
    for snap in board.worktrees:
        hay = " ".join(
            [
                snap.path,
                snap.repo,
                snap.branch,
                snap.feature_guess,
                basename(snap.path),
                snap.task.id if snap.task else "",
                snap.task.title if snap.task else "",
            ]
        ).lower()
        if q in hay:
            matches.append(snap)
    if len(matches) == 1:
        return matches[0]
    return None


def find_worktree_matches(
    board: BoardSnapshot,
    *,
    query: str,
) -> list[WorktreeSnapshot]:
    q = query.strip().lower()
    if not q:
        return []
    matches: list[WorktreeSnapshot] = []
    for snap in board.worktrees:
        hay = " ".join(
            [
                snap.path,
                snap.repo,
                snap.branch,
                snap.feature_guess,
                Path(snap.path).name,
                snap.task.id if snap.task else "",
                snap.task.title if snap.task else "",
            ]
        ).lower()
        if q in hay:
            matches.append(snap)
    return matches


def find_task_group(board: BoardSnapshot, *, query: str) -> Optional[TaskGroup]:
    q = query.strip().lower()
    if not q:
        return None

    for group in board.tasks:
        if group.id.lower() == q:
            return group
        if group.feature_key.lower() == q:
            return group
        if group.title.lower() == q:
            return group

    matches = []
    for group in board.tasks:
        hay = " ".join(
            [
                group.id,
                group.title,
                group.feature_key,
                " ".join(group.repos),
                " ".join(group.branches),
                " ".join(Path(w.path).name for w in group.worktrees),
            ]
        ).lower()
        if q in hay:
            matches.append(group)
    if len(matches) == 1:
        return matches[0]
    return None
