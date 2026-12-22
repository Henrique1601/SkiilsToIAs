#!/usr/bin/env python3
"""Typed agent handoff validation (ADR-003) and lightweight local usage telemetry."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG = REPO_ROOT / ".cache" / "agent_telemetry.jsonl"
VALID_STATUSES = {"done", "blocked", "needs_review"}


def validate_handoff(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a typed agent-to-agent handoff contract."""
    required = ("from_agent", "to_agent", "goal", "status")
    for key in required:
        val = payload.get(key)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"Handoff field '{key}' must be a non-empty string")

    status = payload["status"].strip().lower()
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid handoff status {status!r}; expected one of {sorted(VALID_STATUSES)}")

    files_changed = payload.get("files_changed", [])
    checks_run = payload.get("checks_run", [])
    blockers = payload.get("blockers", [])
    if not isinstance(files_changed, list) or not isinstance(checks_run, list) or not isinstance(blockers, list):
        raise ValueError("'files_changed', 'checks_run', and 'blockers' must be lists")

    return {
        "from_agent": payload["from_agent"].strip(),
        "to_agent": payload["to_agent"].strip(),
        "goal": payload["goal"].strip(),
        "status": status,
        "files_changed": [str(x) for x in files_changed],
        "checks_run": [str(x) for x in checks_run],
        "blockers": [str(x) for x in blockers],
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def record_event(
    agent: str,
    action: str,
    status: str = "ok",
    duration_ms: float = 0.0,
    log_path: Path = DEFAULT_LOG,
) -> dict[str, Any]:
    """Append a single lightweight telemetry event to JSONL."""
    if not agent.strip() or not action.strip():
        raise ValueError("agent and action must be non-empty")
    event = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "agent": agent.strip(),
        "action": action.strip(),
        "status": status.strip(),
        "duration_ms": round(float(duration_ms), 2),
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event


def summarize_telemetry(log_path: Path = DEFAULT_LOG) -> dict[str, Any]:
    """Aggregate usage counts by agent and status from JSONL telemetry."""
    if not log_path.is_file():
        return {"total_events": 0, "by_agent": {}, "by_status": {}}
    by_agent: Counter[str] = Counter()
    by_status: Counter[str] = Counter()
    total = 0
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        total += 1
        by_agent[item.get("agent", "unknown")] += 1
        by_status[item.get("status", "unknown")] += 1
    return {
        "total_events": total,
        "by_agent": dict(by_agent.most_common()),
        "by_status": dict(by_status.most_common()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate agent handoffs and track lightweight agent telemetry.")
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG, help="Telemetry JSONL path")
    parser.add_argument("--record-agent", help="Agent name to log")
    parser.add_argument("--action", default="invoke", help="Action name to log")
    parser.add_argument("--status", default="ok", help="Status to log")
    parser.add_argument("--duration-ms", type=float, default=0.0, help="Duration in ms")
    parser.add_argument("--validate-handoff", help="JSON string of handoff contract to validate")
    parser.add_argument("--report", action="store_true", help="Print aggregated telemetry report")
    args = parser.parse_args()

    if args.validate_handoff:
        normalized = validate_handoff(json.loads(args.validate_handoff))
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
        return 0

    if args.record_agent:
        ev = record_event(args.record_agent, args.action, args.status, args.duration_ms, args.log)
        print(json.dumps(ev, ensure_ascii=False))
        return 0

    if args.report:
        print(json.dumps(summarize_telemetry(args.log), indent=2, ensure_ascii=False))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
