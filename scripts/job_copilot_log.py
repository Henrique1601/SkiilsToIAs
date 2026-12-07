#!/usr/bin/env python3
"""Structured JSONL step logger, self-learning playbook store, and dedicated SQLite FTS5 RAG for job-copilot-agent."""

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def get_base_dir() -> Path:
    base = Path.home() / ".gemini" / "job-copilot"
    base.mkdir(parents=True, exist_ok=True)
    return base


def get_runs_dir() -> Path:
    runs_dir = get_base_dir() / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    return runs_dir


def get_learnings_path() -> Path:
    path = get_base_dir() / "learnings.md"
    if not path.exists():
        path.write_text("# Job Copilot Learnings & ATS Playbooks\n\n", encoding="utf-8")
    return path


def rebuild_job_rag() -> int:
    base = get_base_dir()
    cache_dir = base / ".cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    db_path = cache_dir / "job_rag.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("DROP TABLE IF EXISTS job_memory")
        conn.execute("CREATE VIRTUAL TABLE job_memory USING fts5(source, content)")
        count = 0

        learnings = get_learnings_path()
        conn.execute("INSERT INTO job_memory(source, content) VALUES (?, ?)", ("learnings.md", learnings.read_text(encoding="utf-8", errors="replace")))
        count += 1

        for jf in sorted(get_runs_dir().glob("*.jsonl")):
            conn.execute("INSERT INTO job_memory(source, content) VALUES (?, ?)", (f"runs/{jf.name}", jf.read_text(encoding="utf-8", errors="replace")))
            count += 1

        conn.commit()
        return count
    finally:
        conn.close()


def append_learning(platform: str, note: str) -> Path:
    path = get_learnings_path()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    with path.open("a", encoding="utf-8") as fh:
        fh.write(f"- **[{now}] [{platform}]** {note}\n")
    rebuild_job_rag()
    return path


def query_job_rag(term: str, limit: int = 5) -> list[dict[str, str]]:
    db_path = get_base_dir() / ".cache" / "job_rag.db"
    if not db_path.exists():
        rebuild_job_rag()
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT source, snippet(job_memory, 1, '[', ']', '...', 24) "
            "FROM job_memory WHERE job_memory MATCH ? LIMIT ?",
            (term, limit),
        ).fetchall()
        return [{"source": r[0], "snippet": r[1]} for r in rows]
    finally:
        conn.close()


def log_event(args: argparse.Namespace) -> Path:
    now = datetime.now(timezone.utc)
    log_file = get_runs_dir() / f"{now.strftime('%Y-%m-%d')}.jsonl"
    entry = {
        "timestamp": now.isoformat(),
        "job_title": args.title,
        "company": args.company,
        "platform": args.platform,
        "track": args.track,
        "language": args.lang,
        "work_model": args.model,
        "match_score": args.score,
        "step": args.step,
        "status": args.status,
        "job_url": args.url,
        "screenshot_path": args.screenshot or "",
        "error_reason": args.error or "",
    }
    with log_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return log_file


def show_summary(date_str: str | None) -> None:
    target = date_str or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    log_file = get_runs_dir() / f"{target}.jsonl"
    if not log_file.exists():
        print(f"No runs logged for {target} ({log_file}).")
        return
    events = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    print(f"Runs for {target}: {len(events)} event(s)")
    for ev in events:
        print(f"- [{ev['status']}] {ev['job_title']} @ {ev['company']} ({ev['platform']} | {ev['track']} | {ev['match_score']}%)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Job Copilot structured run logger & RAG")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_log = sub.add_parser("log", help="Append a job pipeline event")
    p_log.add_argument("--title", required=True)
    p_log.add_argument("--company", required=True)
    p_log.add_argument("--platform", required=True)
    p_log.add_argument("--track", required=True, choices=["Full-Stack", "Front-End", "Back-End", "AI Engineer"])
    p_log.add_argument("--lang", default="PT-BR", choices=["PT-BR", "PT-PT", "EN"])
    p_log.add_argument("--model", default="Remoto", choices=["Remoto", "Híbrido", "Presencial"])
    p_log.add_argument("--score", type=int, default=0)
    p_log.add_argument("--step", required=True)
    p_log.add_argument("--status", required=True)
    p_log.add_argument("--url", required=True)
    p_log.add_argument("--screenshot", default="")
    p_log.add_argument("--error", default="")

    p_sum = sub.add_parser("summary", help="Show summary for a date (YYYY-MM-DD)")
    p_sum.add_argument("--date", default=None)

    p_learn = sub.add_parser("learn", help="Record an ATS/platform learning and reindex RAG")
    p_learn.add_argument("--platform", required=True)
    p_learn.add_argument("--note", required=True)

    sub.add_parser("rag-index", help="Rebuild dedicated SQLite FTS5 RAG index for job-copilot")

    p_rq = sub.add_parser("rag-query", help="Query dedicated job-copilot RAG index")
    p_rq.add_argument("term", help="Search term")
    p_rq.add_argument("--limit", type=int, default=5)

    args = parser.parse_args()
    if args.cmd == "log":
        path = log_event(args)
        print(f"Logged event to {path}")
    elif args.cmd == "summary":
        show_summary(args.date)
    elif args.cmd == "learn":
        path = append_learning(args.platform, args.note)
        print(f"Recorded learning in {path}")
    elif args.cmd == "rag-index":
        count = rebuild_job_rag()
        print(f"Indexed {count} job-copilot document(s) into RAG.")
    elif args.cmd == "rag-query":
        print(json.dumps(query_job_rag(args.term, limit=args.limit), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
