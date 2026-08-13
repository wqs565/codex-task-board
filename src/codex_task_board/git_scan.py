from __future__ import annotations

import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional

from .config import AppConfig
from .models import WorktreeSnapshot


class GitError(RuntimeError):
    pass


def run_git(args: list[str], cwd: Optional[Path] = None, timeout: int = 12) -> str:
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=str(cwd) if cwd else None,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise GitError("git executable not found in PATH") from exc
    except subprocess.TimeoutExpired as exc:
        raise GitError(f"git command timed out: git {' '.join(args)}") from exc

    if completed.returncode != 0:
        stderr = (completed.stderr or "").strip()
        raise GitError(stderr or f"git {' '.join(args)} failed")
    return completed.stdout


def safe_git(args: list[str], cwd: Optional[Path] = None, timeout: int = 12) -> Optional[str]:
    try:
        return run_git(args, cwd=cwd, timeout=timeout)
    except GitError:
        return None


def _is_git_checkout(path: Path) -> bool:
    return (path / ".git").exists()


def _ignored(path: Path, ignore_substrings: list[str]) -> bool:
    text = str(path)
    return any(token in text for token in ignore_substrings)


def discover_candidate_paths(config: AppConfig, roots: Iterable[Path]) -> list[Path]:
    """Find likely worktree/checkout paths without deep monorepo walks."""
    found: list[Path] = []
    seen: set[Path] = set()

    def add(path: Path) -> None:
        if not path.exists() or not path.is_dir():
            return
        if _ignored(path, config.ignore_path_substrings):
            return
        if not _is_git_checkout(path):
            return
        try:
            resolved = path.resolve()
        except OSError:
            return
        if resolved in seen:
            return
        seen.add(resolved)
        found.append(resolved)

    for root in roots:
        if not root.exists():
            continue

        add(root)

        # Fast path: dedicated worktrees containers.
        # Layout: <root>/<feature-worktree>/.git
        try:
            children = sorted([p for p in root.iterdir() if p.is_dir()], key=lambda p: p.name.lower())
        except OSError:
            children = []

        for child in children:
            add(child)

        # If this root already looks like a worktree container, skip expensive nested scans.
        child_hits = sum(1 for child in children if _is_git_checkout(child))
        root_name = root.name.lower()
        looks_like_container = child_hits > 0 or root_name in {"worktrees", ".worktrees", "wt"}
        if looks_like_container:
            continue

        # Nested patterns for monorepo-style trees (cheap non-recursive first).
        for container_name in ("worktrees", ".worktrees", "wt"):
            container = root / container_name
            if container.is_dir():
                try:
                    for child in container.iterdir():
                        if child.is_dir():
                            add(child)
                except OSError:
                    pass

        # One more level: root/*/worktrees/*
        try:
            for mid in root.iterdir():
                if not mid.is_dir():
                    continue
                if mid.name in {"node_modules", ".git", ".venv", "venv", "dist", "build"}:
                    continue
                for container_name in ("worktrees", ".worktrees", "wt"):
                    container = mid / container_name
                    if not container.is_dir():
                        continue
                    try:
                        for child in container.iterdir():
                            if child.is_dir():
                                add(child)
                    except OSError:
                        pass
        except OSError:
            pass

    return found


def _parse_ahead_behind(text: str) -> tuple[Optional[int], Optional[int]]:
    match = re.search(r"\[([^\]]+)\]", text)
    if not match:
        return None, None
    token = match.group(1)
    ahead = None
    behind = None
    ahead_match = re.search(r"ahead\s+(\d+)", token)
    behind_match = re.search(r"behind\s+(\d+)", token)
    if ahead_match:
        ahead = int(ahead_match.group(1))
    if behind_match:
        behind = int(behind_match.group(1))
    if ahead is None and behind is None and "gone" in token:
        return 0, 0
    return ahead, behind


def _repo_root_for(path: Path) -> Path:
    common = safe_git(["rev-parse", "--git-common-dir"], cwd=path, timeout=5)
    if not common:
        return path
    common_path = Path(common.strip())
    if not common_path.is_absolute():
        common_path = (path / common_path).resolve()
    else:
        common_path = common_path.resolve()
    if common_path.name == ".git":
        return common_path.parent
    if common_path.parent.name == ".git":
        return common_path.parent.parent
    return path


def inspect_path(path: Path) -> Optional[WorktreeSnapshot]:
    if not path.exists() or not _is_git_checkout(path):
        return None

    branch = (safe_git(["branch", "--show-current"], cwd=path, timeout=5) or "").strip()
    detached = not bool(branch)

    status = safe_git(["status", "--porcelain=v1", "--branch"], cwd=path, timeout=15) or ""
    lines = status.splitlines()
    branch_line = lines[0] if lines and lines[0].startswith("## ") else "##"
    dirty_lines = [line for line in lines[1:] if line.strip()]
    dirty_count = len(dirty_lines)
    dirty = dirty_count > 0
    ahead, behind = _parse_ahead_behind(branch_line)

    upstream = None
    if "..." in branch_line:
        head = branch_line[3:]
        upstream = head.split("...", 1)[1].split(" ", 1)[0]

    if not branch:
        branch = "HEAD"
        detached = True

    last = safe_git(["log", "-1", "--format=%H%x09%s%x09%cI%x09%an"], cwd=path, timeout=5)
    last_hash = last_subject = last_time = last_author = None
    if last:
        parts = last.strip().split("\t")
        if len(parts) >= 4:
            last_hash, last_subject, last_time, last_author = parts[:4]
        elif len(parts) == 3:
            last_hash, last_subject, last_time = parts
        elif len(parts) == 2:
            last_hash, last_subject = parts
        elif len(parts) == 1:
            last_hash = parts[0]

    repo_root = _repo_root_for(path)
    repo_name = repo_root.name

    is_main = False
    try:
        is_main = path.resolve() == repo_root.resolve()
    except OSError:
        is_main = False

    feature_guess = branch
    for prefix in ("feat/", "feature/", "fix/", "bugfix/", "chore/", "merge/"):
        if feature_guess.startswith(prefix):
            feature_guess = feature_guess[len(prefix) :]
            break

    return WorktreeSnapshot(
        path=str(path.resolve()),
        repo=repo_name,
        repo_root=str(repo_root.resolve()) if repo_root.exists() else str(repo_root),
        branch=branch,
        detached=detached,
        dirty=dirty,
        dirty_count=dirty_count,
        ahead=ahead,
        behind=behind,
        upstream=upstream,
        last_commit_hash=last_hash,
        last_commit_subject=last_subject,
        last_commit_time=last_time,
        last_commit_author=last_author,
        is_main_worktree=is_main,
        feature_guess=feature_guess,
    )


def scan_worktrees(config: AppConfig) -> tuple[list[WorktreeSnapshot], list[str]]:
    warnings: list[str] = []
    roots = config.expanded_scan_roots()
    if not roots:
        warnings.append("No scan roots found. Configure scan_roots in config.toml.")
        return [], warnings

    candidates = discover_candidate_paths(config, roots)
    if not candidates:
        warnings.append(
            "No git worktrees found under scan_roots. "
            "Check scan_roots or set include_main_worktrees = true."
        )
        return [], warnings

    snapshots: list[WorktreeSnapshot] = []
    errors = 0

    workers = min(8, max(2, os.cpu_count() or 4))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {pool.submit(inspect_path, path): path for path in candidates}
        for future in as_completed(future_map):
            try:
                snap = future.result()
            except Exception:
                errors += 1
                continue
            if snap is None:
                errors += 1
                continue
            if snap.is_main_worktree and not config.include_main_worktrees:
                path_lower = snap.path.lower()
                in_worktrees_dir = any(
                    token in path_lower for token in ("/worktrees/", "/.worktrees/", "/wt/")
                )
                if not in_worktrees_dir:
                    continue
            snapshots.append(snap)

    if errors:
        warnings.append(f"Skipped {errors} path(s) due to git inspection errors or timeouts.")

    snapshots.sort(key=lambda s: (s.repo.lower(), s.branch.lower(), s.path.lower()))
    return snapshots, warnings


def parse_commit_time(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None
