#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
🚀 INSTALADOR AUTOMÁTICO DE SKILLS, AGENTES E MCPS - SkiilsToIAs
Desenvolvido por Henrique Bezerra Dos Santos (@Henrique1601)
Compatível com Windows, macOS e Linux
Suporta: Antigravity / Gemini CLI, Claude Code, Cursor IDE, Codex, Windsurf
=============================================================================
"""

import os
import sys
import json
import shutil
import platform
import argparse
from pathlib import Path

# Garantir UTF-8 no stdout/stderr do Windows PowerShell/CMD
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

REPO_CATEGORIES = [
    "ai-agents",
    "backend-database",
    "business-management",
    "career",
    "design",
    "development",
    "devops-cloud",
    "documents-productivity",
    "marketing",
    "seo",
    "utilities",
]

CORE_SKILLS: set[str] = {
    "brainstorming",
    "brandkit",
    "grill-me",
    "grill-with-docs",
    "architecture",
    "architecture-decision-records",
    "context7-mcp",
    "obsidian-vault",
    "caveman",
    "caveman-commit",
    "caveman-review",
    "code-review",
    "agent-browser",
    "browser-qa",
    "lighthouse",
    "deploy-to-vercel",
    "security-review",
    "accidental-data-loss-prevention",
    "verification-loop",
    "tdd-workflow",
    "design-taste-frontend",
    "ui-ux-pro-max",
    "write-spec",
    "search-first",
    "repo-scan",
    "graphify",
    "coding-standards",
    "error-handling",
    "postgres-patterns",
    "database-migrations",
    "typesafe-ai",
    "production-audit",
    "seo-audit",
    "ponytail",
}

DEV_CATEGORIES = (
    "ai-agents",
    "backend-database",
    "design",
    "development",
    "devops-cloud",
    "utilities",
)

CORE_MCPS = {
    "prospector-crm": {
        "url": "https://api-prospector-delta.vercel.app/api/mcp",
        "headers": {
            "Authorization": "Bearer SUA_CHAVE_PROSPECTOR_CRM_AQUI"
        }
    },
    "chrome-devtools-mcp": {
        "command": "npx",
        "args": ["-y", "chrome-devtools-mcp@latest"]
    },
    "mcp-server-neon": {
        "command": "npx",
        "args": ["-y", "mcp-remote", "https://mcp.neon.tech/sse"]
    },
    "notion-mcp-server": {
        "command": "npx",
        "args": ["-y", "@notionhq/notion-mcp-server"],
        "env": {
            "OPENAPI_MCP_HEADERS": "{\"Authorization\": \"Bearer SUA_NOTION_INTEGRATION_KEY\", \"Notion-Version\": \"2022-06-28\"}"
        }
    },
    "rea": {
        "command": "npx",
        "args": ["-y", "rea-agents@6.0.0", "mcp"]
    },
    "buffer": {
        "serverUrl": "https://mcp.buffer.com/mcp"
    },
    "apollo": {
        "serverUrl": "https://mcp.apollo.io/mcp"
    },
    "github": {
        "serverUrl": "https://api.githubcopilot.com/mcp/",
        "headers": {
            "Authorization": "Bearer SUA_CHAVE_GITHUB_PAT_AQUI"
        }
    },
    "playwright": {
        "command": "npx",
        "args": ["-y", "@playwright/mcp@latest"]
    },
    "brightdata": {
        "serverUrl": "https://mcp.brightdata.com/mcp?token=SEU_TOKEN_BRIGHTDATA_AQUI"
    },
    "magicuidesign-mcp": {
        "command": "npx",
        "args": ["-y", "@magicuidesign/mcp@latest"]
    },
    "desktop-commander": {
        "command": "npx",
        "args": ["-y", "@wonderwhy-er/desktop-commander@latest"]
    },
    "Prisma-Remote": {
        "command": "npx",
        "args": ["-y", "mcp-remote", "https://mcp.prisma.io/mcp"]
    },
    "google-maps": {
        "command": "npx",
        "args": ["-y", "@cablate/mcp-google-map", "--stdio"],
        "env": {"GOOGLE_MAPS_API_KEY": "SUA_CHAVE_API_GOOGLE_MAPS"}
    },
    "vercel": {
        "command": "npx",
        "args": ["-y", "mcp-remote", "https://mcp.vercel.com"]
    },
    "netlify": {
        "command": "npx",
        "args": ["-y", "@netlify/mcp"]
    },
    "mongodb-atlas-mcp-remote": {
        "command": "npx",
        "args": ["-y", "mongodb-atlas-mcp-remote@latest"],
        "env": {
            "MDB_MCP_API_CLIENT_ID": "SEU_CLIENT_ID_ATLAS",
            "MDB_MCP_API_CLIENT_SECRET": "SEU_CLIENT_SECRET_ATLAS"
        }
    },
    "browserstack": {
        "serverUrl": "https://mcp.browserstack.com/mcp"
    },
    "drawio": {
        "command": "npx",
        "args": ["-y", "@next-ai-drawio/mcp-server@latest"]
    },
    "mcp-server-linkedin": {
        "command": "uvx",
        "args": ["mcp-server-linkedin@latest"],
        "env": {"UV_HTTP_TIMEOUT": "300"}
    },
    "solides-vagas": {
        "serverUrl": "https://mcp.solides.com.br/ats/candidate"
    },
    "lovable": {
        "serverUrl": "https://mcp.lovable.dev"
    }
}

OPTIONAL_LOCAL_MCPS = {
    "shots-studio": {
        "command": "node",
        "args": [
            "--experimental-strip-types",
            "c:\\Users\\Public\\Downloads\\shots-studio\\mcp-server\\index.ts"
        ]
    },
    "ai-memory": {
        "serverUrl": "http://127.0.0.1:49374/mcp",
        "timeout": 5000
    },
    "youtube-music-server": {
        "command": "node",
        "args": ["c:\\caminho\\para\\youtube-music-server\\build\\index.js"]
    },
    "spotify": {
        "command": "uv",
        "args": [
            "--directory",
            "c:\\caminho\\para\\spotify-mcp",
            "run",
            "spotify-mcp"
        ],
        "env": {
            "SPOTIFY_CLIENT_ID": "SEU_CLIENT_ID_SPOTIFY",
            "SPOTIFY_CLIENT_SECRET": "SEU_CLIENT_SECRET_SPOTIFY",
            "SPOTIFY_REDIRECT_URI": "http://127.0.0.1:8080/callback"
        }
    },
    "openscreen": {
        "serverUrl": "http://127.0.0.1:47821/mcp",
        "headers": {
            "Authorization": "Bearer "
        }
    },
    "botprogracraft": {
        "command": "node",
        "args": ["C:/Users/Public/Downloads/BotPrograCraft/packages/mcp-server/dist/index.js"]
    },
}

DEFAULT_MCPS = {**CORE_MCPS, **OPTIONAL_LOCAL_MCPS}


def print_banner():
    print("""
================================================================================
     🧠 SkiilsToIAs - Instalador Multiplataforma de Skills, Agentes & MCPs
          Desenvolvido por Henrique Bezerra Dos Santos (@Henrique1601)
================================================================================
    """)


def get_paths():
    home = Path.home()
    is_windows = platform.system() == "Windows"
    
    paths = {
        "gemini_skills": home / ".gemini" / "config" / "skills",
        "gemini_agents": home / ".gemini" / "config" / "agents",
        "gemini_mcp": home / ".gemini" / "config" / "mcp_config.json",
        "gemini_plugin": home / ".gemini" / "config" / "plugins" / "skiilstoias",
        
        "claude_skills": home / ".claude" / "skills",
        "claude_desktop_config": (
            home / "AppData" / "Roaming" / "Claude" / "claude_desktop_config.json"
            if is_windows
            else home / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
        ),
        
        "cursor_skills": home / ".cursor" / "skills",
        "openclaw_skills": home / ".openclaw" / "skills",
        "codex_skills": home / ".codex" / "skills",
    }
    return paths


def copy_tree_safe(src: Path, dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    copied = 0
    for root, dirs, files in os.walk(src):
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for f in files:
            src_file = Path(root) / f
            dst_file = target_dir / f
            shutil.copy2(src_file, dst_file)
            copied += 1
    return copied


def _strip_frontmatter(text: str) -> str:
    """Remove leading YAML frontmatter block from markdown text if present."""
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            return parts[2].lstrip("\r\n")
    return text


def install_skills(repo_root: Path, target_dir: Path, preserve_categories: bool = True, profile: str = "full"):
    print(f"\n📦 Instalando Skills (profile={profile}) em: {target_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)
    total_skills = 0
    categories = DEV_CATEGORIES if profile == "dev" else REPO_CATEGORIES

    for cat in categories:
        src_cat = repo_root / cat
        if not src_cat.is_dir():
            continue

        for skill_file in src_cat.glob("**/SKILL.md"):
            skill_dir = skill_file.parent
            if profile == "core" and skill_dir.name not in CORE_SKILLS:
                continue
            if preserve_categories:
                rel = skill_dir.relative_to(src_cat)
                dest_skill = target_dir / cat / rel
            else:
                dest_skill = target_dir / skill_dir.name

            copy_tree_safe(skill_dir, dest_skill)
            total_skills += 1

    print(f"   ✅ {total_skills} skills instaladas (profile={profile}) com sucesso!")
    return total_skills


def install_plugin(repo_root: Path, target_dir: Path, profile: str = "core") -> Path:
    """Build and install the native Antigravity plugin bundle."""
    print(f"\n🧩 Instalando Plugin Antigravity (profile={profile}) em: {target_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)

    manifest_src = repo_root / "plugin" / "plugin.json"
    if not manifest_src.is_file():
        raise FileNotFoundError(f"Manifesto do plugin não encontrado: {manifest_src}")
    shutil.copy2(manifest_src, target_dir / "plugin.json")

    logo_src = repo_root / "assets" / "logo.png"
    if logo_src.is_file():
        logo_dst = target_dir / "assets" / "logo.png"
        logo_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(logo_src, logo_dst)

    rule_src = repo_root / "rules" / "global-ecosystem.md"
    if rule_src.is_file():
        rule_dst = target_dir / "rules" / "AGENTS.md"
        rule_dst.parent.mkdir(parents=True, exist_ok=True)
        cleaned_rule = _strip_frontmatter(rule_src.read_text(encoding="utf-8"))
        rule_dst.write_text(cleaned_rule, encoding="utf-8")

    hooks_src = repo_root / "plugin" / "hooks.json"
    if hooks_src.is_file():
        rendered_hooks = (
            hooks_src.read_text(encoding="utf-8")
            .replace("{PYTHON}", sys.executable.replace("\\", "/"))
            .replace("{REPO_ROOT}", str(repo_root.resolve()).replace("\\", "/"))
        )
        json.loads(rendered_hooks)
        (target_dir / "hooks.json").write_text(rendered_hooks, encoding="utf-8")

    mcp_payload = {
        "mcpServers": {
            "skiilstoias-rag": {
                "command": sys.executable,
                "args": [str((repo_root / "scripts" / "skills_mcp.py").resolve())],
            }
        }
    }
    (target_dir / "mcp_config.json").write_text(
        json.dumps(mcp_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    install_skills(repo_root, target_dir / "skills", preserve_categories=False, profile=profile)

    agents_src = repo_root / "custom-agents"
    if agents_src.is_dir():
        agents_dst = target_dir / "agents"
        agents_dst.mkdir(parents=True, exist_ok=True)
        agent_count = 0
        for item in sorted(agents_src.glob("*.md")):
            if item.name.lower() in ("readme.md", "prompts_motion_social.md"):
                continue
            shutil.copy2(item, agents_dst / item.name)
            agent_count += 1
        print(f"   ✅ {agent_count} agentes incluídos no plugin!")

    print(f"   ✅ Plugin Antigravity pronto em: {target_dir}")
    return target_dir


def install_custom_agents(repo_root: Path, target_dir: Path):
    src_agents = repo_root / "custom-agents"
    if not src_agents.is_dir():
        return 0

    print(f"\n👑 Instalando Agentes Customizados em: {target_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)
    count = 0

    for item in src_agents.iterdir():
        if item.is_file() and item.suffix == ".md" and item.name.lower() != "readme.md":
            shutil.copy2(item, target_dir / item.name)
            count += 1
        elif item.is_dir() and (item / "SKILL.md").exists():
            copy_tree_safe(item, target_dir / item.name)
            count += 1

    print(f"   ✅ {count} agentes customizados instalados!")
    return count


def prune_skills_for_profile(repo_root: Path, target_dir: Path, profile: str) -> int:
    """Remove repo-categorized skills from target_dir that are outside the chosen profile."""
    if profile == "full" or not target_dir.is_dir():
        return 0
    allowed_cats = DEV_CATEGORIES if profile == "dev" else REPO_CATEGORIES
    keep: set[str] = set()
    repo_skills: set[str] = set()
    for cat in REPO_CATEGORIES:
        cat_dir = repo_root / cat
        if not cat_dir.is_dir():
            continue
        for skill_file in cat_dir.glob("*/SKILL.md"):
            name = skill_file.parent.name
            repo_skills.add(name)
            if profile == "core" and name in CORE_SKILLS:
                keep.add(name)
            elif profile == "dev" and cat in allowed_cats:
                keep.add(name)
    removed = 0
    for child in target_dir.iterdir():
        if child.is_dir() and child.name in repo_skills and child.name not in keep:
            shutil.rmtree(child)
            removed += 1
    print(f"   🧹 {removed} skills fora do profile={profile} removidas de {target_dir}")
    return removed


def update_mcp_config(
    config_file: Path,
    core_only: bool = False,
    prune_broken_templates: bool = False,
):
    print(f"\n🔌 Configurando Servidores MCP em: {config_file}")
    config_file.parent.mkdir(parents=True, exist_ok=True)

    data = {}
    if config_file.is_file():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"   ⚠️ Aviso ao ler {config_file}: {e}. Criando novo arquivo.")
            data = {}

    if "mcpServers" not in data or not isinstance(data["mcpServers"], dict):
        data["mcpServers"] = {}

    source_mcps = CORE_MCPS if core_only else DEFAULT_MCPS
    added = 0
    updated = 0
    for server_name, server_conf in source_mcps.items():
        if server_name not in data["mcpServers"]:
            data["mcpServers"][server_name] = server_conf
            added += 1
        else:
            updated += 1

    pruned = 0
    if prune_broken_templates:
        for server_name in list(OPTIONAL_LOCAL_MCPS.keys()):
            conf = data["mcpServers"].get(server_name)
            if not isinstance(conf, dict):
                continue
            args_list = conf.get("args") or []
            if not isinstance(args_list, list):
                continue
            args_joined = " ".join(str(a) for a in args_list).lower()
            if "c:\\caminho\\para\\" in args_joined or "users\\public\\downloads\\" in args_joined or "users/public/downloads/" in args_joined:
                del data["mcpServers"][server_name]
                pruned += 1

    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"   ✅ MCP atualizado: {added} adicionados, {updated} mantidos, {pruned} templates quebrados removidos.")


def main():
    print_banner()

    script_dir = Path(__file__).resolve().parent
    repo_root = script_dir.parent if script_dir.name.lower() == "scripts" else script_dir

    if not (repo_root / "ai-agents").exists() and not (repo_root / "README.md").exists():
        print(f"❌ Erro: Não foi possível localizar a raiz do repositório em: {repo_root}")
        sys.exit(1)

    print(f"📍 Raiz do repositório identificada: {repo_root.resolve()}")

    parser = argparse.ArgumentParser(description="Instalador Automático de Skills e MCPs")
    parser.add_argument("--all", action="store_true", help="Instala para todos os clientes compatíveis detectados")
    parser.add_argument("--gemini", action="store_true", help="Instala apenas para Antigravity / Gemini CLI")
    parser.add_argument("--claude", action="store_true", help="Instala apenas para Claude Code e Claude Desktop")
    parser.add_argument("--mcp-only", action="store_true", help="Instala apenas as configurações de servidores MCP")
    parser.add_argument("--skills-only", action="store_true", help="Instala apenas as skills")
    parser.add_argument("--with-hook", action="store_true", help="Instala o hook git pre-commit (audit_repo + catalog check)")
    parser.add_argument(
        "--profile",
        choices=["core", "dev", "full"],
        default="full",
        help="Perfil de instalação de skills: core (Kit Universal Top 21), dev (categorias de engenharia) ou full (todas)",
    )
    parser.add_argument(
        "--plugin",
        action="store_true",
        help="Instala/atualiza o bundle de plugin nativo do Antigravity em ~/.gemini/config/plugins/skiilstoias",
    )
    parser.add_argument(
        "--core-mcps-only",
        action="store_true",
        help="Instala apenas CORE_MCPS e remove entradas opcionais com caminhos de template quebrados",
    )
    parser.add_argument(
        "--prune-skills",
        action="store_true",
        help="Remove skills categorizadas fora do --profile selecionado (nunca remove skills de custom-agents)",
    )
    args = parser.parse_args()

    default_all = not (args.gemini or args.claude or args.mcp_only or args.skills_only or args.plugin)
    paths = get_paths()

    # 1. Antigravity / Gemini CLI
    if default_all or args.all or args.gemini:
        if not args.mcp_only:
            install_skills(repo_root, paths["gemini_skills"], preserve_categories=False, profile=args.profile)
            if args.prune_skills:
                prune_skills_for_profile(repo_root, paths["gemini_skills"], args.profile)
            install_custom_agents(repo_root, paths["gemini_agents"])
            install_custom_agents(repo_root, Path.home() / ".agents" / "custom-agents")
        if not args.skills_only:
            update_mcp_config(
                paths["gemini_mcp"],
                core_only=args.core_mcps_only,
                prune_broken_templates=args.core_mcps_only,
            )

    # 2. Claude Code & Claude Desktop
    if default_all or args.all or args.claude:
        if not args.mcp_only:
            install_skills(repo_root, paths["claude_skills"], preserve_categories=False, profile=args.profile)
            if args.prune_skills:
                prune_skills_for_profile(repo_root, paths["claude_skills"], args.profile)
        if not args.skills_only and paths["claude_desktop_config"].parent.exists():
            update_mcp_config(
                paths["claude_desktop_config"],
                core_only=args.core_mcps_only,
                prune_broken_templates=args.core_mcps_only,
            )

    # 3. Cursor & OpenClaw
    if default_all or args.all:
        if not args.mcp_only:
            install_skills(repo_root, paths["openclaw_skills"], preserve_categories=False, profile=args.profile)

    # 4. Native Antigravity Plugin Bundle
    if args.plugin:
        install_plugin(repo_root, paths["gemini_plugin"], profile=args.profile)

    if args.with_hook and (repo_root / ".git" / "hooks").is_dir():
        from sync_all import install_pre_commit_hook
        hook_path = install_pre_commit_hook(repo_root)
        print(f"\n🪝 Hook pre-commit instalado em: {hook_path}")

    print("\n" + "=" * 80)
    print("✨ INSTALAÇÃO E ATUALIZAÇÃO CONCLUÍDAS COM SUCESSO!")
    print("================================================================================")
    print("👉 Suas IAs (Antigravity, Claude, Cursor) já estão com skills, 27 agentes e MCPs ativos!")
    print("👉 Chame 'global-master-agent' ou 'skills-orchestrator' para começar qualquer projeto.")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
