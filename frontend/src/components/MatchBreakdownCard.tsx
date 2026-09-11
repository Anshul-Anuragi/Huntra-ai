import React from "react";
import { Check, X, ShieldCheck, Zap } from "lucide-react";
import { ScoreBreakdown } from "@/lib/types";

interface MatchBreakdownCardProps {
  score: number;
  breakdown: ScoreBreakdown;
}

export function MatchBreakdownCard({ score, breakdown }: MatchBreakdownCardProps) {
  const dimensions = [
    {
      label: "Role Title Alignment",
      score: breakdown.role_score,
      max: breakdown.max_role || 30,
      description: `Match type: ${breakdown.role_match_type || "evaluated"}`,
    },
    {
      label: "Skills Overlap",
      score: breakdown.skills_score ?? breakdown.skill_score ?? 0,
      max: breakdown.max_skill || 30,
      description: `${breakdown.matched_skills?.length || 0} skills matched`,
    },
    {
      label: "Location & Remote",
      score: breakdown.location_score,
      max: breakdown.max_location || 15,
      description: "Geographic & remote criteria",
    },
    {
      label: "Experience Level",
      score: breakdown.experience_score,
      max: breakdown.max_experience || 10,
      description: "Seniority compatibility",
    },
    {
      label: "Opportunity Type",
      score: breakdown.type_score,
      max: breakdown.max_type || 10,
      description: "Full-time, internship, or contract",
    },
    {
      label: "Publication Recency",
      score: breakdown.recency_score,
      max: breakdown.max_recency || 5,
      description: "Freshness score",
    },
  ];

  return (
    <div className="rounded-2xl border border-white/10 bg-slate-900/70 p-6 shadow-xl backdrop-blur-md">
      {/* Header */}
      <div className="flex items-center justify-between pb-4 border-b border-white/10">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">
              Stage-1 Deterministic Matching
            </h3>
            <p className="text-xs text-slate-400">
              100-point explainable algorithmic fit score
            </p>
          </div>
        </div>

        <div className="flex items-baseline gap-1">
          <span className="text-3xl font-extrabold text-emerald-400">
            {Math.round(score * 10) / 10}
          </span>
          <span className="text-xs text-slate-400 font-semibold">/ 100</span>
        </div>
      </div>

      {/* 6 Dimensions Progress Meters */}
      <div className="mt-5 grid grid-cols-1 md:grid-cols-2 gap-4">
        {dimensions.map((dim, idx) => {
          const percent = Math.min(100, Math.round((dim.score / dim.max) * 100));
          return (
            <div
              key={idx}
              className="rounded-xl border border-white/5 bg-slate-950/40 p-3.5 flex flex-col justify-between"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-300">{dim.label}</span>
                <span className="text-xs font-bold text-emerald-400">
                  {Math.round(dim.score * 10) / 10} / {dim.max} pts
                </span>
              </div>

              {/* Progress track */}
              <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-cyan-400 transition-all duration-500"
                  style={{ width: `${percent}%` }}
                />
              </div>

              <span className="mt-2 text-[10px] text-slate-400 capitalize">
                {dim.description}
              </span>
            </div>
          );
        })}
      </div>

      {/* Matched & Missing Skills Details */}
      <div className="mt-5 pt-4 border-t border-white/10 grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* Matched */}
        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-400 uppercase tracking-wider mb-2">
            <Check className="h-4 w-4" />
            <span>Matched User Skills ({breakdown.matched_skills?.length || 0})</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {breakdown.matched_skills && breakdown.matched_skills.length > 0 ? (
              breakdown.matched_skills.map((skill, idx) => (
                <span
                  key={idx}
                  className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-xs font-medium text-emerald-300 border border-emerald-500/30"
                >
                  {skill}
                </span>
              ))
            ) : (
              <span className="text-xs text-slate-400 italic">No skills directly matched</span>
            )}
          </div>
        </div>

        {/* Missing / Unmatched */}
        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-400 uppercase tracking-wider mb-2">
            <X className="h-4 w-4" />
            <span>Skill Gaps ({breakdown.missing_skills?.length || 0})</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {breakdown.missing_skills && breakdown.missing_skills.length > 0 ? (
              breakdown.missing_skills.map((skill, idx) => (
                <span
                  key={idx}
                  className="rounded-md bg-amber-500/10 px-2 py-0.5 text-xs font-medium text-amber-300 border border-amber-500/20"
                >
                  {skill}
                </span>
              ))
            ) : (
              <span className="text-xs text-slate-400 italic">
                Zero skill gaps! Full skill compatibility.
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

