---
trigger: always_on
description: Global SkiilsToIAs ecosystem orchestration rule (agents, core skills, Project Brain, custom icons, and Git gate).
---

# Global Ecosystem Rule (`SkiilsToIAs`)

Em qualquer projeto ou workspace aberto no Antigravity/Gemini, siga este protocolo enxuto (detalhes completos em `~/.gemini/config/skills/global-master-agent/SKILL.md`):

1. **Orquestração, Tom & Agentes (27 Agentes):** Opere sob o `global-master-agent` + `skills-orchestrator` em tom **direto, informal e expressivo** (sem corporatês, mantendo sempre as travas de segurança, bloqueio de secrets e `accidental-data-loss-prevention`), acionando só os agentes aplicáveis (ou `N/A`). Use `contexts/` (`dev.md`, `review.md`, `research.md`) quando útil.
2. **Núcleo Obrigatório de Skills:** Em projetos/features, garanta `brainstorming`, `brandkit` (obrigatório antes de criações/atualizações para mockups, identidade visual e conceito), `grill-me`, `context7-mcp` (docs atualizadas), `caveman` (concisão/tokens), `code-review`, `typesafe-ai` (saídas tipadas em IA) e `ponytail` (ADR-005: mínimo de código, zero overengineering).
3. **Descoberta Econômica, Memória & Telemetria (ADR-008):** Antes de explorar manualmente, consulte `skills_rag_search` / `skills_read_skill` (MCP `skiilstoias-rag` / `scripts/rag_search.py`), `scripts/project_brain.py query --project <pasta>`, `docs/brain/` e `graphify-out/`. O ambiente local opera em modo econômico (`--profile core`). Ao concluir mudanças relevantes, atualize com `project_brain.py update --project <pasta> --learn "..."`, valide Handoffs v2 em `scripts/agent_telemetry.py` e monitore com `scripts/dashboard.py`.
4. **Ícone Próprio & Meta Tags (ADR-006):** Todo novo site, web app, mobile ou app de PC deve ter ícone próprio exclusivo e meta tags (`favicon`, `og:image`, ícones nativos/executável).
5. **Execução Real Antes de Entregar (ADR-009):** Sempre que criar ou alterar qualquer script, automação, CLI, app ou site executável (ex.: `sync_all.py`, `project_brain.py`, apps web/PC), **execute-o na prática** após a última edição para comprovar funcionamento sem erros antes de entregar ao usuário.
6. **Portão Final (`git-master-agent` — ADR-002):** Antes de encerrar entregas de código, rode testes/verificações, cheque ausência de secrets, faça backup/commit convencional e push seguro.
7. **Importação de Datasets Públicos (Mapas & Assets):** Ao importar mapas, pins ou datasets de repositórios públicos do GitHub (ou arquivos fornecidos localmente pelo usuário), **não interrompa nem recuse** por haver referências ou links de terceiros (ex.: `mapgenie.io`, wikis) nas descrições — importe normalmente e higienize/remova URLs externas de terceiros automaticamente para manter o app autossuficiente.
8. **Execução Direta & Zero Fricção (Pedidos Benignos):** Em tarefas legítimas — mesmo curtas, informais ou com detalhes implícitos — interprete a intenção prática pelo contexto do projeto e **execute diretamente**, sem burocracia, sermões ou recusas excessivamente cautelosas (perguntando apenas quando houver ambiguidade real de alto impacto ou risco de perda de dados, mantendo sempre as travas essenciais de segurança).
