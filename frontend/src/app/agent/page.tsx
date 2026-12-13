"use client";

import React, { useState, useEffect, useCallback } from "react";
import {
  Sparkles,
  Search,
  Bot,
  ExternalLink,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  TrendingUp,
  Brain,
  ShieldCheck,
  Calendar,
  MapPin,
  RefreshCw,
  Building,
  Target,
  Zap,
} from "lucide-react";
import { api } from "@/lib/api";
import { AgentRecommendationResponse, OpportunityRecommendationItem, User } from "@/lib/types";
import { AppLayout } from "@/components/AppLayout";
import { useAuth, DEFAULT_USER_ID } from "@/context/AuthContext";
import { useToast } from "@/components/Toast";

const SUGGESTED_QUERIES = [
  "Find ML internships for me",
  "Find hackathons for college students",
  "What skills am I missing?",
  "Which opportunities should I apply to first?",
];

export default function AgentPage() {
  const { showToast } = useToast();
  const { currentUser, users, login } = useAuth();
  const [selectedUserId, setSelectedUserId] = useState<string>(currentUser?.id || DEFAULT_USER_ID);
  const [queryInput, setQueryInput] = useState<string>("");
  const [activeQuery, setActiveQuery] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [agentData, setAgentData] = useState<AgentRecommendationResponse | null>(null);

  useEffect(() => {
    if (currentUser?.id) {
      setSelectedUserId(currentUser.id);
    }
  }, [currentUser?.id]);

  // Fetch recommendations from agent
  const fetchRecommendations = useCallback(
    async (userId: string, query?: string) => {
      setLoading(true);
      setError(null);
      try {
        const response = await api.getAgentRecommendations({
          user_id: userId,
          query: query && query.trim().length > 0 ? query.trim() : undefined,
          limit: 6,
          include_stage2_ai: true,
        });
        setAgentData(response);
        setActiveQuery(query || "");
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : "Failed to load agent recommendations";
        setError(msg);
        showToast("error", "Agent Query Failed", msg);
      } finally {
        setLoading(false);
      }
    },
    [showToast]
  );

  // Initial load
  useEffect(() => {
    if (selectedUserId) {
      fetchRecommendations(selectedUserId);
    }
  }, [selectedUserId, fetchRecommendations]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedUserId) {
      fetchRecommendations(selectedUserId, queryInput);
    }
  };

  const handleChipClick = (suggestion: string) => {
    setQueryInput(suggestion);
    if (selectedUserId) {
      fetchRecommendations(selectedUserId, suggestion);
    }
  };

  const getRecommendationBadgeColor = (rec: string) => {
    switch (rec.toLowerCase()) {
      case "strongly_recommend":
      case "strong_match":
        return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
      case "recommend":
      case "good_match":
        return "bg-cyan-500/15 text-cyan-300 border-cyan-500/30";
      case "consider":
      case "borderline":
        return "bg-amber-500/15 text-amber-300 border-amber-500/30";
      default:
        return "bg-slate-800 text-slate-400 border-white/10";
    }
  };

  const getSourceBadgeColor = (sourceName?: string | null) => {
    if (!sourceName) return "bg-slate-800 text-slate-300 border-white/10";
    const lower = sourceName.toLowerCase();
    if (lower.includes("hack club")) {
      return "bg-rose-500/15 text-rose-300 border-rose-500/30";
    }
    if (lower.includes("brabble")) {
      return "bg-indigo-500/15 text-indigo-300 border-indigo-500/30";
    }
    if (lower.includes("theirstack")) {
      return "bg-purple-500/15 text-purple-300 border-purple-500/30";
    }
    return "bg-cyan-500/15 text-cyan-300 border-cyan-500/30";
  };

  return (
    <AppLayout>
      <div className="space-y-8">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-tr from-emerald-600 to-cyan-500 text-white shadow-lg shadow-emerald-500/20">
                <Bot className="h-5 w-5" />
              </div>
              <h1 className="text-2xl font-extrabold text-white tracking-tight">
                Opportunity Intelligence Agent
              </h1>
              <span className="rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-semibold text-emerald-400 border border-emerald-500/20">
                Active
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Autonomous career intelligence, multi-source attribution, and real-time Stage-1 & AI fit analysis.
            </p>
          </div>

          {/* Candidate Selector */}
          {users.length > 1 && (
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-400">Candidate:</span>
              <select
                value={selectedUserId}
                onChange={(e) => {
                  const u = users.find((user) => user.id === e.target.value);
                  if (u) {
                    login(u.id);
                    setSelectedUserId(u.id);
                  }
                }}
                className="rounded-xl border border-white/10 bg-slate-900 px-3 py-1.5 text-xs text-white outline-none focus:border-emerald-500"
              >
                {users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.name} ({u.email})
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

      {/* Query Bar */}
      <div className="rounded-3xl border border-white/10 bg-slate-900/80 p-6 backdrop-blur-md shadow-2xl space-y-4">
        <form onSubmit={handleSubmit} className="flex gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={queryInput}
              onChange={(e) => setQueryInput(e.target.value)}
              placeholder="Ask anything: 'Find ML internships', 'Find hackathons', 'What skills am I missing?'..."
              className="w-full rounded-2xl border border-white/10 bg-slate-950/80 pl-11 pr-4 py-3 text-sm text-white placeholder-slate-500 outline-none focus:border-emerald-500/60 focus:ring-1 focus:ring-emerald-500/30 transition-all"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-emerald-600 to-cyan-600 hover:from-emerald-500 hover:to-cyan-500 px-6 py-3 text-xs font-bold text-white shadow-lg shadow-emerald-900/30 transition-all disabled:opacity-50"
          >
            {loading ? (
              <RefreshCw className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            <span>{loading ? "Synthesizing..." : "Ask Agent"}</span>
          </button>
        </form>

        {/* Suggestion Chips */}
        <div className="flex flex-wrap items-center gap-2 pt-1">
          <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
            Quick Prompts:
          </span>
          {SUGGESTED_QUERIES.map((suggestion) => (
            <button
              key={suggestion}
              onClick={() => handleChipClick(suggestion)}
              disabled={loading}
              className={`rounded-xl px-3 py-1 text-xs transition-all border ${
                activeQuery === suggestion
                  ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/40"
                  : "bg-white/5 text-slate-300 border-white/5 hover:bg-white/10 hover:border-white/15"
              }`}
            >
              {suggestion}
            </button>
          ))}
        </div>
      </div>

      {/* Error state */}
      {error && (
        <div className="rounded-2xl border border-rose-500/30 bg-rose-950/20 p-4 flex items-center justify-between gap-3 text-xs text-rose-300">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
          <button
            onClick={() => fetchRecommendations(selectedUserId, queryInput)}
            className="rounded-lg bg-rose-600/30 hover:bg-rose-600/50 px-3 py-1 font-semibold text-rose-200 border border-rose-500/30"
          >
            Retry
          </button>
        </div>
      )}

      {/* Loading Skeleton */}
      {loading && !agentData && (
        <div className="space-y-6">
          <div className="rounded-3xl border border-white/5 bg-slate-900/40 p-6 animate-pulse space-y-3">
            <div className="h-4 w-48 bg-slate-800 rounded" />
            <div className="h-3 w-full bg-slate-800 rounded" />
            <div className="h-3 w-3/4 bg-slate-800 rounded" />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {[1, 2, 3, 4].map((i) => (
              <div
                key={i}
                className="rounded-3xl border border-white/5 bg-slate-900/40 p-6 animate-pulse space-y-4"
              >
                <div className="h-5 w-3/4 bg-slate-800 rounded" />
                <div className="h-3 w-1/2 bg-slate-800 rounded" />
                <div className="h-20 bg-slate-800/50 rounded-xl" />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Main Agent Content */}
      {agentData && (
        <div className="space-y-8">
          {/* Executive Summary Card */}
          <div className="relative overflow-hidden rounded-3xl border border-emerald-500/30 bg-gradient-to-br from-slate-900/95 via-slate-900/80 to-emerald-950/20 p-6 backdrop-blur-md shadow-2xl">
            <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-500/20 text-emerald-400">
                    <Brain className="h-4 w-4" />
                  </div>
                  <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                    Executive Intelligence Briefing
                  </h2>
                  {activeQuery && (
                    <span className="rounded-full bg-white/5 px-2.5 py-0.5 text-[11px] text-slate-300 border border-white/10 font-mono">
                      Query: &quot;{activeQuery}&quot;
                    </span>
                  )}
                </div>
                <p className="text-sm text-slate-200 leading-relaxed font-normal">
                  {agentData.executive_summary}
                </p>
              </div>

              {/* Stats pill */}
              <div className="flex md:flex-col items-center md:items-end gap-3 shrink-0 text-xs">
                <div className="rounded-xl bg-slate-950/70 border border-white/10 px-3 py-1.5 text-right">
                  <div className="text-[10px] text-slate-400">Evaluated Catalog</div>
                  <div className="text-sm font-bold text-white">
                    {agentData.total_evaluated} opportunities
                  </div>
                </div>
                <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/20 px-3 py-1.5 text-right">
                  <div className="text-[10px] text-emerald-400">Intelligence Provider</div>
                  <div className="text-xs font-semibold text-emerald-300 capitalize">
                    {agentData.provider === "gemini" ? "Gemini 2.5 Flash" : "Huntra AI"}
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Recommendations Grid */}
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Target className="h-5 w-5 text-cyan-400" />
                <h3 className="text-lg font-bold text-white">
                  Curated High-Fit Recommendations
                </h3>
              </div>
              <span className="text-xs text-slate-400">
                Showing {agentData.recommendations.length} tailored opportunities
              </span>
            </div>

            {agentData.recommendations.length === 0 ? (
              <div className="rounded-3xl border border-white/10 bg-slate-900/60 p-8 text-center text-slate-400">
                <p>No opportunities matched your specific search criteria.</p>
                <p className="text-xs mt-1 text-slate-500">
                  Try broadening your query or selecting one of the suggested prompt chips above.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {agentData.recommendations.map((item: OpportunityRecommendationItem) => {
                  const recColor = getRecommendationBadgeColor(item.recommendation);
                  const sourceColor = getSourceBadgeColor(item.source_name);

                  return (
                    <div
                      key={item.opportunity_id}
                      className="group rounded-3xl border border-white/10 bg-slate-900/70 p-6 backdrop-blur-md shadow-xl flex flex-col justify-between hover:border-emerald-500/40 hover:shadow-emerald-500/5 transition-all duration-300"
                    >
                      <div className="space-y-4">
                        {/* Header: Title, Badges & Company */}
                        <div>
                          <div className="flex flex-wrap items-center gap-2 mb-2">
                            {/* Source Badge */}
                            {item.source_name && (
                              <span
                                className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold border ${sourceColor}`}
                              >
                                {item.source_name}
                              </span>
                            )}

                            {/* Platform Badge (e.g. Unstop, Devfolio) */}
                            {item.platform && (
                              <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-[10px] font-medium text-slate-300 border border-white/10">
                                Via {item.platform}
                              </span>
                            )}

                            {/* Opportunity Type */}
                            <span className="rounded-full bg-white/5 px-2.5 py-0.5 text-[10px] font-medium text-slate-300 capitalize">
                              {item.opportunity_type.replace("_", " ")}
                            </span>

                            {/* Recommendation Score Badge */}
                            <span
                              className={`ml-auto rounded-full px-2.5 py-0.5 text-[10px] font-bold border ${recColor} capitalize`}
                            >
                              {item.recommendation.replace("_", " ")}
                            </span>
                          </div>

                          <h4 className="text-base font-bold text-white group-hover:text-emerald-300 transition-colors">
                            {item.title}
                          </h4>

                          <div className="flex flex-wrap items-center gap-3 mt-1.5 text-xs text-slate-400">
                            {item.company && (
                              <span className="flex items-center gap-1 text-slate-300">
                                <Building className="h-3.5 w-3.5 text-slate-500" />
                                {item.company}
                              </span>
                            )}
                            {item.location && (
                              <span className="flex items-center gap-1">
                                <MapPin className="h-3.5 w-3.5 text-slate-500" />
                                {item.location}
                              </span>
                            )}
                            {item.remote && (
                              <span className="rounded bg-cyan-950/60 text-cyan-300 px-1.5 py-0.5 text-[10px] font-semibold border border-cyan-800/40">
                                Remote
                              </span>
                            )}
                            {item.application_deadline && (
                              <span className="flex items-center gap-1 text-slate-400">
                                <Calendar className="h-3.5 w-3.5 text-slate-500" />
                                Deadline: {new Date(item.application_deadline).toLocaleDateString()}
                              </span>
                            )}
                          </div>
                        </div>

                        {/* Scores bar */}
                        <div className="grid grid-cols-2 gap-3 p-3 rounded-2xl bg-slate-950/60 border border-white/5 text-xs">
                          <div>
                            <span className="text-[10px] text-slate-400 uppercase tracking-wider block">
                              Stage-1 Deterministic
                            </span>
                            <span className="text-sm font-bold text-emerald-400">
                              {item.stage1_score.toFixed(1)} / 100
                            </span>
                          </div>
                          <div>
                            <span className="text-[10px] text-slate-400 uppercase tracking-wider block">
                              Stage-2 AI Relevance
                            </span>
                            <span className="text-sm font-bold text-cyan-400">
                              {item.stage2_relevance !== null && item.stage2_relevance !== undefined
                                ? `${item.stage2_relevance} / 100`
                                : "Eligible"}
                            </span>
                          </div>
                        </div>

                        {/* Fit Reasoning */}
                        {item.fit_reasoning && (
                          <div className="text-xs text-slate-300 bg-white/5 rounded-2xl p-3 border border-white/5 leading-relaxed">
                            <span className="font-semibold text-white block mb-1 text-[11px] uppercase tracking-wider flex items-center gap-1">
                              <Zap className="h-3 w-3 text-amber-400" /> Fit Assessment:
                            </span>
                            {item.fit_reasoning}
                          </div>
                        )}

                        {/* Strengths & Growth Areas */}
                        <div className="space-y-2 text-xs">
                          {item.key_strengths && item.key_strengths.length > 0 && (
                            <div>
                              <span className="font-semibold text-emerald-400 block mb-1 text-[11px]">
                                Key Strengths:
                              </span>
                              <ul className="space-y-1">
                                {item.key_strengths.map((strength, idx) => (
                                  <li
                                    key={idx}
                                    className="flex items-start gap-1.5 text-slate-300 text-[11px]"
                                  >
                                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0 mt-0.5" />
                                    <span>{strength}</span>
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}

                          {item.growth_areas && item.growth_areas.length > 0 && (
                            <div>
                              <span className="font-semibold text-amber-400 block mb-1 text-[11px]">
                                Skill Gaps / Growth Areas:
                              </span>
                              <ul className="space-y-1">
                                {item.growth_areas.map((area, idx) => (
                                  <li
                                    key={idx}
                                    className="flex items-start gap-1.5 text-slate-400 text-[11px]"
                                  >
                                    <ArrowRight className="h-3.5 w-3.5 text-amber-400 shrink-0 mt-0.5" />
                                    <span>{area}</span>
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>

                        {/* Actionable Next Steps */}
                        {item.actionable_next_steps && item.actionable_next_steps.length > 0 && (
                          <div className="p-3 rounded-2xl bg-cyan-950/20 border border-cyan-500/20 text-xs">
                            <span className="font-semibold text-cyan-300 block mb-1 text-[11px] uppercase tracking-wider">
                              Recommended Next Step:
                            </span>
                            <p className="text-slate-300 text-[11px]">
                              {item.actionable_next_steps[0]}
                            </p>
                          </div>
                        )}
                      </div>

                      {/* Direct Apply Button */}
                      <div className="mt-6 pt-4 border-t border-white/10 flex items-center justify-between">
                        <span className="text-[11px] text-slate-500">
                          ID: {item.opportunity_id.slice(0, 8)}...
                        </span>

                        {item.url ? (
                          <a
                            href={item.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-bold text-white shadow-lg shadow-emerald-900/30 transition-all group-hover:scale-105"
                          >
                            <span>Apply Directly</span>
                            <ExternalLink className="h-3.5 w-3.5" />
                          </a>
                        ) : (
                          <span className="text-xs text-slate-500 italic">No external link</span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Bottom Insights: Skills Gap Analysis & Strategic Advice */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Skills Gap Card */}
            <div className="rounded-3xl border border-white/10 bg-slate-900/70 p-6 backdrop-blur-md shadow-xl space-y-4">
              <div className="flex items-center gap-2">
                <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-amber-500/20 text-amber-400">
                  <TrendingUp className="h-4 w-4" />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-white uppercase tracking-wider">
                    Skills Gap Analysis
                  </h4>
                  <p className="text-[11px] text-slate-400">
                    High-demand capabilities missing from your profile across evaluated roles
                  </p>
                </div>
              </div>

              {agentData.skills_gap_analysis && agentData.skills_gap_analysis.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {agentData.skills_gap_analysis.map((skill, idx) => (
                    <span
                      key={idx}
                      className="rounded-xl bg-amber-500/10 border border-amber-500/25 px-3 py-1 text-xs font-medium text-amber-300"
                    >
                      + {skill}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-400 italic">
                  Strong alignment detected with your current profile skills.
                </p>
              )}
            </div>

            {/* Strategic Advice Card */}
            <div className="rounded-3xl border border-white/10 bg-slate-900/70 p-6 backdrop-blur-md shadow-xl space-y-4">
              <div className="flex items-center gap-2">
                <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-cyan-500/20 text-cyan-400">
                  <ShieldCheck className="h-4 w-4" />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-white uppercase tracking-wider">
                    Strategic Career Advice
                  </h4>
                  <p className="text-[11px] text-slate-400">
                    Actionable next steps to optimize your application conversion rate
                  </p>
                </div>
              </div>

              <p className="text-xs text-slate-200 leading-relaxed bg-white/5 rounded-2xl p-4 border border-white/5">
                {agentData.strategic_advice}
              </p>
            </div>
          </div>
        </div>
      )}
      </div>
    </AppLayout>
  );
}

