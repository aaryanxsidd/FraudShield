import React from "react";
import type { LucideIcon } from "lucide-react";

interface StatCardProps {
  title: string;
  value: string;
  subtitle?: string;
  icon: LucideIcon;
  tone?: "cyan" | "emerald" | "amber" | "rose" | "slate";
}

const TONE_MAP = {
  cyan: "text-cyan-400 bg-cyan-500/10 border-cyan-500/20",
  emerald: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
  amber: "text-amber-400 bg-amber-500/10 border-amber-500/20",
  rose: "text-rose-400 bg-rose-500/10 border-rose-500/20",
  slate: "text-slate-300 bg-slate-700/30 border-slate-600/30",
};

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  tone = "cyan",
}) => {
  return (
    <div className="fs-card p-4 sm:p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-[11px] sm:text-xs font-medium uppercase tracking-wider text-slate-400 truncate">
            {title}
          </p>
          <p className="mt-1.5 sm:mt-2 text-lg sm:text-xl xl:text-2xl font-semibold tracking-tight text-white font-mono tabular-nums break-words">
            {value}
          </p>
          {subtitle && (
            <p className="mt-1 sm:mt-1.5 text-[11px] sm:text-xs text-slate-400 leading-snug">
              {subtitle}
            </p>
          )}
        </div>
        <div className={`rounded-lg border p-2 sm:p-2.5 shrink-0 ${TONE_MAP[tone]}`}>
          <Icon className="h-4 w-4 sm:h-5 sm:w-5" />
        </div>
      </div>
    </div>
  );
};
