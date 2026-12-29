import { CheckCircle2, Lock, ShieldCheck, XCircle } from "lucide-react";
import type { LocalSessionItem, SourceStatus } from "../types";
import { TokenBadge } from "./TokenBadge";

interface PrivacySourcesTabProps {
  sources: SourceStatus[];
  topSessions: LocalSessionItem[];
  claudeFallbackReason: string;
}

export function PrivacySourcesTab({
  sources,
  topSessions,
  claudeFallbackReason,
}: PrivacySourcesTabProps) {
  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4">
        <div className="flex items-start gap-3">
          <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-emerald-400" />
          <div>
            <h2 className="text-sm font-semibold text-emerald-200">
              Garantia de Privacidade 100% Local
            </h2>
            <p className="mt-1 text-xs text-emerald-100/80">
              Este cockpit opera estritamente em <code className="font-mono-num">127.0.0.1</code>,
              sem telemetria externa, sem envio de prompts, código ou segredos. Logs de sessão do
              Antigravity/Claude são inspecionados apenas via metadados de arquivo (
              <code className="font-mono-num">os.stat().st_size</code> e{" "}
              <code className="font-mono-num">st_mtime</code>).
            </p>
          </div>
        </div>
      </div>

      {/* Sources Status */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
        {sources.map((src) => (
          <div key={src.name} className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
            <div className="flex items-center justify-between gap-2">
              <div className="text-sm font-semibold text-slate-100">{src.name}</div>
              {src.available ? (
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
              ) : (
                <XCircle className="h-4 w-4 shrink-0 text-amber-400" />
              )}
            </div>
            <div className="mt-1 font-mono-num text-[11px] text-slate-400">{src.path}</div>
            <div className="mt-2 flex items-center justify-between text-xs">
              <span className="inline-flex items-center gap-1 rounded-full border border-[#1F2937] bg-[#0B0E14] px-2 py-0.5 text-[10px] text-slate-300">
                <Lock className="h-2.5 w-2.5 text-sky-400" />
                {src.privacy === "metadata_only" ? "somente metadados" : "100% local"}
              </span>
              <span className="font-mono-num text-slate-200">{src.records} itens</span>
            </div>
            <div className="mt-2 text-[11px] text-slate-500">{src.note}</div>
          </div>
        ))}
      </div>

      {/* Top local sessions */}
      <div className="rounded-xl border border-[#1F2937] bg-[#121722] p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-slate-100">
              Maiores Sessões Locais (ID truncado · metadata-only)
            </h2>
            {claudeFallbackReason && (
              <p className="text-[11px] text-amber-400/90">Claude: {claudeFallbackReason}</p>
            )}
          </div>
          <TokenBadge isEstimate />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[600px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1F2937] text-[11px] uppercase tracking-wider text-slate-500">
                <th className="py-2 pr-3">ID (truncado)</th>
                <th className="py-2 pr-3">Fonte</th>
                <th className="py-2 pr-3 text-right">Tamanho</th>
                <th className="py-2 pr-3 text-right">Tokens (est.)</th>
                <th className="py-2 text-right">Modificado em</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1F2937]/70">
              {topSessions.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-slate-500">
                    Nenhuma sessão local encontrada.
                  </td>
                </tr>
              ) : (
                topSessions.map((s) => (
                  <tr key={`${s.source}-${s.id}`} className="hover:bg-slate-800/35">
                    <td className="py-2 pr-3 font-mono-num text-slate-200">{s.id}</td>
                    <td className="py-2 pr-3 capitalize text-slate-400">{s.source}</td>
                    <td className="py-2 pr-3 text-right font-mono-num text-slate-300">
                      {s.size_kb.toFixed(1)} KB
                    </td>
                    <td className="py-2 pr-3 text-right font-mono-num text-amber-300">
                      ~{s.estimated_tokens.toLocaleString("pt-BR")}
                    </td>
                    <td className="py-2 text-right font-mono-num text-[11px] text-slate-400">
                      {s.last_modified.replace("T", " ").replace("Z", "")}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
