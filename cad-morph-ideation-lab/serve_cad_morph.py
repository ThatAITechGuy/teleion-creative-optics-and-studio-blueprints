#!/usr/bin/env python3
"""Local Offline Server for Teleion CAD-Morph Ideation Lab.

Pure Python 3 stdlib ThreadingHTTPServer with request_queue_size = 128.
Bridges Teleion-CAD-Morph-Ideation-Lab.html to cad_morph_engine.py, serves
live read-only contours from ../teleion-qd-asset-variety-forge/data/reference_dna_bank.json,
and exposes clean OBJ / SVG / progression / anti-collapse mutation endpoints.

Zero external dependencies. Zero home-path leaks.
"""

from __future__ import annotations

import argparse
import json
import threading
import urllib.error
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

import cad_morph_engine as engine

BASE_DIR = Path(__file__).resolve().parent
HTML_FILE = BASE_DIR / "Teleion-CAD-Morph-Ideation-Lab.html"
EXPORTS_DIR = BASE_DIR / "exports"


class CADMorphHTTPServer(ThreadingHTTPServer):
    """High-backlog stdlib threaded server (request_queue_size = 128)."""

    request_queue_size = 128
    allow_reuse_address = True
    daemon_threads = True


class CADMorphHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if getattr(self.server, "quiet", False):
            return
        super().log_message(format, *args)

    def _send_bytes(self, status: int, content_type: str, payload: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _send_json(self, status: int, data: Dict[str, Any]) -> None:
        body = json.dumps(data).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", body)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0 or length > 8 * 1024 * 1024:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html", "/Teleion-CAD-Morph-Ideation-Lab.html"):
            if not HTML_FILE.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "HTML UI not found"})
                return
            self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", HTML_FILE.read_bytes())
            return

        if path == "/api/health":
            bank = engine.get_ref_bank()
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "engine_version": engine.ENGINE_VERSION,
                    "request_queue_size": CADMorphHTTPServer.request_queue_size,
                    "styles_count": len(engine.STYLE_ALLOWANCES),
                    "reference_dna_bank_loaded": bank["loaded_from_disk"],
                    "reference_count": bank["reference_count"],
                },
            )
            return

        if path == "/api/styles":
            self._send_json(HTTPStatus.OK, {"styles": engine.STYLE_ALLOWANCES})
            return

        if path == "/api/references":
            bank = engine.get_ref_bank()
            self._send_json(
                HTTPStatus.OK,
                {
                    "source_rel_path": bank["source_rel_path"],
                    "loaded_from_disk": bank["loaded_from_disk"],
                    "reference_count": bank["reference_count"],
                    "references": bank["references"],
                },
            )
            return

        if path.startswith("/exports/"):
            fname = Path(path).name
            target = (EXPORTS_DIR / fname).resolve()
            if target.parent != EXPORTS_DIR.resolve() or not target.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Export file not found"})
                return
            ctype = "application/octet-stream"
            if fname.endswith(".json"):
                ctype = "application/json; charset=utf-8"
            elif fname.endswith(".svg"):
                ctype = "image/svg+xml; charset=utf-8"
            elif fname.endswith(".obj"):
                ctype = "text/plain; charset=utf-8"
            self._send_bytes(HTTPStatus.OK, ctype, target.read_bytes())
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown route: {path}"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Invalid JSON payload: {exc}"})
            return

        try:
            if path == "/api/seed":
                seed_name = str(body.get("seed_name", "cube"))
                target_name = str(body.get("target_name", "sr71_stealth_chine"))
                ref_id = body.get("ref_id")
                style_id = str(body.get("style_id", "cad_technical_iso"))
                mesh = engine.create_seed(seed_name=seed_name, target_name=target_name, ref_id=ref_id)
                met = engine.evaluate_convergence(mesh)
                qa = engine.evaluate_style_qa(mesh, style_id, met)
                self._send_json(HTTPStatus.OK, {"mesh": mesh.to_dict(), "metrics": met, "qa": qa})
                return

            if path == "/api/op":
                mesh = engine.CADMesh.from_dict(body["mesh"])
                op_name = str(body.get("op", "ADD_EDGE_LOOP"))
                style_id = str(body.get("style_id", "cad_technical_iso"))
                if isinstance(body.get("snap_state"), dict):
                    mesh.snap_state.update(body["snap_state"])
                res = engine.apply_operator(mesh, op_name, auto_snap=bool(body.get("auto_snap", True)))
                qa = engine.evaluate_style_qa(mesh, style_id, res["metrics"])
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "mesh": mesh.to_dict(),
                        "op_result": res["op_result"],
                        "metrics": res["metrics"],
                        "qa": qa,
                    },
                )
                return

            if path == "/api/snap":
                mesh = engine.CADMesh.from_dict(body["mesh"])
                style_id = str(body.get("style_id", "cad_technical_iso"))
                if isinstance(body.get("snap_state"), dict):
                    mesh.snap_state.update(body["snap_state"])
                snaps = engine.apply_active_snaps(mesh)
                met = engine.evaluate_convergence(mesh)
                qa = engine.evaluate_style_qa(mesh, style_id, met)
                self._send_json(HTTPStatus.OK, {"mesh": mesh.to_dict(), "snaps": snaps, "metrics": met, "qa": qa})
                return

            if path == "/api/progression":
                seed_name = str(body.get("seed_name", "cube"))
                target_name = str(body.get("target_name", "sr71_stealth_chine"))
                ref_id = body.get("ref_id")
                prog = engine.run_morphogenesis_progression(
                    seed_name=seed_name,
                    target_name=target_name,
                    ref_id=ref_id,
                    capture_snapshots=False,
                )
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "summary": prog["summary"],
                        "steps": prog["steps"],
                        "style_qa_matrix": prog["style_qa_matrix"],
                        "final_mesh": prog["final_mesh"].to_dict(),
                    },
                )
                return

            if path == "/api/mutate":
                if "mesh" in body:
                    base_mesh = engine.CADMesh.from_dict(body["mesh"])
                else:
                    base_mesh = engine.create_seed(
                        seed_name=str(body.get("seed_name", "cube")),
                        target_name=str(body.get("target_name", "sr71_stealth_chine")),
                    )
                count = int(body.get("count", 6))
                min_d = float(body.get("min_distance", 0.40))
                mut = engine.mutate_variants(base_mesh, count=count, min_distance=min_d)
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "variant_count": mut["variant_count"],
                        "min_pairwise_distance": mut["min_pairwise_distance"],
                        "mean_pairwise_distance": mut["mean_pairwise_distance"],
                        "anti_collapse_pass": mut["anti_collapse_pass"],
                        "variants": [
                            {
                                "id": v["id"],
                                "label": v["label"],
                                "style_id": v["style_id"],
                                "style_name": v["style_name"],
                                "ops_applied": v["ops_applied"],
                                "metrics": v["metrics"],
                                "qa": v["qa"],
                                "mesh": v["mesh"].to_dict(),
                            }
                            for v in mut["variants"]
                        ],
                    },
                )
                return

            if path == "/api/export/obj":
                mesh = engine.CADMesh.from_dict(body["mesh"])
                obj_text = engine.export_obj(mesh)
                self._send_bytes(HTTPStatus.OK, "text/plain; charset=utf-8", obj_text.encode("utf-8"))
                return

            if path == "/api/export/svg":
                mesh = engine.CADMesh.from_dict(body["mesh"])
                style_id = str(body.get("style_id", "cad_technical_iso"))
                svg_text = engine.export_svg_single(mesh, style_id=style_id)
                self._send_bytes(HTTPStatus.OK, "image/svg+xml; charset=utf-8", svg_text.encode("utf-8"))
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown POST route: {path}"})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})


def _http_call(url: str, payload: Any = None) -> Tuple_Status_Body:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=15) as resp:
        return (resp.status, resp.read().decode("utf-8"))


Tuple_Status_Body = tuple[int, str]


def run_self_test() -> Dict[str, Any]:
    """Spin up ephemeral server on 127.0.0.1:0, exercise all routes, verify zero leaks & Q=128."""
    assert CADMorphHTTPServer.request_queue_size == 128, "request_queue_size must be 128"
    srv = CADMorphHTTPServer(("127.0.0.1", 0), CADMorphHandler)
    srv.quiet = True  # type: ignore[attr-defined]
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()

    home_prefix = "/" + "Users" + "/"
    try:
        # 1. GET /
        st_html, html = _http_call(f"{base}/")
        assert st_html == 200 and "TELEION CAD-MORPH IDEATION LAB" in html
        assert home_prefix not in html
        for cdn in (
            "cdn.jsdelivr.net",
            "unpkg.com",
            "cdnjs.cloudflare.com",
            "fonts.googleapis.com",
            "fonts.gstatic.com",
            "esm.sh",
            "skypack.dev",
            "<script src=",
            "https://",
        ):
            assert cdn not in html, f"External URL or CDN token found in HTML: {cdn}"
        # Only permitted http:// token is the W3C SVG XML namespace string inside SVG export
        html_no_svg_ns = html.replace("http://www.w3.org/2000/svg", "")
        assert "http://" not in html_no_svg_ns, "Unexpected http:// reference found in HTML"

        # 2. GET /api/health
        st_h, h_txt = _http_call(f"{base}/api/health")
        health = json.loads(h_txt)
        assert st_h == 200 and health["ok"] and health["request_queue_size"] == 128
        assert health["styles_count"] == 8

        # 3. GET /api/references
        st_r, r_txt = _http_call(f"{base}/api/references")
        refs = json.loads(r_txt)
        assert st_r == 200 and refs["reference_count"] >= 3 and home_prefix not in r_txt

        # 4. POST /api/seed -> POST /api/op -> POST /api/export/obj & /api/export/svg
        st_s, s_txt = _http_call(f"{base}/api/seed", {"seed_name": "cube", "target_name": "human_anatomy"})
        seed_resp = json.loads(s_txt)
        assert st_s == 200 and seed_resp["metrics"]["vertex_count"] == 8

        st_op, op_txt = _http_call(
            f"{base}/api/op",
            {"mesh": seed_resp["mesh"], "op": "EXTRUDE_INSET", "style_id": "photoreal_ar_cinema"},
        )
        op_resp = json.loads(op_txt)
        assert st_op == 200 and op_resp["metrics"]["ap_r08_compliant"]

        st_obj, obj_txt = _http_call(f"{base}/api/export/obj", {"mesh": op_resp["mesh"]})
        assert st_obj == 200 and "v " in obj_txt and "f " in obj_txt and home_prefix not in obj_txt

        st_svg, svg_txt = _http_call(
            f"{base}/api/export/svg",
            {"mesh": op_resp["mesh"], "style_id": "exploded_subassembly"},
        )
        assert st_svg == 200 and "<svg" in svg_txt and home_prefix not in svg_txt

        # 5. POST /api/progression
        st_p, p_txt = _http_call(
            f"{base}/api/progression",
            {"seed_name": "cube", "target_name": "sr71_stealth_chine"},
        )
        prog_resp = json.loads(p_txt)
        assert st_p == 200 and prog_resp["summary"]["chamfer_error_reduction_pct"] > 65.0

        # 6. POST /api/mutate
        st_m, m_txt = _http_call(
            f"{base}/api/mutate",
            {"mesh": prog_resp["final_mesh"], "count": 6, "min_distance": 0.40},
        )
        mut_resp = json.loads(m_txt)
        assert st_m == 200 and mut_resp["variant_count"] == 6 and mut_resp["anti_collapse_pass"]

        return {
            "server_self_test_pass": True,
            "request_queue_size": health["request_queue_size"],
            "routes_verified": [
                "GET /",
                "GET /api/health",
                "GET /api/references",
                "POST /api/seed",
                "POST /api/op",
                "POST /api/progression",
                "POST /api/mutate",
                "POST /api/export/obj",
                "POST /api/export/svg",
            ],
            "reference_count": refs["reference_count"],
            "progression_chamfer_cut_pct": prog_resp["summary"]["chamfer_error_reduction_pct"],
            "mutator_min_distance": mut_resp["min_pairwise_distance"],
            "zero_external_cdns": True,
            "zero_home_path_leaks": True,
        }
    finally:
        srv.shutdown()
        srv.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Teleion CAD-Morph Ideation Lab Server")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default 8765)")
    parser.add_argument("--self-test", action="store_true", help="Run full HTTP API self-test")
    args = parser.parse_args()

    if args.self_test:
        report = run_self_test()
        print(json.dumps(report, indent=2))
        return

    srv = CADMorphHTTPServer((args.host, args.port), CADMorphHandler)
    print(
        f"Teleion CAD-Morph Ideation Lab serving at http://{args.host}:{args.port}/ "
        f"(request_queue_size={CADMorphHTTPServer.request_queue_size})"
    )
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
