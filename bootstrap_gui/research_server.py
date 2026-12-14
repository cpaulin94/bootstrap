"""bootstrap_gui.research_server — local HTTP server for the research dashboard.

Serves the static page in ``bootstrap_gui/web/`` and forwards ``/api/*`` to
:meth:`ResearchService.handle`. Same pattern as the Space Explorer's click
server (a browser page talking to the app over localhost), but bound to
127.0.0.1 only, with a Host-header check so another site open in the browser
cannot drive it (DNS rebinding).
"""

from __future__ import annotations

import http.server
import json
import logging
import os
import socketserver
import threading
from typing import Optional
from urllib.parse import parse_qs, urlparse

from bootstrap_gui.research_service import ResearchService

log = logging.getLogger("bootstrap.gui.research")

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
_STATIC = {
    "/": ("research.html", "text/html; charset=utf-8"),
    "/research.html": ("research.html", "text/html; charset=utf-8"),
    "/research.css": ("research.css", "text/css; charset=utf-8"),
    "/research.js": ("research.js", "application/javascript; charset=utf-8"),
    "/charts.js": ("charts.js", "application/javascript; charset=utf-8"),
}
_MAX_BODY = 1_000_000


class ResearchServer:
    def __init__(self, service: ResearchService, port: int = 0):
        self.service = service
        self._port = port
        self._srv: Optional[socketserver.ThreadingTCPServer] = None

    @property
    def url(self) -> Optional[str]:
        return f"http://127.0.0.1:{self._srv.server_address[1]}/" if self._srv else None

    def start(self) -> str:
        service = self.service

        class Handler(http.server.BaseHTTPRequestHandler):
            def _host_ok(self) -> bool:
                host = (self.headers.get("Host") or "").split(":")[0]
                return host in ("127.0.0.1", "localhost")

            def _send(self, code: int, body: bytes, ctype: str) -> None:
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)

            def _json(self, code: int, payload: dict) -> None:
                self._send(code, json.dumps(payload, ensure_ascii=False).encode(),
                           "application/json; charset=utf-8")

            def _dispatch(self, method: str) -> None:
                if not self._host_ok():
                    self._send(403, b"forbidden", "text/plain")
                    return
                u = urlparse(self.path)
                if method == "GET" and u.path in _STATIC:
                    fname, ctype = _STATIC[u.path]
                    try:
                        with open(os.path.join(WEB_DIR, fname), "rb") as f:
                            self._send(200, f.read(), ctype)
                    except OSError:
                        self._send(404, b"missing", "text/plain")
                    return
                if not u.path.startswith("/api/"):
                    self._send(404, b"not found", "text/plain")
                    return
                body = None
                if method == "POST":
                    n = int(self.headers.get("Content-Length") or 0)
                    if n > _MAX_BODY:
                        self._json(413, {"error": "body too large"})
                        return
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                    except json.JSONDecodeError:
                        self._json(400, {"error": "invalid JSON"})
                        return
                query = {k: v[0] for k, v in parse_qs(u.query).items()}
                code, payload = service.handle(method, u.path, query, body)
                self._json(code, payload)

            def do_GET(self):
                self._dispatch("GET")

            def do_POST(self):
                self._dispatch("POST")

            def log_message(self, *args):
                pass

        srv = socketserver.ThreadingTCPServer(("127.0.0.1", self._port), Handler)
        srv.daemon_threads = True
        self._srv = srv
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        log.info("[RESEARCH] dashboard at %s", self.url)
        return self.url

    def stop(self) -> None:
        if self._srv:
            try:
                self._srv.shutdown()
                self._srv.server_close()
            except Exception:
                pass
            self._srv = None
