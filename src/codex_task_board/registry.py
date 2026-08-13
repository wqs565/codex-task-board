from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .models import TaskEntry, VALID_STATUSES


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value or "task"


class TaskRegistry:
    def __init__(self, path: Path):
        self.path = path
        self.tasks: dict[str, TaskEntry] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            self.tasks = {}
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self.tasks = {}
            return

        items = []
        if isinstance(raw, dict):
            items = raw.get("tasks") or []
        elif isinstance(raw, list):
            items = raw

        tasks: dict[str, TaskEntry] = {}
        for item in items:
            if not isinstance(item, dict):
                continue
            entry = TaskEntry.from_dict(item)
            if not entry.id:
                continue
            tasks[entry.id] = entry
        self.tasks = tasks

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "updated_at": utc_now_iso(),
            "tasks": [task.to_dict() for task in sorted(self.tasks.values(), key=lambda t: t.id)],
        }
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def list_tasks(self) -> list[TaskEntry]:
        return sorted(self.tasks.values(), key=lambda t: ((t.updated_at or ""), t.id), reverse=True)

    def get(self, task_id: str) -> Optional[TaskEntry]:
        return self.tasks.get(task_id)

    def upsert(
        self,
        *,
        task_id: Optional[str] = None,
        title: str,
        repo: str,
        branch: str,
        path: str,
        status: str = "active",
        notes: str = "",
        thread_id: Optional[str] = None,
        tags: Optional[list[str]] = None,
    ) -> TaskEntry:
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{status}'. Expected one of: {', '.join(VALID_STATUSES)}")

        now = utc_now_iso()
        resolved_id = task_id or slugify(f"{repo}-{branch or title}")
        existing = self.tasks.get(resolved_id)
        entry = TaskEntry(
            id=resolved_id,
            title=title or (existing.title if existing else resolved_id),
            repo=repo or (existing.repo if existing else ""),
            branch=branch or (existing.branch if existing else ""),
            path=path or (existing.path if existing else ""),
            status=status,
            notes=notes if notes is not None else (existing.notes if existing else ""),
            thread_id=thread_id if thread_id is not None else (existing.thread_id if existing else None),
            tags=list(tags) if tags is not None else (existing.tags if existing else []),
            created_at=existing.created_at if existing else now,
            updated_at=now,
        )
        self.tasks[resolved_id] = entry
        self.save()
        return entry

    def set_status(self, task_id: str, status: str) -> TaskEntry:
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{status}'. Expected one of: {', '.join(VALID_STATUSES)}")
        entry = self.tasks.get(task_id)
        if entry is None:
            raise KeyError(f"Task not found: {task_id}")
        entry.status = status
        entry.updated_at = utc_now_iso()
        self.save()
        return entry

    def link_thread(self, task_id: str, thread_id: str) -> TaskEntry:
        entry = self.tasks.get(task_id)
        if entry is None:
            raise KeyError(f"Task not found: {task_id}")
        entry.thread_id = thread_id
        entry.updated_at = utc_now_iso()
        self.save()
        return entry

    def delete(self, task_id: str) -> None:
        if task_id not in self.tasks:
            raise KeyError(f"Task not found: {task_id}")
        del self.tasks[task_id]
        self.save()

    def match_for_worktree(self, *, path: str, repo: str, branch: str) -> Optional[TaskEntry]:
        path_norm = str(Path(path).expanduser().resolve()) if path else ""
        # Exact path match first.
        for task in self.tasks.values():
            if task.path:
                try:
                    if str(Path(task.path).expanduser().resolve()) == path_norm:
                        return task
                except OSError:
                    if task.path == path:
                        return task
        # Then repo + branch.
        for task in self.tasks.values():
            if task.repo == repo and task.branch == branch and branch:
                return task
        # Then branch only when unique.
        branch_matches = [t for t in self.tasks.values() if t.branch == branch and branch]
        if len(branch_matches) == 1:
            return branch_matches[0]
        return None
