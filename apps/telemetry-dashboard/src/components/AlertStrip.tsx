import { AlertTriangle, Info, ShieldAlert } from "lucide-react";
import type { AlertItem } from "../types";

export function AlertStrip({ alerts }: { alerts: AlertItem[] }) {
  if (!alerts.length) return null;

  return (
    <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
      {alerts.map((alert) => {
        const isCritical = alert.severity === "critical";
        const isWarning = alert.severity === "warning";
        const styles = isCritical
          ? "border-rose-500/40 bg-rose-500/10 text-rose-200"
          : isWarning
          ? "border-amber-500/40 bg-amber-500/10 text-amber-200"
          : "border-sky-500/35 bg-sky-500/10 text-sky-200";
        const Icon = isCritical ? ShieldAlert : isWarning ? AlertTriangle : Info;
        return (
          <div
            key={alert.id}
            className={`flex items-start gap-2.5 rounded-xl border px-3.5 py-2.5 ${styles}`}
          >
            <Icon className="mt-0.5 h-4 w-4 shrink-0" />
            <div className="min-w-0">
              <div className="text-xs font-semibold">{alert.title}</div>
              <div className="mt-0.5 text-[11px] opacity-85">{alert.detail}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
