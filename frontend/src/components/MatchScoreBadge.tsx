import React from "react";
import { getScoreColor } from "@/lib/utils";

interface MatchScoreBadgeProps {
  score: number;
  size?: "sm" | "md" | "lg";
  showLabel?: boolean;
}

export function MatchScoreBadge({
  score,
  size = "md",
  showLabel = true,
}: MatchScoreBadgeProps) {
  const { badge, label } = getScoreColor(score);

  const sizeClasses = {
    sm: "px-2 py-0.5 text-xs font-semibold gap-1",
    md: "px-2.5 py-1 text-sm font-bold gap-1.5",
    lg: "px-3.5 py-1.5 text-base font-extrabold gap-2",
  };

  return (
    <div
      className={`inline-flex items-center rounded-full border shadow-sm ${badge} ${sizeClasses[size]}`}
    >
      <span className="relative flex h-2 w-2">
        {score >= 70 && (
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
        )}
        <span
          className={`relative inline-flex rounded-full h-2 w-2 ${
            score >= 70 ? "bg-emerald-400" : score >= 50 ? "bg-cyan-400" : "bg-slate-400"
          }`}
        ></span>
      </span>

      <span>{Math.round(score)}%</span>

      {showLabel && (
        <span className="text-[10px] font-medium opacity-85 uppercase tracking-wider hidden xs:inline">
          {label}
        </span>
      )}
    </div>
  );
}

