#!/usr/bin/env python3
"""Zero-dependency stdio MCP server exposing SkiilsToIAs RAG, Catalog, Bootstrap, and Healthcheck."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agent_telemetry
import mcp_health
import project_brain
import rag_search

SERVER_INFO = {"name": "skiilstoias-mcp", "version": "1.1.0"}
PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "skills_rag_search",
        "description": "Search the local SkiilsToIAs SQLite FTS5/BM25 RAG index across skills, agents, MCPs, and brain docs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query text"},
                "top_k": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
                "doc_type": {"type": "string", "enum": ["skill", "agent", "mcp", "brain"]},
            },
            "required": ["query"],
        },
    },
    {
        "name": "skills_catalog_lookup",
        "description": "Filter and search items in docs/catalog/catalog.json by query, type, or category.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "default": ""},
                "item_type": {"type": "string", "enum": ["skill", "agent", "mcp"]},
                "category": {"type": "string"},
                "limit": {"type": "integer", "default": 15, "minimum": 1, "maximum": 50},
            },
        },
    },
    {
        "name": "skills_mcp_health",
        "description": "Run masked healthchecks across configured MCP servers in mcp_config.json.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "timeout": {"type": "number", "default": 3.0},
            },
        },
    },
    {
        "name": "skills_bootstrap_project",
        "description": "Scaffold a Padrao Ouro project structure (defaults to dry_run=true for safety).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "project_type": {"type": "string", "enum": ["web", "desktop", "lib"], "default": "web"},
                "out_dir": {"type": "string"},
                "dry_run": {"type": "boolean", "default": True},
            },
            "required": ["name", "out_dir"],
        },
    },
    {
        "name": "skills_graph_query",
        "description": "Query the local graphify-out/graph.json knowledge graph (nodes + 1-hop neighbors).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Substring or symbol to match in node labels, ids, or paths"},
                "max_nodes": {"type": "integer", "default": 20, "minimum": 1, "maximum": 50},
            },
            "required": ["query"],
        },
    },
    {
        "name": "skills_read_skill",
        "description": "Read the full Markdown content of a skill, custom agent, or doc inside SkiilsToIAs by relative path or name.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path (e.g. development/brainstorming/SKILL.md) or bare skill/agent name"},
                "max_chars": {"type": "integer", "default": 24000, "minimum": 500, "maximum": 100000},
            },
            "required": ["path"],
        },
    },
    {
        "name": "skills_project_brain_query",
        "description": "Query a project's local Project Brain FTS5 index (docs/brain/ and README.md).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query term"},
                "project": {"type": "string", "description": "Project path (defaults to SkiilsToIAs root)"},
                "limit": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
            },
            "required": ["query"],
        },
    },
    {
        "name": "skills_telemetry_report",
        "description": "Return aggregated usage counts by agent and status from .cache/agent_telemetry.jsonl.",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
]


def catalog_lookup(
    query: str = "",
    item_type: str | None = None,
    category: str | None = None,
    limit: int = 15,
    catalog_path: Path | None = None,
) -> dict[str, Any]:
    path = catalog_path or (REPO_ROOT / "docs" / "catalog" / "catalog.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    q = query.strip().lower()
    matches = []
    for item in data.get("items", []):
        if item_type and item.get("type") != item_type:
            continue
        if category and item.get("category") != category:
            continue
        if q and q not in item.get("name", "").lower() and q not in item.get("description", "").lower():
            continue
        matches.append(item)
        if len(matches) >= limit:
            break
    return {"counts": data.get("counts", {}), "matched": len(matches), "items": matches}


def graph_query(
    query: str,
    max_nodes: int = 20,
    graph_path: Path | None = None,
) -> dict[str, Any]:
    path = graph_path or (REPO_ROOT / "graphify-out" / "graph.json")
    if not path.is_file():
        raise FileNotFoundError(f"Graph not found at '{path}'. Run /graphify first.")

    data = json.loads(path.read_text(encoding="utf-8"))
    nodes = data.get("nodes", [])
    links = data.get("links", data.get("edges", []))
    q = query.strip().lower()
    if not q:
        return {"total_nodes": len(nodes), "matched_nodes": [], "edges": []}

    by_id = {n["id"]: n for n in nodes if "id" in n}
    seeds = [
        n for n in nodes
        if q in str(n.get("label", "")).lower()
        or q in str(n.get("id", "")).lower()
        or q in str(n.get("source_file", "")).lower()
    ][:max_nodes]
    seed_ids = {n["id"] for n in seeds}

    rel_edges = []
    neighbor_ids: set[str] = set()
    for link in links:
        src, tgt = link.get("source"), link.get("target")
        if src in seed_ids or tgt in seed_ids:
            rel_edges.append({"source": src, "target": tgt, "relation": link.get("relation", "")})
            if src in by_id:
                neighbor_ids.add(src)
            if tgt in by_id:
                neighbor_ids.add(tgt)
            if len(rel_edges) >= max_nodes * 2:
                break

    combined_ids = list(seed_ids) + [nid for nid in neighbor_ids if nid not in seed_ids]
    result_nodes = [
        {
            "id": by_id[nid].get("id"),
            "label": by_id[nid].get("label"),
            "source_file": by_id[nid].get("source_file", ""),
            "community": by_id[nid].get("community"),
        }
        for nid in combined_ids[:max_nodes]
        if nid in by_id
    ]
    return {
        "total_nodes": len(nodes),
        "seed_count": len(seeds),
        "nodes": result_nodes,
        "edges": rel_edges,
    }


def read_skill(path: str, max_chars: int = 24000) -> dict[str, Any]:
    raw = path.strip().replace("\\", "/")
    if not raw:
        raise ValueError("path is required")
    repo_root = REPO_ROOT.resolve()
    candidate = (repo_root / raw).resolve()
    if not candidate.is_relative_to(repo_root):
        raise ValueError("Access denied: path escapes repository root")
    if not candidate.is_file() and "/" not in raw:
        agent_cand = (repo_root / "custom-agents" / f"{raw}.md").resolve()
        if agent_cand.is_file():
            candidate = agent_cand
        else:
            matches = sorted(repo_root.glob(f"*/{raw}/SKILL.md"))
            if matches:
                candidate = matches[0].resolve()
    if not candidate.is_file() or candidate.suffix.lower() != ".md":
        raise FileNotFoundError(f"Markdown skill/agent not found: {path}")
    text = candidate.read_text(encoding="utf-8", errors="replace")
    truncated = len(text) > max_chars
    return {
        "path": str(candidate.relative_to(repo_root)).replace("\\", "/"),
        "truncated": truncated,
        "content": text[:max_chars],
    }


def execute_tool(name: str, args: dict[str, Any]) -> Any:
    if name == "skills_rag_search":
        db = REPO_ROOT / ".cache" / "rag_index.db"
        return rag_search.search_index(
            db,
            str(args["query"]),
            top_k=max(1, min(20, int(args.get("top_k", 5)))),
            doc_type=args.get("doc_type"),
        )
    if name == "skills_catalog_lookup":
        return catalog_lookup(
            query=str(args.get("query", "")),
            item_type=args.get("item_type"),
            category=args.get("category"),
            limit=max(1, min(50, int(args.get("limit", 15)))),
        )
    if name == "skills_mcp_health":
        timeout = float(args.get("timeout", 3.0))
        cfg_path = mcp_health.DEFAULT_CONFIG_PATH
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        servers = raw.get("mcpServers", {})
        results = [mcp_health.check_server(k, v, timeout) for k, v in servers.items()]
        return [
            {"name": r.name, "type": r.transport, "status": r.status, "latency_ms": r.latency_ms, "detail": r.detail}
            for r in results
        ]
    if name == "skills_bootstrap_project":
        cmd = [
            sys.executable,
            str(SCRIPTS_DIR / "bootstrap_project.py"),
            "--name",
            str(args["name"]),
            "--type",
            str(args.get("project_type", "web")),
            "--out",
            str(args["out_dir"]),
        ]
        if args.get("dry_run", True):
            cmd.append("--dry-run")
        proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, check=True)
        return {"returncode": proc.returncode, "output": proc.stdout.strip()}
    if name == "skills_graph_query":
        return graph_query(
            query=str(args["query"]),
            max_nodes=max(1, min(50, int(args.get("max_nodes", 20)))),
        )
    if name == "skills_read_skill":
        return read_skill(
            path=str(args["path"]),
            max_chars=max(500, min(100000, int(args.get("max_chars", 24000)))),
        )
    if name == "skills_project_brain_query":
        proj_arg = args.get("project")
        proj_path = Path(str(proj_arg)).resolve() if proj_arg else REPO_ROOT.resolve()
        limit = max(1, min(20, int(args.get("limit", 5))))
        return project_brain.query_brain(proj_path, str(args["query"]), limit=limit)
    if name == "skills_telemetry_report":
        return agent_telemetry.summarize_telemetry()
    raise KeyError(f"Unknown tool: {name}")


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "notifications/initialized" or req_id is None:
        return None

    try:
        if method == "initialize":
            result: Any = {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            }
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            tool_name = params.get("name", "")
            tool_args = params.get("arguments") or {}
            payload = execute_tool(tool_name, tool_args)
            result = {
                "content": [{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=False)}],
                "isError": False,
            }
        elif method == "ping":
            result = {}
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
        return {"jsonrpc": "2.0", "id": req_id, "result": result}
    except Exception as exc:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True},
        }


def main() -> int:
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except json.JSONDecodeError as exc:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
