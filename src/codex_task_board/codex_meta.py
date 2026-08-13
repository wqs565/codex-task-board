from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .models import ThreadMatch, WorktreeSnapshot


def _clip(value: Optional[str], limit: int = 180) -> Optional[str]:
    if value is None:
        return None
    text = " ".join(str(value).split())
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


@dataclass
class CodexThread:
    id: str
    title: str
    cwd: Optional[str]
    git_branch: Optional[str]
    updated_at: Optional[int]
    model: Optional[str]
    archived: bool
    first_user_message: Optional[str]
    preview: Optional[str]


def load_codex_threads(db_path: Path, limit: int = 500) -> list[CodexThread]:
    if not db_path.exists():
        return []

    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        cols = {row[1] for row in con.execute("pragma table_info(threads)")}
        wanted = [
            "id",
            "title",
            "cwd",
            "git_branch",
            "updated_at",
            "model",
            "archived",
            "first_user_message",
            "preview",
        ]
        select_cols = [c for c in wanted if c in cols]
        if "id" not in select_cols:
            return []
        order_col = "updated_at" if "updated_at" in cols else select_cols[0]
        sql = f"select {', '.join(select_cols)} from threads order by {order_col} desc limit ?"
        rows = con.execute(sql, (limit,)).fetchall()
    except sqlite3.Error:
        return []
    finally:
        con.close()

    threads: list[CodexThread] = []
    for row in rows:
        data = dict(row)
        threads.append(
            CodexThread(
                id=str(data.get("id") or ""),
                title=_clip(str(data.get("title") or ""), 160) or "",
                cwd=data.get("cwd"),
                git_branch=data.get("git_branch"),
                updated_at=data.get("updated_at"),
                model=data.get("model"),
                archived=bool(data.get("archived") or 0),
                first_user_message=_clip(data.get("first_user_message"), 240),
                preview=_clip(data.get("preview"), 240),
            )
        )
    return [t for t in threads if t.id]


def _tokenize(value: Optional[str]) -> set[str]:
    if not value:
        return set()
    parts = re.split(r"[^a-zA-Z0-9\u4e00-\u9fff]+", value.lower())
    return {p for p in parts if len(p) >= 2}


def score_thread(thread: CodexThread, snap: WorktreeSnapshot) -> float:
    if thread.archived:
        return 0.0

    score = 0.0
    cwd = (thread.cwd or "").rstrip("/")
    path = snap.path.rstrip("/")
    repo_root = snap.repo_root.rstrip("/")

    if cwd and path and (cwd == path or path.startswith(cwd + "/") or cwd.startswith(path + "/")):
        score += 8.0
    elif cwd and repo_root and (cwd == repo_root or cwd.startswith(repo_root + "/")):
        score += 3.0

    if thread.git_branch and snap.branch and thread.git_branch == snap.branch:
        score += 6.0

    text = " ".join(
        part
        for part in [thread.title, thread.first_user_message, thread.preview, thread.git_branch]
        if part
    )
    tokens = _tokenize(text)
    branch_tokens = _tokenize(snap.branch) | _tokenize(snap.feature_guess) | _tokenize(snap.repo)
    path_tokens = _tokenize(Path(snap.path).name)

    overlap = tokens & (branch_tokens | path_tokens)
    score += min(5.0, float(len(overlap)) * 1.2)

    # Prefer recent threads slightly when there is already some relevance.
    if score > 0 and thread.updated_at:
        score += 0.1

    return score


def match_threads_for_worktree(
    snap: WorktreeSnapshot,
    threads: list[CodexThread],
    limit: int = 3,
) -> list[ThreadMatch]:
    ranked: list[ThreadMatch] = []
    for thread in threads:
        score = score_thread(thread, snap)
        if score < 2.5:
            continue
        ranked.append(
            ThreadMatch(
                id=thread.id,
                title=thread.title or thread.id,
                cwd=thread.cwd,
                git_branch=thread.git_branch,
                updated_at=thread.updated_at,
                model=thread.model,
                score=round(score, 2),
                archived=thread.archived,
            )
        )
    ranked.sort(key=lambda item: (item.score, item.updated_at or 0), reverse=True)
    return ranked[:limit]
