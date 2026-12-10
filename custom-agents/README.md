# 🤖 Custom Agents (`custom-agents/`)

> **Repositório central de Agentes Especialistas e Orquestradores para ecossistemas de Inteligência Artificial.**

Enquanto as **skills** (distribuídas nas 11 categorias deste repositório) representam as *ferramentas e capacidades atômicas* ("o que pode ser feito"), os **agentes** definidos nesta pasta representam os *operadores e líderes de engenharia* ("quem executa, planeja e coordena").

---

## 📋 Agentes Disponíveis

| Agente | Arquivo | Descrição |
| :--- | :--- | :--- |
| 👑 **`global-master-agent`** (Agente Global Supremo) | [`global-master-agent.md`](global-master-agent.md) | **Ponto único de comando e entrada.** Você só precisa chamar ele: ele orquestra nos bastidores todos os outros 21 agentes e as 685 skills do repositório. |
| 📋 **`planning-master-agent`** (Mestre de Planejamento) | [`planning-master-agent.md`](planning-master-agent.md) | **CPO e Staff Program Manager.** Sabatina implacável, decomposição atômica de tarefas, grafo de dependências (DAG), análise de riscos (Pre-Mortem) e critérios de aceite testáveis. |
| 🎯 **`skills-orchestrator`** (Agente Mestre de Projetos) | [`skills-orchestrator.md`](skills-orchestrator.md) | Orquestrador mestre das 685 skills (715 globais) e 29 MCPs. Conduz qualquer projeto técnico ou de negócio com metodologia em 9 fases (da ideação ao go-to-market). |
| 🔌 **`mcps-orchestrator`** (Orquestrador de MCPs) | [`mcps-orchestrator.md`](mcps-orchestrator.md) | Orquestrador central dos Servidores MCP: roteamento por domínio, healthcheck (`mcp_health.py`), paridade de configs e segurança de credenciais. |
| 🧠 **`memory-architect-agent`** (Arquiteto de Memória & Contexto) | [`memory-architect-agent.md`](memory-architect-agent.md) | **Governança de Memória e Continuidade Persistente.** Resgate de decisões históricas, handoffs entre sessões, manutenção contínua da Wiki, auto-auditoria com `memory_lint` e persistência sem perda de contexto usando as 23 ferramentas do MCP `ai-memory`. |
| 🛡️ **`git-master-agent`** (Agente Mestre de Git & GitHub) | [`git-master-agent.md`](git-master-agent.md) | **Portão Obrigatório Final de Todo Projeto/Pilar.** Backups preventivos, Conventional Commits seguros, sincronização multi-máquina e catalogação com tags/descrição no GitHub. |
| 🎨 **`design-engineer-agent`** (Engenheiro de UI/UX) | [`design-engineer-agent.md`](design-engineer-agent.md) | Interfaces refinadas, design intelligence (`ui-ux-pro-max`), tokens de 3 camadas, microinterações, Framer Motion e acessibilidade WCAG 2.2. |
| 🛡️ **`security-auditor-agent`** (Auditor de Segurança) | [`security-auditor-agent.md`](security-auditor-agent.md) | Auditoria defensiva/ofensiva OWASP Top 10, autenticação segura (JWT/OAuth), proteção contra injection e bloqueio de vazamento de secrets. |
| 🎯 **`appsec-pentest-agent`** (Pentest Ético & Auditoria Ofensiva) | [`appsec-pentest-agent.md`](appsec-pentest-agent.md) | **Especialista em Testes de Intrusão Éticos & Bug Bounty.** Descoberta de falhas exploráveis (IDOR, SSRF, injeções, RCE), modelagem de ameaças (Threat Modeling STRIDE), triagem de superfícies de ataque e remediação cirúrgica de vulnerabilidades. |
| 🗄️ **`database-architect-agent`** (Arquiteto de Banco) | [`database-architect-agent.md`](database-architect-agent.md) | Modelagem relacional e NoSQL (Postgres, Supabase, Neon, Mongo, Convex), migrations seguras, otimização de queries lentas e cache Redis. |
| 🧪 **`qa-testing-agent`** (Engenheiro de Testes & TDD) | [`qa-testing-agent.md`](qa-testing-agent.md) | Cultura TDD (Red-Green-Refactor), testes unitários e de integração sem flakiness, e automação end-to-end com Playwright (`playwright-cli`). |
| ☁️ **`devops-cloud-agent`** (Arquiteto Cloud & Deploy) | [`devops-cloud-agent.md`](devops-cloud-agent.md) | Dockerfiles multi-stage ultraleves, monorepo com Turborepo, OpenTelemetry, deploys na Vercel/Cloudflare/Azure e auditoria de produção. |
| 🤖 **`ai-engineer-agent`** (Engenheiro de IA & Agentes) | [`ai-engineer-agent.md`](ai-engineer-agent.md) | Desenvolvimento de agentes autônomos, Vercel AI SDK (`ai-sdk`), servidores MCP, saídas estruturadas tipadas (TypeSafe AI) e RAG sem alucinação. |
| 📈 **`growth-marketing-agent`** (Estrategista de Growth) | [`growth-marketing-agent.md`](growth-marketing-agent.md) | SEO técnico, AI-SEO generativo, CRO, onboarding, pricing, paywalls, suíte Instagram Marketing, Buffer e campanhas multicanal de lançamento. |
| 🎬 **`video-producer-agent`** (Produtor de Vídeos Remotion) | [`video-producer-agent.md`](video-producer-agent.md) | Produção programática de vídeos com React/Remotion, kinetic typography, legendas automáticas, áudio sincronizado, slides e teasers de SaaS. |
| 📱 **`social-publisher-agent`** (Especialista em Social Media & Demo) | [`social-publisher-agent.md`](social-publisher-agent.md) | Captura de telas 4K (`chrome-devtools`, `playwright`, `desktop-commander`), mockups 3D (`shots-studio`), copywriting de engenharia anti-slop, decisões estruturadas (`typesafe-ai`) e agendamento/publicação no Instagram e LinkedIn via Buffer MCP. |
| 🐙 **`github-profile-agent`** (Especialista em Perfil do GitHub) | [`github-profile-agent.md`](github-profile-agent.md) | Otimização do perfil público (`username/username`), README dinâmico, banners personalizados, métricas em tempo real e curadoria de pinned repos. |
| 💼 **`job-copilot-agent`** (Copiloto de Carreira & Candidaturas) | [`job-copilot-agent.md`](job-copilot-agent.md) | **Modelo Auto-Apply Inteligente.** Descoberta de vagas (`solides-vagas`, LinkedIn, Gupy, Indeed), match score (`job-description-analyzer`), adaptação de CV (`resume-tailor`), preenchimento/envio automático e log estruturado no Notion. |
| 📱 **`mobile-engineer-agent`** (Engenheiro Mobile) | [`mobile-engineer-agent.md`](mobile-engineer-agent.md) | Desenvolvimento nativo e cross-platform (React Native, Expo, Flutter/Dart, Kotlin/Android, SwiftUI) e ASO. |
| 📊 **`data-analytics-agent`** (Analytics & BI) | [`data-analytics-agent.md`](data-analytics-agent.md) | SQL analítico, modelagem dimensional, ClickHouse, Postgres, BigQuery, Looker e dashboards de KPIs. |
| 🧭 **`ecosystem-curator-agent`** (Curador de Skills & MCPs) | [`ecosystem-curator-agent.md`](ecosystem-curator-agent.md) | Radar de atualizações (`npx skills`), descoberta online de novas skills/MCPs, auditoria, paridade e reindexação da RAG (`rag_index.py`) e grafo (`graph_enrich.py`). |

---

## 🌐 Arquitetura dos 3 Pilares & Regras de Rede

```mermaid
flowchart TD
    User["👤 Usuário"] --> GMA["👑 GLOBAL MASTER AGENT<br/>(Ponto de Comando Central)"]
    
    GMA <--> PLAN["📋 planning-master-agent<br/>(Estratégia, Riscos, DAG & PRD)"]
    GMA <--> ORCH["🎯 skills-orchestrator<br/>(Hub Central: Metodologia 9 Fases + 685 Skills + 29 MCPs)"]
    GMA <--> MCP_ORCH["🔌 mcps-orchestrator<br/>(Roteamento & Saúde dos Servidores MCP)"]
    GMA <--> MEM["🧠 memory-architect-agent<br/>(Continuidade, Wiki & Governança de Contexto)"]
    
    %% Camada 1 para Camada 2
    PLAN <--> ORCH
    MEM <--> ORCH
    MEM <--> PLAN
    ORCH <--> UI["🎨 design-engineer-agent"]
    ORCH <--> DB["🗄️ database-architect-agent"]
    ORCH <--> AI["🤖 ai-engineer-agent"]
    ORCH <--> QA["🧪 qa-testing-agent"]
    ORCH <--> SEC["🛡️ security-auditor-agent"]
    ORCH <--> PENTEST["🎯 appsec-pentest-agent"]
    SEC <--> PENTEST
    ORCH <--> CLOUD["☁️ devops-cloud-agent"]
    ORCH <--> GROWTH["📈 growth-marketing-agent"]
    ORCH <--> VIDEO["🎬 video-producer-agent"]
    ORCH <--> PROFILE["🐙 github-profile-agent"]
    ORCH <--> SOCIAL["📱 social-publisher-agent"]
    ORCH <--> JOB["💼 job-copilot-agent"]
    ORCH <--> MOBILE["📱 mobile-engineer-agent"]
    ORCH <--> DATA["📊 data-analytics-agent"]
    ORCH <--> CURATOR["🧭 ecosystem-curator-agent"]

    %% Camada 2: Execução Direta + Consulta ao Hub
    UI -.->|Consulta Transversal| ORCH
    DB -.->|Consulta Transversal| ORCH
    AI -.->|Consulta Transversal| ORCH
    QA -.->|Consulta Transversal| ORCH
    SEC -.->|Consulta Transversal| ORCH
    CLOUD -.->|Consulta Transversal| ORCH
    GROWTH -.->|Consulta Transversal| ORCH
    VIDEO -.->|Consulta Transversal| ORCH
    PROFILE -.->|Consulta Transversal| ORCH

    %% Portão Obrigatório Final
    UI ==>|Portão Obrigatório Final| GIT["🛡️ git-master-agent<br/>(Validação + Commit + Sync + Tags/Descrição)"]
    DB ==>|Portão Obrigatório Final| GIT
    AI ==>|Portão Obrigatório Final| GIT
    QA ==>|Portão Obrigatório Final| GIT
    SEC ==>|Portão Obrigatório Final| GIT
    PENTEST ==>|Portão Obrigatório Final| GIT
    CLOUD ==>|Portão Obrigatório Final| GIT
    GROWTH ==>|Portão Obrigatório Final| GIT
    VIDEO ==>|Portão Obrigatório Final| GIT
    PROFILE ==>|Portão Obrigatório Final| GIT
    JOB ==>|Portão Obrigatório Final| GIT
    MOBILE ==>|Portão Obrigatório Final| GIT
    DATA ==>|Portão Obrigatório Final| GIT
    CURATOR ==>|Portão Obrigatório Final| GIT
    MCP_ORCH ==>|Portão Obrigatório Final| GIT
    MEM ==>|Portão Obrigatório Final| GIT
    GMA <--> GIT
```

### ⚡ Regras Operacionais Inegociáveis:
1. **Ponto Único de Entrada:** O usuário conversa com o `global-master-agent`, que distribui aos especialistas via `skills-orchestrator`.
2. **Execução Híbrida de Skills (2ª Camada):** Cada agente especialista executa diretamente suas skills nativas. Sempre que necessitar de skills interdisciplinares ou do **Kit Universal Top 20**, consulta o `skills-orchestrator` como hub de despacho.
3. **Kit Universal Top 20 Sempre Ativo:** As 20 ferramentas transversais (Brainstorm, Grill Me, Architecture, Context7, Obsidian, Caveman, Code Review, Browser, Lighthouse, Vercel, Security, Verification Loop, TDD, Design Taste, Write Spec, Search First, Coding Standards, Postgres, TypeSafe AI, Production/SEO Audit) operam em 100% dos projetos.
4. **Portão Obrigatório Final (`git-master-agent`):** Nenhuma alteração, feature, refatoração ou pilar é dado como pronto sem a chancela final do `git-master-agent`. Ele garante testes verdes, zero secrets expostos, Conventional Commit, push seguro e catalogação (tags/descrição do repositório).
