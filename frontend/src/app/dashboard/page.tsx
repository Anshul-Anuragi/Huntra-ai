"use client";

import React, { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import {
  Compass,
  Sparkles,
  RefreshCw,
  Bell,
  Database,
  ArrowRight,
  TrendingUp,
  Target,
  Sliders,
  Send,
  AlertCircle,
  ShieldCheck,
  CheckCircle2,
} from "lucide-react";
import { api } from "@/lib/api";
import {
  MatchResult,
  Opportunity,
  Source,
} from "@/lib/types";
import { StatCard } from "@/components/StatCard";
import { OpportunityCard } from "@/components/OpportunityCard";
import {
  OpportunityCardSkeleton,
  StatCardSkeleton,
} from "@/components/LoadingSkeleton";
import { EmptyState } from "@/components/EmptyState";
import { useToast } from "@/components/Toast";
import { AppLayout } from "@/components/AppLayout";
import { useAuth, DEFAULT_USER_ID } from "@/context/AuthContext";

export default function DashboardPage() {
  const { currentUser, openAuthModal } = useAuth();
  const { showToast } = useToast();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [ingesting, setIngesting] = useState(false);
  const [dispatching, setDispatching] = useState<string | null>(null);

  // Data states
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [matches, setMatches] = useState<MatchResult[]>([]);
  const [sources, setSources] = useState<Source[]>([]);
  const [totalNotifications, setTotalNotifications] = useState<number>(0);
  const [activeFilter, setActiveFilter] = useState<"qualified" | "ai" | "all">("qualified");

  const activeUserId = currentUser?.id || DEFAULT_USER_ID;
  const activeUserName = currentUser?.name || "Ans";

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. Fetch opportunities
      const oppsRes = await api.getOpportunities({ limit: 50 });
      setOpportunities(oppsRes.items || []);

      // 2. Fetch sources
      const sourcesRes = await api.getSources();
      setSources(sourcesRes || []);

      // 3. Fetch notifications
      const notifsRes = await api.getNotifications({ limit: 100 });
      setTotalNotifications(notifsRes?.length || 0);

      // 4. Run matching for active user
      try {
        const matchRes = await api.runUserMatching(activeUserId, {
          include_ai: false, // Fast heuristic load
        });
        setMatches(matchRes.matches || matchRes.qualified_matches || []);
      } catch (matchErr) {
        console.warn("Matching failed or partial:", matchErr);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load dashboard data";
      setError(msg);
      showToast("error", "Error Loading Dashboard", msg);
    } finally {
      setLoading(false);
    }
  }, [activeUserId, showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Quick Ingestion Trigger
  const handleQuickIngest = async () => {
    if (sources.length === 0) {
      showToast("info", "No Sources Configured", "Please add an active source first.");
      return;
    }

    const activeSource = sources.find((s) => s.active) || sources[0];
    setIngesting(true);
    showToast("info", "Ingestion Triggered", `Fetching live opportunities from ${activeSource.name}...`);

    try {
      const result = await api.triggerIngestSource(activeSource.id);
      showToast(
        "success",
        "Ingestion Complete",
        `Fetched ${result.total_fetched} items. ${result.new_opportunities} new opportunities, ${result.skipped_duplicates} duplicates skipped.`
      );
      await loadData();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Ingestion failed";
      showToast("error", "Ingestion Failed", msg);
    } finally {
      setIngesting(false);
    }
  };

  // Dispatch Notification Trigger
  const handleDispatchAlert = async (opportunityId: string) => {
    setDispatching(opportunityId);
    try {
      const result = await api.dispatchNotifications({
        user_id: activeUserId,
        opportunity_id: opportunityId,
        include_ai: true,
        channel: "telegram",
      });

      if (result.sent_count > 0) {
        showToast(
          "success",
          "Notification Dispatched!",
          `Alert successfully sent via Telegram (${result.sent_count} delivered).`
        );
      } else if (result.failed_count > 0) {
        showToast(
          "error",
          "Dispatch Failed",
          `${result.failed_count} notification(s) failed to deliver.`
        );
      } else if (result.skipped_duplicate_count > 0) {
        showToast(
          "info",
          "Already Dispatched",
          `Notification was previously sent (${result.skipped_duplicate_count} duplicate skipped, idempotent delivery enforced).`
        );
      } else {
        showToast(
          "info",
          "No Dispatch",
          "No candidate opportunities qualified for notification dispatch."
        );
      }
      // Refresh notifications count
      const notifs = await api.getNotifications({ limit: 100 });
      setTotalNotifications(notifs?.length || 0);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Dispatch failed";
      showToast("error", "Dispatch Error", msg);
    } finally {
      setDispatching(null);
    }
  };

  // Filtered top opportunities
  const matchMap = new Map(matches.map((m) => [m.opportunity_id, m]));
  const qualifiedCount = matches.filter((m) => m.score >= 70).length;
  const aiEvaluatedCount = matches.filter((m) => !!m.stage2_ai_evaluation).length;

  let displayOpportunities = opportunities.map((opp) => ({
    opp,
    match: matchMap.get(opp.id),
  }));

  if (activeFilter === "qualified") {
    displayOpportunities = displayOpportunities.filter(
      (item) => item.match && item.match.score >= 70
    );
  } else if (activeFilter === "ai") {
    displayOpportunities = displayOpportunities.filter(
      (item) => item.match && !!item.match.stage2_ai_evaluation
    );
  }

  // Sort by score descending
  displayOpportunities.sort((a, b) => {
    const scoreA = a.match?.score ?? -1;
    const scoreB = b.match?.score ?? -1;
    return scoreB - scoreA;
  });

  return (
    <AppLayout onQuickIngest={handleQuickIngest} isIngesting={ingesting}>
      <div className="space-y-8">
        {/* Hero / Header banner */}
        <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-r from-slate-900/90 via-slate-900/80 to-emerald-950/30 p-6 sm:p-8 backdrop-blur-md shadow-2xl">
          <div className="absolute top-0 right-0 h-64 w-64 bg-emerald-500/10 rounded-full blur-3xl -mr-16 -mt-16 pointer-events-none" />

          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div>
              <div className="flex items-center gap-2 mb-2">
                <span className="flex h-2 w-2 rounded-full bg-emerald-400 animate-ping" />
                <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
                  Huntra AI Live Radar Active
                </span>
              </div>
              <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight font-serif">
                Welcome back, <span className="text-emerald-400">{activeUserName}</span>
              </h1>
              <p className="mt-1.5 text-xs sm:text-sm text-slate-300 max-w-2xl leading-relaxed">
                Huntra AI monitors configured platforms 24/7. Opportunities are normalized, 4-tier deduplicated, and matched against your profile using a 100-point deterministic formula and Gemini semantic analysis.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <button
                onClick={handleQuickIngest}
                disabled={ingesting || loading}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 px-4 py-2.5 text-xs font-bold text-slate-950 shadow-lg shadow-emerald-500/20 transition-all disabled:opacity-50"
              >
                <RefreshCw className={`h-4 w-4 ${ingesting ? "animate-spin" : ""}`} />
                <span>{ingesting ? "Scouting..." : "Scout Live Feeds"}</span>
              </button>

              <Link
                href="/preferences"
                className="inline-flex items-center gap-2 rounded-xl bg-slate-800 hover:bg-slate-700 px-4 py-2.5 text-xs font-medium text-slate-200 border border-white/10 transition-colors"
              >
                <Sliders className="h-4 w-4 text-slate-400" />
                <span>Adjust Criteria</span>
              </Link>
            </div>
          </div>
        </div>

        {/* Error banner if backend connection failed */}
        {error && (
          <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-300 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 text-rose-400 shrink-0" />
              <span>Unable to load dashboard data: {error}. Please check backend connection.</span>
            </div>
            <button
              onClick={loadData}
              className="rounded-lg bg-rose-600/30 hover:bg-rose-600/50 px-3 py-1 font-semibold text-rose-200 border border-rose-500/30 transition-colors"
            >
              Retry
            </button>
          </div>
        )}

        {/* KPI Stats Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {loading ? (
            <>
              <StatCardSkeleton />
              <StatCardSkeleton />
              <StatCardSkeleton />
              <StatCardSkeleton />
            </>
          ) : (
            <>
              <StatCard
                title="Total Opportunities"
                value={opportunities.length}
                icon={Compass}
                trend="+Live"
                description="Normalized in PostgreSQL"
                accentColor="cyan"
              />
              <StatCard
                title="Qualified Matches"
                value={qualifiedCount}
                icon={Target}
                trend="Score >= 70%"
                description="100-point deterministic formula"
                accentColor="emerald"
              />
              <StatCard
                title="Active Sources"
                value={sources.filter((s) => s.active).length}
                icon={Database}
                trend="Monitoring"
                description="Greenhouse, Lever, RemoteOK..."
                accentColor="indigo"
              />
              <StatCard
                title="Telegram Dispatches"
                value={totalNotifications}
                icon={Bell}
                trend="Idempotent"
                description="Zero duplicate alerts"
                accentColor="amber"
              />
            </>
          )}
        </div>

        {/* Opportunities Header & Filter Bar */}
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-white/5 pb-4">
            <div>
              <h2 className="text-lg font-bold text-white flex items-center gap-2">
                <Compass className="h-5 w-5 text-emerald-400" />
                <span>Ranked Matches for {activeUserName}</span>
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Top career opportunities evaluated against your preferences.
              </p>
            </div>

            {/* Filter Pills */}
            <div className="flex items-center gap-1.5 p-1 rounded-xl bg-slate-900/80 border border-white/10 self-start sm:self-auto">
              <button
                onClick={() => setActiveFilter("qualified")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                  activeFilter === "qualified"
                    ? "bg-emerald-500 text-slate-950 shadow-sm"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                Qualified ({qualifiedCount})
              </button>
              <button
                onClick={() => setActiveFilter("all")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                  activeFilter === "all"
                    ? "bg-slate-800 text-white border border-white/10"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                All Opportunities ({opportunities.length})
              </button>
            </div>
          </div>

          {/* Opportunities Cards Grid */}
          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              <OpportunityCardSkeleton />
              <OpportunityCardSkeleton />
              <OpportunityCardSkeleton />
              <OpportunityCardSkeleton />
              <OpportunityCardSkeleton />
              <OpportunityCardSkeleton />
            </div>
          ) : displayOpportunities.length === 0 ? (
            <EmptyState
              title={activeFilter === "qualified" ? "No Qualified Matches Yet" : "No Opportunities Found"}
              description={
                activeFilter === "qualified"
                  ? "No qualified matches scored &ge; 70% for your current target criteria. Ingest live opportunities or customize your Preferences."
                  : "No opportunities match this filter. Try refreshing or updating active sources."
              }
              icon={Compass}
              actionText="Scout Live Feeds"
              onAction={handleQuickIngest}
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {displayOpportunities.map(({ opp, match }) => (
                <OpportunityCard
                  key={opp.id}
                  opportunity={opp}
                  match={match}
                  onDispatchAlert={() => handleDispatchAlert(opp.id)}
                />
              ))}
            </div>
          )}

          {/* View All Button */}
          {opportunities.length > displayOpportunities.length && (
            <div className="pt-2 text-center">
              <Link
                href="/opportunities"
                className="inline-flex items-center gap-2 text-xs font-semibold text-emerald-400 hover:text-emerald-300 transition-colors"
              >
                <span>Explore All {opportunities.length} Opportunities with Custom Filters</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          )}
        </div>

        {/* System Architecture Explanation Section */}
        <div className="rounded-2xl border border-white/10 bg-slate-900/50 p-6 backdrop-blur-md">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4 flex items-center gap-2">
            <TrendingUp className="h-4 w-4 text-emerald-400" />
            <span>Huntra AI Autonomous Pipeline Architecture</span>
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="rounded-xl border border-white/5 bg-slate-950/40 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-cyan-400 mb-1">
                <Database className="h-4 w-4" />
                <span>1. Ingestion & Dedup</span>
              </div>
              <p className="text-xs text-slate-400">
                Adapters fetch ATS feeds (Greenhouse, Lever), remote boards (RemoteOK, Remotive), and hackathons (Brabble, Hack Club) with 4-tier deduplication.
              </p>
            </div>

            <div className="rounded-xl border border-white/5 bg-slate-950/40 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-emerald-400 mb-1">
                <Target className="h-4 w-4" />
                <span>2. 100-pt Heuristic Fit</span>
              </div>
              <p className="text-xs text-slate-400">
                Deterministic scoring formula evaluates Role (30), Skills (30), Location (15), Experience (10), Type (10), and Recency (5).
              </p>
            </div>

            <div className="rounded-xl border border-white/5 bg-slate-950/40 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-purple-400 mb-1">
                <Sparkles className="h-4 w-4" />
                <span>3. Gemini AI Semantic</span>
              </div>
              <p className="text-xs text-slate-400">
                Gated on score &ge; 70. Evaluates semantic synergy, unique candidate strengths, skill gaps, and urgency ratings.
              </p>
            </div>

            <div className="rounded-xl border border-white/5 bg-slate-950/40 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-amber-400 mb-1">
                <Send className="h-4 w-4" />
                <span>4. Idempotent Alerts</span>
              </div>
              <p className="text-xs text-slate-400">
                Formatted markdown cards dispatched to Telegram. Database constraints guarantee zero duplicate alerts.
              </p>
            </div>
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
