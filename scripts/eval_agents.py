#!/usr/bin/env python3
"""Zero-dependency evaluation suite for custom-agent routing and mesh integrity."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import rag_search
import sync_all

GOLDEN_AGENT_ROUTES: list[tuple[str, str]] = [
    ("deploy docker kubernetes vercel ci/cd", "devops-cloud-agent"),
    ("postgres supabase migration rls schema", "database-architect-agent"),
    ("pentest idor ssrf owasp threat model", "appsec-pentest-agent"),
    ("playwright e2e tdd unit test qa", "qa-testing-agent"),
    ("remotion video teaser captions", "video-producer-agent"),
    ("pgvector hybrid rag embeddings", "rag-architect-agent"),
    ("flutter react native expo mobile app", "mobile-engineer-agent"),
    ("clickhouse bi sql analytics dashboard", "data-analytics-agent"),
    ("mcp server catalog healthcheck", "mcps-orchestrator"),
    ("git commit push release changelog", "git-master-agent"),
    ("n8n whatsapp webhook automacao zapier", "automation-ops-agent"),
    ("rest api pix mercado pago fastapi nestjs", "backend-api-agent"),
    ("prospeccao b2b leads crm apollo proposta comercial", "sales-prospector-agent"),
    ("profiling memory leak p95 latency sentry benchmark", "performance-sre-agent"),
    ("windows hardware cpu ram gpu wifi event viewer otimizacao pc", "pc-analysis-agent"),
]


def evaluate_agents(
    db_path: Path = rag_search.DEFAULT_DB,
    cases: list[tuple[str, str]] = GOLDEN_AGENT_ROUTES,
    top_k: int = 5,
) -> dict[str, float | int | list[str]]:
    unrouted = sync_all.check_agent_routes()
    hits = 0
    t0 = time.perf_counter()

    for query, expected_agent in cases:
        results = rag_search.search_index(db_path, query, top_k=top_k, doc_type="agent")
        matched = any(expected_agent in item["path"] for item in results)
        if matched:
            hits += 1
        status = "PASS" if matched else "MISS"
        print(f"  [{status}] {query!r} -> expected {expected_agent!r}")

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    total = len(cases)
    hit_rate = hits / total if total else 0.0
    return {
        "total": total,
        "hits": hits,
        "hit_rate": hit_rate,
        "unrouted": unrouted,
        "elapsed_ms": elapsed_ms,
    }


def main() -> int:
    rag_search.configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Evaluate custom-agent routing precision and mesh integrity.")
    parser.add_argument("--db", type=Path, default=rag_search.DEFAULT_DB, help="SQLite FTS5 index path")
    parser.add_argument("--min-hit-rate", type=float, default=0.80, help="Minimum agent routing Hit@5 threshold")
    args = parser.parse_args()

    print(f"Running agent routing evaluation on {args.db}...")
    metrics = evaluate_agents(args.db)
    print(
        f"Summary: Route@5={metrics['hits']}/{metrics['total']} ({metrics['hit_rate']:.0%}), "
        f"unrouted={metrics['unrouted']}, elapsed={metrics['elapsed_ms']}ms"
    )
    if metrics["unrouted"]:
        print(f"FAIL: unrouted agents: {metrics['unrouted']}", file=sys.stderr)
        return 1
    if metrics["hit_rate"] < args.min_hit_rate:
        print(f"FAIL: Route@5 {metrics['hit_rate']:.2f} < {args.min_hit_rate:.2f}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
