#!/usr/bin/env python3
"""Zero-dependency local dashboard for SkiilsToIAs token budgets, runs, and agent telemetry."""

from __future__ import annotations

import argparse
import html
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agent_telemetry

CATALOG_PATH = REPO_ROOT / "docs" / "catalog" / "catalog.json"


def build_dashboard_data(
    catalog_path: Path = CATALOG_PATH,
    db_path: Path = agent_telemetry.DEFAULT_DB,
    log_path: Path = agent_telemetry.DEFAULT_LOG,
) -> dict[str, Any]:
    catalog: dict[str, Any] = {"counts": {}, "categories": [], "items": []}
    if catalog_path.is_file():
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    items = catalog.get("items", [])
    top_heavy = sorted(items, key=lambda x: int(x.get("estimated_tokens", 0)), reverse=True)[:15]
    runs = agent_telemetry.query_runs(db_path)
    telemetry = agent_telemetry.summarize_telemetry(log_path)
    return {
        "counts": catalog.get("counts", {}),
        "categories": catalog.get("categories", []),
        "tokens_is_estimate": True,
        "top_heavy_items": [
            {
                "name": it.get("name"),
                "type": it.get("type"),
                "category": it.get("category"),
                "path": it.get("path"),
                "estimated_tokens": int(it.get("estimated_tokens", 0)),
            }
            for it in top_heavy
        ],
        "runs": runs,
        "telemetry": telemetry,
    }


def render_html(data: dict[str, Any]) -> str:
    counts = data.get("counts", {})
    runs = data.get("runs", {})
    heavy_rows = "\n".join(
        f"<tr><td>{html.escape(str(i['name']))}</td><td>{html.escape(str(i['type']))}</td>"
        f"<td>{html.escape(str(i['category']))}</td><td>~{i['estimated_tokens']:,} tok</td></tr>"
        for i in data.get("top_heavy_items", [])
    )
    event_rows = "\n".join(
        f"<tr><td>{html.escape(str(e['timestamp']))}</td><td>{html.escape(str(e['agent']))}</td>"
        f"<td>{html.escape(str(e['action']))}</td><td>{html.escape(str(e['status']))}</td>"
        f"<td>~{int(e.get('tokens_estimated', 0)):,}</td></tr>"
        for e in runs.get("recent_events", [])[:20]
    ) or '<tr><td colspan="5">Nenhum evento registrado ainda em .cache/runs.db</td></tr>'
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>SkiilsToIAs — Local Token & Agent Dashboard</title>
<style>
  body {{ font-family: system-ui, sans-serif; background: #0d1117; color: #e6edf3; margin: 0; padding: 24px; }}
  h1, h2 {{ margin: 0 0 12px; }}
  .badge {{ display:inline-block; background:#1f6feb33; color:#79c0ff; padding:2px 8px; border-radius:999px; font-size:12px; }}
  .grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(180px,1fr)); gap:12px; margin:20px 0; }}
  .card {{ background:#161b22; border:1px solid #30363d; border-radius:10px; padding:16px; }}
  .num {{ font-size:28px; font-weight:700; margin-top:4px; }}
  table {{ width:100%; border-collapse:collapse; background:#161b22; border:1px solid #30363d; margin-top:8px; }}
  th, td {{ padding:8px 12px; border-bottom:1px solid #30363d; text-align:left; font-size:13px; }}
  th {{ color:#8b949e; }}
  section {{ margin-top:28px; }}
</style>
</head>
<body>
  <h1>SkiilsToIAs — Local Dashboard <span class="badge">tokens = estimativa</span></h1>
  <div class="grid">
    <div class="card"><div>Skills</div><div class="num">{counts.get('skills', 0)}</div></div>
    <div class="card"><div>Agentes</div><div class="num">{counts.get('agents', 0)}</div></div>
    <div class="card"><div>MCPs</div><div class="num">{counts.get('mcps', 0)}</div></div>
    <div class="card"><div>Catálogo (est.)</div><div class="num">~{counts.get('estimated_tokens_total', 0):,}</div></div>
    <div class="card"><div>Eventos (SQLite)</div><div class="num">{runs.get('total_events', 0)}</div></div>
    <div class="card"><div>Handoffs v2</div><div class="num">{runs.get('total_handoffs', 0)}</div></div>
  </div>
  <section>
    <h2>Top 15 itens mais pesados (estimativa de tokens)</h2>
    <table><thead><tr><th>Nome</th><th>Tipo</th><th>Categoria</th><th>Tokens (est.)</th></tr></thead><tbody>{heavy_rows}</tbody></table>
  </section>
  <section>
    <h2>Eventos recentes (.cache/runs.db)</h2>
    <table><thead><tr><th>Timestamp</th><th>Agente</th><th>Ação</th><th>Status</th><th>Tokens (est.)</th></tr></thead><tbody>{event_rows}</tbody></table>
  </section>
</body>
</html>
"""


def serve(host: str, port: int) -> None:
    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, payload: Any) -> None:
            raw = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            data = build_dashboard_data()
            if self.path.startswith("/api/summary"):
                self._send_json({"counts": data["counts"], "telemetry": data["telemetry"], "tokens_is_estimate": True})
            elif self.path.startswith("/api/runs"):
                self._send_json(data["runs"])
            elif self.path.startswith("/api/catalog"):
                self._send_json({"categories": data["categories"], "top_heavy_items": data["top_heavy_items"]})
            else:
                raw = render_html(data).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"SkiilsToIAs dashboard running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Local zero-dependency dashboard for SkiilsToIAs.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--export-html", type=Path, default=None, help="Export standalone HTML snapshot")
    parser.add_argument("--check", action="store_true", help="Build payload & HTML in memory and print summary JSON")
    args = parser.parse_args()

    data = build_dashboard_data()
    if args.check:
        html_out = render_html(data)
        print(
            json.dumps(
                {
                    "ok": True,
                    "html_bytes": len(html_out),
                    "counts": data["counts"],
                    "events": data["runs"]["total_events"],
                    "handoffs": data["runs"]["total_handoffs"],
                },
                ensure_ascii=False,
            )
        )
        return 0
    if args.export_html:
        args.export_html.parent.mkdir(parents=True, exist_ok=True)
        args.export_html.write_text(render_html(data), encoding="utf-8")
        print(f"Exported dashboard HTML to {args.export_html}")
        return 0
    serve(args.host, args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
