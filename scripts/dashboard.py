#!/usr/bin/env python3
"""Local dashboard API, SSE stream, and SPA server for SkiilsToIAs Telemetry."""

from __future__ import annotations

import argparse
import html
import json
import mimetypes
import os
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agent_telemetry

CATALOG_PATH = REPO_ROOT / "docs" / "catalog" / "catalog.json"
SETTINGS_PATH = REPO_ROOT / ".cache" / "dashboard_settings.json"
DIST_DIR = REPO_ROOT / "apps" / "telemetry-dashboard" / "dist"

ORCHESTRATOR_AGENTS = {
    "global-master-agent",
    "skills-orchestrator",
    "mcps-orchestrator",
    "planning-master-agent",
}

DEFAULT_SETTINGS: dict[str, Any] = {
    "daily_budget_usd": 5.0,
    "context_warning_tokens": 8000,
    "session_warning_tokens": 100000,
    "pricing_per_1m": {
        "gemini-2.5-pro": {"input": 1.25, "output": 10.00},
        "gemini-2.5-flash": {"input": 0.15, "output": 0.60},
        "claude-sonnet-4": {"input": 3.00, "output": 15.00},
        "claude-opus-4": {"input": 15.00, "output": 75.00},
        "gpt-4.1": {"input": 2.00, "output": 8.00},
        "default-estimated": {"input": 1.25, "output": 5.00},
    },
}


def load_settings(settings_path: Path = SETTINGS_PATH) -> dict[str, Any]:
    merged: dict[str, Any] = {
        "daily_budget_usd": DEFAULT_SETTINGS["daily_budget_usd"],
        "context_warning_tokens": DEFAULT_SETTINGS["context_warning_tokens"],
        "session_warning_tokens": DEFAULT_SETTINGS["session_warning_tokens"],
        "pricing_per_1m": {k: dict(v) for k, v in DEFAULT_SETTINGS["pricing_per_1m"].items()},
    }
    if settings_path.is_file():
        try:
            raw = json.loads(settings_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key in ("daily_budget_usd", "context_warning_tokens", "session_warning_tokens"):
                    if key in raw:
                        merged[key] = float(raw[key]) if key == "daily_budget_usd" else int(raw[key])
                if isinstance(raw.get("pricing_per_1m"), dict):
                    for m_name, prices in raw["pricing_per_1m"].items():
                        if isinstance(prices, dict) and "input" in prices and "output" in prices:
                            merged["pricing_per_1m"][str(m_name)] = {
                                "input": max(0.0, float(prices["input"])),
                                "output": max(0.0, float(prices["output"])),
                            }
        except Exception:
            pass
    return merged


def save_settings(payload: dict[str, Any], settings_path: Path = SETTINGS_PATH) -> dict[str, Any]:
    current = load_settings(settings_path)
    if "daily_budget_usd" in payload:
        current["daily_budget_usd"] = max(0.01, float(payload["daily_budget_usd"]))
    if "context_warning_tokens" in payload:
        current["context_warning_tokens"] = max(100, int(payload["context_warning_tokens"]))
    if "session_warning_tokens" in payload:
        current["session_warning_tokens"] = max(1000, int(payload["session_warning_tokens"]))
    if isinstance(payload.get("pricing_per_1m"), dict):
        for m_name, prices in payload["pricing_per_1m"].items():
            if isinstance(prices, dict) and "input" in prices and "output" in prices:
                current["pricing_per_1m"][str(m_name).strip()] = {
                    "input": max(0.0, float(prices["input"])),
                    "output": max(0.0, float(prices["output"])),
                }
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")
    return current


def _parse_iso(ts: str) -> datetime | None:
    if not ts:
        return None
    try:
        cleaned = ts.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _estimate_cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
    tokens_estimated: int,
    cost_usd: float,
    pricing: dict[str, dict[str, float]],
) -> float:
    if cost_usd and cost_usd > 0:
        return float(cost_usd)
    key = model if model in pricing else "default-estimated"
    rate = pricing.get(key, {"input": 1.25, "output": 5.0})
    if input_tokens > 0 or output_tokens > 0:
        return (input_tokens * rate["input"] + output_tokens * rate["output"]) / 1_000_000.0
    if tokens_estimated > 0:
        blended = (rate["input"] * 0.7) + (rate["output"] * 0.3)
        return (tokens_estimated * blended) / 1_000_000.0
    return 0.0


def scan_local_sessions(
    antigravity_root: Path | None = None,
    claude_root: Path | None = None,
) -> dict[str, Any]:
    """Metadata-only scanner: reads ONLY file sizes (st_size) and mtimes (st_mtime). Never reads content."""
    now = datetime.now(timezone.utc)
    today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    d7 = now - timedelta(days=7)
    d30 = now - timedelta(days=30)

    ag_dir = antigravity_root or (Path.home() / ".gemini" / "antigravity" / "brain")
    cl_dir = claude_root or (Path.home() / ".claude" / "projects")

    ag_info: dict[str, Any] = {
        "source": "~/.gemini/antigravity/brain",
        "available": ag_dir.is_dir(),
        "privacy": "metadata_only",
        "sessions_count": 0,
        "estimated_tokens_total": 0,
        "today_estimated_tokens": 0,
        "d7_estimated_tokens": 0,
        "d30_estimated_tokens": 0,
        "top_sessions": [],
        "reason": "" if ag_dir.is_dir() else "Diretório não encontrado localmente",
    }
    sessions: list[dict[str, Any]] = []
    if ag_dir.is_dir():
        try:
            for entry in ag_dir.iterdir():
                if not entry.is_dir():
                    continue
                transcript = entry / ".system_generated" / "logs" / "transcript.jsonl"
                if not transcript.is_file():
                    continue
                st = os.stat(transcript)
                est_tokens = st.st_size // 4
                mtime_dt = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc)
                ag_info["sessions_count"] += 1
                ag_info["estimated_tokens_total"] += est_tokens
                if mtime_dt >= today_start:
                    ag_info["today_estimated_tokens"] += est_tokens
                if mtime_dt >= d7:
                    ag_info["d7_estimated_tokens"] += est_tokens
                if mtime_dt >= d30:
                    ag_info["d30_estimated_tokens"] += est_tokens
                short_id = entry.name[:8] + "..." if len(entry.name) > 8 else entry.name
                sessions.append(
                    {
                        "id": short_id,
                        "source": "antigravity",
                        "size_kb": round(st.st_size / 1024.0, 1),
                        "estimated_tokens": est_tokens,
                        "tokens_is_estimate": True,
                        "last_modified": mtime_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    }
                )
        except Exception as exc:
            ag_info["reason"] = f"Erro parcial ao ler metadados: {exc}"
    sessions.sort(key=lambda s: s["estimated_tokens"], reverse=True)
    ag_info["top_sessions"] = sessions[:10]

    cl_info: dict[str, Any] = {
        "source": "~/.claude/projects",
        "available": cl_dir.is_dir(),
        "privacy": "metadata_only",
        "sessions_count": 0,
        "estimated_tokens_total": 0,
        "today_estimated_tokens": 0,
        "d7_estimated_tokens": 0,
        "d30_estimated_tokens": 0,
        "top_sessions": [],
        "reason": "" if cl_dir.is_dir() else "Diretório não encontrado localmente (fallback ativo)",
    }
    if cl_dir.is_dir():
        cl_sessions: list[dict[str, Any]] = []
        try:
            for p in cl_dir.rglob("*.jsonl"):
                st = os.stat(p)
                est_tokens = st.st_size // 4
                mtime_dt = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc)
                cl_info["sessions_count"] += 1
                cl_info["estimated_tokens_total"] += est_tokens
                if mtime_dt >= today_start:
                    cl_info["today_estimated_tokens"] += est_tokens
                if mtime_dt >= d7:
                    cl_info["d7_estimated_tokens"] += est_tokens
                if mtime_dt >= d30:
                    cl_info["d30_estimated_tokens"] += est_tokens
                short_id = p.stem[:8] + "..." if len(p.stem) > 8 else p.stem
                cl_sessions.append(
                    {
                        "id": short_id,
                        "source": "claude",
                        "size_kb": round(st.st_size / 1024.0, 1),
                        "estimated_tokens": est_tokens,
                        "tokens_is_estimate": True,
                        "last_modified": mtime_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    }
                )
        except Exception as exc:
            cl_info["reason"] = f"Erro parcial ao ler metadados: {exc}"
        cl_sessions.sort(key=lambda s: s["estimated_tokens"], reverse=True)
        cl_info["top_sessions"] = cl_sessions[:10]

    return {
        "antigravity": ag_info,
        "claude": cl_info,
        "combined": {
            "sessions_count": ag_info["sessions_count"] + cl_info["sessions_count"],
            "estimated_tokens_total": ag_info["estimated_tokens_total"] + cl_info["estimated_tokens_total"],
            "today_estimated_tokens": ag_info["today_estimated_tokens"] + cl_info["today_estimated_tokens"],
            "d7_estimated_tokens": ag_info["d7_estimated_tokens"] + cl_info["d7_estimated_tokens"],
            "d30_estimated_tokens": ag_info["d30_estimated_tokens"] + cl_info["d30_estimated_tokens"],
            "top_sessions": sorted(
                ag_info["top_sessions"] + cl_info["top_sessions"],
                key=lambda s: s["estimated_tokens"],
                reverse=True,
            )[:10],
        },
    }


def _load_jsonl_events(log_path: Path, limit: int = 200) -> list[dict[str, Any]]:
    if not log_path.is_file():
        return []
    items: list[dict[str, Any]] = []
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                items.append(
                    {
                        "timestamp": obj.get("timestamp", ""),
                        "run_id": obj.get("run_id", ""),
                        "agent": obj.get("agent", "unknown"),
                        "action": obj.get("action", ""),
                        "status": obj.get("status", "ok"),
                        "duration_ms": float(obj.get("duration_ms", 0.0) or 0.0),
                        "tokens_estimated": int(obj.get("tokens_estimated", 0) or 0),
                        "tokens_is_estimate": bool(obj.get("tokens_is_estimate", True)),
                        "model": str(obj.get("model", "") or ""),
                        "input_tokens": int(obj.get("input_tokens", 0) or 0),
                        "output_tokens": int(obj.get("output_tokens", 0) or 0),
                        "cost_usd": float(obj.get("cost_usd", 0.0) or 0.0),
                    }
                )
        except Exception:
            continue
    return list(reversed(items[-limit:]))


def _build_demo_events_and_handoffs(catalog_agents: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Deterministic in-memory demo dataset (never persisted to runs.db)."""
    now = datetime.now(timezone.utc)
    def ts(hours_ago: float) -> str:
        return (now - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")

    events: list[dict[str, Any]] = [
        {"timestamp": ts(0.2), "run_id": "demo-run-042", "agent": "global-master-agent", "action": "orchestrate", "status": "ok", "duration_ms": 1420, "tokens_estimated": 0, "tokens_is_estimate": False, "model": "gemini-2.5-pro", "input_tokens": 18400, "output_tokens": 3100, "cost_usd": 0.054},
        {"timestamp": ts(0.4), "run_id": "demo-run-042", "agent": "skills-orchestrator", "action": "route_skills", "status": "ok", "duration_ms": 640, "tokens_estimated": 0, "tokens_is_estimate": False, "model": "gemini-2.5-flash", "input_tokens": 9200, "output_tokens": 1400, "cost_usd": 0.0022},
        {"timestamp": ts(0.8), "run_id": "demo-run-042", "agent": "design-engineer-agent", "action": "build_ui", "status": "ok", "duration_ms": 4890, "tokens_estimated": 0, "tokens_is_estimate": False, "model": "claude-sonnet-4", "input_tokens": 32500, "output_tokens": 8900, "cost_usd": 0.231},
        {"timestamp": ts(1.1), "run_id": "demo-run-042", "agent": "qa-testing-agent", "action": "run_e2e", "status": "rework", "duration_ms": 6120, "tokens_estimated": 14800, "tokens_is_estimate": True, "model": "gemini-2.5-pro", "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0},
        {"timestamp": ts(2.5), "run_id": "demo-run-041", "agent": "planning-master-agent", "action": "write_plan", "status": "ok", "duration_ms": 2310, "tokens_estimated": 0, "tokens_is_estimate": False, "model": "claude-opus-4", "input_tokens": 22000, "output_tokens": 5400, "cost_usd": 0.735},
        {"timestamp": ts(3.2), "run_id": "demo-run-041", "agent": "security-auditor-agent", "action": "audit_secrets", "status": "ok", "duration_ms": 1850, "tokens_estimated": 9600, "tokens_is_estimate": True, "model": "gemini-2.5-pro", "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0},
        {"timestamp": ts(4.0), "run_id": "demo-run-041", "agent": "git-master-agent", "action": "commit_gate", "status": "ok", "duration_ms": 980, "tokens_estimated": 4100, "tokens_is_estimate": True, "model": "gemini-2.5-flash", "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0},
        {"timestamp": ts(28), "run_id": "demo-run-038", "agent": "ai-engineer-agent", "action": "tune_rag", "status": "ok", "duration_ms": 5340, "tokens_estimated": 0, "tokens_is_estimate": False, "model": "gpt-4.1", "input_tokens": 41000, "output_tokens": 7600, "cost_usd": 0.1428},
        {"timestamp": ts(31), "run_id": "demo-run-038", "agent": "rag-architect-agent", "action": "fts5_index", "status": "ok", "duration_ms": 3120, "tokens_estimated": 12400, "tokens_is_estimate": True, "model": "gemini-2.5-pro", "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0},
        {"timestamp": ts(52), "run_id": "demo-run-035", "agent": "appsec-pentest-agent", "action": "scan_headers", "status": "ok", "duration_ms": 2740, "tokens_estimated": 0, "tokens_is_estimate": False, "model": "claude-sonnet-4", "input_tokens": 27000, "output_tokens": 4800, "cost_usd": 0.153},
        {"timestamp": ts(74), "run_id": "demo-run-031", "agent": "database-architect-agent", "action": "migrate_sqlite", "status": "ok", "duration_ms": 1950, "tokens_estimated": 8300, "tokens_is_estimate": True, "model": "gemini-2.5-flash", "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0},
        {"timestamp": ts(120), "run_id": "demo-run-028", "agent": "mcps-orchestrator", "action": "health_check", "status": "ok", "duration_ms": 810, "tokens_estimated": 6200, "tokens_is_estimate": True, "model": "gemini-2.5-flash", "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0},
        {"timestamp": ts(210), "run_id": "demo-run-022", "agent": "devops-cloud-agent", "action": "build_check", "status": "ok", "duration_ms": 3400, "tokens_estimated": 0, "tokens_is_estimate": False, "model": "gpt-4.1", "input_tokens": 19000, "output_tokens": 3500, "cost_usd": 0.066},
        {"timestamp": ts(340), "run_id": "demo-run-017", "agent": "data-analytics-agent", "action": "kpi_rollup", "status": "ok", "duration_ms": 2120, "tokens_estimated": 11200, "tokens_is_estimate": True, "model": "gemini-2.5-pro", "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0},
        {"timestamp": ts(420), "run_id": "demo-run-011", "agent": "memory-architect-agent", "action": "brain_sync", "status": "ok", "duration_ms": 1190, "tokens_estimated": 5400, "tokens_is_estimate": True, "model": "gemini-2.5-flash", "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0},
    ]

    handoffs: list[dict[str, Any]] = [
        {
            "timestamp": ts(0.6),
            "run_id": "demo-run-042",
            "task_id": "task-ui-01",
            "from_agent": "global-master-agent",
            "to_agent": "design-engineer-agent",
            "parent_agent": "global-master-agent",
            "role": "Frontend Specialist",
            "goal": "Implementar Overview + Badges REAL vs EST ~4c/t com paleta Brandkit",
            "status": "done",
            "iteration": 1,
            "verdict": "approved",
            "tokens_estimated": 0,
            "tokens_is_estimate": False,
            "model": "claude-sonnet-4",
            "input_tokens": 24000,
            "output_tokens": 6200,
            "cost_usd": 0.165,
            "next_action": "Encaminhar para qa-testing-agent validar responsividade",
            "files_changed": ["src/components/OverviewTab.tsx", "src/components/TokenBadge.tsx"],
            "checks_run": ["npm.cmd run build"],
            "blockers": [],
            "findings": ["Contraste >= 4.5:1 confirmado nos badges Emerald/Amber/Rose"],
        },
        {
            "timestamp": ts(0.35),
            "run_id": "demo-run-042",
            "task_id": "task-qa-02",
            "from_agent": "design-engineer-agent",
            "to_agent": "qa-testing-agent",
            "parent_agent": "global-master-agent",
            "role": "QA E2E Reviewer",
            "goal": "Validar gráfico Orchestrator vs Subagents e filtro de handoffs v2",
            "status": "blocked",
            "iteration": 3,
            "verdict": "rework",
            "tokens_estimated": 18200,
            "tokens_is_estimate": True,
            "model": "gemini-2.5-pro",
            "input_tokens": 0,
            "output_tokens": 0,
            "cost_usd": 0.0,
            "next_action": "Escalar ao planejamento humano: limite de 3 iterações atingido",
            "files_changed": ["src/components/RunsTab.tsx"],
            "checks_run": ["browser_qa", "unittest"],
            "blockers": ["Overflow horizontal em viewport 1024px na tabela de 22 agentes"],
            "findings": ["Rework #3: adicionar overflow-x-auto e compactar colunas secundárias"],
        },
        {
            "timestamp": ts(2.1),
            "run_id": "demo-run-041",
            "task_id": "task-sec-01",
            "from_agent": "planning-master-agent",
            "to_agent": "security-auditor-agent",
            "parent_agent": "global-master-agent",
            "role": "Security Auditor",
            "goal": "Garantir leitura metadata-only em ~/.gemini/antigravity/brain",
            "status": "done",
            "iteration": 1,
            "verdict": "approved",
            "tokens_estimated": 8400,
            "tokens_is_estimate": True,
            "model": "gemini-2.5-pro",
            "input_tokens": 0,
            "output_tokens": 0,
            "cost_usd": 0.0,
            "next_action": "Liberar para portão git-master-agent",
            "files_changed": ["scripts/dashboard.py"],
            "checks_run": ["audit_repo.py"],
            "blockers": [],
            "findings": ["Confirmado: apenas os.stat().st_size e st_mtime são acessados"],
        },
        {
            "timestamp": ts(29),
            "run_id": "demo-run-038",
            "task_id": "task-rag-03",
            "from_agent": "ai-engineer-agent",
            "to_agent": "rag-architect-agent",
            "parent_agent": "skills-orchestrator",
            "role": "RAG Specialist",
            "goal": "Reduzir peso do catálogo de skills acima de 8.000 tokens estimados",
            "status": "needs_review",
            "iteration": 2,
            "verdict": "rework",
            "tokens_estimated": 0,
            "tokens_is_estimate": False,
            "model": "gpt-4.1",
            "input_tokens": 16500,
            "output_tokens": 3900,
            "cost_usd": 0.0642,
            "next_action": "Revisar top 5 skills mais pesadas (graphify, aws-observability)",
            "files_changed": ["docs/catalog/catalog.json"],
            "checks_run": ["eval_rag.py"],
            "blockers": [],
            "findings": ["graphify tem ~13,305 tok estimados; considerar lazy-loading de seções"],
        },
        {
            "timestamp": ts(50),
            "run_id": "demo-run-035",
            "task_id": "task-sec-02",
            "from_agent": "appsec-pentest-agent",
            "to_agent": "devops-cloud-agent",
            "parent_agent": "global-master-agent",
            "role": "Release Gate",
            "goal": "Validar cabeçalhos CORS locais sem expor fora de 127.0.0.1",
            "status": "done",
            "iteration": 2,
            "verdict": "rejected",
            "tokens_estimated": 5200,
            "tokens_is_estimate": True,
            "model": "gemini-2.5-flash",
            "input_tokens": 0,
            "output_tokens": 0,
            "cost_usd": 0.0,
            "next_action": "Manter bind padrão estrito em 127.0.0.1",
            "files_changed": ["scripts/dashboard.py"],
            "checks_run": ["mcp_health.py"],
            "blockers": ["Não fazer bind em 0.0.0.0 por padrão"],
            "findings": ["Rejeitada tentativa de expor LAN sem autenticação"],
        },
    ]

    _ = catalog_agents
    return events, handoffs


def build_dashboard_data(
    catalog_path: Path = CATALOG_PATH,
    db_path: Path = agent_telemetry.DEFAULT_DB,
    log_path: Path = agent_telemetry.DEFAULT_LOG,
) -> dict[str, Any]:
    """Backward-compatible lightweight dashboard payload used by legacy HTML, --check, and tests."""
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


def build_full_telemetry_payload(
    mode: str = "live",
    catalog_path: Path = CATALOG_PATH,
    db_path: Path = agent_telemetry.DEFAULT_DB,
    log_path: Path = agent_telemetry.DEFAULT_LOG,
    settings_path: Path = SETTINGS_PATH,
    antigravity_root: Path | None = None,
    claude_root: Path | None = None,
) -> dict[str, Any]:
    """Build complete analytics payload for SkiilsToIAs Telemetry UI."""
    settings = load_settings(settings_path)
    pricing = settings["pricing_per_1m"]

    catalog: dict[str, Any] = {"counts": {}, "categories": [], "items": []}
    if catalog_path.is_file():
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    catalog_items: list[dict[str, Any]] = catalog.get("items", [])
    catalog_agents_map: dict[str, int] = {}
    for it in catalog_items:
        if it.get("type") == "agent":
            catalog_agents_map[str(it.get("name", ""))] = int(it.get("estimated_tokens", 0))

    session_logs = scan_local_sessions(antigravity_root=antigravity_root, claude_root=claude_root)
    is_demo = mode == "demo"

    used_jsonl_fallback = False
    if is_demo:
        events, handoffs = _build_demo_events_and_handoffs(list(catalog_agents_map.keys()))
    else:
        runs = agent_telemetry.query_runs(db_path, limit=200)
        events = list(runs.get("recent_events", []))
        handoffs = list(runs.get("recent_handoffs", []))
        if not events and log_path.is_file():
            jsonl_events = _load_jsonl_events(log_path, limit=200)
            if jsonl_events:
                events = jsonl_events
                used_jsonl_fallback = True

    now = datetime.now(timezone.utc)
    today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    cutoffs = {
        "today": today_start,
        "7d": now - timedelta(days=7),
        "30d": now - timedelta(days=30),
        "all": None,
    }

    def _tok_split(row: dict[str, Any]) -> tuple[int, int, float, bool]:
        is_est = bool(row.get("tokens_is_estimate", True))
        inp = int(row.get("input_tokens", 0) or 0)
        out = int(row.get("output_tokens", 0) or 0)
        est = int(row.get("tokens_estimated", 0) or 0)
        if not is_est and (inp > 0 or out > 0):
            real_tok = inp + out
            est_tok = 0
        elif not is_est and est > 0:
            real_tok = est
            est_tok = 0
        else:
            real_tok = 0
            est_tok = est if est > 0 else (inp + out)
        cost = _estimate_cost_usd(
            str(row.get("model", "") or ""),
            inp,
            out,
            est_tok if real_tok == 0 else 0,
            float(row.get("cost_usd", 0.0) or 0.0),
            pricing,
        )
        return real_tok, est_tok, cost, (real_tok > 0 and est_tok == 0)

    periods: dict[str, dict[str, Any]] = {}
    session_period_map = {
        "today": session_logs["combined"]["today_estimated_tokens"],
        "7d": session_logs["combined"]["d7_estimated_tokens"],
        "30d": session_logs["combined"]["d30_estimated_tokens"],
        "all": session_logs["combined"]["estimated_tokens_total"],
    }
    for p_key, cutoff in cutoffs.items():
        r_sum = 0
        e_sum = 0
        c_sum = 0.0
        ev_cnt = 0
        ho_cnt = 0
        for ev in events:
            dt = _parse_iso(ev.get("timestamp", ""))
            if cutoff is not None and (dt is None or dt < cutoff):
                continue
            rt, et, cost, _ = _tok_split(ev)
            r_sum += rt
            e_sum += et
            c_sum += cost
            ev_cnt += 1
        for ho in handoffs:
            dt = _parse_iso(ho.get("timestamp", ""))
            if cutoff is not None and (dt is None or dt < cutoff):
                continue
            rt, et, cost, _ = _tok_split(ho)
            r_sum += rt
            e_sum += et
            c_sum += cost
            ho_cnt += 1
        periods[p_key] = {
            "real_tokens": r_sum,
            "estimated_tokens": e_sum,
            "total_tokens": r_sum + e_sum,
            "cost_usd": round(c_sum, 4),
            "events_count": ev_cnt,
            "handoffs_count": ho_cnt,
            "session_estimated_tokens": int(session_period_map[p_key]),
        }

    # Cost by model
    model_agg: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"model": "", "real_tokens": 0, "estimated_tokens": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "count": 0}
    )
    for row in events + handoffs:
        m_name = str(row.get("model", "") or "").strip() or "default-estimated"
        rt, et, cost, _ = _tok_split(row)
        entry = model_agg[m_name]
        entry["model"] = m_name
        entry["real_tokens"] += rt
        entry["estimated_tokens"] += et
        entry["input_tokens"] += int(row.get("input_tokens", 0) or 0)
        entry["output_tokens"] += int(row.get("output_tokens", 0) or 0)
        entry["cost_usd"] += cost
        entry["count"] += 1

    cost_by_model = sorted(
        [
            {
                **v,
                "cost_usd": round(v["cost_usd"], 4),
                "is_estimate": v["real_tokens"] == 0,
            }
            for v in model_agg.values()
        ],
        key=lambda x: x["cost_usd"],
        reverse=True,
    )

    # Agents ranking (always include all 22 catalog agents)
    agent_names = set(catalog_agents_map.keys())
    agent_stats: dict[str, dict[str, Any]] = {}
    for name in agent_names:
        agent_stats[name] = {
            "name": name,
            "role_type": "orchestrator" if name in ORCHESTRATOR_AGENTS else "subagent",
            "catalog_tokens_est": catalog_agents_map.get(name, 0),
            "runs_count": 0,
            "real_tokens": 0,
            "estimated_tokens": 0,
            "cost_usd": 0.0,
            "rework_count": 0,
            "max_iteration": 0,
            "duration_sum_ms": 0.0,
        }

    def _ensure_agent(name: str) -> dict[str, Any]:
        if name not in agent_stats:
            agent_stats[name] = {
                "name": name,
                "role_type": "orchestrator" if name in ORCHESTRATOR_AGENTS else "subagent",
                "catalog_tokens_est": catalog_agents_map.get(name, 0),
                "runs_count": 0,
                "real_tokens": 0,
                "estimated_tokens": 0,
                "cost_usd": 0.0,
                "rework_count": 0,
                "max_iteration": 0,
                "duration_sum_ms": 0.0,
            }
        return agent_stats[name]

    for ev in events:
        ag = _ensure_agent(str(ev.get("agent", "unknown")))
        rt, et, cost, _ = _tok_split(ev)
        ag["runs_count"] += 1
        ag["real_tokens"] += rt
        ag["estimated_tokens"] += et
        ag["cost_usd"] += cost
        ag["duration_sum_ms"] += float(ev.get("duration_ms", 0.0) or 0.0)
        if str(ev.get("status", "")).lower() == "rework":
            ag["rework_count"] += 1

    for ho in handoffs:
        ag = _ensure_agent(str(ho.get("to_agent", "unknown")))
        rt, et, cost, _ = _tok_split(ho)
        ag["runs_count"] += 1
        ag["real_tokens"] += rt
        ag["estimated_tokens"] += et
        ag["cost_usd"] += cost
        it_num = int(ho.get("iteration", 1) or 1)
        ag["max_iteration"] = max(ag["max_iteration"], it_num)
        if str(ho.get("verdict", "")).lower() == "rework":
            ag["rework_count"] += 1

    agents_ranking = []
    for ag in agent_stats.values():
        avg_dur = (ag["duration_sum_ms"] / ag["runs_count"]) if ag["runs_count"] > 0 else 0.0
        agents_ranking.append(
            {
                "name": ag["name"],
                "role_type": ag["role_type"],
                "catalog_tokens_est": ag["catalog_tokens_est"],
                "runs_count": ag["runs_count"],
                "real_tokens": ag["real_tokens"],
                "estimated_tokens": ag["estimated_tokens"],
                "total_tokens": ag["real_tokens"] + ag["estimated_tokens"],
                "cost_usd": round(ag["cost_usd"], 4),
                "rework_count": ag["rework_count"],
                "max_iteration": ag["max_iteration"],
                "avg_duration_ms": round(avg_dur, 1),
            }
        )
    agents_ranking.sort(key=lambda a: (a["runs_count"], a["cost_usd"], a["catalog_tokens_est"]), reverse=True)

    # Orchestrator vs Subagents
    orch_summary = {"label": "Orquestradores", "role_type": "orchestrator", "agents_count": 0, "runs_count": 0, "real_tokens": 0, "estimated_tokens": 0, "cost_usd": 0.0, "rework_count": 0}
    sub_summary = {"label": "Subagentes", "role_type": "subagent", "agents_count": 0, "runs_count": 0, "real_tokens": 0, "estimated_tokens": 0, "cost_usd": 0.0, "rework_count": 0}
    for ag in agents_ranking:
        bucket = orch_summary if ag["role_type"] == "orchestrator" else sub_summary
        bucket["agents_count"] += 1
        bucket["runs_count"] += ag["runs_count"]
        bucket["real_tokens"] += ag["real_tokens"]
        bucket["estimated_tokens"] += ag["estimated_tokens"]
        bucket["cost_usd"] += ag["cost_usd"]
        bucket["rework_count"] += ag["rework_count"]
    orch_summary["cost_usd"] = round(orch_summary["cost_usd"], 4)
    sub_summary["cost_usd"] = round(sub_summary["cost_usd"], 4)

    # Top heavy catalog items + category totals
    top_heavy_items = [
        {
            "name": it.get("name"),
            "type": it.get("type"),
            "category": it.get("category"),
            "path": it.get("path"),
            "description": str(it.get("description", ""))[:180],
            "estimated_tokens": int(it.get("estimated_tokens", 0)),
            "tokens_is_estimate": True,
        }
        for it in sorted(catalog_items, key=lambda x: int(x.get("estimated_tokens", 0)), reverse=True)[:50]
    ]

    cat_tokens: dict[str, dict[str, Any]] = defaultdict(lambda: {"category": "", "items": 0, "estimated_tokens": 0})
    for it in catalog_items:
        cat_name = str(it.get("category", "other"))
        cat_tokens[cat_name]["category"] = cat_name
        cat_tokens[cat_name]["items"] += 1
        cat_tokens[cat_name]["estimated_tokens"] += int(it.get("estimated_tokens", 0))
    categories_breakdown = sorted(cat_tokens.values(), key=lambda c: c["estimated_tokens"], reverse=True)

    # Alerts
    alerts: list[dict[str, Any]] = []
    ctx_warn = int(settings["context_warning_tokens"])
    heavy_over = [i for i in top_heavy_items if i["estimated_tokens"] >= ctx_warn]
    if heavy_over:
        top_name = heavy_over[0]["name"]
        top_tok = heavy_over[0]["estimated_tokens"]
        alerts.append(
            {
                "id": "high_context_catalog",
                "severity": "warning",
                "type": "context",
                "title": f"{len(heavy_over)} itens do catálogo acima de {ctx_warn:,} tok (est.)",
                "detail": f"Maior peso: {top_name} (~{top_tok:,} tok estimados). Avalie lazy-loading ou poda de contexto.",
            }
        )
    max_rework = [h for h in handoffs if int(h.get("iteration", 1)) >= 3 and str(h.get("verdict", "")).lower() == "rework"]
    if max_rework:
        ho = max_rework[0]
        alerts.append(
            {
                "id": "max_rework_reached",
                "severity": "critical",
                "type": "rework",
                "title": f"Rework 3/3 atingido em {ho.get('to_agent')}",
                "detail": f"Run {ho.get('run_id') or '-'} — {ho.get('goal') or 'Sem descrição'}",
            }
        )
    today_cost = periods["today"]["cost_usd"]
    budget = float(settings["daily_budget_usd"])
    if today_cost >= budget:
        alerts.append(
            {
                "id": "daily_budget_exceeded",
                "severity": "critical",
                "type": "budget",
                "title": f"Orçamento diário excedido: ${today_cost:.4f} / ${budget:.2f}",
                "detail": "Reduza uso de modelos premium ou ajuste o limite em Configurações.",
            }
        )
    elif today_cost >= budget * 0.8:
        alerts.append(
            {
                "id": "daily_budget_warning",
                "severity": "warning",
                "type": "budget",
                "title": f"Orçamento diário em {(today_cost / budget * 100):.0f}%: ${today_cost:.4f} / ${budget:.2f}",
                "detail": "Próximo do teto diário configurado localmente.",
            }
        )
    sess_warn = int(settings["session_warning_tokens"])
    big_sessions = [s for s in session_logs["combined"]["top_sessions"] if s["estimated_tokens"] >= sess_warn]
    if big_sessions:
        alerts.append(
            {
                "id": "large_local_session",
                "severity": "info",
                "type": "session",
                "title": f"{len(big_sessions)} sessões locais grandes (>= {sess_warn:,} tok est.)",
                "detail": f"Maior transcript: {big_sessions[0]['id']} (~{big_sessions[0]['estimated_tokens']:,} tok est., somente metadados).",
            }
        )

    sources_status = [
        {
            "name": "SQLite Runs & Handoffs",
            "path": ".cache/runs.db",
            "available": db_path.is_file(),
            "privacy": "local_only",
            "records": len(events) + len(handoffs) if not is_demo else 0,
            "note": "Modo Demo ativo (não altera runs.db)" if is_demo else ("Conectado" if db_path.is_file() else "Ainda não criado"),
        },
        {
            "name": "Telemetry JSONL (Fallback)",
            "path": ".cache/agent_telemetry.jsonl",
            "available": log_path.is_file(),
            "privacy": "local_only",
            "records": len(_load_jsonl_events(log_path, 500)) if log_path.is_file() else 0,
            "note": "Em uso como fallback" if used_jsonl_fallback else ("Disponível como fallback" if log_path.is_file() else "Ausente"),
        },
        {
            "name": "Catálogo SkiilsToIAs",
            "path": "docs/catalog/catalog.json",
            "available": catalog_path.is_file(),
            "privacy": "local_only",
            "records": len(catalog_items),
            "note": f"{catalog.get('counts', {}).get('skills', 0)} skills, {catalog.get('counts', {}).get('agents', 0)} agentes, {catalog.get('counts', {}).get('mcps', 0)} MCPs",
        },
        {
            "name": "Logs Antigravity Brain",
            "path": "~/.gemini/antigravity/brain",
            "available": session_logs["antigravity"]["available"],
            "privacy": "metadata_only",
            "records": session_logs["antigravity"]["sessions_count"],
            "note": "Apenas tamanho/mtime (st_size // 4), zero conteúdo lido",
        },
        {
            "name": "Logs Claude Projects",
            "path": "~/.claude/projects",
            "available": session_logs["claude"]["available"],
            "privacy": "metadata_only",
            "records": session_logs["claude"]["sessions_count"],
            "note": session_logs["claude"]["reason"] or "Somente metadados (st_size // 4)",
        },
    ]

    return {
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "demo" if is_demo else "live",
        "counts": catalog.get("counts", {}),
        "periods": periods,
        "cost_by_model": cost_by_model,
        "orchestrator_vs_subagents": [orch_summary, sub_summary],
        "agents_ranking": agents_ranking,
        "top_heavy_items": top_heavy_items,
        "categories_breakdown": categories_breakdown,
        "events": events,
        "handoffs": handoffs,
        "session_logs": session_logs,
        "alerts": alerts,
        "sources_status": sources_status,
        "settings": settings,
        "privacy": {
            "local_only": True,
            "reads_prompts_or_code": False,
            "outbound_requests": False,
        },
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
<title>SkiilsToIAs Telemetry — Local Dashboard</title>
<style>
  body {{ font-family: system-ui, sans-serif; background: #0B0E14; color: #e6edf3; margin: 0; padding: 24px; }}
  h1, h2 {{ margin: 0 0 12px; }}
  .badge {{ display:inline-block; background:#F59E0B22; color:#F59E0B; border:1px solid #F59E0B55; padding:2px 8px; border-radius:999px; font-size:12px; }}
  .grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(180px,1fr)); gap:12px; margin:20px 0; }}
  .card {{ background:#121722; border:1px solid #1F2937; border-radius:10px; padding:16px; }}
  .num {{ font-size:28px; font-weight:700; margin-top:4px; font-variant-numeric: tabular-nums; }}
  table {{ width:100%; border-collapse:collapse; background:#121722; border:1px solid #1F2937; margin-top:8px; }}
  th, td {{ padding:8px 12px; border-bottom:1px solid #1F2937; text-align:left; font-size:13px; }}
  th {{ color:#8b949e; }}
  section {{ margin-top:28px; }}
</style>
</head>
<body>
  <h1>SkiilsToIAs Telemetry <span class="badge">EST ~4c/t</span></h1>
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


def _watched_mtime() -> float:
    m = 0.0
    for p in (agent_telemetry.DEFAULT_DB, agent_telemetry.DEFAULT_LOG, CATALOG_PATH, SETTINGS_PATH):
        try:
            if p.is_file():
                m = max(m, p.stat().st_mtime)
        except Exception:
            pass
    return m


def serve(host: str, port: int) -> None:
    class Handler(BaseHTTPRequestHandler):
        def _set_cors(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _send_json(self, payload: Any, status: int = 200) -> None:
            raw = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._set_cors()
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self._set_cors()
            self.end_headers()

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/api/settings":
                try:
                    length = int(self.headers.get("Content-Length", "0") or 0)
                    body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
                    payload = json.loads(body)
                    saved = save_settings(payload if isinstance(payload, dict) else {})
                    self._send_json({"ok": True, "settings": saved})
                except Exception as exc:
                    self._send_json({"ok": False, "error": str(exc)}, status=400)
                return
            self._send_json({"ok": False, "error": "Not found"}, status=404)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)
            mode = (qs.get("mode", ["live"])[0] or "live").lower()

            if parsed.path == "/api/dashboard":
                self._send_json(build_full_telemetry_payload(mode=mode))
                return
            if parsed.path == "/api/settings":
                self._send_json(load_settings())
                return
            if parsed.path == "/api/stream":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self._set_cors()
                self.end_headers()
                last_mtime = -1.0
                last_ping = 0.0
                try:
                    while True:
                        cur_mtime = _watched_mtime()
                        now_ts = time.monotonic()
                        if cur_mtime != last_mtime or (now_ts - last_ping) >= 3.0:
                            last_mtime = cur_mtime
                            last_ping = now_ts
                            payload = build_full_telemetry_payload(mode=mode)
                            msg = f"data: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")
                            self.wfile.write(msg)
                            self.wfile.flush()
                        time.sleep(1.0)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    return
            if parsed.path.startswith("/api/summary"):
                data = build_dashboard_data()
                self._send_json({"counts": data["counts"], "telemetry": data["telemetry"], "tokens_is_estimate": True})
                return
            if parsed.path.startswith("/api/runs"):
                data = build_dashboard_data()
                self._send_json(data["runs"])
                return
            if parsed.path.startswith("/api/catalog"):
                data = build_dashboard_data()
                self._send_json({"categories": data["categories"], "top_heavy_items": data["top_heavy_items"]})
                return

            # Serve built SPA from apps/telemetry-dashboard/dist if present
            if DIST_DIR.is_dir():
                rel = parsed.path.lstrip("/") or "index.html"
                candidate = (DIST_DIR / rel).resolve()
                try:
                    candidate.relative_to(DIST_DIR.resolve())
                except ValueError:
                    candidate = DIST_DIR / "index.html"
                if not candidate.is_file():
                    candidate = DIST_DIR / "index.html"
                if candidate.is_file():
                    raw = candidate.read_bytes()
                    ctype, _ = mimetypes.guess_type(str(candidate))
                    self.send_response(200)
                    self.send_header("Content-Type", f"{ctype or 'application/octet-stream'}")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return

            data = build_dashboard_data()
            raw = render_html(data).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"SkiilsToIAs Telemetry running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Local telemetry dashboard for SkiilsToIAs.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--export-html", type=Path, default=None, help="Export standalone HTML snapshot")
    parser.add_argument("--check", action="store_true", help="Build payload & HTML in memory and print summary JSON")
    args = parser.parse_args()

    data = build_dashboard_data()
    if args.check:
        html_out = render_html(data)
        full = build_full_telemetry_payload(mode="live")
        print(
            json.dumps(
                {
                    "ok": True,
                    "html_bytes": len(html_out),
                    "counts": data["counts"],
                    "events": data["runs"]["total_events"],
                    "handoffs": data["runs"]["total_handoffs"],
                    "agents_ranked": len(full["agents_ranking"]),
                    "alerts": len(full["alerts"]),
                    "antigravity_sessions": full["session_logs"]["antigravity"]["sessions_count"],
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
