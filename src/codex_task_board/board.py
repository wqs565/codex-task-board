from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from .codex_meta import load_codex_threads, match_threads_for_worktree
from .config import AppConfig
from .git_scan import parse_commit_time, scan_worktrees
from .models import BoardSnapshot, WorktreeSnapshot
from .registry import TaskRegistry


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
            # If registry has explicit thread_id, pin it to the front.
            if snap.task and snap.task.thread_id:
                explicit = next((t for t in threads if t.id == snap.task.thread_id), None)
                if explicit is not None:
                    from .models import ThreadMatch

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

    return BoardSnapshot(
        generated_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        scan_roots=[str(p) for p in config.expanded_scan_roots()],
        worktrees=worktrees,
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

    # Highest confidence exact matches first.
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

    # Substring search only when unique.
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
                snap.path.lower(),
                snap.repo.lower(),
                snap.branch.lower(),
                snap.feature_guess.lower(),
                Path(snap.path).name.lower(),
                (snap.task.id if snap.task else "").lower(),
                (snap.task.title if snap.task else "").lower(),
            ]
        )
        if q in hay:
            matches.append(snap)
    return matches
