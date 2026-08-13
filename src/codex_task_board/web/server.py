from __future__ import annotations

import json
import mimetypes
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qs, urlparse

from ..board import build_board
from ..config import AppConfig
from ..models import VALID_STATUSES
from ..registry import TaskRegistry


STATIC_DIR = Path(__file__).resolve().parent / "static"


class BoardState:
    def __init__(self, config: AppConfig):
        self.config = config


def _json_response(handler: BaseHTTPRequestHandler, payload: dict, status: int = 200) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def _text_response(handler: BaseHTTPRequestHandler, body: bytes, content_type: str, status: int = 200) -> None:
    handler.send_response(status)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def make_handler(state: BoardState):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            # Keep default server quieter.
            if self.path.startswith("/api/"):
                return
            super().log_message(fmt, *args)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path

            if path in {"/", "/index.html"}:
                index = STATIC_DIR / "index.html"
                _text_response(self, index.read_bytes(), "text/html; charset=utf-8")
                return

            if path == "/api/board":
                board = build_board(state.config)
                _json_response(self, board.to_dict())
                return

            if path == "/api/health":
                _json_response(self, {"ok": True})
                return

            if path.startswith("/static/"):
                rel = path[len("/static/") :]
                file_path = (STATIC_DIR / rel).resolve()
                if not str(file_path).startswith(str(STATIC_DIR.resolve())) or not file_path.exists():
                    _json_response(self, {"error": "not found"}, status=404)
                    return
                content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
                _text_response(self, file_path.read_bytes(), content_type)
                return

            _json_response(self, {"error": "not found"}, status=404)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8") or "{}")
            except json.JSONDecodeError:
                _json_response(self, {"error": "invalid json"}, status=400)
                return

            registry = TaskRegistry(state.config.expanded_registry_path())

            if parsed.path == "/api/tasks":
                try:
                    entry = registry.upsert(
                        task_id=payload.get("id"),
                        title=str(payload.get("title") or payload.get("id") or "task"),
                        repo=str(payload.get("repo") or ""),
                        branch=str(payload.get("branch") or ""),
                        path=str(payload.get("path") or ""),
                        status=str(payload.get("status") or "active"),
                        notes=str(payload.get("notes") or ""),
                        thread_id=payload.get("thread_id"),
                        tags=list(payload.get("tags") or []),
                    )
                except ValueError as exc:
                    _json_response(self, {"error": str(exc)}, status=400)
                    return
                _json_response(self, entry.to_dict())
                return

            if parsed.path == "/api/tasks/status":
                task_id = str(payload.get("id") or "")
                status = str(payload.get("status") or "")
                if status not in VALID_STATUSES:
                    _json_response(self, {"error": f"invalid status: {status}"}, status=400)
                    return
                try:
                    entry = registry.set_status(task_id, status)
                except KeyError as exc:
                    _json_response(self, {"error": str(exc)}, status=404)
                    return
                _json_response(self, entry.to_dict())
                return

            if parsed.path == "/api/tasks/link-thread":
                task_id = str(payload.get("id") or "")
                thread_id = str(payload.get("thread_id") or "")
                try:
                    entry = registry.link_thread(task_id, thread_id)
                except KeyError as exc:
                    _json_response(self, {"error": str(exc)}, status=404)
                    return
                _json_response(self, entry.to_dict())
                return

            _json_response(self, {"error": "not found"}, status=404)

    return Handler


def serve_board(
    config: AppConfig,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
) -> None:
    state = BoardState(config)
    handler = make_handler(state)
    server = ThreadingHTTPServer((host, port), handler)

    if open_browser:
        url = f"http://{host}:{port}"

        def _open() -> None:
            try:
                webbrowser.open(url)
            except Exception:
                pass

        threading.Timer(0.6, _open).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        server.server_close()
