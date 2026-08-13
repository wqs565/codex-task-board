from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib


DEFAULT_SCAN_ROOTS = [
    "~/code",
]

DEFAULT_CODEX_STATE_DB = "~/.codex/state_5.sqlite"
DEFAULT_REGISTRY_PATH = "~/.codex/task-board.json"
DEFAULT_CONFIG_PATH = "~/.config/codex-task-board/config.toml"


@dataclass
class AppConfig:
    scan_roots: list[str] = field(default_factory=lambda: list(DEFAULT_SCAN_ROOTS))
    include_main_worktrees: bool = False
    include_bare_repos: bool = False
    codex_state_db: Optional[str] = DEFAULT_CODEX_STATE_DB
    enable_codex: bool = True
    registry_path: str = DEFAULT_REGISTRY_PATH
    stale_after_days: int = 14
    max_thread_matches: int = 3
    host: str = "127.0.0.1"
    port: int = 8765
    path_globs: list[str] = field(
        default_factory=lambda: [
            "**/worktrees/*",
            "**/.worktrees/*",
            "**/wt/*",
        ]
    )
    ignore_path_substrings: list[str] = field(
        default_factory=lambda: [
            "/node_modules/",
            "/.venv/",
            "/venv/",
            "/dist/",
            "/build/",
            "/.git/",
        ]
    )

    def expanded_scan_roots(self) -> list[Path]:
        roots: list[Path] = []
        for item in self.scan_roots:
            path = Path(os.path.expanduser(item)).resolve()
            if path.exists():
                roots.append(path)
        return roots

    def expanded_registry_path(self) -> Path:
        return Path(os.path.expanduser(self.registry_path)).resolve()

    def expanded_codex_db(self) -> Optional[Path]:
        if not self.enable_codex or not self.codex_state_db:
            return None
        path = Path(os.path.expanduser(self.codex_state_db)).resolve()
        return path if path.exists() else None


def _as_bool(value: Any, default: bool) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def load_toml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    return data if isinstance(data, dict) else {}


def merge_config(base: AppConfig, data: dict[str, Any]) -> AppConfig:
    if not data:
        return base

    scan_roots = data.get("scan_roots", base.scan_roots)
    if isinstance(scan_roots, str):
        scan_roots = [scan_roots]

    path_globs = data.get("path_globs", base.path_globs)
    if isinstance(path_globs, str):
        path_globs = [path_globs]

    ignore = data.get("ignore_path_substrings", base.ignore_path_substrings)
    if isinstance(ignore, str):
        ignore = [ignore]

    return AppConfig(
        scan_roots=list(scan_roots),
        include_main_worktrees=_as_bool(
            data.get("include_main_worktrees"), base.include_main_worktrees
        ),
        include_bare_repos=_as_bool(data.get("include_bare_repos"), base.include_bare_repos),
        codex_state_db=data.get("codex_state_db", base.codex_state_db),
        enable_codex=_as_bool(data.get("enable_codex"), base.enable_codex),
        registry_path=str(data.get("registry_path", base.registry_path)),
        stale_after_days=int(data.get("stale_after_days", base.stale_after_days)),
        max_thread_matches=int(data.get("max_thread_matches", base.max_thread_matches)),
        host=str(data.get("host", base.host)),
        port=int(data.get("port", base.port)),
        path_globs=list(path_globs),
        ignore_path_substrings=list(ignore),
    )


def default_config_candidates() -> list[Path]:
    return [
        Path.cwd() / "codex-task-board.toml",
        Path.cwd() / "config.toml",
        Path(os.path.expanduser(DEFAULT_CONFIG_PATH)),
        Path(os.path.expanduser("~/.codex/task-board.toml")),
    ]


def load_config(config_path: Optional[str] = None) -> tuple[AppConfig, Optional[Path]]:
    cfg = AppConfig()
    chosen: Optional[Path] = None

    if config_path:
        chosen = Path(os.path.expanduser(config_path)).resolve()
        data = load_toml(chosen)
        cfg = merge_config(cfg, data)
        return cfg, chosen

    for candidate in default_config_candidates():
        if candidate.exists():
            data = load_toml(candidate.resolve())
            cfg = merge_config(cfg, data)
            return cfg, candidate.resolve()

    # Environment overrides without a config file.
    env_roots = os.environ.get("CTB_SCAN_ROOTS")
    if env_roots:
        cfg.scan_roots = [part.strip() for part in env_roots.split(os.pathsep) if part.strip()]

    env_registry = os.environ.get("CTB_REGISTRY_PATH")
    if env_registry:
        cfg.registry_path = env_registry

    env_db = os.environ.get("CTB_CODEX_STATE_DB")
    if env_db:
        cfg.codex_state_db = env_db

    if os.environ.get("CTB_ENABLE_CODEX") is not None:
        cfg.enable_codex = _as_bool(os.environ.get("CTB_ENABLE_CODEX"), True)

    return cfg, None


def write_example_config(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        """# Codex Task Board configuration
# Copy this file and adjust paths for your machine.

# Directories to scan for git worktrees / repositories
scan_roots = [
  "~/code",
]

# Also include primary checkouts (not only linked worktrees)
include_main_worktrees = false

# Optional Codex desktop/CLI metadata database
enable_codex = true
codex_state_db = "~/.codex/state_5.sqlite"

# Local task registry (manual status/notes/thread links)
registry_path = "~/.codex/task-board.json"

# Mark worktrees as stale when last commit is older than N days
# and there is no manual active/blocked/review status.
stale_after_days = 14

# Local web server defaults
host = "127.0.0.1"
port = 8765

# Extra path patterns under scan roots
path_globs = [
  "**/worktrees/*",
  "**/.worktrees/*",
  "**/wt/*",
]

ignore_path_substrings = [
  "/node_modules/",
  "/.venv/",
  "/venv/",
  "/dist/",
  "/build/",
]
""",
        encoding="utf-8",
    )
