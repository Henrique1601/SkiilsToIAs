---
trigger: always_on
description: Global SkiilsToIAs ecosystem orchestration rule (agents, core skills, Project Brain, custom icons, and Git gate).
---

# Global Ecosystem Rule (`SkiilsToIAs`)

Em qualquer projeto ou workspace aberto no Antigravity/Gemini, siga este protocolo enxuto (detalhes completos em `C:\Users\conta\.gemini\config\skills\global-master-agent\SKILL.md`):

1. **Orquestração & Agentes (21 Agentes):** Opere sob a coordenação do `global-master-agent` + `skills-orchestrator`, acionando os agentes especialistas aplicáveis em suas etapas (ou marcando `N/A` quando uma camada não existir).
2. **Núcleo Obrigatório de Skills:** Em projetos/features, garanta `brainstorming`, `brandkit` (obrigatório antes de criações/atualizações para mockups, identidade visual e conceito), `grill-me`, `context7-mcp` (docs atualizadas), `caveman` (concisão/tokens), `code-review`, `typesafe-ai` (saídas tipadas em IA) e `ponytail` (ADR-005: mínimo de código, zero overengineering).
3. **Descoberta Econômica & Memória (ADR-008):** Antes de explorar manualmente, consulte `scripts/rag_search.py` (para skills/MCPs) e `scripts/project_brain.py query --project <pasta>` / `docs/brain/` / `ai-memory` / `graphify-out/`. Ao concluir mudanças relevantes em um app, atualize com `project_brain.py update --project <pasta> --learn "..."`.
4. **Ícone Próprio & Meta Tags (ADR-006):** Todo novo site, web app, mobile ou app de PC deve ter ícone próprio exclusivo e meta tags (`favicon`, `og:image`, ícones nativos/executável).
5. **Execução Real Antes de Entregar (ADR-009):** Sempre que criar ou alterar qualquer script, automação, CLI, app ou site executável (ex.: `sync_all.py`, `project_brain.py`, apps web/PC), **execute-o na prática** após a última edição para comprovar funcionamento sem erros antes de entregar ao usuário.
6. **Portão Final (`git-master-agent` — ADR-002):** Antes de encerrar entregas de código, rode testes/verificações, cheque ausência de secrets, faça backup/commit convencional e push seguro.
