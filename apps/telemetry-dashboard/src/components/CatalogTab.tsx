import { useMemo, useState } from "react";
import { Search } from "lucide-react";
import type { CatalogItem, CategoryBreakdown } from "../types";
import { TokenBadge } from "./TokenBadge";

interface CatalogTabProps {
  items: CatalogItem[];
  categories: CategoryBreakdown[];
  totalTokens: number;
  warningThreshold: number;
}

export function CatalogTab({ items, categories, totalTokens, warningThreshold }: CatalogTabProps) {
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return items.filter((it) => {
      if (typeFilter !== "all" && it.type !== typeFilter) return false;
      if (categoryFilter !== "all" && it.category !== categoryFilter) return false;
      if (q && !`${it.name} ${it.category} ${it.path}`.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [items, search, typeFilter, categoryFilter]);

  const maxTokens = items[0]?.estimated_tokens || 1;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#1F2937] bg-[#121722] p-3">
        <div className="relative min-w-[200px] flex-1">
          <Search className="pointer-events-none absolute top-2 left-2.5 h-3.5 w-3.5 text-slate-500" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar skill, agente ou MCP mais pesado..."
            className="w-full rounded-lg border border-[#1F2937] bg-[#0B0E14] py-1.5 pr-3 pl-8 text-xs text-slate-200 placeholder-slate-500 focus:border-sky-500 focus:outline-none"
          />
        </div>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="rounded-lg border border-[#1F2937] bg-[#0B0E14] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
        >
          <option value="all">Tipo: Todos</option>
          <option value="skill">skill</option>
          <option value="agent">agent</option>
          <option value="mcp">mcp</option>
        </select>
        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="rounded-lg border border-[#1F2937] bg-[#0B0E14] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
        >
          <option value="all">Categoria: Todas</option>
          {categories.map((c) => (
            <option key={c.category} value={c.category}>
              {c.category} ({c.items})
            </option>
          ))}
        </select>
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <span className="font-mono-num">Total: ~{totalTokens.toLocaleString("pt-BR")}</span>
          <TokenBadge isEstimate />
        </div>
      </div>

      <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
        <div className="mb-3">
          <h2 className="text-sm font-semibold text-slate-100">
            Itens Mais Pesados para Poda de Contexto (Top {filtered.length})
          </h2>
          <p className="text-[11px] text-slate-400">
            Itens acima de {warningThreshold.toLocaleString("pt-BR")} tok (estimativa) são destacados em âmbar/rosa
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1F2937] text-[11px] uppercase tracking-wider text-slate-500">
                <th className="py-2 pr-3">Nome</th>
                <th className="py-2 pr-3">Tipo</th>
                <th className="py-2 pr-3">Categoria</th>
                <th className="py-2 pr-3">Peso relativo</th>
                <th className="py-2 pr-3 text-right">Tokens (est.)</th>
                <th className="py-2 text-center">Origem</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1F2937]/70">
              {filtered.map((it) => {
                const pct = Math.min(100, (it.estimated_tokens / maxTokens) * 100);
                const overWarn = it.estimated_tokens >= warningThreshold;
                return (
                  <tr key={`${it.type}-${it.path}`} className="hover:bg-slate-800/35">
                    <td className="py-2.5 pr-3">
                      <div className="font-mono-num font-medium text-slate-200">{it.name}</div>
                      <div className="font-mono-num text-[10px] text-slate-500">{it.path}</div>
                    </td>
                    <td className="py-2.5 pr-3">
                      <span className="rounded border border-slate-700 bg-slate-800/70 px-1.5 py-0.5 font-mono-num text-[10px] text-slate-300">
                        {it.type}
                      </span>
                    </td>
                    <td className="py-2.5 pr-3 text-slate-400">{it.category}</td>
                    <td className="py-2.5 pr-3 w-44">
                      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
                        <div
                          className={`h-full rounded-full ${overWarn ? "bg-amber-400" : "bg-sky-400"}`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </td>
                    <td
                      className={`py-2.5 pr-3 text-right font-mono-num font-semibold ${
                        overWarn ? "text-amber-300" : "text-slate-200"
                      }`}
                    >
                      ~{it.estimated_tokens.toLocaleString("pt-BR")}
                    </td>
                    <td className="py-2.5 text-center">
                      <TokenBadge isEstimate compact />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
