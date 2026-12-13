"use client";

import React, { useState, useEffect, useCallback } from "react";
import {
  Database,
  Plus,
  RefreshCw,
  ExternalLink,
  CheckCircle2,
  XCircle,
  Clock,
  Globe,
  Trash2,
  AlertCircle,
} from "lucide-react";
import { api } from "@/lib/api";
import { Source, SourceCreate, IngestionSummary } from "@/lib/types";
import { formatDate } from "@/lib/utils";
import { useToast } from "@/components/Toast";
import { EmptyState } from "@/components/EmptyState";
import { AppLayout } from "@/components/AppLayout";

const VALID_SOURCE_TYPES = [
  { value: "job_portal", label: "Job Portal / Aggregator" },
  { value: "company_career", label: "Company Career Page" },
  { value: "internship", label: "Internship Board" },
  { value: "hackathon", label: "Hackathon Platform" },
  { value: "competition", label: "Competition / Fellowship" },
  { value: "other", label: "Other Source" },
];

export default function SourcesPage() {
  const { showToast } = useToast();
  const [loading, setLoading] = useState(true);
  const [sources, setSources] = useState<Source[]>([]);
  const [ingestingId, setIngestingId] = useState<string | null>(null);
  const [ingestionSummary, setIngestionSummary] = useState<IngestionSummary | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // New source modal state
  const [showAddModal, setShowAddModal] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [newSource, setNewSource] = useState<SourceCreate>({
    name: "",
    base_url: "",
    type: "job_portal",
    active: true,
  });

  const loadSources = useCallback(async () => {
    setLoading(true);
    setErrorMessage(null);
    try {
      const data = await api.getSources();
      setSources(Array.isArray(data) ? data : []);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load sources";
      setErrorMessage(msg);
      showToast("error", "Error Loading Sources", msg);
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadSources();
  }, [loadSources]);

  const handleTriggerIngest = async (source: Source) => {
    setIngestingId(source.id);
    showToast("info", "Ingestion Started", `Polling ${source.name} for latest listings...`);
    try {
      const summary = await api.triggerIngestSource(source.id);
      setIngestionSummary(summary);
      showToast(
        "success",
        "Ingestion Successful",
        `Fetched ${summary.total_fetched} opportunities (${summary.new_opportunities} new, ${summary.updated_opportunities} updated).`
      );
      await loadSources();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Ingestion failed";
      showToast("error", "Ingestion Error", msg);
    } finally {
      setIngestingId(null);
    }
  };

  const handleToggleActive = async (source: Source) => {
    try {
      await api.updateSource(source.id, { active: !source.active });
      showToast(
        "success",
        "Source Updated",
        `${source.name} is now ${!source.active ? "Active" : "Inactive"}`
      );
      await loadSources();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Update failed";
      showToast("error", "Update Error", msg);
    }
  };

  const handleDeleteSource = async (source: Source) => {
    if (!confirm(`Are you sure you want to delete source "${source.name}"?`)) {
      return;
    }
    try {
      await api.deleteSource(source.id);
      showToast("success", "Source Deleted", `${source.name} was removed.`);
      await loadSources();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Delete failed";
      showToast("error", "Delete Error", msg);
    }
  };

  const handleAddSource = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await api.createSource(newSource);
      showToast("success", "Source Registered", `${newSource.name} added to radar monitoring.`);
      setShowAddModal(false);
      setNewSource({
        name: "",
        base_url: "",
        type: "job_portal",
        active: true,
      });
      await loadSources();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to create source";
      showToast("error", "Registration Error", msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-8">
        {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Database className="h-6 w-6 text-cyan-400" />
            <h1 className="text-2xl font-extrabold text-white tracking-tight">
              Source Monitoring & Ingestion
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Configure external job board APIs, rate limits, and trigger automated 4-tier deduplication ingestion.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={loadSources}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 px-3.5 py-2 text-xs font-medium text-slate-200 border border-white/10 transition-colors"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            <span>Refresh</span>
          </button>

          <button
            onClick={() => setShowAddModal(true)}
            className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-bold text-white shadow-lg shadow-emerald-900/30 transition-all"
          >
            <Plus className="h-4 w-4" />
            <span>Register Source</span>
          </button>
        </div>
      </div>

      {/* Error banner if backend connection failed */}
      {errorMessage && (
        <div className="rounded-2xl border border-rose-500/30 bg-rose-950/20 p-4 flex items-center justify-between gap-3 text-xs text-rose-300">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{errorMessage}</span>
          </div>
          <button
            onClick={loadSources}
            className="rounded-lg bg-rose-600/30 hover:bg-rose-600/50 px-3 py-1 font-semibold text-rose-200 border border-rose-500/30"
          >
            Retry
          </button>
        </div>
      )}

      {/* Ingestion Summary Banner (if recently executed) */}
      {ingestionSummary && (
        <div className="rounded-2xl border border-emerald-500/30 bg-emerald-950/20 p-5 backdrop-blur-md flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/20 text-emerald-400">
              <CheckCircle2 className="h-6 w-6" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-white uppercase tracking-wider">
                Latest Ingestion Batch Complete: {ingestionSummary.source_name}
              </h4>
              <p className="text-xs text-slate-300 mt-0.5">
                Processed at {new Date(ingestionSummary.timestamp).toLocaleTimeString()}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 text-xs">
            <div className="rounded-lg bg-slate-900/80 px-3 py-1.5 border border-white/5">
              <span className="text-slate-400">Fetched: </span>
              <span className="font-bold text-white">{ingestionSummary.total_fetched}</span>
            </div>
            <div className="rounded-lg bg-emerald-500/20 px-3 py-1.5 border border-emerald-500/30">
              <span className="text-emerald-300">New: </span>
              <span className="font-bold text-emerald-300">{ingestionSummary.new_opportunities}</span>
            </div>
            <div className="rounded-lg bg-cyan-500/20 px-3 py-1.5 border border-cyan-500/30">
              <span className="text-cyan-300">Updated: </span>
              <span className="font-bold text-cyan-300">{ingestionSummary.updated_opportunities}</span>
            </div>
          </div>
        </div>
      )}

      {/* Loading Skeleton */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="rounded-3xl border border-white/5 bg-slate-900/40 p-6 animate-pulse space-y-4">
            <div className="flex items-center gap-3">
              <div className="h-11 w-11 rounded-2xl bg-slate-800" />
              <div className="space-y-2">
                <div className="h-4 w-32 bg-slate-800 rounded" />
                <div className="h-3 w-20 bg-slate-800 rounded" />
              </div>
            </div>
            <div className="h-12 bg-slate-800 rounded-xl" />
          </div>
          <div className="rounded-3xl border border-white/5 bg-slate-900/40 p-6 animate-pulse space-y-4">
            <div className="flex items-center gap-3">
              <div className="h-11 w-11 rounded-2xl bg-slate-800" />
              <div className="space-y-2">
                <div className="h-4 w-32 bg-slate-800 rounded" />
                <div className="h-3 w-20 bg-slate-800 rounded" />
              </div>
            </div>
            <div className="h-12 bg-slate-800 rounded-xl" />
          </div>
        </div>
      ) : sources.length === 0 ? (
        <EmptyState
          title="No Sources Registered"
          description="Register your first opportunity source platform to begin monitoring and ingesting listings."
          icon={Database}
          actionText="Register First Source"
          onAction={() => setShowAddModal(true)}
        />
      ) : (
        /* Sources Grid */
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {sources.map((source) => {
            const isIngesting = ingestingId === source.id;
            const displayType = (source.type || "job_portal").replace("_", " ");

            return (
              <div
                key={source.id}
                className="rounded-3xl border border-white/10 bg-slate-900/70 p-6 backdrop-blur-md shadow-xl flex flex-col justify-between transition-all hover:border-white/20"
              >
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-cyan-500/15 text-cyan-400 border border-cyan-500/30">
                        <Globe className="h-6 w-6" />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="text-base font-bold text-white">{source.name}</h3>
                          {source.name.toLowerCase().includes("hack club") && (
                            <span className="rounded-full bg-rose-500/15 px-2 py-0.5 text-[9px] font-bold text-rose-300 border border-rose-500/30">
                              Hackathons
                            </span>
                          )}
                          {source.name.toLowerCase().includes("brabble") && (
                            <span className="rounded-full bg-indigo-500/15 px-2 py-0.5 text-[9px] font-bold text-indigo-300 border border-indigo-500/30">
                              Contests & Hackathons
                            </span>
                          )}
                          {source.name.toLowerCase().includes("theirstack") && (
                            <span className="rounded-full bg-purple-500/15 px-2 py-0.5 text-[9px] font-bold text-purple-300 border border-purple-500/30">
                              Tech Jobs
                            </span>
                          )}
                        </div>
                        <div className="flex items-center gap-2 mt-0.5">
                          <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-[10px] font-semibold text-slate-300 capitalize">
                            {displayType}
                          </span>
                          <span className="text-[10px] text-slate-500 font-mono">
                            Adapter Active
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Active Toggle Button */}
                    <button
                      onClick={() => handleToggleActive(source)}
                      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold border transition-colors ${
                        source.active
                          ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                          : "bg-slate-800 text-slate-400 border-white/10"
                      }`}
                    >
                      {source.active ? (
                        <>
                          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                          <span>Active</span>
                        </>
                      ) : (
                        <>
                          <XCircle className="h-3.5 w-3.5 text-slate-400" />
                          <span>Inactive</span>
                        </>
                      )}
                    </button>
                  </div>

                  {/* URL and Metadata */}
                  <div className="mt-4 space-y-2 text-xs">
                    <div className="flex items-center gap-1.5 text-slate-400">
                      <span className="text-slate-500 font-semibold">Endpoint:</span>
                      <a
                        href={source.base_url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-cyan-400 hover:underline truncate max-w-xs font-mono text-[11px] flex items-center gap-1"
                      >
                        <span>{source.base_url}</span>
                        <ExternalLink className="h-3 w-3 inline shrink-0" />
                      </a>
                    </div>

                    <div className="flex items-center justify-between py-1 border-t border-white/5 text-slate-400">
                      <span className="flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5 text-slate-500" />
                        <span>Last Ingested:</span>
                      </span>
                      <span className="font-medium text-slate-200">
                        {source.last_checked_at
                          ? formatDate(source.last_checked_at)
                          : "Never polled"}
                      </span>
                    </div>

                    <div className="flex items-center justify-between py-1 border-t border-white/5 text-slate-400">
                      <span>Source ID:</span>
                      <span className="font-mono text-[11px] text-slate-400">
                        {source.id}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="mt-6 pt-4 border-t border-white/10 flex items-center justify-between">
                  <button
                    onClick={() => handleDeleteSource(source)}
                    className="inline-flex items-center gap-1 text-xs text-rose-400 hover:text-rose-300 transition-colors p-1"
                    title="Delete source"
                  >
                    <Trash2 className="h-4 w-4" />
                    <span className="hidden sm:inline">Delete</span>
                  </button>

                  <button
                    onClick={() => handleTriggerIngest(source)}
                    disabled={isIngesting || !source.active}
                    className="inline-flex items-center gap-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 px-4 py-2 text-xs font-bold text-white shadow-lg shadow-cyan-900/30 transition-all disabled:opacity-40"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${isIngesting ? "animate-spin" : ""}`} />
                    <span>{isIngesting ? "Ingesting..." : "Trigger Ingestion"}</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add Source Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-white/10 bg-slate-900 p-6 shadow-2xl">
            <h3 className="text-lg font-bold text-white">Register Ingestion Source</h3>
            <p className="text-xs text-slate-400 mt-1">
              Add a new public API endpoint to monitor for opportunities.
            </p>

            <form onSubmit={handleAddSource} className="mt-5 space-y-4">
              <div>
                <label className="text-xs font-bold text-slate-300 uppercase block mb-1">
                  Source Name
                </label>
                <input
                  type="text"
                  required
                  value={newSource.name}
                  onChange={(e) => setNewSource({ ...newSource, name: e.target.value })}
                  placeholder="e.g. Tech Careers Portal"
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white outline-none focus:border-cyan-500"
                />
              </div>

              <div>
                <label className="text-xs font-bold text-slate-300 uppercase block mb-1">
                  Base URL
                </label>
                <input
                  type="url"
                  required
                  value={newSource.base_url}
                  onChange={(e) => setNewSource({ ...newSource, base_url: e.target.value })}
                  placeholder="https://api.example.com"
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white outline-none focus:border-cyan-500 font-mono text-[11px]"
                />
              </div>

              <div>
                <label className="text-xs font-bold text-slate-300 uppercase block mb-1">
                  Source Type
                </label>
                <select
                  value={newSource.type}
                  onChange={(e) =>
                    setNewSource({ ...newSource, type: e.target.value })
                  }
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-slate-200 outline-none focus:border-cyan-500"
                >
                  {VALID_SOURCE_TYPES.map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex justify-end gap-2 pt-3">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="rounded-xl bg-slate-800 px-4 py-2 text-xs font-medium text-slate-300 hover:bg-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white hover:bg-emerald-500 disabled:opacity-50"
                >
                  {submitting ? "Saving..." : "Save Source"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      </div>
    </AppLayout>
  );
}
