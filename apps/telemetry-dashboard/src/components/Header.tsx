import { Activity, Database, Eye, RefreshCw, Settings, ShieldCheck } from "lucide-react";
import type { DataMode, PeriodKey } from "../types";
import type { StreamState } from "../hooks/useTelemetry";

interface HeaderProps {
  mode: DataMode;
  onModeChange: (m: DataMode) => void;
  period: PeriodKey;
  onPeriodChange: (p: PeriodKey) => void;
  streamState: StreamState;
  onRefresh: () => void;
  onOpenSettings: () => void;
}

const PERIODS: { key: PeriodKey; label: string }[] = [
  { key: "today", label: "Hoje" },
  { key: "7d", label: "7d" },
  { key: "30d", label: "30d" },
  { key: "all", label: "Total" },
];

export function Header({
  mode,
  onModeChange,
  period,
  onPeriodChange,
  streamState,
  onRefresh,
  onOpenSettings,
}: HeaderProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-[#1F2937] bg-[#0B0E14]/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <img src="/favicon.svg" alt="SkiilsToIAs Telemetry" className="h-9 w-9 rounded-lg border border-[#1F2937]" />
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-semibold tracking-tight text-slate-100">
                SkiilsToIAs Telemetry
              </h1>
              <span className="hidden items-center gap-1 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 font-mono-num text-[10px] font-medium text-emerald-400 sm:inline-flex">
                <ShieldCheck className="h-3 w-3" />
                100% LOCAL
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              Tokens reais vs. estimados, custos por modelo &amp; 22 agentes
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Period Switcher */}
          <div className="inline-flex rounded-lg border border-[#1F2937] bg-[#121722] p-0.5">
            {PERIODS.map((p) => (
              <button
                key={p.key}
                type="button"
                onClick={() => onPeriodChange(p.key)}
                className={`rounded-md px-2.5 py-1 text-xs font-medium transition ${
                  period === p.key
                    ? "bg-sky-500/20 text-sky-300"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>

          {/* Live vs Demo toggle */}
          <div className="inline-flex rounded-lg border border-[#1F2937] bg-[#121722] p-0.5">
            <button
              type="button"
              onClick={() => onModeChange("live")}
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-medium transition ${
                mode === "live"
                  ? "bg-emerald-500/20 text-emerald-300"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Database className="h-3 w-3" />
              Live
            </button>
            <button
              type="button"
              onClick={() => onModeChange("demo")}
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-medium transition ${
                mode === "demo"
                  ? "bg-amber-500/20 text-amber-300"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Eye className="h-3 w-3" />
              Demo Preview
            </button>
          </div>

          {/* SSE Status */}
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-mono-num text-[10px] font-semibold ${
              streamState === "sse"
                ? "border-sky-500/40 bg-sky-500/10 text-sky-300"
                : streamState === "polling"
                ? "border-amber-500/40 bg-amber-500/10 text-amber-300"
                : "border-rose-500/40 bg-rose-500/10 text-rose-300"
            }`}
          >
            <Activity className="h-3 w-3" />
            {streamState === "sse" ? "LIVE SSE" : streamState === "polling" ? "POLL 5s" : "OFFLINE"}
          </span>

          <button
            type="button"
            onClick={onRefresh}
            title="Atualizar agora"
            className="rounded-lg border border-[#1F2937] bg-[#121722] p-1.5 text-slate-300 transition hover:border-slate-600 hover:text-white"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={onOpenSettings}
            title="Configurações de orçamento e preços"
            className="rounded-lg border border-[#1F2937] bg-[#121722] p-1.5 text-slate-300 transition hover:border-slate-600 hover:text-white"
          >
            <Settings className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  );
}
