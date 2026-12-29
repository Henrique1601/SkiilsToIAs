#!/usr/bin/env python3
"""Lightweight runtime hook guard (safety + telemetry) for Antigravity plugins."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

BLOCK_PATTERNS: list[tuple[str, str]] = [
    (r"\brm\s+-rf\s+/(?:\s|$)", "Blocked destructive command: rm -rf /"),
    (r"\brm\s+-rf\s+~(?:\s|$|/)", "Blocked destructive command: rm -rf ~"),
    (r"\bgit\s+push\s+(?:--force|-f)\s+origin\s+(?:main|master)\b", "Blocked force-push to main/master"),
    (r"\bdrop\s+database\b", "Blocked destructive SQL: DROP DATABASE"),
    (r"\bformat\s+c:", "Blocked destructive command: format c:"),
]


def check_command_safety(command: str) -> str | None:
    """Return a human-readable block reason if the command matches a destructive pattern."""
    text = command.strip().lower()
    if not text:
        return None
    for pattern, reason in BLOCK_PATTERNS:
        if re.search(pattern, text):
            return reason
    return None


def _extract_command_from_stdin() -> str:
    if sys.stdin is None or sys.stdin.isatty():
        return ""
    try:
        raw = sys.stdin.read().strip()
        if not raw:
            return ""
        data = json.loads(raw)
    except Exception:
        return ""
    if not isinstance(data, dict):
        return ""
    for key in ("command", "CommandLine"):
        val = data.get(key)
        if isinstance(val, str):
            return val
    tool_input = data.get("tool_input") or data.get("input") or data.get("parameters")
    if isinstance(tool_input, dict):
        for key in ("command", "CommandLine"):
            val = tool_input.get(key)
            if isinstance(val, str):
                return val
    return ""


def main() -> int:
    parser = argparse.ArgumentParser(description="SkiilsToIAs runtime hook guard.")
    parser.add_argument("--mode", choices=["pre-tool", "stop"], required=True)
    args = parser.parse_args()

    if args.mode == "pre-tool":
        cmd = _extract_command_from_stdin()
        reason = check_command_safety(cmd)
        if reason:
            print(reason, file=sys.stderr)
            return 2
        return 0

    if args.mode == "stop":
        try:
            import agent_telemetry

            agent_telemetry.record_event("session", "stop", "ok")
        except Exception:
            pass
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
