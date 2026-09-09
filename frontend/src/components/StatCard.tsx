import React from "react";
import { LucideIcon } from "lucide-react";

interface StatCardProps {
  title: string;
  value: string | number;
  icon: LucideIcon;
  description?: string;
  trend?: string;
  accentColor?: "emerald" | "cyan" | "indigo" | "amber" | "rose";
}

export function StatCard({
  title,
  value,
  icon: Icon,
  description,
  trend,
  accentColor = "emerald",
}: StatCardProps) {
  const colorMap = {
    emerald: {
      iconBg: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20",
      accent: "from-emerald-500/20 to-transparent",
    },
    cyan: {
      iconBg: "bg-cyan-500/10 text-cyan-400 border-cyan-500/20",
      accent: "from-cyan-500/20 to-transparent",
    },
    indigo: {
      iconBg: "bg-indigo-500/10 text-indigo-400 border-indigo-500/20",
      accent: "from-indigo-500/20 to-transparent",
    },
    amber: {
      iconBg: "bg-amber-500/10 text-amber-400 border-amber-500/20",
      accent: "from-amber-500/20 to-transparent",
    },
    rose: {
      iconBg: "bg-rose-500/10 text-rose-400 border-rose-500/20",
      accent: "from-rose-500/20 to-transparent",
    },
  };

  const selected = colorMap[accentColor];

  return (
    <div className="relative overflow-hidden rounded-2xl border border-white/10 bg-slate-900/60 p-5 shadow-lg backdrop-blur-md transition-all hover:border-white/20">
      <div
        className={`absolute top-0 right-0 h-24 w-24 bg-gradient-to-br ${selected.accent} rounded-full blur-2xl opacity-50 -mr-6 -mt-6 pointer-events-none`}
      />

      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            {title}
          </p>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold tracking-tight text-white">{value}</span>
            {trend && (
              <span className="text-xs font-medium text-emerald-400 bg-emerald-500/10 px-1.5 py-0.5 rounded border border-emerald-500/20">
                {trend}
              </span>
            )}
          </div>
          {description && (
            <p className="mt-1 text-xs text-slate-400 line-clamp-1">{description}</p>
          )}
        </div>

        <div
          className={`flex h-11 w-11 items-center justify-center rounded-xl border p-2.5 ${selected.iconBg}`}
        >
          <Icon className="h-6 w-6" />
        </div>
      </div>
    </div>
  );
}

