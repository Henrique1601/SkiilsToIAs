interface TokenBadgeProps {
  isEstimate: boolean;
  compact?: boolean;
}

export function TokenBadge({ isEstimate, compact = false }: TokenBadgeProps) {
  if (!isEstimate) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/40 bg-emerald-500/15 px-2 py-0.5 font-mono-num text-[10px] font-semibold tracking-wide text-emerald-400">
        <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
        REAL
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/40 bg-amber-500/15 px-2 py-0.5 font-mono-num text-[10px] font-semibold tracking-wide text-amber-400">
      <span className="h-1.5 w-1.5 rounded-full bg-amber-400" />
      {compact ? "EST" : "EST ~4c/t"}
    </span>
  );
}

export function VerdictBadge({ verdict, iteration }: { verdict: string; iteration?: number }) {
  const v = (verdict || "").toLowerCase();
  if (v === "rework" && (iteration ?? 0) >= 3) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-rose-500/50 bg-rose-500/15 px-2 py-0.5 font-mono-num text-[10px] font-semibold text-rose-400">
        REWORK {iteration}/3
      </span>
    );
  }
  if (v === "approved") {
    return (
      <span className="inline-flex items-center rounded-full border border-emerald-500/40 bg-emerald-500/15 px-2 py-0.5 font-mono-num text-[10px] font-semibold text-emerald-400">
        APPROVED
      </span>
    );
  }
  if (v === "rejected") {
    return (
      <span className="inline-flex items-center rounded-full border border-rose-500/40 bg-rose-500/15 px-2 py-0.5 font-mono-num text-[10px] font-semibold text-rose-400">
        REJECTED
      </span>
    );
  }
  if (v === "rework") {
    return (
      <span className="inline-flex items-center rounded-full border border-amber-500/40 bg-amber-500/15 px-2 py-0.5 font-mono-num text-[10px] font-semibold text-amber-400">
        REWORK{iteration ? ` ${iteration}/3` : ""}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full border border-slate-700 bg-slate-800/70 px-2 py-0.5 font-mono-num text-[10px] text-slate-400">
      —
    </span>
  );
}
