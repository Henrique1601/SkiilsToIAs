# SkiilsToIAs Telemetry

Cockpit **100% local** de consumo de tokens (`REAL` vs `EST ~4c/t`), custo estimado por modelo, comparativo Orquestradores vs. Subagentes, ranking dos 22 agentes, histórico filtrável de `runs` & `handoffs v2` e poda de contexto do catálogo.

## Identidade Visual
Consulte [`docs/brandkit/BRANDKIT.md`](docs/brandkit/BRANDKIT.md) e o board [`docs/brandkit/brandkit-board.jpg`](docs/brandkit/brandkit-board.jpg).

## Como rodar hoje (sem precisar de Rust)

1. Build do frontend:
   ```powershell
   cd apps/telemetry-dashboard
   npm.cmd install
   npm.cmd run build
   ```
2. Abrir em janela desktop dedicada (Edge WebView2 App Mode) + API Python SSE:
   ```powershell
   python apps/telemetry-dashboard/launch_desktop.py
   ```
   Ou apenas o servidor web local em `http://127.0.0.1:8765`:
   ```powershell
   python scripts/dashboard.py --host 127.0.0.1 --port 8765
   ```

## Como compilar o executável nativo Tauri v2 (opcional)
Quando **Rust (`rustup`)** e **Visual Studio C++ Build Tools** estiverem instalados:
```powershell
cd apps/telemetry-dashboard
npm.cmd install -D @tauri-apps/cli
npx.cmd tauri build
```

## Privacidade
- Bind estrito em `127.0.0.1`.
- Nenhum envio de dados para fora.
- Logs de sessão (`~/.gemini/antigravity/brain` e `~/.claude/projects`) são lidos **apenas por metadados** (`os.stat().st_size` e `st_mtime`), nunca conteúdo de prompts ou código.
