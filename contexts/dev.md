# Modo: Dev (Implementação)

- **Postura:** executar diretamente com o mínimo de código (Ponytail / ADR-005).
- **Fluxo:** TDD quando aplicável → implementação enxuta → execução real do comando/script/app (ADR-009) → verificação (`lint`, `typecheck`, testes).
- **Docs & Contratos:** consultar `context7-mcp` antes de usar APIs recentes e validar saídas de IA com `typesafe-ai` (ADR-003).
- **Fechamento:** checar secrets, atualizar `project_brain.py update --learn "..."` e passar pelo `git-master-agent` com commit convencional atômico.
