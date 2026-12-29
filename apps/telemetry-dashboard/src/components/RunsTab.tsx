import { Fragment, useMemo, useState } from "react";
import { ChevronDown, ChevronRight, Search } from "lucide-react";
import type { HandoffRecord, TelemetryEvent } from "../types";
import { TokenBadge, VerdictBadge } from "./TokenBadge";

interface RunsTabProps {
  events: TelemetryEvent[];
  handoffs: HandoffRecord[];
}

export function RunsTab({ events, handoffs }: RunsTabProps) {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [verdictFilter, setVerdictFilter] = useState("all");
  const [iterFilter, setIterFilter] = useState("all");
  const [expandedKey, setExpandedKey] = useState<string | null>(null);

  const filteredHandoffs = useMemo(() => {
    const q = search.trim().toLowerCase();
    return handoffs.filter((h) => {
      if (statusFilter !== "all" && h.status.toLowerCase() !== statusFilter) return false;
      if (verdictFilter !== "all" && (h.verdict || "").toLowerCase() !== verdictFilter) return false;
      if (iterFilter !== "all" && String(h.iteration) !== iterFilter) return false;
      if (q) {
        const hay = `${h.run_id} ${h.from_agent} ${h.to_agent} ${h.goal} ${h.model}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [handoffs, search, statusFilter, verdictFilter, iterFilter]);

  const filteredEvents = useMemo(() => {
    const q = search.trim().toLowerCase();
    return events.filter((e) => {
      if (statusFilter !== "all" && e.status.toLowerCase() !== statusFilter) return false;
      if (q) {
        const hay = `${e.run_id} ${e.agent} ${e.action} ${e.model}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [events, search, statusFilter]);

  return (
    <div className="space-y-4">
      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[#1F2937] bg-[#121722] p-3">
        <div className="relative min-w-[200px] flex-1">
          <Search className="pointer-events-none absolute top-2 left-2.5 h-3.5 w-3.5 text-slate-500" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filtrar por agente, run_id, goal ou modelo..."
            className="w-full rounded-lg border border-[#1F2937] bg-[#0B0E14] py-1.5 pr-3 pl-8 text-xs text-slate-200 placeholder-slate-500 focus:border-sky-500 focus:outline-none"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-[#1F2937] bg-[#0B0E14] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
        >
          <option value="all">Status: Todos</option>
          <option value="done">done</option>
          <option value="needs_review">needs_review</option>
          <option value="blocked">blocked</option>
          <option value="ok">ok</option>
          <option value="rework">rework</option>
        </select>
        <select
          value={verdictFilter}
          onChange={(e) => setVerdictFilter(e.target.value)}
          className="rounded-lg border border-[#1F2937] bg-[#0B0E14] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
        >
          <option value="all">Veredicto: Todos</option>
          <option value="approved">approved</option>
          <option value="rework">rework</option>
          <option value="rejected">rejected</option>
        </select>
        <select
          value={iterFilter}
          onChange={(e) => setIterFilter(e.target.value)}
          className="rounded-lg border border-[#1F2937] bg-[#0B0E14] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
        >
          <option value="all">Iteração: 1..3</option>
          <option value="1">Iteração 1</option>
          <option value="2">Iteração 2</option>
          <option value="3">Iteração 3 (max)</option>
        </select>
      </div>

      {/* Handoffs v2 Table */}
      <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-100">
            Handoffs v2 ({filteredHandoffs.length})
          </h2>
          <span className="text-[11px] text-slate-400">
            Clique em uma linha para expandir achados e arquivos alterados
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[780px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1F2937] text-[11px] uppercase tracking-wider text-slate-500">
                <th className="w-7 py-2" />
                <th className="py-2 pr-3">Timestamp</th>
                <th className="py-2 pr-3">Fluxo (from → to)</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Veredicto</th>
                <th className="py-2 pr-3 text-center">Iter</th>
                <th className="py-2 pr-3 text-right">Tokens</th>
                <th className="py-2 text-center">Origem</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1F2937]/70">
              {filteredHandoffs.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-6 text-center text-slate-500">
                    Nenhum handoff v2 encontrado com os filtros atuais.
                  </td>
                </tr>
              ) : (
                filteredHandoffs.map((h, i) => {
                  const key = `${h.timestamp}-${h.task_id}-${i}`;
                  const isOpen = expandedKey === key;
                  const tokDisplay = !h.tokens_is_estimate && (h.input_tokens > 0 || h.output_tokens > 0)
                    ? h.input_tokens + h.output_tokens
                    : h.tokens_estimated;
                  return (
                    <Fragment key={key}>
                      <tr
                        onClick={() => setExpandedKey(isOpen ? null : key)}
                        className="cursor-pointer transition hover:bg-slate-800/40"
                      >
                        <td className="py-2.5 text-slate-500">
                          {isOpen ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
                        </td>
                        <td className="py-2.5 pr-3 font-mono-num text-[11px] text-slate-400">
                          {h.timestamp.replace("T", " ").replace("Z", "")}
                        </td>
                        <td className="py-2.5 pr-3">
                          <div className="font-mono-num text-slate-200">
                            {h.from_agent} <span className="text-slate-500">→</span> {h.to_agent}
                          </div>
                          <div className="truncate text-[11px] text-slate-400 max-w-md">{h.goal}</div>
                        </td>
                        <td className="py-2.5 pr-3 font-mono-num text-slate-300">{h.status}</td>
                        <td className="py-2.5 pr-3">
                          <VerdictBadge verdict={h.verdict} iteration={h.iteration} />
                        </td>
                        <td className="py-2.5 pr-3 text-center font-mono-num text-slate-300">
                          {h.iteration}/3
                        </td>
                        <td className="py-2.5 pr-3 text-right font-mono-num text-slate-200">
                          {h.tokens_is_estimate ? `~${tokDisplay.toLocaleString("pt-BR")}` : tokDisplay.toLocaleString("pt-BR")}
                        </td>
                        <td className="py-2.5 text-center">
                          <TokenBadge isEstimate={h.tokens_is_estimate} compact />
                        </td>
                      </tr>
                      {isOpen && (
                        <tr className="bg-[#0B0E14]/70">
                          <td colSpan={8} className="p-4">
                            <div className="grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-3">
                              <div>
                                <div className="mb-1 text-[10px] font-semibold uppercase text-slate-500">
                                  Achados (findings)
                                </div>
                                {h.findings.length ? (
                                  <ul className="list-disc space-y-0.5 pl-4 text-slate-300">
                                    {h.findings.map((f, fi) => (
                                      <li key={fi}>{typeof f === "string" ? f : JSON.stringify(f)}</li>
                                    ))}
                                  </ul>
                                ) : (
                                  <span className="text-slate-500">Sem achados registrados</span>
                                )}
                              </div>
                              <div>
                                <div className="mb-1 text-[10px] font-semibold uppercase text-slate-500">
                                  Arquivos alterados
                                </div>
                                {h.files_changed.length ? (
                                  <ul className="space-y-0.5 font-mono-num text-[11px] text-sky-300">
                                    {h.files_changed.map((fc, fci) => (
                                      <li key={fci}>{fc}</li>
                                    ))}
                                  </ul>
                                ) : (
                                  <span className="text-slate-500">Nenhum</span>
                                )}
                              </div>
                              <div>
                                <div className="mb-1 text-[10px] font-semibold uppercase text-slate-500">
                                  Próxima ação &amp; Bloqueios
                                </div>
                                <div className="text-slate-300">{h.next_action || "—"}</div>
                                {h.blockers.length > 0 && (
                                  <div className="mt-1.5 rounded border border-rose-500/30 bg-rose-500/10 px-2 py-1 text-[11px] text-rose-300">
                                    {h.blockers.join(" | ")}
                                  </div>
                                )}
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Events Table */}
      <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
        <h2 className="mb-3 text-sm font-semibold text-slate-100">
          Eventos de Runs ({filteredEvents.length})
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1F2937] text-[11px] uppercase tracking-wider text-slate-500">
                <th className="py-2 pr-3">Timestamp</th>
                <th className="py-2 pr-3">Agente</th>
                <th className="py-2 pr-3">Ação</th>
                <th className="py-2 pr-3">Modelo</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3 text-right">Duração</th>
                <th className="py-2 pr-3 text-right">Tokens</th>
                <th className="py-2 text-center">Origem</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1F2937]/70">
              {filteredEvents.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-6 text-center text-slate-500">
                    Nenhum evento encontrado.
                  </td>
                </tr>
              ) : (
                filteredEvents.map((e, i) => {
                  const tok = !e.tokens_is_estimate && (e.input_tokens > 0 || e.output_tokens > 0)
                    ? e.input_tokens + e.output_tokens
                    : e.tokens_estimated;
                  return (
                    <tr key={`${e.timestamp}-${e.agent}-${i}`} className="hover:bg-slate-800/35">
                      <td className="py-2 pr-3 font-mono-num text-[11px] text-slate-400">
                        {e.timestamp.replace("T", " ").replace("Z", "")}
                      </td>
                      <td className="py-2 pr-3 font-mono-num text-slate-200">{e.agent}</td>
                      <td className="py-2 pr-3 text-slate-300">{e.action}</td>
                      <td className="py-2 pr-3 font-mono-num text-[11px] text-slate-400">{e.model || "—"}</td>
                      <td className="py-2 pr-3 font-mono-num text-slate-300">{e.status}</td>
                      <td className="py-2 pr-3 text-right font-mono-num text-slate-400">
                        {e.duration_ms.toFixed(0)} ms
                      </td>
                      <td className="py-2 pr-3 text-right font-mono-num text-slate-200">
                        {e.tokens_is_estimate ? `~${tok.toLocaleString("pt-BR")}` : tok.toLocaleString("pt-BR")}
                      </td>
                      <td className="py-2 text-center">
                        <TokenBadge isEstimate={e.tokens_is_estimate} compact />
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
