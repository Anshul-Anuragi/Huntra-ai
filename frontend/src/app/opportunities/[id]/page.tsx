"use client";

import React, { useState, useEffect, useCallback, use } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  Building2,
  MapPin,
  Calendar,
  ExternalLink,
  Send,
  Sparkles,
  DollarSign,
  Briefcase,
  Share2,
} from "lucide-react";
import { api } from "@/lib/api";
import { Opportunity, MatchResult } from "@/lib/types";
import { MatchScoreBadge } from "@/components/MatchScoreBadge";
import { MatchBreakdownCard } from "@/components/MatchBreakdownCard";
import { AIEvaluationCard } from "@/components/AIEvaluationCard";
import { AppLayout } from "@/components/AppLayout";
import { useAuth, DEFAULT_USER_ID } from "@/context/AuthContext";
import { formatDate } from "@/lib/utils";
import { useToast } from "@/components/Toast";

interface OpportunityDetailPageProps {
  params: Promise<{ id: string }>;
}

export default function OpportunityDetailPage({ params }: OpportunityDetailPageProps) {
  const { id } = use(params);
  const { showToast } = useToast();
  const { currentUser } = useAuth();
  const activeUserId = currentUser?.id || DEFAULT_USER_ID;

  const [loading, setLoading] = useState(true);
  const [evaluatingAI, setEvaluatingAI] = useState(false);
  const [dispatching, setDispatching] = useState(false);

  const [opportunity, setOpportunity] = useState<Opportunity | null>(null);
  const [match, setMatch] = useState<MatchResult | null>(null);

  const loadOpportunityAndMatch = useCallback(
    async (includeAI = true) => {
      try {
        const opp = await api.getOpportunity(id);
        setOpportunity(opp);

        // Run matching specifically for this opportunity
        try {
          const matchRes = await api.runUserMatching(activeUserId, {
            opportunity_id: id,
            include_ai: includeAI,
          });
          const foundMatch = matchRes.matches?.[0] || matchRes.qualified_matches?.[0];
          if (foundMatch) {
            setMatch(foundMatch);
          }
        } catch (matchErr) {
          console.warn("Matching failed for opportunity:", matchErr);
        }
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : "Opportunity not found";
        showToast("error", "Error", msg);
      } finally {
        setLoading(false);
      }
    },
    [id, activeUserId, showToast]
  );

  useEffect(() => {
    loadOpportunityAndMatch(true);
  }, [loadOpportunityAndMatch]);

  const handleRunAIAnalysis = async () => {
    setEvaluatingAI(true);
    showToast("info", "Gemini Evaluation", "Running deep semantic AI analysis with Google Gemini...");
    try {
      const matchRes = await api.runUserMatching(activeUserId, {
        opportunity_id: id,
        include_ai: true,
      });
      const foundMatch = matchRes.matches?.[0] || matchRes.qualified_matches?.[0];
      if (foundMatch) {
        setMatch(foundMatch);
        showToast("success", "AI Analysis Complete", "Gemini semantic qualification generated.");
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "AI analysis failed";
      showToast("error", "Analysis Error", msg);
    } finally {
      setEvaluatingAI(false);
    }
  };

  const handleDispatchTelegram = async () => {
    setDispatching(true);
    try {
      const result = await api.dispatchNotifications({
        user_id: activeUserId,
        opportunity_id: id,
        include_ai: true,
        channel: "telegram",
      });

      if (result.sent_count > 0) {
        showToast("success", "Alert Delivered!", "Telegram message sent with match intelligence.");
      } else if (result.failed_count > 0) {
        showToast("error", "Dispatch Failed", `${result.failed_count} delivery failed via Telegram bot.`);
      } else if (result.skipped_duplicate_count > 0) {
        showToast("info", "Already Dispatched", "Notification was previously sent (idempotent delivery enforced).");
      } else {
        showToast("info", "No Dispatch", "Opportunity does not qualify for notification dispatch.");
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Dispatch failed";
      showToast("error", "Dispatch Error", msg);
    } finally {
      setDispatching(false);
    }
  };

  if (loading) {
    return (
      <AppLayout>
        <div className="space-y-6 animate-pulse py-8">
          <div className="h-6 w-32 bg-slate-800 rounded" />
          <div className="h-32 w-full bg-slate-900 rounded-3xl" />
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="h-64 bg-slate-900 rounded-2xl" />
            <div className="h-64 bg-slate-900 rounded-2xl" />
          </div>
        </div>
      </AppLayout>
    );
  }

  if (!opportunity) {
    return (
      <AppLayout>
        <div className="text-center py-16">
          <h2 className="text-lg font-bold text-white">Opportunity Not Found</h2>
          <p className="mt-1 text-xs text-slate-400">The requested opportunity does not exist or was removed.</p>
          <Link
            href="/opportunities"
            className="mt-4 inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white"
          >
            Back to Opportunities
          </Link>
        </div>
      </AppLayout>
    );
  }

  const score = match?.score;
  const stage1Eligible = score !== undefined && score >= 70;

  return (
    <AppLayout>
      <div className="space-y-8">
        {/* Back button */}
        <div>
          <Link
            href="/opportunities"
            className="inline-flex items-center gap-2 text-xs font-semibold text-slate-400 hover:text-emerald-400 transition-colors"
          >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to Opportunities</span>
        </Link>
      </div>

      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-slate-900/80 p-6 sm:p-8 backdrop-blur-md shadow-2xl">
        <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-6">
          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-400">
                <Building2 className="h-4 w-4 text-emerald-400" />
                {opportunity.company}
              </span>
              <span className="text-slate-600">•</span>
              <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs font-semibold text-slate-300 capitalize">
                {opportunity.opportunity_type.replace("_", " ")}
              </span>
              {opportunity.remote && (
                <span className="rounded-full bg-cyan-500/10 px-2.5 py-0.5 text-xs font-semibold text-cyan-400 border border-cyan-500/20">
                  Remote Available
                </span>
              )}
            </div>

            <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
              {opportunity.title}
            </h1>

            <div className="flex flex-wrap items-center gap-y-1 gap-x-4 text-xs text-slate-300">
              {opportunity.location && (
                <span className="flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5 text-slate-500" />
                  <span>{opportunity.location}</span>
                </span>
              )}
              {opportunity.compensation && (
                <span className="flex items-center gap-1 text-emerald-400 font-semibold">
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
              <span className="flex items-center gap-1 text-slate-400">
                <Calendar className="h-3.5 w-3.5 text-slate-500" />
                <span>Posted: {formatDate(opportunity.published_at || opportunity.created_at)}</span>
              </span>
            </div>
          </div>

          {/* Action buttons & Score Meter */}
          <div className="flex flex-row lg:flex-col items-end justify-between gap-4">
            {score !== undefined && (
              <div className="flex items-center gap-2">
                <MatchScoreBadge score={score} size="lg" />
              </div>
            )}

            <div className="flex flex-wrap items-center gap-2.5">
              <button
                onClick={handleDispatchTelegram}
                disabled={dispatching}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 px-4 py-2 text-xs font-bold text-emerald-300 border border-emerald-500/40 shadow-lg shadow-emerald-950/30 transition-all disabled:opacity-50"
              >
                <Send className="h-3.5 w-3.5" />
                <span>{dispatching ? "Dispatching..." : "Send Telegram Alert"}</span>
              </button>

              <a
                href={opportunity.url || opportunity.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-bold text-white shadow-lg shadow-emerald-900/30 transition-all"
              >
                <span>Apply on Source</span>
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          </div>
        </div>
      </div>

      {/* Deep Intelligence Grid: Stage 1 Breakdown & Stage 2 AI */}
      <div className="space-y-6">
        <div className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-emerald-400" />
          <h2 className="text-lg font-bold text-white tracking-tight">
            Match Intelligence & Semantic Evaluation
          </h2>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Stage 1: Deterministic Heuristic Matcher */}
          {match?.score_breakdown ? (
            <MatchBreakdownCard
              score={match.score}
              breakdown={match.score_breakdown}
            />
          ) : (
            <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-6 text-center text-slate-400 text-xs">
              Matching calculation not available for this opportunity.
            </div>
          )}

          {/* Stage 2: Gemini AI Semantic Reasoning */}
          <AIEvaluationCard
            evaluation={match?.stage2_ai_evaluation}
            stage1Eligible={stage1Eligible}
            onTriggerEvaluation={handleRunAIAnalysis}
            loading={evaluatingAI}
          />
        </div>
      </div>

      {/* Description & Requirements Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Full Job Description */}
        <div className="lg:col-span-2 rounded-2xl border border-white/10 bg-slate-900/60 p-6 backdrop-blur-md space-y-4">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider">
            Job Description & Overview
          </h3>
          <div className="prose prose-invert max-w-none text-xs sm:text-sm text-slate-300 leading-relaxed whitespace-pre-line">
            {opportunity.description || "No full description provided by source."}
          </div>
        </div>

        {/* Extracted Skills & Source Metadata */}
        <div className="space-y-6">
          {/* Extracted Skills */}
          <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-6 backdrop-blur-md space-y-3">
            <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
              Required & Extracted Skills
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {opportunity.skills && opportunity.skills.length > 0 ? (
                opportunity.skills.map((s, idx) => {
                  const skillName = typeof s === "string" ? s : (s as any)?.skill_name || "";
                  return (
                    <span
                      key={idx}
                      className="rounded-lg bg-slate-800 border border-white/10 px-2.5 py-1 text-xs font-medium text-slate-200"
                    >
                      {skillName}
                    </span>
                  );
                })
              ) : (
                <span className="text-xs text-slate-500 italic">No skills extracted</span>
              )}
            </div>
          </div>

          {/* Source Metadata */}
          <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-6 backdrop-blur-md space-y-3">
            <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
              Ingestion Metadata
            </h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between py-1 border-b border-white/5">
                <span className="text-slate-400">Source ID:</span>
                <span className="text-slate-300 font-mono text-[11px] truncate max-w-[160px]">
                  {opportunity.source_id}
                </span>
              </div>
              <div className="flex justify-between py-1 border-b border-white/5">
                <span className="text-slate-400">External ID:</span>
                <span className="text-slate-300 font-mono text-[11px]">
                  {opportunity.external_id || "N/A"}
                </span>
              </div>
              <div className="flex justify-between py-1 border-b border-white/5">
                <span className="text-slate-400">Ingested:</span>
                <span className="text-slate-300">
                  {formatDate(opportunity.created_at)}
                </span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-slate-400">Status:</span>
                <span className="text-emerald-400 uppercase font-semibold text-[10px]">
                  {opportunity.status}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </AppLayout>
);
}

