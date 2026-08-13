from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional


VALID_STATUSES = ("active", "blocked", "review", "done", "stale", "unknown")

STATUS_RANK = {
    "blocked": 0,
    "active": 1,
    "review": 2,
    "unknown": 3,
    "stale": 4,
    "done": 5,
}


@dataclass
class ThreadMatch:
    id: str
    title: str
    cwd: Optional[str] = None
    git_branch: Optional[str] = None
    updated_at: Optional[int] = None
    model: Optional[str] = None
    score: float = 0.0
    archived: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TaskEntry:
    id: str
    title: str
    repo: str
    branch: str
    path: str
    status: str = "active"
    notes: str = ""
    thread_id: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TaskEntry":
        return cls(
            id=str(data.get("id") or ""),
            title=str(data.get("title") or data.get("id") or ""),
            repo=str(data.get("repo") or ""),
            branch=str(data.get("branch") or ""),
            path=str(data.get("path") or ""),
            status=str(data.get("status") or "active"),
            notes=str(data.get("notes") or ""),
            thread_id=data.get("thread_id"),
            tags=list(data.get("tags") or []),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
        )


@dataclass
class WorktreeSnapshot:
    path: str
    repo: str
    repo_root: str
    branch: str
    detached: bool
    dirty: bool
    dirty_count: int
    ahead: Optional[int]
    behind: Optional[int]
    upstream: Optional[str]
    last_commit_hash: Optional[str]
    last_commit_subject: Optional[str]
    last_commit_time: Optional[str]
    last_commit_author: Optional[str]
    is_main_worktree: bool
    task: Optional[TaskEntry] = None
    thread_matches: list[ThreadMatch] = field(default_factory=list)
    inferred_status: str = "unknown"
    feature_guess: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        if self.task is not None:
            data["task"] = self.task.to_dict()
        data["thread_matches"] = [m.to_dict() for m in self.thread_matches]
        return data


@dataclass
class TaskGroup:
    """A logical development task spanning one or more repos/worktrees."""

    id: str
    title: str
    status: str
    feature_key: str
    worktrees: list[WorktreeSnapshot] = field(default_factory=list)
    repos: list[str] = field(default_factory=list)
    branches: list[str] = field(default_factory=list)
    notes: str = ""
    tags: list[str] = field(default_factory=list)
    thread_matches: list[ThreadMatch] = field(default_factory=list)
    dirty_count: int = 0
    worktree_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "status": self.status,
            "feature_key": self.feature_key,
            "repos": self.repos,
            "branches": self.branches,
            "notes": self.notes,
            "tags": self.tags,
            "dirty_count": self.dirty_count,
            "worktree_count": self.worktree_count,
            "thread_matches": [m.to_dict() for m in self.thread_matches],
            "worktrees": [w.to_dict() for w in self.worktrees],
        }


@dataclass
class BoardSnapshot:
    generated_at: str
    scan_roots: list[str]
    worktrees: list[WorktreeSnapshot]
    tasks: list[TaskGroup] = field(default_factory=list)
    registry_path: str = ""
    codex_enabled: bool = False
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        task_summary = {
            "tasks": len(self.tasks),
            "task_active": sum(1 for t in self.tasks if t.status == "active"),
            "task_blocked": sum(1 for t in self.tasks if t.status == "blocked"),
            "task_review": sum(1 for t in self.tasks if t.status == "review"),
            "task_done": sum(1 for t in self.tasks if t.status == "done"),
            "task_stale": sum(1 for t in self.tasks if t.status == "stale"),
            "task_unknown": sum(1 for t in self.tasks if t.status == "unknown"),
        }
        return {
            "generated_at": self.generated_at,
            "scan_roots": self.scan_roots,
            "worktrees": [w.to_dict() for w in self.worktrees],
            "tasks": [t.to_dict() for t in self.tasks],
            "registry_path": self.registry_path,
            "codex_enabled": self.codex_enabled,
            "warnings": self.warnings,
            "summary": {
                "total": len(self.worktrees),
                "dirty": sum(1 for w in self.worktrees if w.dirty),
                "detached": sum(1 for w in self.worktrees if w.detached),
                "with_task": sum(1 for w in self.worktrees if w.task is not None),
                "with_thread": sum(1 for w in self.worktrees if w.thread_matches),
                "active": sum(1 for w in self.worktrees if w.inferred_status == "active"),
                "blocked": sum(1 for w in self.worktrees if w.inferred_status == "blocked"),
                "review": sum(1 for w in self.worktrees if w.inferred_status == "review"),
                "done": sum(1 for w in self.worktrees if w.inferred_status == "done"),
                "stale": sum(1 for w in self.worktrees if w.inferred_status == "stale"),
                **task_summary,
            },
        }
