import React from "react";
import Link from "next/link";
import {
  Building2,
  MapPin,
  ExternalLink,
  Sparkles,
  ArrowRight,
  Clock,
  Briefcase,
  DollarSign,
} from "lucide-react";
import { Opportunity, MatchResult } from "@/lib/types";
import { MatchScoreBadge } from "./MatchScoreBadge";
import { formatRelativeTime, getRecommendationBadge } from "@/lib/utils";

interface OpportunityCardProps {
  opportunity: Opportunity;
  match?: MatchResult;
  onDispatchAlert?: (opportunityId: string) => void;
}

export function OpportunityCard({
  opportunity,
  match,
  onDispatchAlert,
}: OpportunityCardProps) {
  const score = match?.score;
  const aiEval = match?.stage2_ai_evaluation;
  const aiBadge = aiEval ? getRecommendationBadge(aiEval.recommendation) : null;

  return (
    <div className="group relative flex flex-col justify-between overflow-hidden rounded-2xl border border-white/10 bg-slate-900/60 p-5 shadow-lg backdrop-blur-md transition-all hover:border-emerald-500/40 hover:bg-slate-900/80 hover:shadow-xl hover:shadow-emerald-950/20">
      {/* Top Bar: Company, Type & Score */}
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-tr from-slate-800 to-slate-700 border border-white/10 text-emerald-400 font-bold text-sm">
              <Building2 className="h-5 w-5" />
            </div>
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                {opportunity.company}
              </h4>
              <div className="flex items-center gap-2 mt-0.5">
                <span className="text-xs font-medium text-slate-300 flex items-center gap-1">
                  <Clock className="h-3 w-3 text-slate-500" />
                  {formatRelativeTime(opportunity.published_at || opportunity.created_at)}
                </span>
                {opportunity.remote && (
                  <span className="rounded-full bg-cyan-500/10 px-2 py-0.5 text-[10px] font-semibold text-cyan-400 border border-cyan-500/20">
                    Remote
                  </span>
                )}
                <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-slate-300 capitalize">
                  {opportunity.opportunity_type.replace("_", " ")}
                </span>
              </div>
            </div>
          </div>

          {score !== undefined ? (
            <MatchScoreBadge score={score} size="md" />
          ) : (
            <span className="rounded-full bg-slate-800/80 px-2.5 py-1 text-xs text-slate-400 border border-white/5">
              Unmatched
            </span>
          )}
        </div>

        {/* Title */}
        <Link
          href={`/opportunities/${opportunity.id}`}
          className="mt-3 block group-hover:text-emerald-400 transition-colors"
        >
          <h3 className="text-base font-bold text-white line-clamp-1">
            {opportunity.title}
          </h3>
        </Link>

        {/* Location & Compensation */}
        <div className="mt-2 flex flex-wrap items-center gap-y-1 gap-x-3 text-xs text-slate-400">
          {opportunity.location && (
            <span className="flex items-center gap-1">
              <MapPin className="h-3.5 w-3.5 text-slate-500" />
              <span className="line-clamp-1">{opportunity.location}</span>
            </span>
          )}
          {opportunity.compensation && (
            <span className="flex items-center gap-1 text-emerald-400/90 font-medium">
              <DollarSign className="h-3.5 w-3.5 text-emerald-500" />
              <span>{opportunity.compensation}</span>
            </span>
          )}
          {opportunity.experience_level && (
            <span className="flex items-center gap-1">
              <Briefcase className="h-3.5 w-3.5 text-slate-500" />
              <span className="capitalize">{opportunity.experience_level}</span>
            </span>
          )}
        </div>

        {/* AI Insight Pill (if evaluated) */}
        {aiBadge && (
          <div className="mt-3 flex items-center gap-2 rounded-xl bg-slate-950/60 p-2 border border-white/5">
            <Sparkles className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
            <span
              className={`rounded-md px-1.5 py-0.5 text-[10px] font-bold border uppercase tracking-wider ${aiBadge.color}`}
            >
              {aiBadge.label}
            </span>
            <p className="text-[11px] text-slate-300 line-clamp-1">
              {aiEval?.evaluation_summary || aiEval?.key_reasons?.[0]}
            </p>
          </div>
        )}

        {/* Extracted Skills Chips */}
        {opportunity.skills && opportunity.skills.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {opportunity.skills.slice(0, 5).map((s, idx) => {
              const skillName = typeof s === "string" ? s : (s as any)?.skill_name || "";
              const isMatched = match?.score_breakdown?.matched_skills?.some(
                (ms) => ms.toLowerCase() === skillName.toLowerCase()
              );

              return (
                <span
                  key={idx}
                  className={`rounded-md px-2 py-0.5 text-[11px] font-medium border ${
                    isMatched
                      ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                      : "bg-slate-800/80 text-slate-300 border-white/5"
                  }`}
                >
                  {skillName}
                </span>
              );
            })}
            {opportunity.skills.length > 5 && (
              <span className="rounded-md bg-slate-800/50 px-1.5 py-0.5 text-[10px] text-slate-400">
                +{opportunity.skills.length - 5} more
              </span>
            )}
          </div>
        )}
      </div>

      {/* Action Footer */}
      <div className="mt-4 pt-3 border-t border-white/5 flex items-center justify-between gap-2">
        <Link
          href={`/opportunities/${opportunity.id}`}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-400 hover:text-emerald-300 transition-colors"
        >
          <span>View Intelligence</span>
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>

        <div className="flex items-center gap-2">
          {score !== undefined && score >= 70 && onDispatchAlert && (
            <button
              onClick={() => onDispatchAlert(opportunity.id)}
              className="rounded-lg bg-emerald-500/10 hover:bg-emerald-500/20 px-2.5 py-1 text-xs font-semibold text-emerald-300 border border-emerald-500/30 transition-colors flex items-center gap-1"
            >
              <Sparkles className="h-3 w-3" />
              <span>Alert</span>
            </button>
          )}

          <a
            href={opportunity.url || opportunity.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 rounded-lg bg-slate-800 hover:bg-slate-700 px-2.5 py-1 text-xs font-medium text-slate-200 transition-colors"
          >
            <span>Apply</span>
            <ExternalLink className="h-3 w-3 text-slate-400" />
          </a>
        </div>
      </div>
    </div>
  );
}

