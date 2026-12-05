"""Serve the built console and the data files, on this machine only.

Bound to 127.0.0.1. ``/`` and ``/assets/...`` come from ``dist``; ``/data/<name>.json`` comes
from ``.metadata/generated/data`` and only for the names the data format defines.
``/doc/<SCOPE>/<path>`` shows one spec document (Markdown, PDF, an image, a link file) read
from that project's folder, for the preview panel; ``/doc/`` lists the projects it can read.
``/live`` answers the open run of each project and its heartbeats (kitlib/live.py), with a
stamp that moves whenever they or the data change, so the page polls it and reloads only then.
Each poll first lets a ``live.Keeper`` rebuild the data of any project whose spec files changed,
so an edit made by hand shows without an export.
``/api/session`` says whether the console may write; ``/api/options?key=SCOPE:ID`` lists what can
be done to one item, and ``POST /api/act`` checks or does it (kitlib/console_act.py, the kit's
own scripts). A write needs the session token from ``/api/session`` in ``X-Specwright-Token``,
JSON, a same-origin ``Origin`` and a console started without ``--read-only``.
Otherwise GET and HEAD only, no directory listing, no path outside those folders, no dot-files, no
machine files (`.metadata` shows only its flat truth files and `generated/` reports), a Host
check against DNS rebinding, and a strict Content-Security-Policy on every answer.
"""

from __future__ import annotations

import http.server
import json
import re
import secrets
import socketserver
from pathlib import Path
from urllib.parse import parse_qs, unquote

from kitlib import console_act, dataformat, live

CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; "
    "connect-src 'self'; frame-src 'self'; base-uri 'none'; form-action 'none'"
)
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
}
DOC_TYPES = {
    ".md": "text/markdown; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".url": "text/plain; charset=utf-8",
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
}
# A script inside an SVG would run in this origin when the file is opened on its own.
SANDBOX = "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src 'self'"
# The browser's own viewer draws a PDF, and Chrome refuses one served under a sandbox policy.
FRAMED = "frame-ancestors 'self'"
DOC_MAX = 25 * 1024 * 1024
DOC_SKIP = {"console", "node_modules", "_shared"}
DATA_NAMES = {f"{name}.json" for name in (*dataformat.KINDS, dataformat.INDEX)}
ASSET = re.compile(r"^assets/[\w.-]+$")
ACT_MAX = 64 * 1024
TOKEN_HEADER = "X-Specwright-Token"


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "specwright-view"
    sys_version = ""
    dist: Path
    data: Path
    docs: dict[str, Path]
    root: Path | None
    keeper: live.Keeper | None
    allowed_hosts: set[str]
    edit: bool
    token: str

    def log_message(self, fmt: str, *args) -> None:  # quiet by default
        return

    def _send(
        self,
        status: int,
        body: bytes = b"",
        kind: str = "text/plain; charset=utf-8",
        head: bool = False,
        policy: str = CSP,
        size: int | None = None,
        inline: bool = False,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body) if size is None else size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", policy)
        if inline:
            self.send_header("Content-Disposition", "inline")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if status == 405:
            self.send_header("Allow", "GET, HEAD, POST")
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def _file(self, root: Path, rel: str, head: bool) -> None:
        path = (root / rel).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            self._send(404, b"not found", head=head)
            return
        kind = TYPES.get(path.suffix)
        if kind is None:
            self._send(404, b"not found", head=head)
            return
        self._send(200, path.read_bytes(), kind, head)

    def _doc(self, target: str, head: bool) -> None:
        """One document of one project, or the list of projects that can be read."""
        rest = target[len("/doc/") :]
        if not rest:
            body = json.dumps({"scopes": sorted(self.docs)}).encode()
            self._send(200, body, TYPES[".json"], head)
            return
        scope, _, relative = unquote(rest).partition("/")
        path = doc_path(self.docs.get(scope), relative)
        if path is None:
            self._send(404, b"not found", head=head)
            return
        size = path.stat().st_size
        if size > DOC_MAX:
            self._send(413, b"too large", head=head)
            return
        suffix = path.suffix.lower()
        policy = {".pdf": FRAMED, ".svg": SANDBOX}.get(suffix, CSP)
        body = b"" if head else path.read_bytes()
        self._send(200, body, DOC_TYPES[suffix], head, policy, size, suffix in (".pdf", ".svg"))

    def _serve(self, head: bool) -> None:
        if self.headers.get("Host", "") not in self.allowed_hosts:
            self._send(403, b"forbidden host", head=head)
            return
        target = self.path.split("?", 1)[0].split("#", 1)[0]
        if target in ("/", "/index.html"):
            self._file(self.dist, "index.html", head)
        elif target == "/doc" or target.startswith("/doc/"):
            if self.docs:
                self._doc(target if target != "/doc" else "/doc/", head)
            else:
                self._send(404, b"not found", head=head)
        elif target == "/live":
            if self.root is None:
                self._send(404, b"not found", head=head)
                return
            try:
                if self.keeper is not None:
                    self.keeper.tick()
                body = json.dumps(live.snapshot(self.root)).encode()
            except (OSError, ValueError) as exc:
                self._send(503, f"live state unreadable: {exc}".encode(), head=head)
                return
            self._send(200, body, TYPES[".json"], head)
        elif target.startswith("/api/"):
            self._api_get(target, head)
        elif target.startswith("/data/"):
            name = target[len("/data/") :]
            if name in DATA_NAMES:
                self._file(self.data, name, head)
            else:
                self._send(404, b"not found", head=head)
        elif ASSET.match(target.lstrip("/")):
            self._file(self.dist, target.lstrip("/"), head)
        else:
            self._send(404, b"not found", head=head)

    def _json(self, status: int, payload: dict, head: bool = False) -> None:
        self._send(status, json.dumps(payload).encode(), TYPES[".json"], head)

    def _api_get(self, target: str, head: bool) -> None:
        if self.root is None:
            self._send(404, b"not found", head=head)
        elif target == "/api/session":
            body = {"edit": self.edit, "token": self.token if self.edit else ""}
            self._json(200, body, head)
        elif target == "/api/options":
            query = parse_qs(self.path.partition("?")[2])
            key = (query.get("key") or [""])[0]
            try:
                self._json(200, console_act.options(self.root, key, self.edit), head)
            except (console_act.Refused, ValueError, OSError) as exc:
                self._json(409, {"ok": False, "said": [str(exc)]}, head)
        else:
            self._send(404, b"not found", head=head)

    def do_POST(self) -> None:  # noqa: N802
        if self.headers.get("Host", "") not in self.allowed_hosts:
            self._send(403, b"forbidden host")
            return
        target = self.path.split("?", 1)[0]
        if target != "/api/act" or self.root is None:
            self._send(405, b"method not allowed")
            return
        origin = self.headers.get("Origin")
        if origin is not None and origin != f"http://{self.headers.get('Host')}":
            self._send(403, b"forbidden origin")
            return
        if not self.edit:
            self._json(403, {"ok": False, "said": ["the console is read-only"]})
            return
        sent = self.headers.get(TOKEN_HEADER, "")
        if not sent or not secrets.compare_digest(sent, self.token):
            self._send(403, b"missing or wrong session token")
            return
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self._send(415, b"json only")
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = -1
        if size < 0 or size > ACT_MAX:
            self._send(413, b"too large")
            return
        try:
            body = json.loads(self.rfile.read(size) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("a JSON object is needed")
            step = body.get("step")
            if step == "check":
                result = console_act.check(self.root, body, self.edit)
            elif step == "do":
                result = console_act.do(self.root, body, self.edit)
            else:
                raise console_act.Refused("step must be check or do")
        except (console_act.Refused, ValueError) as exc:
            self._json(409, {"ok": False, "said": [str(exc)]})
            return
        except (OSError, TimeoutError) as exc:
            self._json(500, {"ok": False, "said": [f"the action could not run: {exc}"]})
            return
        self._json(200, result)

    def do_GET(self) -> None:  # noqa: N802
        self._serve(False)

    def do_HEAD(self) -> None:  # noqa: N802
        self._serve(True)

    def _refuse(self) -> None:
        self._send(405, b"method not allowed")

    do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _refuse  # noqa: N815


def doc_path(base: Path | None, relative: str) -> Path | None:
    """The file a document URL names inside one project folder, or None when it may not be shown."""
    if base is None or not relative or "\x00" in relative or "\\" in relative:
        return None
    parts = relative.split("/")
    if relative.startswith("/") or any(
        p in ("", ".", "..") or (p.startswith(".") and not (i == 0 and p == ".metadata"))
        for i, p in enumerate(parts)
    ):
        return None
    if parts[0] in DOC_SKIP:
        return None
    # Truth sits flat in `.metadata/`; reports sit flat in `generated/`. Nothing deeper is shown.
    if parts[0] == ".metadata" and not (
        (len(parts) == 2 and parts[1].count(".") == 1)
        or (len(parts) == 3 and parts[1] == "generated" and parts[2].count(".") == 1)
    ):
        return None
    if Path(relative).suffix.lower() not in DOC_TYPES:
        return None
    root = base.resolve()
    path = (root / relative).resolve()
    return path if path.is_relative_to(root) and path.is_file() else None


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def make_server(
    dist: Path,
    data: Path,
    port: int = 4173,
    tries: int = 20,
    docs: dict[str, Path] | None = None,
    root: Path | None = None,
    edit: bool = False,
) -> Server:
    """A server on 127.0.0.1, on ``port`` or the next free one.

    ``docs`` maps each project to the folder its documents are read from; without it `/doc/`
    answers 404 and the console shows only the data. ``root`` is the workspace whose run
    `/live` reports and keeps fresh; without it `/live` answers 404 and the page polls the data
    index instead. ``edit`` lets the page write through `/api/act` (needs ``root``).
    """
    last: OSError | None = None
    keeper = live.Keeper(root) if root is not None else None
    token = secrets.token_urlsafe(24)
    for candidate in range(port, port + tries):
        handler = type("BoundHandler", (Handler,), {})
        handler.dist, handler.data = dist, data
        handler.docs = dict(docs or {})
        handler.root = root
        handler.keeper = keeper
        handler.edit = bool(edit and root is not None)
        handler.token = token
        handler.allowed_hosts = {f"127.0.0.1:{candidate}", f"localhost:{candidate}"}
        try:
            return Server(("127.0.0.1", candidate), handler)
        except OSError as exc:
            last = exc
    raise OSError(f"no free port from {port} to {port + tries - 1}: {last}")
