import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { AgentRankItem, ModelCost, RoleComparison } from "../types";
import { TokenBadge } from "./TokenBadge";

interface OverviewTabProps {
  roleComparison: RoleComparison[];
  costByModel: ModelCost[];
  agents: AgentRankItem[];
}

type SortKey = "runs" | "cost" | "rework" | "catalog";

export function OverviewTab({ roleComparison, costByModel, agents }: OverviewTabProps) {
  const [sortBy, setSortBy] = useState<SortKey>("runs");

  const sortedAgents = useMemo(() => {
    const copy = [...agents];
    copy.sort((a, b) => {
      if (sortBy === "cost") return b.cost_usd - a.cost_usd || b.runs_count - a.runs_count;
      if (sortBy === "rework") return b.rework_count - a.rework_count || b.max_iteration - a.max_iteration;
      if (sortBy === "catalog") return b.catalog_tokens_est - a.catalog_tokens_est;
      return b.runs_count - a.runs_count || b.total_tokens - a.total_tokens;
    });
    return copy;
  }, [agents, sortBy]);

  const roleChartData = roleComparison.map((r) => ({
    name: r.label,
    Reais: r.real_tokens,
    Estimados: r.estimated_tokens,
    custo: r.cost_usd,
    runs: r.runs_count,
  }));

  const modelChartData = costByModel.slice(0, 6).map((m) => ({
    name: m.model,
    "Custo USD": Number(m.cost_usd.toFixed(4)),
    isEstimate: m.is_estimate,
  }));

  return (
    <div className="space-y-4">
      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-100">
                Orquestradores vs. Subagentes
              </h2>
              <p className="text-[11px] text-slate-400">
                Comparativo de tokens reais (emerald) e estimados (amber)
              </p>
            </div>
            <div className="flex gap-1.5">
              <TokenBadge isEstimate={false} compact />
              <TokenBadge isEstimate compact />
            </div>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={roleChartData} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid stroke="#1F2937" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" stroke="#94A3B8" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis stroke="#94A3B8" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0B0E14",
                    borderColor: "#1F2937",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <Bar dataKey="Reais" fill="#10B981" radius={[6, 6, 0, 0]} />
                <Bar dataKey="Estimados" fill="#F59E0B" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-100">Custo Estimado por Modelo (USD)</h2>
              <p className="text-[11px] text-slate-400">
                Baseado na tabela local de preços por 1M de tokens
              </p>
            </div>
          </div>
          {modelChartData.length === 0 ? (
            <div className="flex h-64 items-center justify-center rounded-lg border border-dashed border-[#1F2937] text-xs text-slate-500">
              Sem eventos registrados ainda no modo Live — ative &ldquo;Demo Preview&rdquo; para visualizar exemplo.
            </div>
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={modelChartData} layout="vertical" margin={{ top: 4, right: 20, left: 10, bottom: 0 }}>
                  <CartesianGrid stroke="#1F2937" strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" stroke="#94A3B8" fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis type="category" dataKey="name" stroke="#CBD5E1" fontSize={11} width={115} tickLine={false} axisLine={false} />
                  <Tooltip
                    formatter={(val: number) => [`$${val.toFixed(4)}`, "Custo"]}
                    contentStyle={{
                      backgroundColor: "#0B0E14",
                      borderColor: "#1F2937",
                      borderRadius: "8px",
                      fontSize: "12px",
                    }}
                  />
                  <Bar dataKey="Custo USD" fill="#38BDF8" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* 22 Agents Ranking Table */}
      <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-slate-100">
              Ranking dos {sortedAgents.length} Agentes do Ecossistema
            </h2>
            <p className="text-[11px] text-slate-400">
              Inclui peso de definição no catálogo (~4 chars/tok) e telemetria de execução
            </p>
          </div>
          <div className="inline-flex flex-wrap rounded-lg border border-[#1F2937] bg-[#0B0E14] p-0.5 text-xs">
            {(
              [
                ["runs", "Mais usados"],
                ["cost", "Mais caros"],
                ["rework", "Mais rework"],
                ["catalog", "Peso catálogo"],
              ] as [SortKey, string][]
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setSortBy(key)}
                className={`rounded-md px-2.5 py-1 transition ${
                  sortBy === key ? "bg-sky-500/20 text-sky-300" : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[740px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1F2937] text-[11px] uppercase tracking-wider text-slate-500">
                <th className="py-2 pr-3">#</th>
                <th className="py-2 pr-3">Agente</th>
                <th className="py-2 pr-3">Papel</th>
                <th className="py-2 pr-3 text-right">Runs</th>
                <th className="py-2 pr-3 text-right">Tokens Reais</th>
                <th className="py-2 pr-3 text-right">Tokens Est.</th>
                <th className="py-2 pr-3 text-right">Custo USD</th>
                <th className="py-2 pr-3 text-right">Rework</th>
                <th className="py-2 text-right">Definição (est.)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1F2937]/70">
              {sortedAgents.map((ag, idx) => (
                <tr key={ag.name} className="transition hover:bg-slate-800/35">
                  <td className="py-2.5 pr-3 font-mono-num text-slate-500">{idx + 1}</td>
                  <td className="py-2.5 pr-3 font-mono-num font-medium text-slate-200">{ag.name}</td>
                  <td className="py-2.5 pr-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                        ag.role_type === "orchestrator"
                          ? "border border-sky-500/40 bg-sky-500/15 text-sky-300"
                          : "border border-slate-700 bg-slate-800/60 text-slate-300"
                      }`}
                    >
                      {ag.role_type === "orchestrator" ? "Orquestrador" : "Subagente"}
                    </span>
                  </td>
                  <td className="py-2.5 pr-3 text-right font-mono-num text-slate-200">{ag.runs_count}</td>
                  <td className="py-2.5 pr-3 text-right font-mono-num text-emerald-400">
                    {ag.real_tokens.toLocaleString("pt-BR")}
                  </td>
                  <td className="py-2.5 pr-3 text-right font-mono-num text-amber-400">
                    ~{ag.estimated_tokens.toLocaleString("pt-BR")}
                  </td>
                  <td className="py-2.5 pr-3 text-right font-mono-num text-slate-200">
                    ${ag.cost_usd.toFixed(4)}
                  </td>
                  <td className="py-2.5 pr-3 text-right font-mono-num">
                    {ag.rework_count > 0 ? (
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          ag.max_iteration >= 3
                            ? "border border-rose-500/40 bg-rose-500/15 text-rose-400"
                            : "border border-amber-500/40 bg-amber-500/15 text-amber-400"
                        }`}
                      >
                        {ag.rework_count}x (it {ag.max_iteration}/3)
                      </span>
                    ) : (
                      <span className="text-slate-600">0</span>
                    )}
                  </td>
                  <td className="py-2.5 text-right font-mono-num text-slate-400">
                    ~{ag.catalog_tokens_est.toLocaleString("pt-BR")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
