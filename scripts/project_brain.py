#!/usr/bin/env python3
"""Project Brain & Auto-Learn helper: maps any app's stack, runbook, learnings, and local FTS5 index."""

from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "dist",
    "build",
    "__pycache__",
    ".cache",
    "venv",
    ".venv",
    ".netlify",
    ".vercel",
}

KEY_DIRS = ("src", "app", "pages", "components", "lib", "api", "scripts", "tests", "prisma", "supabase")


def _detect_stack(project: Path) -> tuple[list[str], list[str], list[str]]:
    stack: list[str] = []
    commands: list[str] = []
    dirs_found: list[str] = [d for d in KEY_DIRS if (project / d).is_dir()]

    pkg_path = project / "package.json"
    if pkg_path.exists():
        try:
            pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            for name in ("next", "react", "vue", "vite", "tailwindcss", "typescript", "prisma", "playwright", "electron"):
                if name in deps:
                    stack.append(name)
            for k, v in pkg.get("scripts", {}).items():
                commands.append(f"`npm run {k}` -> `{v}`")
        except Exception:
            stack.append("node (package.json)")

    if (project / "pyproject.toml").exists() or (project / "requirements.txt").exists():
        stack.append("python")
        if (project / "tests").is_dir():
            commands.append("`python -m unittest discover -s tests -v`")
    if (project / "Cargo.toml").exists():
        stack.append("rust")
        commands.append("`cargo test`")
    if (project / "go.mod").exists():
        stack.append("go")
        commands.append("`go test ./...`")
    if (project / "Dockerfile").exists():
        stack.append("docker")

    return stack or ["generic"], commands, dirs_found


def _list_top_files(project: Path, limit: int = 40) -> list[str]:
    results: list[str] = []
    for p in sorted(project.rglob("*")):
        if any(part in IGNORE_DIRS for part in p.parts):
            continue
        if p.is_file() and p.suffix.lower() in {".ts", ".tsx", ".js", ".jsx", ".py", ".go", ".rs", ".md", ".json", ".sql"}:
            results.append(p.relative_to(project).as_posix())
            if len(results) >= limit:
                break
    return results


def _rebuild_fts(project: Path) -> int:
    cache_dir = project / ".cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    db_path = cache_dir / "project_brain.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("DROP TABLE IF EXISTS brain_docs")
        conn.execute("CREATE VIRTUAL TABLE brain_docs USING fts5(path, content)")
        files: list[Path] = []
        brain_dir = project / "docs" / "brain"
        if brain_dir.is_dir():
            files.extend(sorted(brain_dir.glob("*.md")))
        readme = project / "README.md"
        if readme.exists():
            files.append(readme)

        count = 0
        for f in files:
            rel = f.relative_to(project).as_posix()
            text = f.read_text(encoding="utf-8", errors="replace")
            conn.execute("INSERT INTO brain_docs(path, content) VALUES (?, ?)", (rel, text))
            count += 1
        conn.commit()
        return count
    finally:
        conn.close()


def sync_brain(project: Path, learn: str | None = None, cmd_note: str | None = None) -> dict[str, object]:
    brain_dir = project / "docs" / "brain"
    brain_dir.mkdir(parents=True, exist_ok=True)

    stack, commands, dirs_found = _detect_stack(project)
    top_files = _list_top_files(project)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    index_path = brain_dir / "INDEX.md"
    if not index_path.exists():
        index_path.write_text(
            f"# Project Brain — {project.name}\n\n"
            f"- [[ARCHITECTURE]] — Stack, pastas e mapa de arquivos\n"
            f"- [[RUNBOOK]] — Como rodar, testar e verificar o app\n"
            f"- [[LEARNINGS]] — Decisões, correções e aprendizados contínuos\n",
            encoding="utf-8",
        )

    arch_lines = [
        f"# Architecture Map — {project.name}",
        f"_Atualizado em: {now}_",
        "",
        f"- **Stack detectada:** {', '.join(stack)}",
        f"- **Pastas principais:** {', '.join(dirs_found) if dirs_found else 'raiz'}",
        "",
        "## Arquivos mapeados (amostra)",
        *[f"- `{f}`" for f in top_files],
    ]
    (brain_dir / "ARCHITECTURE.md").write_text("\n".join(arch_lines) + "\n", encoding="utf-8")

    runbook_path = brain_dir / "RUNBOOK.md"
    runbook_lines = [
        f"# Runbook — {project.name}",
        f"_Atualizado em: {now}_",
        "",
        "## Comandos detectados",
        *([f"- {c}" for c in commands] if commands else ["- Nenhum script automático detectado."]),
    ]
    if cmd_note:
        runbook_lines.extend(["", "## Nota operacional", f"- `{cmd_note}`"])
    runbook_path.write_text("\n".join(runbook_lines) + "\n", encoding="utf-8")

    learnings_path = brain_dir / "LEARNINGS.md"
    if not learnings_path.exists():
        learnings_path.write_text(f"# Learnings — {project.name}\n\n", encoding="utf-8")
    if learn:
        with learnings_path.open("a", encoding="utf-8") as fh:
            fh.write(f"- **[{now}]** {learn}\n")

    indexed = _rebuild_fts(project)
    return {"project": str(project), "stack": stack, "indexed_docs": indexed}


def query_brain(project: Path, term: str, limit: int = 5) -> list[dict[str, str]]:
    db_path = project / ".cache" / "project_brain.db"
    if not db_path.exists():
        sync_brain(project)
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT path, snippet(brain_docs, 1, '[', ']', '...', 24) "
            "FROM brain_docs WHERE brain_docs MATCH ? LIMIT ?",
            (term, limit),
        ).fetchall()
        return [{"path": r[0], "snippet": r[1]} for r in rows]
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Project Brain & Auto-Learn manager")
    sub = parser.add_subparsers(dest="cmd", required=True)

    for action in ("init", "update"):
        p = sub.add_parser(action, help=f"{action} project brain docs and FTS5 index")
        p.add_argument("--project", default=".", help="Path to target app/project")
        p.add_argument("--learn", default=None, help="Learning or decision to append to LEARNINGS.md")
        p.add_argument("--cmd-note", default=None, help="Operational command note for RUNBOOK.md")

    pq = sub.add_parser("query", help="Query a project's local FTS5 brain index")
    pq.add_argument("term", help="Search query")
    pq.add_argument("--project", default=".", help="Path to target app/project")
    pq.add_argument("--limit", type=int, default=5)

    args = parser.parse_args()
    project = Path(args.project).resolve()

    if args.cmd in ("init", "update"):
        res = sync_brain(project, learn=args.learn, cmd_note=args.cmd_note)
        print(json.dumps(res, ensure_ascii=False))
        return 0

    hits = query_brain(project, args.term, limit=args.limit)
    print(json.dumps(hits, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
