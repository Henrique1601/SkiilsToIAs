import { useState } from "react";
import { Save, X } from "lucide-react";
import type { DashboardSettings } from "../types";

interface SettingsModalProps {
  settings: DashboardSettings;
  onClose: () => void;
  onSave: (partial: Partial<DashboardSettings>) => Promise<void>;
}

export function SettingsModal({ settings, onClose, onSave }: SettingsModalProps) {
  const [dailyBudget, setDailyBudget] = useState(String(settings.daily_budget_usd));
  const [ctxWarn, setCtxWarn] = useState(String(settings.context_warning_tokens));
  const [sessWarn, setSessWarn] = useState(String(settings.session_warning_tokens));
  const [pricing, setPricing] = useState<Record<string, { input: number; output: number }>>(
    JSON.parse(JSON.stringify(settings.pricing_per_1m))
  );
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    try {
      await onSave({
        daily_budget_usd: Number(dailyBudget) || 5.0,
        context_warning_tokens: Number(ctxWarn) || 8000,
        session_warning_tokens: Number(sessWarn) || 100000,
        pricing_per_1m: pricing,
      });
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-2xl rounded-2xl border border-[#1F2937] bg-[#121722] p-5 shadow-2xl">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-slate-100">Configurações Locais</h2>
            <p className="text-xs text-slate-400">
              Salvo em <code className="font-mono-num">.cache/dashboard_settings.json</code>
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-[#1F2937] p-1.5 text-slate-400 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
          <label className="text-xs text-slate-300">
            Orçamento diário (USD)
            <input
              type="number"
              step="0.5"
              value={dailyBudget}
              onChange={(e) => setDailyBudget(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#1F2937] bg-[#0B0E14] px-2.5 py-1.5 font-mono-num text-slate-100"
            />
          </label>
          <label className="text-xs text-slate-300">
            Alerta contexto (tok)
            <input
              type="number"
              step="500"
              value={ctxWarn}
              onChange={(e) => setCtxWarn(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#1F2937] bg-[#0B0E14] px-2.5 py-1.5 font-mono-num text-slate-100"
            />
          </label>
          <label className="text-xs text-slate-300">
            Alerta sessão (tok)
            <input
              type="number"
              step="10000"
              value={sessWarn}
              onChange={(e) => setSessWarn(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#1F2937] bg-[#0B0E14] px-2.5 py-1.5 font-mono-num text-slate-100"
            />
          </label>
        </div>

        <div className="mt-4">
          <div className="mb-2 text-xs font-semibold text-slate-200">
            Tabela de preços (USD por 1M de tokens)
          </div>
          <div className="max-h-60 space-y-2 overflow-y-auto pr-1">
            {Object.entries(pricing).map(([model, vals]) => (
              <div key={model} className="grid grid-cols-3 items-center gap-2 text-xs">
                <div className="font-mono-num text-slate-300 truncate">{model}</div>
                <input
                  type="number"
                  step="0.05"
                  value={vals.input}
                  onChange={(e) =>
                    setPricing((prev) => ({
                      ...prev,
                      [model]: { ...prev[model], input: Number(e.target.value) || 0 },
                    }))
                  }
                  placeholder="Input"
                  className="rounded-lg border border-[#1F2937] bg-[#0B0E14] px-2 py-1 font-mono-num text-slate-100"
                />
                <input
                  type="number"
                  step="0.05"
                  value={vals.output}
                  onChange={(e) =>
                    setPricing((prev) => ({
                      ...prev,
                      [model]: { ...prev[model], output: Number(e.target.value) || 0 },
                    }))
                  }
                  placeholder="Output"
                  className="rounded-lg border border-[#1F2937] bg-[#0B0E14] px-2 py-1 font-mono-num text-slate-100"
                />
              </div>
            ))}
          </div>
        </div>

        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-[#1F2937] px-3 py-1.5 text-xs text-slate-300 hover:text-white"
          >
            Cancelar
          </button>
          <button
            type="button"
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3.5 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-sky-400 disabled:opacity-50"
          >
            <Save className="h-3.5 w-3.5" />
            {saving ? "Salvando..." : "Salvar"}
          </button>
        </div>
      </div>
    </div>
  );
}
