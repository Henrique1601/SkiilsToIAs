# Protocolo 3 & 4 — Bootstrap Padrão Ouro & Modernização (`git-master-agent`)

## 📦 Protocolo 3: Novo Projeto (Bootstrap Padrão Ouro)
1. **Entrevista de Naming & Conciliação:** Perguntar nome do repo (`repo-name`) e título/subtítulo do `README.md`, oferecer 3–5 sugestões e manter consistência exata em `gh repo create`, `README.md`, manifestos e logs.
2. **Logo/Identidade Visual (ADR-006):** Gerar via `image-generator` / `brandkit` / `banner-design` (`assets/logo.png` ou `public/logo.png`), centralizar no topo do `README.md` e aplicar como favicon/ícone do app.
3. **Scaffold:** `git init -b main` e `python scripts/bootstrap_project.py --target <pasta>` (`.gitignore` da stack, `LICENSE` MIT `Henrique Bezerra Dos Santos`, `README.md` com badges, quick links, setup, `.env.example` e Mermaid).
4. **Apps de PC (`.exe`, Electron, Tauri, CLI):** Bump semântico (`vX.Y.Z`), `CHANGELOG.md`, `.github/workflows/release.yml` para GitHub Releases (nunca commitar binários na árvore Git) e sincronização com website/landing page.
5. **Catalogação & Push:** Atualizar `description`/`keywords` nos manifestos e via `gh repo edit`, então `git add .`, `git commit`, `git remote add origin` e `git push -u origin main`.

## 🛠️ Protocolo 4: Modernização e Auditoria de Projetos Existentes
1. **Raio-X:** Checar conciliação de nome, logo oficial no `README.md`, `LICENSE` MIT, `.gitignore` (sem `.env`/binários rastreados — `git rm --cached` se houver), badges/guia de uso no `README.md`, `description`/`keywords` nos manifestos e `.github/workflows/release.yml` para binários.
2. **Aplicação Cirúrgica:** Criar `LICENSE`, corrigir `.gitignore`, atualizar `README.md` e CI de release.
3. **Metadados & Push:** Executar Protocolo 6 (`gh repo edit --description ... --add-topic ...`), commitar (`chore(repo): modernizar projeto para padrao ouro`) e enviar para `origin`.
