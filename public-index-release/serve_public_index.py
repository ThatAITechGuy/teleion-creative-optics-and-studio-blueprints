#!/usr/bin/env python3
"""Teleion Labs Public Index Local Preview & Endpoint Parity Server.

Pure Python 3 standard library only. Zero external dependencies, zero hardcoded
user-home paths, ThreadingHTTPServer with request_queue_size = 128.

Serves the brand-matched interactive preview portal AND every production
index.teleionlabs.com and teams.teleionlabs.com merge-pack endpoint on exact
URL paths with matching security headers and ETag/304 conditional caching.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
INDEX_DIR = ROOT_DIR / "index_teleionlabs_com"
TEAMS_DIR = ROOT_DIR / "teams_teleionlabs_com"
PREVIEW_HTML = ROOT_DIR / "Teleion-Public-Index-Preview.html"

FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
    '<rect width="32" height="32" rx="7" fill="#074b41"/>'
    '<path d="M8 10h16v3.2h-6.3V23h-3.4v-9.8H8V10z" fill="#fbfffc"/>'
    "</svg>"
).encode("utf-8")


def _etag_for(data: bytes) -> str:
    return f'"teleion-{hashlib.sha256(data).hexdigest()[:16]}"'


def _build_route_table() -> dict[str, tuple[Path, str]]:
    return {
        "/": (PREVIEW_HTML, "text/html; charset=utf-8"),
        "/preview": (PREVIEW_HTML, "text/html; charset=utf-8"),
        "/Teleion-Public-Index-Preview.html": (PREVIEW_HTML, "text/html; charset=utf-8"),
        "/index.txt": (INDEX_DIR / "index.txt", "text/plain; charset=utf-8"),
        "/index.json": (INDEX_DIR / "index.json", "application/json; charset=utf-8"),
        "/systems.json": (INDEX_DIR / "systems.json", "application/json; charset=utf-8"),
        "/prompts.json": (INDEX_DIR / "prompts.json", "application/json; charset=utf-8"),
        "/optics-standards.json": (INDEX_DIR / "optics-standards.json", "application/json; charset=utf-8"),
        "/game-design-blueprints.json": (INDEX_DIR / "game-design-blueprints.json", "application/json; charset=utf-8"),
        "/remix-recipes.json": (INDEX_DIR / "remix-recipes.json", "application/json; charset=utf-8"),
        "/teams/agent-index-additions.json": (TEAMS_DIR / "agent_index_additions.json", "application/json; charset=utf-8"),
        "/teams/agent_index_additions.json": (TEAMS_DIR / "agent_index_additions.json", "application/json; charset=utf-8"),
        "/teams/templates-additions.json": (TEAMS_DIR / "templates_additions.json", "application/json; charset=utf-8"),
        "/teams/templates_additions.json": (TEAMS_DIR / "templates_additions.json", "application/json; charset=utf-8"),
        "/teams/muse-prompts-additions.json": (TEAMS_DIR / "muse_prompts_additions.json", "application/json; charset=utf-8"),
        "/teams/muse_prompts_additions.json": (TEAMS_DIR / "muse_prompts_additions.json", "application/json; charset=utf-8"),
    }


class TeleionPublicIndexServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128


class PublicIndexRequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "TeleionPublicIndexPreview/2.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if getattr(self.server, "quiet", False):
            return
        super().log_message(format, *args)

    def _send_common_headers(self, content_type: str, content_length: int, etag: str | None = None, is_html: bool = False) -> None:
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(content_length))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, If-None-Match")
        self.send_header("Cache-Control", "public, max-age=60, no-transform")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        if is_html:
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'",
            )
        else:
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
            )
        if etag:
            self.send_header("ETag", etag)

    def _respond_bytes(self, status: int, body: bytes, content_type: str, *, head_only: bool = False, is_html: bool = False) -> None:
        etag = _etag_for(body) if status == 200 else None
        inm = self.headers.get("If-None-Match", "").strip()
        if status == 200 and etag and inm == etag:
            self.send_response(304)
            self._send_common_headers(content_type, 0, etag=etag, is_html=is_html)
            self.end_headers()
            return
        self.send_response(status)
        self._send_common_headers(content_type, len(body), etag=etag, is_html=is_html)
        self.end_headers()
        if not head_only and body:
            self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, If-None-Match")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self) -> None:
        self._handle_read(head_only=True)

    def do_GET(self) -> None:
        self._handle_read(head_only=False)

    def _handle_read(self, *, head_only: bool) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        raw_path = urllib.parse.unquote(parsed.path)

        # Reject path traversal attempts immediately.
        if ".." in raw_path or "\\" in raw_path or "\x00" in raw_path:
            payload = (json.dumps({"ok": False, "error": "Invalid path"}) + "\n").encode("utf-8")
            self._respond_bytes(400, payload, "application/json; charset=utf-8", head_only=head_only)
            return

        norm_path = raw_path.rstrip("/") or "/"
        if norm_path == "/favicon.ico":
            self._respond_bytes(200, FAVICON_SVG, "image/svg+xml", head_only=head_only)
            return

        routes = _build_route_table()
        if norm_path == "/health":
            etags: dict[str, str] = {}
            for rpath, (fpath, _) in routes.items():
                if fpath.is_file():
                    etags[rpath] = _etag_for(fpath.read_bytes())
            payload = (
                json.dumps(
                    {
                        "ok": True,
                        "service": "teleion-public-index-preview",
                        "request_queue_size": self.server.request_queue_size,
                        "routes": sorted(list(routes.keys()) + ["/health", "/favicon.ico"]),
                        "etags": etags,
                    },
                    indent=2,
                )
                + "\n"
            ).encode("utf-8")
            self._respond_bytes(200, payload, "application/json; charset=utf-8", head_only=head_only)
            return

        entry = routes.get(norm_path)
        if not entry:
            payload = (
                json.dumps(
                    {
                        "ok": False,
                        "error": "Not Found",
                        "available_routes": sorted(list(routes.keys()) + ["/health"]),
                    },
                    indent=2,
                )
                + "\n"
            ).encode("utf-8")
            self._respond_bytes(404, payload, "application/json; charset=utf-8", head_only=head_only)
            return

        fpath, ctype = entry
        resolved = fpath.resolve()
        if ROOT_DIR not in resolved.parents and resolved != ROOT_DIR:
            payload = (json.dumps({"ok": False, "error": "Forbidden"}) + "\n").encode("utf-8")
            self._respond_bytes(403, payload, "application/json; charset=utf-8", head_only=head_only)
            return

        if not resolved.is_file():
            payload = (json.dumps({"ok": False, "error": f"Missing artifact: {fpath.name}"}) + "\n").encode("utf-8")
            self._respond_bytes(404, payload, "application/json; charset=utf-8", head_only=head_only)
            return

        data = resolved.read_bytes()
        is_html = ctype.startswith("text/html")
        self._respond_bytes(200, data, ctype, head_only=head_only, is_html=is_html)


def run_self_test() -> int:
    srv = TeleionPublicIndexServer(("127.0.0.1", 0), PublicIndexRequestHandler)
    srv.quiet = True  # type: ignore[attr-defined]
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()

    results: list[dict[str, Any]] = []
    failures: list[str] = []

    def req(method: str, path: str, headers: dict[str, str] | None = None) -> tuple[int, dict[str, str], bytes]:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            conn.request(method, path, headers=headers or {})
            resp = conn.getresponse()
            body = resp.read()
            hdrs = {k.lower(): v for k, v in resp.getheaders()}
            return resp.status, hdrs, body
        finally:
            conn.close()

    def check(name: str, ok: bool, detail: str) -> None:
        results.append({"test": name, "ok": ok, "detail": detail})
        if not ok:
            failures.append(f"{name}: {detail}")

    try:
        check("request_queue_size", srv.request_queue_size == 128, f"queue={srv.request_queue_size}")

        # HTML Preview Portal
        st, hdrs, body = req("GET", "/")
        check("GET / (Preview HTML)", st == 200 and b"Teleion" in body and "text/html" in hdrs.get("content-type", ""), f"status={st}, bytes={len(body)}")

        # Plain-text Master Index
        st, hdrs, body = req("GET", "/index.txt")
        check(
            "GET /index.txt",
            st == 200 and b"TELEION LABS - MASTER CAPABILITIES" in body and "text/plain" in hdrs.get("content-type", ""),
            f"status={st}, bytes={len(body)}",
        )

        # JSON endpoints
        json_paths = [
            "/index.json",
            "/systems.json",
            "/prompts.json",
            "/optics-standards.json",
            "/game-design-blueprints.json",
            "/remix-recipes.json",
            "/health",
            "/teams/agent-index-additions.json",
            "/teams/templates-additions.json",
            "/teams/muse-prompts-additions.json",
        ]
        etag_sample = ""
        for p in json_paths:
            st, hdrs, body = req("GET", p)
            parsed = json.loads(body.decode("utf-8")) if st == 200 else {}
            ok = (
                st == 200
                and parsed.get("ok") is True
                and "application/json" in hdrs.get("content-type", "")
                and hdrs.get("access-control-allow-origin") == "*"
                and hdrs.get("x-content-type-options") == "nosniff"
                and bool(hdrs.get("etag"))
            )
            if p == "/index.json":
                etag_sample = hdrs.get("etag", "")
                ok = ok and len(parsed.get("machine_endpoints", [])) == 21
            elif p == "/systems.json":
                ok = ok and len(parsed.get("systems", [])) == 11
            elif p == "/remix-recipes.json":
                ok = ok and parsed.get("schema_id") == "teleion.remix_recipes.v1" and len(parsed.get("recipes", [])) == 10
            check(f"GET {p}", ok, f"status={st}, bytes={len(body)}, etag={hdrs.get('etag', '')}")

        # ETag 304 conditional check
        st304, _, body304 = req("GET", "/index.json", headers={"If-None-Match": etag_sample})
        check("GET /index.json If-None-Match -> 304", st304 == 304 and len(body304) == 0, f"status={st304}")

        # HEAD, OPTIONS, favicon
        st_h, _, b_h = req("HEAD", "/systems.json")
        check("HEAD /systems.json", st_h == 200 and len(b_h) == 0, f"status={st_h}")
        st_o, hdrs_o, _ = req("OPTIONS", "/index.json")
        check("OPTIONS /index.json", st_o == 204 and hdrs_o.get("access-control-allow-origin") == "*", f"status={st_o}")
        st_f, hdrs_f, b_f = req("GET", "/favicon.ico")
        check("GET /favicon.ico", st_f == 200 and b"<svg" in b_f and "image/svg+xml" in hdrs_f.get("content-type", ""), f"status={st_f}")

        # Security: traversal & unknown route
        st_tr, _, _ = req("GET", "/../etc/passwd")
        check("Path traversal blocked", st_tr == 400, f"status={st_tr}")
        st_404, _, _ = req("GET", "/does-not-exist")
        check("Unknown route 404", st_404 == 404, f"status={st_404}")
    finally:
        srv.shutdown()
        srv.server_close()

    report = {
        "ok": len(failures) == 0,
        "tests_passed": sum(1 for r in results if r["ok"]),
        "tests_total": len(results),
        "failures": failures,
        "results": results,
    }
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Serve the Teleion Labs Public Index Preview Portal and all production-parity JSON/text endpoints locally."
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8860, help="Bind port (default: 8860)")
    parser.add_argument("--self-test", action="store_true", help="Run automated HTTP endpoint & security self-test")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    srv = TeleionPublicIndexServer((args.host, args.port), PublicIndexRequestHandler)
    print(f"Teleion Public Index Preview listening on http://{args.host}:{args.port}/ (queue={srv.request_queue_size})")
    print("  Endpoints: /, /index.txt, /index.json, /systems.json, /prompts.json,")
    print("             /optics-standards.json, /game-design-blueprints.json, /remix-recipes.json,")
    print("             /health, /teams/*")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down cleanly.")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
