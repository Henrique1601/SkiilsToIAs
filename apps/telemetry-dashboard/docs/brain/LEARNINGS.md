# Learnings — telemetry-dashboard

- **[2026-12-29 22:17 UTC]** SkiilsToIAs Telemetry: hybrid Tauri v2 + React/Vite/Tailwind + Python SSE cockpit; reads .cache/runs.db, catalog.json, and ~/.gemini/antigravity/brain metadata only; uses npm.cmd on Windows.
- **[2027-01-02 03:42 UTC]** Native Tauri v2 Windows build complete (Rust 1.101.0 + MSVC 14.52.37025): auto-spawns scripts/dashboard.py hidden on startup, uses API_BASE=http://127.0.0.1:8765 inside Tauri WebView, produces .exe, .msi (2.84 MiB), and NSIS setup (1.95 MiB).
