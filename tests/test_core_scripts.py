"""Unit tests for core zero-dependency scripts in scripts/."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agent_telemetry
import audit_repo
import build_catalog
import concat_mcp
import dashboard
import eval_agents
import eval_rag
import graph_enrich
import hook_guard
import install
import job_copilot_log
import mcp_health
import project_brain
import rag_index
import rag_search
import skills_mcp
import sync_all


class TestAuditRepo(unittest.TestCase):
    def test_mask_secret_and_placeholder(self) -> None:
        sample = "sk_" + "1234567890abcdef"
        masked = audit_repo.mask_secret(sample)
        self.assertTrue(masked.startswith("sk_1"))
        self.assertIn("...", masked)
        self.assertTrue(audit_repo.is_placeholder("sk_<SUPOCLIP_API_KEY>", "Authorization: Bearer sk_<SUPOCLIP_API_KEY>"))
        real_val = "sk_" + "real_secret_value_12345"
        self.assertFalse(audit_repo.is_placeholder(real_val, f"token = {real_val}"))

    def test_check_secrets_detects_and_skips_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            safe_file = root / "safe.md"
            safe_file.write_text("Authorization: Bearer <TOKEN_HERE>\n", encoding="utf-8")
            bad_file = root / "leak.txt"
            bad_token = "sk_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
            bad_file.write_text(f"token={bad_token}\n", encoding="utf-8")

            findings = audit_repo.check_secrets(root, [safe_file, bad_file])
            self.assertEqual(len(findings), 1)
            self.assertIn("leak.txt", findings[0])


class TestBuildCatalog(unittest.TestCase):
    def test_parse_frontmatter_and_freshness(self) -> None:
        fm = build_catalog.parse_frontmatter(
            '---\nname: demo-skill\ndescription: |\n  Line one\n  Line two\n---\n# Body\n'
        )
        self.assertEqual(fm["name"], "demo-skill")
        self.assertEqual(fm["description"], "Line one Line two")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "development" / "demo-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: demo-skill\ndescription: Demo description\n---\n# Demo\n",
                encoding="utf-8",
            )
            out = root / "docs" / "catalog" / "catalog.json"
            catalog = build_catalog.build_catalog(root=root, output=out)
            self.assertEqual(catalog["counts"]["skills"], 1)
            self.assertTrue(build_catalog.is_catalog_fresh(root=root, output=out))

            (skill_dir / "SKILL.md").write_text(
                "---\nname: demo-skill\ndescription: Changed description\n---\n# Demo\n",
                encoding="utf-8",
            )
            self.assertFalse(build_catalog.is_catalog_fresh(root=root, output=out))


class TestRagEngine(unittest.TestCase):
    def test_index_and_search_sqlite_and_rrf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "ai-agents" / "demo-rag"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: demo-rag\ndescription: Hybrid RAG test\n---\n"
                "# Demo RAG\n\n## Vector Search\nUse pgvector with HNSW and BM25.\n",
                encoding="utf-8",
            )
            db_path = root / ".cache" / "rag_index.db"
            _, stats1 = rag_index.index_sqlite(root, db_path)
            self.assertEqual(stats1["indexed"], 1)

            _, stats2 = rag_index.index_sqlite(root, db_path)
            self.assertEqual(stats2["skipped"], 1)

            hits = rag_search.search_index(db_path, "pgvector HNSW", top_k=3, doc_type="skill")
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["doc_type"], "skill")

            fused = rag_search.reciprocal_rank_fusion(
                [{"path": "a.md", "section": "S1", "doc_type": "skill", "score": 10, "snippet": "a", "content": "a"}],
                [
                    {"path": "b.md", "section": "S2", "doc_type": "skill", "score": 0.9, "snippet": "b", "content": "b"},
                    {"path": "a.md", "section": "S1", "doc_type": "skill", "score": 0.8, "snippet": "a", "content": "a"},
                ],
                top_k=2,
            )
            self.assertEqual(fused[0]["path"], "a.md")


class TestBootstrapAndSyncAndMcp(unittest.TestCase):
    def test_bootstrap_dry_run_and_create(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample-app"
            dry = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "bootstrap_project.py"), "--name", "sample-app", "--type", "web", "--out", str(target), "--dry-run"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(dry.returncode, 0)
            self.assertFalse(target.exists())

            real = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "bootstrap_project.py"), "--name", "sample-app", "--type", "web", "--out", str(target)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(real.returncode, 0)
            self.assertTrue((target / "docs" / "brain" / "INDEX.md").is_file())

    def test_mcp_masking(self) -> None:
        secret_tok = "sk_" + "secret_1234567890"
        masked = mcp_health.mask_secrets(f"Authorization: Bearer {secret_tok}", [secret_tok])
        self.assertNotIn(secret_tok, masked)
        masked_url = mcp_health.mask_url("https://example.com/mcp?apiKey=secret123")
        self.assertNotIn("secret123", masked_url)
        self.assertIn("apiKey=", masked_url)

    def test_sync_all_agents_and_mcps(self) -> None:
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            agents_src = root / "custom-agents"
            agents_src.mkdir(parents=True)
            (agents_src / "demo-agent.md").write_text("# Demo Agent\n", encoding="utf-8")
            (root / "ai-agents" / "demo-skill").mkdir(parents=True)
            (root / "ai-agents" / "demo-skill" / "SKILL.md").write_text("---\nname: demo-skill\ndescription: d\n---\n", encoding="utf-8")
            (root / "mcps").mkdir(parents=True)
            (root / "mcps" / "mcp_template.json").write_text('{"mcpServers":{"demo":{}}}', encoding="utf-8")
            gem_mcp = root / "gem" / "mcp_config.json"
            gem_mcp.parent.mkdir(parents=True)
            gem_mcp.write_text('{"mcpServers":{"demo":{}}}', encoding="utf-8")

            with mock.patch.multiple(
                sync_all,
                REPO=root,
                GEM_AGENTS=root / "gem" / "agents",
                GEM_SKILLS=root / "gem" / "skills",
                AGENTS_CUSTOM=root / "agents_custom",
                GEM_MCP=gem_mcp,
            ):
                s_total, s_upd, s_err = sync_all.sync_skills()
                self.assertEqual((s_total, s_upd, s_err), (1, 1, []))
                total, errors = sync_all.sync_agents()
                self.assertEqual(total, 1)
                self.assertEqual(errors, [])
                self.assertEqual(sync_all.check_mcps(), [])

    def test_skills_mcp_and_graph_enrich(self) -> None:
        init_resp = skills_mcp.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "skiilstoias-mcp")
        list_resp = skills_mcp.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        tool_names = {t["name"] for t in list_resp["result"]["tools"]}
        self.assertIn("skills_rag_search", tool_names)
        self.assertIn("skills_catalog_lookup", tool_names)
        self.assertIn("skills_graph_query", tool_names)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gpath = root / "graph.json"
            gpath.write_text(
                '{"nodes":[{"id":"n1","label":"Agent: global-master-agent","source_file":"custom-agents/global-master-agent.md","community":1},'
                '{"id":"n2","label":"Skill: graphify","source_file":"ai-agents/graphify/SKILL.md","community":1}],'
                '"links":[{"source":"n1","target":"n2","relation":"uses_skill"}]}',
                encoding="utf-8",
            )
            gres = skills_mcp.graph_query("global-master-agent", max_nodes=10, graph_path=gpath)
            self.assertEqual(gres["seed_count"], 1)
            self.assertEqual(len(gres["nodes"]), 2)
            self.assertEqual(len(gres["edges"]), 1)

            db_path = root / "rag.db"
            (root / "ai-agents" / "graphify").mkdir(parents=True)
            (root / "ai-agents" / "graphify" / "SKILL.md").write_text("# graphify\ngraphify knowledge graph", encoding="utf-8")
            rag_index.index_sqlite(root, db_path)
            metrics = eval_rag.evaluate_rag(db_path, cases=[("graphify", "ai-agents/graphify/SKILL.md")], top_k=3)
            self.assertEqual(metrics["hits"], 1)

    def test_concat_mcp_protocol(self) -> None:
        init_resp = concat_mcp.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "concat-mcp")
        list_resp = concat_mcp.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        names = {t["name"] for t in list_resp["result"]["tools"]}
        self.assertIn("concat_call", names)
        self.assertIn("concat_project_list", names)
        with self.assertRaises(ValueError):
            concat_mcp.call_concat_rpc("invalid.method", token="dummy")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "custom-agents").mkdir(parents=True)
            (root / "mcps" / "supoclip").mkdir(parents=True)
            (root / "docs" / "brain").mkdir(parents=True)
            (root / "ai-agents" / "graphify").mkdir(parents=True)
            (root / "mcps" / "supoclip" / "README.md").write_text("# SupoClip\n", encoding="utf-8")
            (root / "ai-agents" / "graphify" / "SKILL.md").write_text("---\nname: graphify\ndescription: g\n---\n", encoding="utf-8")
            (root / "custom-agents" / "global-master-agent.md").write_text("Uses `supoclip` and `graphify`.\n", encoding="utf-8")
            (root / "docs" / "brain" / "INDEX.md").write_text("[[DECISIONS]]\n", encoding="utf-8")
            (root / "docs" / "brain" / "DECISIONS.md").write_text("# Decisions\n", encoding="utf-8")

            sem = graph_enrich.build_ecosystem_semantic(root)
            self.assertGreaterEqual(len(sem["nodes"]), 4)
            self.assertGreaterEqual(len(sem["edges"]), 3)

    def test_job_copilot_log_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            with mock.patch("pathlib.Path.home", return_value=fake_home):
                args = mock.Mock(
                    title="Full Stack Dev",
                    company="Acme",
                    platform="Solides",
                    track="Full-Stack",
                    lang="PT-BR",
                    model="Remoto",
                    score=88,
                    step="auto_apply",
                    status="Enviada",
                    url="https://example.com/job/1",
                    screenshot="",
                    error="",
                )
                log_file = job_copilot_log.log_event(args)
                self.assertTrue(log_file.exists())
                content = log_file.read_text(encoding="utf-8")
                self.assertIn("Full Stack Dev", content)
                self.assertIn("Enviada", content)

                learn_file = job_copilot_log.append_learning("Workday", "Check login state before filling steps")
                self.assertTrue(learn_file.exists())
                hits = job_copilot_log.query_job_rag("Workday")
                self.assertGreaterEqual(len(hits), 1)

    def test_project_brain_init_update_and_query(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp) / "sample-app"
            (app_dir / "src").mkdir(parents=True)
            (app_dir / "package.json").write_text(
                '{"name":"sample","scripts":{"dev":"next dev"},"dependencies":{"next":"16.0.0"}}',
                encoding="utf-8",
            )
            (app_dir / "src" / "page.tsx").write_text("export default function Page() {}", encoding="utf-8")

            res = project_brain.sync_brain(app_dir, learn="Rota principal fica em src/page.tsx", cmd_note="npm run dev")
            self.assertIn("next", res["stack"])
            self.assertTrue((app_dir / "docs" / "brain" / "ARCHITECTURE.md").exists())
            self.assertTrue((app_dir / "docs" / "brain" / "RUNBOOK.md").exists())
            self.assertTrue((app_dir / "docs" / "brain" / "LEARNINGS.md").exists())

            hits = project_brain.query_brain(app_dir, "page")
            self.assertGreaterEqual(len(hits), 1)

    def test_skills_read_skill_and_traversal_guard(self) -> None:
        res = skills_mcp.execute_tool("skills_read_skill", {"path": "brainstorming", "max_chars": 800})
        self.assertEqual(res["path"], "development/brainstorming/SKILL.md")
        self.assertIn("Brainstorming", res["content"])
        with self.assertRaises(ValueError):
            skills_mcp.read_skill("../outside.md")

    def test_agent_telemetry_handoff_and_report(self) -> None:
        norm = agent_telemetry.validate_handoff(
            {
                "from_agent": "planning-master-agent",
                "to_agent": "qa-testing-agent",
                "goal": "Run E2E suite",
                "status": "done",
                "run_id": "run-1",
                "iteration": 2,
                "verdict": "approved",
                "files_changed": ["src/app.py"],
                "checks_run": ["pytest"],
                "tokens_estimated": 1200,
            }
        )
        self.assertEqual(norm["status"], "done")
        self.assertEqual(norm["verdict"], "approved")
        self.assertEqual(norm["iteration"], 2)
        with self.assertRaises(ValueError):
            agent_telemetry.validate_handoff({"from_agent": "a", "to_agent": "b", "goal": "x", "status": "invalid"})
        with self.assertRaises(ValueError):
            agent_telemetry.validate_handoff(
                {"from_agent": "a", "to_agent": "b", "goal": "x", "status": "needs_review", "iteration": 4}
            )

        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "telemetry.jsonl"
            db_path = Path(tmp) / "runs.db"
            agent_telemetry.record_event("qa-testing-agent", "run_tests", "ok", 42.5, log_path, db_path=db_path, tokens_estimated=300)
            agent_telemetry.record_event("git-master-agent", "push", "ok", 15.0, log_path, db_path=db_path, tokens_estimated=150)
            agent_telemetry.record_handoff(norm, db_path=db_path)
            summary = agent_telemetry.summarize_telemetry(log_path)
            self.assertEqual(summary["total_events"], 2)
            self.assertEqual(summary["by_agent"]["qa-testing-agent"], 1)
            runs = agent_telemetry.query_runs(db_path=db_path)
            self.assertEqual(runs["total_events"], 2)
            self.assertEqual(runs["total_handoffs"], 1)
            self.assertEqual(runs["tokens_estimated_total"], 1650)

    def test_catalog_tokens_and_dashboard_payload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "development" / "demo-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("---\nname: demo-skill\ndescription: d\n---\n" + ("word " * 100), encoding="utf-8")
            out = root / "docs" / "catalog" / "catalog.json"
            cat = build_catalog.build_catalog(root=root, output=out)
            self.assertGreater(cat["items"][0]["estimated_tokens"], 50)
            self.assertGreater(cat["counts"]["estimated_tokens_total"], 50)
            dash = dashboard.build_dashboard_data(catalog_path=out, db_path=root / "runs.db", log_path=root / "t.jsonl")
            self.assertIn("counts", dash)
            self.assertIn("telemetry", dash)
            self.assertIn("top_heavy_items", dash)

    def test_eval_agents_routing(self) -> None:
        db_path = rag_search.DEFAULT_DB
        if not db_path.is_file():
            with tempfile.TemporaryDirectory() as tmp:
                tmp_db = Path(tmp) / "rag_index.db"
                rag_index.index_sqlite(REPO_ROOT, tmp_db)
                metrics = eval_agents.evaluate_agents(db_path=tmp_db)
        else:
            metrics = eval_agents.evaluate_agents(db_path=db_path)
        self.assertEqual(metrics["unrouted"], [])
        self.assertGreaterEqual(metrics["hit_rate"], 0.80)

    def test_install_profiles_and_plugin_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            core_skill = root / "development" / "brainstorming"
            extra_skill = root / "marketing" / "extra-skill"
            core_skill.mkdir(parents=True)
            extra_skill.mkdir(parents=True)
            (core_skill / "SKILL.md").write_text("---\nname: brainstorming\ndescription: core\n---\n", encoding="utf-8")
            (extra_skill / "SKILL.md").write_text("---\nname: extra-skill\ndescription: extra\n---\n", encoding="utf-8")

            agents_dir = root / "custom-agents"
            agents_dir.mkdir(parents=True)
            (agents_dir / "demo-agent.md").write_text("# Demo Agent\n", encoding="utf-8")

            rules_dir = root / "rules"
            rules_dir.mkdir(parents=True)
            (rules_dir / "global-ecosystem.md").write_text(
                "---\ntrigger: always_on\n---\n# Global Rule\n", encoding="utf-8"
            )

            plugin_dir = root / "plugin"
            plugin_dir.mkdir(parents=True)
            (plugin_dir / "plugin.json").write_text('{"name":"skiilstoias"}', encoding="utf-8")
            (plugin_dir / "hooks.json").write_text(
                '{"guard":{"PreToolUse":[{"matcher":"run_command","hooks":[{"type":"command","command":"{PYTHON} \\"{REPO_ROOT}/scripts/hook_guard.py\\" --mode pre-tool"}]}]}}',
                encoding="utf-8",
            )

            scripts_dir = root / "scripts"
            scripts_dir.mkdir(parents=True)
            (scripts_dir / "skills_mcp.py").write_text("# stub\n", encoding="utf-8")

            out_core = Path(tmp) / "out-core"
            out_full = Path(tmp) / "out-full"
            self.assertEqual(install.install_skills(root, out_core, preserve_categories=False, profile="core"), 1)
            self.assertTrue((out_core / "brainstorming" / "SKILL.md").is_file())
            self.assertFalse((out_core / "extra-skill").exists())
            self.assertEqual(install.install_skills(root, out_full, preserve_categories=False, profile="full"), 2)

            plugin_out = Path(tmp) / "plugin-out"
            install.install_plugin(root, plugin_out, profile="core")
            self.assertTrue((plugin_out / "plugin.json").is_file())
            agents_md = (plugin_out / "rules" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertFalse(agents_md.startswith("---"))
            self.assertIn("# Global Rule", agents_md)
            mcp_text = (plugin_out / "mcp_config.json").read_text(encoding="utf-8")
            self.assertIn('"skiilstoias-rag"', mcp_text)
            self.assertTrue((plugin_out / "skills" / "brainstorming" / "SKILL.md").is_file())
            self.assertFalse((plugin_out / "skills" / "extra-skill").exists())
            self.assertTrue((plugin_out / "agents" / "demo-agent.md").is_file())
            hooks_text = (plugin_out / "hooks.json").read_text(encoding="utf-8")
            self.assertNotIn("{PYTHON}", hooks_text)
            self.assertNotIn("{REPO_ROOT}", hooks_text)

    def test_hook_guard_safety_and_mcp_brain_telemetry(self) -> None:
        self.assertIsNotNone(hook_guard.check_command_safety("rm -rf /"))
        self.assertIsNotNone(hook_guard.check_command_safety("git push --force origin main"))
        self.assertIsNone(hook_guard.check_command_safety("git status"))
        report = skills_mcp.execute_tool("skills_telemetry_report", {})
        self.assertIn("total_events", report)
        brain_hits = skills_mcp.execute_tool("skills_project_brain_query", {"query": "SkiilsToIAs", "limit": 2})
        self.assertIsInstance(brain_hits, list)

    def test_telemetry_v2_real_tokens_and_full_dashboard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "runs.db"
            log_path = root / "telemetry.jsonl"
            settings_path = root / "settings.json"
            cat_path = root / "catalog.json"
            cat_path.write_text(
                '{"counts":{"total":2,"skills":1,"agents":1,"mcps":0,"estimated_tokens_total":9500},'
                '"categories":["ai-agents"],"items":['
                '{"name":"heavy-skill","type":"skill","category":"ai-agents","path":"ai-agents/heavy/SKILL.md","estimated_tokens":9000},'
                '{"name":"global-master-agent","type":"agent","category":"agents","path":"custom-agents/global-master-agent.md","estimated_tokens":500}'
                ']}',
                encoding="utf-8",
            )
            agent_telemetry.record_event(
                "global-master-agent",
                "orchestrate",
                "ok",
                125.0,
                log_path=log_path,
                db_path=db_path,
                run_id="r-1",
                tokens_estimated=0,
                tokens_is_estimate=False,
                model="gemini-2.5-pro",
                input_tokens=1000,
                output_tokens=200,
                cost_usd=0.0033,
            )
            ho = agent_telemetry.record_handoff(
                {
                    "from_agent": "global-master-agent",
                    "to_agent": "qa-testing-agent",
                    "goal": "Check layout",
                    "status": "blocked",
                    "run_id": "r-1",
                    "iteration": 3,
                    "verdict": "rework",
                    "tokens_estimated": 2400,
                    "model": "gemini-2.5-pro",
                    "findings": ["overflow"],
                    "files_changed": ["src/App.tsx"],
                },
                db_path=db_path,
            )
            self.assertEqual(ho["model"], "gemini-2.5-pro")
            runs = agent_telemetry.query_runs(db_path=db_path)
            self.assertFalse(runs["recent_events"][0]["tokens_is_estimate"])
            self.assertEqual(runs["recent_events"][0]["input_tokens"], 1000)
            self.assertEqual(runs["recent_handoffs"][0]["files_changed"], ["src/App.tsx"])

            live = dashboard.build_full_telemetry_payload(
                mode="live",
                catalog_path=cat_path,
                db_path=db_path,
                log_path=log_path,
                settings_path=settings_path,
                antigravity_root=root / "no-ag",
                claude_root=root / "no-cl",
            )
            self.assertEqual(live["periods"]["all"]["real_tokens"], 1200)
            self.assertEqual(live["periods"]["all"]["estimated_tokens"], 2400)
            self.assertFalse(live["session_logs"]["claude"]["available"])
            alert_ids = {a["id"] for a in live["alerts"]}
            self.assertIn("high_context_catalog", alert_ids)
            self.assertIn("max_rework_reached", alert_ids)

            demo = dashboard.build_full_telemetry_payload(
                mode="demo",
                catalog_path=cat_path,
                db_path=db_path,
                log_path=log_path,
                settings_path=settings_path,
                antigravity_root=root / "no-ag",
                claude_root=root / "no-cl",
            )
            self.assertEqual(demo["mode"], "demo")
            self.assertGreater(demo["periods"]["all"]["real_tokens"], 0)
            self.assertGreaterEqual(len(demo["orchestrator_vs_subagents"]), 2)



if __name__ == "__main__":
    unittest.main()
