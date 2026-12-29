import { Cpu, DollarSign, Flame, HardDrive, Layers } from "lucide-react";
import type { PeriodKey, PeriodStats } from "../types";
import { TokenBadge } from "./TokenBadge";

interface KpiGridProps {
  stats: PeriodStats;
  period: PeriodKey;
  catalogTokens: number;
  dailyBudgetUsd: number;
}

const PERIOD_LABEL: Record<PeriodKey, string> = {
  today: "Hoje",
  "7d": "Últimos 7 dias",
  "30d": "Últimos 30 dias",
  all: "Total acumulado",
};

function fmtNum(n: number): string {
  return Math.round(n).toLocaleString("pt-BR");
}

export function KpiGrid({ stats, period, catalogTokens, dailyBudgetUsd }: KpiGridProps) {
  const budgetPct = Math.min(100, (stats.cost_usd / Math.max(0.01, dailyBudgetUsd)) * 100);
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
      {/* Real Tokens */}
      <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 text-xs text-slate-400">
            <Cpu className="h-3.5 w-3.5 text-emerald-400" />
            Tokens Reais
          </span>
          <TokenBadge isEstimate={false} compact />
        </div>
        <div className="mt-2 font-mono-num text-2xl font-bold text-emerald-300">
          {fmtNum(stats.real_tokens)}
        </div>
        <div className="mt-1 text-[11px] text-slate-500">
          {PERIOD_LABEL[period]} · reportado por API/log
        </div>
      </div>

      {/* Estimated Tokens (runs + handoffs) */}
      <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 text-xs text-slate-400">
            <Flame className="h-3.5 w-3.5 text-amber-400" />
            Tokens Estimados
          </span>
          <TokenBadge isEstimate compact />
        </div>
        <div className="mt-2 font-mono-num text-2xl font-bold text-amber-300">
          ~{fmtNum(stats.estimated_tokens)}
        </div>
        <div className="mt-1 text-[11px] text-slate-500">
          {stats.events_count} eventos · {stats.handoffs_count} handoffs v2
        </div>
      </div>

      {/* Cost USD */}
      <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 text-xs text-slate-400">
            <DollarSign className="h-3.5 w-3.5 text-sky-400" />
            Custo (USD)
          </span>
          <span className="font-mono-num text-[10px] text-slate-400">
            Teto ${dailyBudgetUsd.toFixed(2)}/d
          </span>
        </div>
        <div className="mt-2 font-mono-num text-2xl font-bold text-slate-100">
          ${stats.cost_usd.toFixed(4)}
        </div>
        <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
          <div
            className={`h-full rounded-full transition-all ${
              budgetPct >= 100 ? "bg-rose-500" : budgetPct >= 80 ? "bg-amber-400" : "bg-sky-400"
            }`}
            style={{ width: `${budgetPct}%` }}
          />
        </div>
      </div>

      {/* Local Session Transcripts (Metadata only) */}
      <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 text-xs text-slate-400">
            <HardDrive className="h-3.5 w-3.5 text-sky-400" />
            Sessões Locais
          </span>
          <TokenBadge isEstimate compact />
        </div>
        <div className="mt-2 font-mono-num text-2xl font-bold text-sky-300">
          ~{fmtNum(stats.session_estimated_tokens)}
        </div>
        <div className="mt-1 text-[11px] text-slate-500">
          Somente tamanho (st_size // 4)
        </div>
      </div>

      {/* Catalog Weight */}
      <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 text-xs text-slate-400">
            <Layers className="h-3.5 w-3.5 text-slate-300" />
            Catálogo Total
          </span>
          <TokenBadge isEstimate compact />
        </div>
        <div className="mt-2 font-mono-num text-2xl font-bold text-slate-100">
          ~{fmtNum(catalogTokens)}
        </div>
        <div className="mt-1 text-[11px] text-slate-500">
          docs/catalog/catalog.json
        </div>
      </div>
    </div>
  );
}
