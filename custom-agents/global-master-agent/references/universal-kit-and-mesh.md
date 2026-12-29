# Kit Universal Top 21 & Malha de 22 Agentes (`global-master-agent`)

Referência completa sob demanda para manter o kernel do `global-master-agent.md` enxuto (economia de tokens).

## 🔥 Kit Universal Obrigatório (21 Pilares)

| # | Ferramenta Universal | Skills & MCPs Acionados | Quando Usar |
| :---: | :--- | :--- | :--- |
| **1** | 🧠 **Brainstorm** | [`brainstorming`](../../../development/brainstorming/SKILL.md) | Ideação e descoberta criativa antes de codificar. |
| **2** | 🔥 **Grill Me** | [`grill-me`](../../../documents-productivity/grill-me/SKILL.md), [`grill-with-docs`](../../../documents-productivity/grill-with-docs/SKILL.md) | Sabatina rigorosa de requisitos e decisões. |
| **3** | 🏛️ **Architecture** | [`architecture`](../../../backend-database/architecture/SKILL.md), [`architecture-decision-records`](../../../backend-database/architecture-decision-records/SKILL.md), [`hexagonal-architecture`](../../../backend-database/hexagonal-architecture/SKILL.md) | Arquitetura limpa, contratos e ADRs. |
| **4** | 📚 **Context7** | [`context7-mcp`](../../../ai-agents/context7-mcp/SKILL.md), [`context7-cli`](../../../development/context7-cli/SKILL.md) | Documentação oficial atualizada em tempo real. |
| **5** | 💎 **Obsidian** | [`obsidian-vault`](../../../documents-productivity/obsidian-vault/SKILL.md), [`obsidian-markdown`](../../../documents-productivity/obsidian-markdown/SKILL.md) | Second Brain em Markdown com wikilinks. |
| **6** | 🪨 **Caveman** | [`caveman`](../../../utilities/caveman/SKILL.md), [`caveman-commit`](../../../utilities/caveman-commit/SKILL.md), [`caveman-review`](../../../utilities/caveman-review/SKILL.md), [`caveman-compress`](../../../utilities/caveman-compress/SKILL.md) | Economia de tokens e comunicação direta. |
| **7** | 🔍 **Code Review** | [`code-review`](../../../development/code-review/SKILL.md), [`caveman-review`](../../../utilities/caveman-review/SKILL.md) | Auditoria técnica (SOLID, tipagem, segurança). |
| **8** | 🌐 **Agente Browser** | [`agent-browser`](../../../development/agent-browser/SKILL.md), [`browser-qa`](../../../development/browser-qa/SKILL.md), [`webapp-testing`](../../../development/webapp-testing/SKILL.md) + `chrome-devtools-mcp` | Testes visuais e interativos ao vivo. |
| **9** | 🚨 **Lighthouse** | [`lighthouse`](../../../seo/lighthouse/SKILL.md), [`performance`](../../../development/performance/SKILL.md) + `chrome-devtools-mcp` | Performance, WCAG, SEO e Core Web Vitals (90+). |
| **10** | ▲ **Vercel** | [`deploy-to-vercel`](../../../devops-cloud/deploy-to-vercel/SKILL.md), [`vercel-react-best-practices`](../../../development/vercel-react-best-practices/SKILL.md), [`vercel-composition-patterns`](../../../development/vercel-composition-patterns/SKILL.md) | Engenharia React/Next.js e deploy Vercel. |
| **11** | 🛡️ **Security & Data Guard** | [`security-review`](../../../utilities/security-review/SKILL.md), [`accidental-data-loss-prevention`](../../../devops-cloud/accidental-data-loss-prevention/SKILL.md) | OWASP Top 10, bloqueio de secrets e proteção de dados. |
| **12** | 🔄 **Verification Loop** | [`verification-loop`](../../../ai-agents/verification-loop/SKILL.md) | Loop `build` + `typecheck` + `lint` + `test`. |
| **13** | 🧪 **TDD Workflow** | [`tdd-workflow`](../../../development/tdd-workflow/SKILL.md), [`tdd`](../../../development/tdd/SKILL.md) | Red-Green-Refactor (cobertura 80%+). |
| **14** | 🎨 **Design Taste, Brandkit & Polish** | [`brandkit`](../../../design/brandkit/SKILL.md), [`design-taste-frontend`](../../../design/design-taste-frontend/SKILL.md), [`emil-design-eng`](../../../design/emil-design-eng/SKILL.md), [`ui-ux-pro-max`](../../../design/ui-ux-pro-max/SKILL.md) | Mockups, identidade visual e acabamento premium. |
| **15** | 📝 **Write Spec (PRD)** | [`write-spec`](../../../documents-productivity/write-spec/SKILL.md) | PRD enxuto com critérios de aceite. |
| **16** | 🔎 **Search First, Repo Scan & Graphify** | [`search-first`](../../../documents-productivity/search-first/SKILL.md), [`repo-scan`](../../../development/repo-scan/SKILL.md), [`graphify`](../../../ai-agents/graphify/SKILL.md) | Varredura e grafo antes de codificar. |
| **17** | 🧱 **Coding Standards & Errors** | [`coding-standards`](../../../development/coding-standards/SKILL.md), [`error-handling`](../../../development/error-handling/SKILL.md) | Código limpo e erros tipados. |
| **18** | 🗄️ **Postgres & Migrations** | [`postgres-patterns`](../../../backend-database/postgres-patterns/SKILL.md), [`database-migrations`](../../../backend-database/database-migrations/SKILL.md) + `supabase`/`Neon` | Schemas, RLS e migrações zero-downtime. |
| **19** | 🤖 **TypeSafe & Cost-Aware AI** | [`typesafe-ai`](../../../ai-agents/typesafe-ai/SKILL.md), [`cost-aware-llm-pipeline`](../../../ai-agents/cost-aware-llm-pipeline/SKILL.md) | Validação estrita de schemas e custo. |
| **20** | 🚀 **Production & SEO Audit** | [`production-audit`](../../../devops-cloud/production-audit/SKILL.md), [`seo-audit`](../../../seo/seo-audit/SKILL.md), [`ai-seo`](../../../seo/ai-seo/SKILL.md) | Headers, HTTPS, OpenGraph e SEO. |
| **21** | 🪚 **Ponytail** | [`ponytail`](../../../ai-agents/ponytail/SKILL.md), [`ponytail-review`](../../../ai-agents/ponytail-review/SKILL.md), [`ponytail-audit`](../../../ai-agents/ponytail-audit/SKILL.md) | Anti-overengineering mandatório. |

## 🏛️ Mesa Diretora em Rede (22 Agentes)

```mermaid
flowchart TD
    User["👤 Usuário"] --> GMA["👑 global-master-agent"]
    GMA <--> PLAN["📋 planning-master-agent"]
    GMA <--> MEM["🧠 memory-architect-agent"]
    GMA <--> ORCH["🎯 skills-orchestrator"]
    GMA <--> MCP_ORCH["🔌 mcps-orchestrator"]
    GMA <--> GIT["🛡️ git-master-agent"]
    ORCH <--> UI["🎨 design-engineer-agent"]
    ORCH <--> DB["🗄️ database-architect-agent"]
    ORCH <--> AI["🤖 ai-engineer-agent"]
    ORCH <--> QA["🧪 qa-testing-agent"]
    ORCH <--> SEC["🛡️ security-auditor-agent"]
    ORCH <--> PENTEST["🎯 appsec-pentest-agent"]
    ORCH <--> CLOUD["☁️ devops-cloud-agent"]
    ORCH <--> GROWTH["📈 growth-marketing-agent"]
    ORCH <--> VIDEO["🎬 video-producer-agent"]
    ORCH <--> PROFILE["🐙 github-profile-agent"]
    ORCH <--> SOCIAL["📱 social-publisher-agent"]
    ORCH <--> RAG["🧠 rag-architect-agent"]
    ORCH <--> JOB["💼 job-copilot-agent"]
    ORCH <--> MOBILE["📱 mobile-engineer-agent"]
    ORCH <--> DATA["📊 data-analytics-agent"]
    ORCH <--> CURATOR["🧭 ecosystem-curator-agent"]
```
