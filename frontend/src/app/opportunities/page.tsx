"use client";

import React, { useState, useEffect, useMemo, useCallback } from "react";
import {
  Search,
  Filter,
  RefreshCw,
  X,
  SlidersHorizontal,
  Compass,
  AlertCircle,
} from "lucide-react";
import { api } from "@/lib/api";
import { Opportunity, MatchResult, Source } from "@/lib/types";
import { OpportunityCard } from "@/components/OpportunityCard";
import { OpportunityCardSkeleton } from "@/components/LoadingSkeleton";
import { EmptyState } from "@/components/EmptyState";
import { useToast } from "@/components/Toast";
import { AppLayout } from "@/components/AppLayout";
import { useAuth, DEFAULT_USER_ID } from "@/context/AuthContext";

export default function OpportunitiesPage() {
  const { currentUser } = useAuth();
  const { showToast } = useToast();
  const activeUserId = currentUser?.id || DEFAULT_USER_ID;
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [matches, setMatches] = useState<MatchResult[]>([]);
  const [sources, setSources] = useState<Source[]>([]);

  // Search & Filters
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedType, setSelectedType] = useState<string>("all");
  const [selectedSource, setSelectedSource] = useState<string>("all");
  const [remoteOnly, setRemoteOnly] = useState<boolean>(false);
  const [minScore, setMinScore] = useState<number>(0);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [oppsRes, sourcesRes, matchRes] = await Promise.all([
        api.getOpportunities({ limit: 100 }),
        api.getSources(),
        api.runUserMatching(activeUserId, { include_ai: false }).catch(() => null),
      ]);

      setOpportunities(oppsRes.items || []);
      setSources(sourcesRes || []);
      if (matchRes) {
        setMatches(matchRes.matches || []);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load opportunities";
      setError(msg);
      showToast("error", "Error Loading Opportunities", msg);
    } finally {
      setLoading(false);
    }
  }, [activeUserId, showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Map match results by opportunity_id
  const matchMap = useMemo(() => {
    return new Map(matches.map((m) => [m.opportunity_id, m]));
  }, [matches]);

  // Client-side filtering across criteria
  const filtered = useMemo(() => {
    return opportunities
      .map((opp) => ({
        opp,
        match: matchMap.get(opp.id),
      }))
      .filter(({ opp, match }) => {
        // Search query
        if (searchQuery.trim()) {
          const q = searchQuery.toLowerCase();
          const matchTitle = opp.title.toLowerCase().includes(q);
          const matchComp = opp.company.toLowerCase().includes(q);
          const matchSkill = opp.skills?.some((s) => {
            const skillName = typeof s === "string" ? s : (s as any)?.skill_name || "";
            return skillName.toLowerCase().includes(q);
          });
          const matchDesc = opp.description ? opp.description.toLowerCase().includes(q) : false;
          if (!matchTitle && !matchComp && !matchDesc && !matchSkill) return false;
        }

        // Type filter
        if (selectedType !== "all" && opp.opportunity_type !== selectedType) {
          return false;
        }

        // Source filter
        if (selectedSource !== "all" && opp.source_id !== selectedSource) {
          return false;
        }

        // Remote only
        if (remoteOnly && !opp.remote) {
          return false;
        }

        // Min score filter
        const score = match?.score ?? 0;
        if (minScore > 0 && score < minScore) {
          return false;
        }

        return true;
      })
      .sort((a, b) => {
        const scoreA = a.match?.score ?? -1;
        const scoreB = b.match?.score ?? -1;
        return scoreB - scoreA;
      });
  }, [opportunities, matchMap, searchQuery, selectedType, selectedSource, remoteOnly, minScore]);

  const resetFilters = () => {
    setSearchQuery("");
    setSelectedType("all");
    setSelectedSource("all");
    setRemoteOnly(false);
    setMinScore(0);
  };

  const hasActiveFilters =
    searchQuery ||
    selectedType !== "all" ||
    selectedSource !== "all" ||
    remoteOnly ||
    minScore > 0;

  return (
    <AppLayout>
      <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-extrabold text-white tracking-tight">
              Opportunity Discovery
            </h1>
            <span className="rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-semibold text-emerald-400 border border-emerald-500/20">
              {filtered.length} of {opportunities.length}
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Browse, search, and filter verified opportunities ranked by your compatibility profile.
          </p>
        </div>

        <button
          onClick={loadData}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl bg-slate-800 hover:bg-slate-700 px-3.5 py-2 text-xs font-medium text-slate-200 border border-white/10 transition-colors self-start sm:self-auto"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          <span>Refresh Feed</span>
        </button>
      </div>

      {/* Error banner if backend connection failed */}
      {error && !loading && (
        <div className="rounded-2xl border border-rose-500/30 bg-rose-950/20 p-4 flex items-center justify-between gap-3 text-xs text-rose-300">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>Unable to load opportunities: {error}. Please verify backend status.</span>
          </div>
          <button
            onClick={loadData}
            className="rounded-lg bg-rose-600/30 hover:bg-rose-600/50 px-3 py-1 font-semibold text-rose-200 border border-rose-500/30 transition-colors"
          >
            Retry
          </button>
        </div>
      )}

      {/* Search & Filter Bar */}
      <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-4 shadow-lg backdrop-blur-md space-y-4">
        {/* Search Input */}
        <div className="relative">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by role title, company, skills (e.g. PyTorch, Machine Learning), or keywords..."
            className="w-full rounded-xl border border-white/10 bg-slate-950/70 pl-10 pr-4 py-2.5 text-xs sm:text-sm text-white placeholder-slate-500 focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/30 outline-none transition-all"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery("")}
              className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        {/* Filter Controls */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-1">
          {/* Opportunity Type */}
          <div>
            <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-1">
              Type
            </label>
            <select
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-slate-950/70 px-3 py-2 text-xs text-slate-200 outline-none focus:border-emerald-500/50"
            >
              <option value="all">All Types</option>
              <option value="internship">Internship</option>
              <option value="full_time">Full Time</option>
              <option value="contract">Contract</option>
              <option value="hackathon">Hackathon</option>
              <option value="fellowship">Fellowship</option>
            </select>
          </div>

          {/* Source Filter */}
          <div>
            <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-1">
              Source Platform
            </label>
            <select
              value={selectedSource}
              onChange={(e) => setSelectedSource(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-slate-950/70 px-3 py-2 text-xs text-slate-200 outline-none focus:border-emerald-500/50"
            >
              <option value="all">All Sources</option>
              {sources.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>

          {/* Min Match Score */}
          <div>
            <div className="flex justify-between items-center mb-1">
              <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                Min Score: {minScore}%
              </label>
            </div>
            <input
              type="range"
              min={0}
              max={100}
              step={5}
              value={minScore}
              onChange={(e) => setMinScore(Number(e.target.value))}
              className="w-full accent-emerald-500 cursor-pointer h-2 bg-slate-800 rounded-lg"
            />
          </div>

          {/* Remote Toggle & Reset */}
          <div className="flex items-end justify-between gap-2">
            <label className="flex items-center gap-2 cursor-pointer pb-2 text-xs font-semibold text-slate-300">
              <input
                type="checkbox"
                checked={remoteOnly}
                onChange={(e) => setRemoteOnly(e.target.checked)}
                className="rounded border-slate-700 bg-slate-900 text-emerald-500 focus:ring-emerald-500 h-4 w-4"
              />
              <span>Remote Only</span>
            </label>

            {hasActiveFilters && (
              <button
                onClick={resetFilters}
                className="pb-2 text-xs font-semibold text-rose-400 hover:text-rose-300 transition-colors"
              >
                Clear Filters
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Opportunity Grid */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <OpportunityCardSkeleton />
          <OpportunityCardSkeleton />
          <OpportunityCardSkeleton />
          <OpportunityCardSkeleton />
          <OpportunityCardSkeleton />
          <OpportunityCardSkeleton />
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No Opportunities Match Your Criteria"
          description="Try broadening your search query or lowering your minimum match score threshold."
          icon={SlidersHorizontal}
          actionText="Clear All Filters"
          onAction={resetFilters}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map(({ opp, match }) => (
            <OpportunityCard
              key={opp.id}
              opportunity={opp}
              match={match}
            />
          ))}
        </div>
      )}
      </div>
    </AppLayout>
  );
}

