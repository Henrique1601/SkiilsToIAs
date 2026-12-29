import { useState } from "react";
import { BarChart3, GitPullRequestArrow, Scissors, Shield } from "lucide-react";
import { useTelemetry } from "./hooks/useTelemetry";
import type { DataMode, PeriodKey } from "./types";
import { Header } from "./components/Header";
import { AlertStrip } from "./components/AlertStrip";
import { KpiGrid } from "./components/KpiGrid";
import { OverviewTab } from "./components/OverviewTab";
import { RunsTab } from "./components/RunsTab";
import { CatalogTab } from "./components/CatalogTab";
import { PrivacySourcesTab } from "./components/PrivacySourcesTab";
import { SettingsModal } from "./components/SettingsModal";

type TabKey = "overview" | "runs" | "catalog" | "privacy";

const TABS: { key: TabKey; label: string; icon: typeof BarChart3 }[] = [
  { key: "overview", label: "Visão Geral", icon: BarChart3 },
  { key: "runs", label: "Runs & Handoffs v2", icon: GitPullRequestArrow },
  { key: "catalog", label: "Poda de Contexto", icon: Scissors },
  { key: "privacy", label: "Privacidade & Fontes", icon: Shield },
];

export default function App() {
  const [mode, setMode] = useState<DataMode>("live");
  const [period, setPeriod] = useState<PeriodKey>("all");
  const [tab, setTab] = useState<TabKey>("overview");
  const [settingsOpen, setSettingsOpen] = useState(false);

  const { data, loading, streamState, error, refresh, saveSettings } = useTelemetry(mode);

  return (
    <div className="min-h-screen bg-[#0B0E14] text-slate-100">
      <Header
        mode={mode}
        onModeChange={setMode}
        period={period}
        onPeriodChange={setPeriod}
        streamState={streamState}
        onRefresh={refresh}
        onOpenSettings={() => setSettingsOpen(true)}
      />

      <main className="mx-auto max-w-7xl space-y-4 px-4 py-5 sm:px-6">
        {mode === "demo" && (
          <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 px-3.5 py-2 text-xs text-amber-200">
            <strong>Modo Demo Preview ativo:</strong> exibindo dados sintéticos em memória para demonstração visual.
            Seu banco <code className="font-mono-num">.cache/runs.db</code> não foi alterado.
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-3.5 py-2 text-xs text-rose-200">
            Erro ao conectar na API local ({error}). Certifique-se de que{" "}
            <code className="font-mono-num">python scripts/dashboard.py</code> está rodando.
          </div>
        )}

        {loading && !data ? (
          <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-12 text-center text-sm text-slate-400">
            Carregando telemetria local...
          </div>
        ) : data ? (
          <>
            <AlertStrip alerts={data.alerts} />

            <KpiGrid
              stats={data.periods[period]}
              period={period}
              catalogTokens={data.counts.estimated_tokens_total ?? 0}
              dailyBudgetUsd={data.settings.daily_budget_usd}
            />

            {/* Tab Bar */}
            <div className="flex flex-wrap gap-1.5 border-b border-[#1F2937] pb-2">
              {TABS.map(({ key, label, icon: Icon }) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setTab(key)}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                    tab === key
                      ? "border border-sky-500/40 bg-sky-500/15 text-sky-300"
                      : "border border-transparent text-slate-400 hover:bg-[#121722] hover:text-slate-200"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {label}
                </button>
              ))}
            </div>

            {tab === "overview" && (
              <OverviewTab
                roleComparison={data.orchestrator_vs_subagents}
                costByModel={data.cost_by_model}
                agents={data.agents_ranking}
              />
            )}
            {tab === "runs" && <RunsTab events={data.events} handoffs={data.handoffs} />}
            {tab === "catalog" && (
              <CatalogTab
                items={data.top_heavy_items}
                categories={data.categories_breakdown}
                totalTokens={data.counts.estimated_tokens_total ?? 0}
                warningThreshold={data.settings.context_warning_tokens}
              />
            )}
            {tab === "privacy" && (
              <PrivacySourcesTab
                sources={data.sources_status}
                topSessions={data.session_logs.combined.top_sessions}
                claudeFallbackReason={data.session_logs.claude.reason}
              />
            )}
          </>
        ) : null}
      </main>

      {settingsOpen && data && (
        <SettingsModal
          settings={data.settings}
          onClose={() => setSettingsOpen(false)}
          onSave={saveSettings}
        />
      )}
    </div>
  );
}
