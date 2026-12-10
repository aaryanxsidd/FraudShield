import React from "react";

const RISK_STYLES: Record<string, string> = {
  low: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  medium: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  high: "bg-orange-500/15 text-orange-300 border-orange-500/30",
  critical: "bg-rose-500/15 text-rose-300 border-rose-500/40",
};

const STATUS_STYLES: Record<string, string> = {
  completed: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  active: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  resolved: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  false_positive: "bg-slate-600/25 text-slate-300 border-slate-500/40",
  acknowledged: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30",
  under_investigation: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30",
  open: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  unread: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  pending: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  flagged: "bg-orange-500/15 text-orange-300 border-orange-500/30",
  escalated: "bg-orange-500/15 text-orange-300 border-orange-500/30",
  frozen: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  suspended: "bg-orange-500/15 text-orange-300 border-orange-500/30",
  failed: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  blocked: "bg-rose-500/20 text-rose-300 border-rose-500/40",
  confirmed_fraud: "bg-rose-500/20 text-rose-300 border-rose-500/40",
  closed: "bg-slate-700/40 text-slate-400 border-slate-600/40",
  dismissed: "bg-slate-700/40 text-slate-400 border-slate-600/40",
};

export const RiskBadge: React.FC<{ category?: string | null; score?: number | null }> = ({
  category,
  score,
}) => {
  const key = (category || "low").toLowerCase();
  const cls = RISK_STYLES[key] || RISK_STYLES.low;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${cls}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {key}
      {typeof score === "number" && <span className="font-mono opacity-85">({score.toFixed(0)})</span>}
    </span>
  );
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const key = status.toLowerCase();
  const cls = STATUS_STYLES[key] || "bg-slate-700/40 text-slate-300 border-slate-600/40";
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium capitalize ${cls}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
};
