#!/usr/bin/env python3
"""Typed agent handoff v2 validation (ADR-003) and local telemetry (JSONL + SQLite)."""

from __future__ import annotations

import argparse
import json
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG = REPO_ROOT / ".cache" / "agent_telemetry.jsonl"
DEFAULT_DB = REPO_ROOT / ".cache" / "runs.db"
VALID_STATUSES = {"done", "blocked", "needs_review"}
VALID_VERDICTS = {"approved", "rejected", "rework"}
MAX_ITERATIONS = 3


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ensure_columns(conn: sqlite3.Connection, table: str, columns: dict[str, str]) -> None:
    existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for name, ddl in columns.items():
        if name not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")


def _init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            run_id TEXT DEFAULT '',
            agent TEXT NOT NULL,
            action TEXT NOT NULL,
            status TEXT NOT NULL,
            duration_ms REAL DEFAULT 0,
            tokens_estimated INTEGER DEFAULT 0,
            tokens_is_estimate INTEGER DEFAULT 1,
            model TEXT DEFAULT '',
            input_tokens INTEGER DEFAULT 0,
            output_tokens INTEGER DEFAULT 0,
            cost_usd REAL DEFAULT 0.0
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS handoffs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            run_id TEXT DEFAULT '',
            task_id TEXT DEFAULT '',
            from_agent TEXT NOT NULL,
            to_agent TEXT NOT NULL,
            parent_agent TEXT DEFAULT '',
            role TEXT DEFAULT '',
            goal TEXT NOT NULL,
            status TEXT NOT NULL,
            iteration INTEGER DEFAULT 1,
            verdict TEXT DEFAULT '',
            tokens_estimated INTEGER DEFAULT 0,
            tokens_is_estimate INTEGER DEFAULT 1,
            next_action TEXT DEFAULT '',
            payload_json TEXT NOT NULL,
            model TEXT DEFAULT '',
            input_tokens INTEGER DEFAULT 0,
            output_tokens INTEGER DEFAULT 0,
            cost_usd REAL DEFAULT 0.0
        )
        """
    )
    extra_cols = {
        "model": "TEXT DEFAULT ''",
        "input_tokens": "INTEGER DEFAULT 0",
        "output_tokens": "INTEGER DEFAULT 0",
        "cost_usd": "REAL DEFAULT 0.0",
    }
    _ensure_columns(conn, "events", extra_cols)
    _ensure_columns(conn, "handoffs", extra_cols)
    conn.commit()
    return conn


def validate_handoff(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a typed agent-to-agent handoff contract (v1 & v2 compatible)."""
    required = ("from_agent", "to_agent", "goal", "status")
    for key in required:
        val = payload.get(key)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"Handoff field '{key}' must be a non-empty string")

    status = payload["status"].strip().lower()
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid handoff status {status!r}; expected one of {sorted(VALID_STATUSES)}")

    for list_key in ("files_changed", "checks_run", "blockers", "findings", "acceptance_criteria"):
        if not isinstance(payload.get(list_key, []), list):
            raise ValueError(f"'{list_key}' must be a list")

    iteration = int(payload.get("iteration", 1))
    if iteration < 1:
        raise ValueError("'iteration' must be >= 1")
    if iteration > MAX_ITERATIONS and status != "blocked":
        raise ValueError(f"Max loop iterations ({MAX_ITERATIONS}) exceeded; set status='blocked'")

    verdict_raw = payload.get("verdict")
    verdict = ""
    if verdict_raw is not None and str(verdict_raw).strip():
        verdict = str(verdict_raw).strip().lower()
        if verdict not in VALID_VERDICTS:
            raise ValueError(f"Invalid verdict {verdict!r}; expected one of {sorted(VALID_VERDICTS)}")

    tokens_estimated = int(payload.get("tokens_estimated", 0))
    if tokens_estimated < 0:
        raise ValueError("'tokens_estimated' must be >= 0")

    input_tokens = int(payload.get("input_tokens", 0) or 0)
    if input_tokens < 0:
        raise ValueError("'input_tokens' must be >= 0")
    output_tokens = int(payload.get("output_tokens", 0) or 0)
    if output_tokens < 0:
        raise ValueError("'output_tokens' must be >= 0")
    cost_usd = float(payload.get("cost_usd", 0.0) or 0.0)
    if cost_usd < 0:
        raise ValueError("'cost_usd' must be >= 0")

    return {
        "from_agent": payload["from_agent"].strip(),
        "to_agent": payload["to_agent"].strip(),
        "goal": payload["goal"].strip(),
        "status": status,
        "run_id": str(payload.get("run_id", "")).strip(),
        "task_id": str(payload.get("task_id", "")).strip(),
        "parent_agent": str(payload.get("parent_agent", "")).strip(),
        "role": str(payload.get("role", "")).strip(),
        "iteration": iteration,
        "verdict": verdict,
        "files_changed": [str(x) for x in payload.get("files_changed", [])],
        "checks_run": [str(x) for x in payload.get("checks_run", [])],
        "blockers": [str(x) for x in payload.get("blockers", [])],
        "findings": list(payload.get("findings", [])),
        "acceptance_criteria": list(payload.get("acceptance_criteria", [])),
        "tokens_estimated": tokens_estimated,
        "tokens_is_estimate": bool(payload.get("tokens_is_estimate", True)),
        "model": str(payload.get("model", "") or "").strip(),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": round(cost_usd, 6),
        "next_action": str(payload.get("next_action", "")).strip(),
        "timestamp": _now_iso(),
    }


def record_event(
    agent: str,
    action: str,
    status: str = "ok",
    duration_ms: float = 0.0,
    log_path: Path = DEFAULT_LOG,
    db_path: Path | None = None,
    run_id: str = "",
    tokens_estimated: int = 0,
    tokens_is_estimate: bool = True,
    model: str = "",
    input_tokens: int = 0,
    output_tokens: int = 0,
    cost_usd: float = 0.0,
) -> dict[str, Any]:
    """Append a lightweight telemetry event to JSONL and optionally SQLite."""
    if not agent.strip() or not action.strip():
        raise ValueError("agent and action must be non-empty")
    event = {
        "timestamp": _now_iso(),
        "run_id": run_id.strip(),
        "agent": agent.strip(),
        "action": action.strip(),
        "status": status.strip(),
        "duration_ms": round(float(duration_ms), 2),
        "tokens_estimated": max(0, int(tokens_estimated)),
        "tokens_is_estimate": bool(tokens_is_estimate),
        "model": str(model or "").strip(),
        "input_tokens": max(0, int(input_tokens)),
        "output_tokens": max(0, int(output_tokens)),
        "cost_usd": round(max(0.0, float(cost_usd)), 6),
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")

    target_db = db_path if db_path is not None else (DEFAULT_DB if log_path == DEFAULT_LOG else None)
    if target_db is not None:
        conn = _init_db(target_db)
        try:
            conn.execute(
                """
                INSERT INTO events(
                    timestamp, run_id, agent, action, status, duration_ms,
                    tokens_estimated, tokens_is_estimate, model, input_tokens, output_tokens, cost_usd
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event["timestamp"],
                    event["run_id"],
                    event["agent"],
                    event["action"],
                    event["status"],
                    event["duration_ms"],
                    event["tokens_estimated"],
                    int(event["tokens_is_estimate"]),
                    event["model"],
                    event["input_tokens"],
                    event["output_tokens"],
                    event["cost_usd"],
                ),
            )
            conn.commit()
        finally:
            conn.close()
    return event


def record_handoff(payload: dict[str, Any], db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    """Validate and persist a Handoff v2 contract to SQLite."""
    norm = validate_handoff(payload)
    conn = _init_db(db_path)
    try:
        conn.execute(
            """
            INSERT INTO handoffs(
                timestamp, run_id, task_id, from_agent, to_agent, parent_agent, role,
                goal, status, iteration, verdict, tokens_estimated, tokens_is_estimate,
                next_action, payload_json, model, input_tokens, output_tokens, cost_usd
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                norm["timestamp"],
                norm["run_id"],
                norm["task_id"],
                norm["from_agent"],
                norm["to_agent"],
                norm["parent_agent"],
                norm["role"],
                norm["goal"],
                norm["status"],
                norm["iteration"],
                norm["verdict"],
                norm["tokens_estimated"],
                int(norm["tokens_is_estimate"]),
                norm["next_action"],
                json.dumps(norm, ensure_ascii=False),
                norm["model"],
                norm["input_tokens"],
                norm["output_tokens"],
                norm["cost_usd"],
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return norm


def summarize_telemetry(log_path: Path = DEFAULT_LOG) -> dict[str, Any]:
    """Aggregate usage counts by agent and status from JSONL telemetry."""
    if not log_path.is_file():
        return {"total_events": 0, "by_agent": {}, "by_status": {}, "tokens_estimated_total": 0, "tokens_is_estimate": True}
    by_agent: Counter[str] = Counter()
    by_status: Counter[str] = Counter()
    total = 0
    tokens_total = 0
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        total += 1
        by_agent[item.get("agent", "unknown")] += 1
        by_status[item.get("status", "unknown")] += 1
        tokens_total += int(item.get("tokens_estimated", 0))
    return {
        "total_events": total,
        "by_agent": dict(by_agent.most_common()),
        "by_status": dict(by_status.most_common()),
        "tokens_estimated_total": tokens_total,
        "tokens_is_estimate": True,
    }


def query_runs(db_path: Path = DEFAULT_DB, limit: int = 50) -> dict[str, Any]:
    """Query recent events, handoffs, and aggregate metrics from SQLite runs.db."""
    if not db_path.is_file():
        return {
            "total_events": 0,
            "total_handoffs": 0,
            "by_agent": {},
            "by_verdict": {},
            "tokens_estimated_total": 0,
            "tokens_is_estimate": True,
            "recent_events": [],
            "recent_handoffs": [],
        }
    conn = _init_db(db_path)
    try:
        ev_rows = conn.execute(
            "SELECT timestamp, run_id, agent, action, status, duration_ms, tokens_estimated, "
            "tokens_is_estimate, model, input_tokens, output_tokens, cost_usd "
            "FROM events ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        ho_rows = conn.execute(
            "SELECT timestamp, run_id, task_id, from_agent, to_agent, parent_agent, role, "
            "goal, status, iteration, verdict, tokens_estimated, tokens_is_estimate, "
            "next_action, model, input_tokens, output_tokens, cost_usd, payload_json "
            "FROM handoffs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        total_events = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        total_handoffs = conn.execute("SELECT COUNT(*) FROM handoffs").fetchone()[0]
        ev_tokens = conn.execute("SELECT COALESCE(SUM(tokens_estimated), 0) FROM events").fetchone()[0]
        ho_tokens = conn.execute("SELECT COALESCE(SUM(tokens_estimated), 0) FROM handoffs").fetchone()[0]
        agent_counts = dict(conn.execute("SELECT agent, COUNT(*) FROM events GROUP BY agent ORDER BY COUNT(*) DESC").fetchall())
        verdict_counts = dict(
            conn.execute(
                "SELECT verdict, COUNT(*) FROM handoffs WHERE verdict != '' GROUP BY verdict ORDER BY COUNT(*) DESC"
            ).fetchall()
        )
        recent_handoffs = []
        for r in ho_rows:
            extra: dict[str, Any] = {}
            try:
                parsed = json.loads(r[18]) if r[18] else {}
                if isinstance(parsed, dict):
                    extra = parsed
            except Exception:
                extra = {}
            recent_handoffs.append(
                {
                    "timestamp": r[0],
                    "run_id": r[1],
                    "task_id": r[2],
                    "from_agent": r[3],
                    "to_agent": r[4],
                    "parent_agent": r[5] or "",
                    "role": r[6] or "",
                    "goal": r[7] or "",
                    "status": r[8],
                    "iteration": r[9],
                    "verdict": r[10] or "",
                    "tokens_estimated": r[11],
                    "tokens_is_estimate": bool(r[12]),
                    "next_action": r[13] or "",
                    "model": r[14] or "",
                    "input_tokens": r[15] or 0,
                    "output_tokens": r[16] or 0,
                    "cost_usd": float(r[17] or 0.0),
                    "files_changed": extra.get("files_changed", []),
                    "checks_run": extra.get("checks_run", []),
                    "blockers": extra.get("blockers", []),
                    "findings": extra.get("findings", []),
                }
            )
        return {
            "total_events": total_events,
            "total_handoffs": total_handoffs,
            "by_agent": agent_counts,
            "by_verdict": verdict_counts,
            "tokens_estimated_total": int(ev_tokens) + int(ho_tokens),
            "tokens_is_estimate": True,
            "recent_events": [
                {
                    "timestamp": r[0],
                    "run_id": r[1],
                    "agent": r[2],
                    "action": r[3],
                    "status": r[4],
                    "duration_ms": r[5],
                    "tokens_estimated": r[6],
                    "tokens_is_estimate": bool(r[7]),
                    "model": r[8] or "",
                    "input_tokens": r[9] or 0,
                    "output_tokens": r[10] or 0,
                    "cost_usd": float(r[11] or 0.0),
                }
                for r in ev_rows
            ],
            "recent_handoffs": recent_handoffs,
        }
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate handoffs v2 and track local agent telemetry (JSONL + SQLite).")
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG, help="Telemetry JSONL path")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="Telemetry SQLite DB path")
    parser.add_argument("--record-agent", help="Agent name to log")
    parser.add_argument("--action", default="invoke", help="Action name to log")
    parser.add_argument("--status", default="ok", help="Status to log")
    parser.add_argument("--duration-ms", type=float, default=0.0, help="Duration in ms")
    parser.add_argument("--run-id", default="", help="Optional run ID")
    parser.add_argument("--tokens-estimated", type=int, default=0, help="Estimated tokens")
    parser.add_argument("--model", default="", help="Model name used for the event")
    parser.add_argument("--input-tokens", type=int, default=0, help="Real input token count (if reported)")
    parser.add_argument("--output-tokens", type=int, default=0, help="Real output token count (if reported)")
    parser.add_argument("--cost-usd", type=float, default=0.0, help="Cost in USD (if known)")
    parser.add_argument("--real-tokens", action="store_true", help="Mark tokens as real (not estimated)")
    parser.add_argument("--validate-handoff", help="JSON string of handoff contract to validate")
    parser.add_argument("--record-handoff", help="JSON string of handoff contract to validate and save to SQLite")
    parser.add_argument("--report", action="store_true", help="Print aggregated JSONL telemetry report")
    parser.add_argument("--runs", action="store_true", help="Print aggregated SQLite runs/handoffs report")
    args = parser.parse_args()

    if args.validate_handoff:
        print(json.dumps(validate_handoff(json.loads(args.validate_handoff)), indent=2, ensure_ascii=False))
        return 0
    if args.record_handoff:
        print(json.dumps(record_handoff(json.loads(args.record_handoff), db_path=args.db), indent=2, ensure_ascii=False))
        return 0
    if args.record_agent:
        ev = record_event(
            args.record_agent,
            args.action,
            args.status,
            args.duration_ms,
            log_path=args.log,
            db_path=args.db,
            run_id=args.run_id,
            tokens_estimated=args.tokens_estimated,
            tokens_is_estimate=not args.real_tokens,
            model=args.model,
            input_tokens=args.input_tokens,
            output_tokens=args.output_tokens,
            cost_usd=args.cost_usd,
        )
        print(json.dumps(ev, ensure_ascii=False))
        return 0
    if args.runs:
        print(json.dumps(query_runs(args.db), indent=2, ensure_ascii=False))
        return 0
    if args.report:
        print(json.dumps(summarize_telemetry(args.log), indent=2, ensure_ascii=False))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
