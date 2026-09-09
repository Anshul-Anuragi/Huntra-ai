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
  Zap,
  Globe,
  Trash2,
} from "lucide-react";
import { api } from "@/lib/api";
import { Source, SourceCreate, IngestionSummary } from "@/lib/types";
import { formatDate } from "@/lib/utils";
import { useToast } from "@/components/Toast";

export default function SourcesPage() {
  const { showToast } = useToast();
  const [loading, setLoading] = useState(true);
  const [sources, setSources] = useState<Source[]>([]);
  const [ingestingId, setIngestingId] = useState<string | null>(null);
  const [ingestionSummary, setIngestionSummary] = useState<IngestionSummary | null>(null);

  // New source modal state
  const [showAddModal, setShowAddModal] = useState(false);
  const [newSource, setNewSource] = useState<SourceCreate>({
    name: "",
    base_url: "",
    opportunity_type: "full_time",
    rate_limit_rpm: 60,
    active: true,
  });

  const loadSources = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getSources();
      setSources(data);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load sources";
      showToast("error", "Error", msg);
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

  const handleAddSource = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createSource(newSource);
      showToast("success", "Source Registered", `${newSource.name} added to radar monitoring.`);
      setShowAddModal(false);
      setNewSource({
        name: "",
        base_url: "",
        opportunity_type: "full_time",
        rate_limit_rpm: 60,
        active: true,
      });
      await loadSources();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to create source";
      showToast("error", "Registration Error", msg);
    }
  };

  return (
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
            onClick={() => setShowAddModal(true)}
            className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-bold text-white shadow-lg shadow-emerald-900/30 transition-all"
          >
            <Plus className="h-4 w-4" />
            <span>Register Source</span>
          </button>
        </div>
      </div>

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

      {/* Sources Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {sources.map((source) => {
          const isIngesting = ingestingId === source.id;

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
                      <h3 className="text-base font-bold text-white">{source.name}</h3>
                      <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-[10px] font-semibold text-slate-300 capitalize">
                        {source.opportunity_type.replace("_", " ")}
                      </span>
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

                {/* URL and Rate Limit */}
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
                    <span>Rate Limit:</span>
                    <span className="font-mono text-slate-200">{source.rate_limit_rpm} req/min</span>
                  </div>

                  <div className="flex items-center justify-between py-1 border-t border-white/5 text-slate-400">
                    <span className="flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5 text-slate-500" />
                      <span>Last Checked:</span>
                    </span>
                    <span className="font-medium text-slate-200">
                      {source.last_checked_at
                        ? formatDate(source.last_checked_at)
                        : "Never polled"}
                    </span>
                  </div>
                </div>
              </div>

              {/* Action Buttons */}
              <div className="mt-6 pt-4 border-t border-white/10 flex items-center justify-between">
                <span className="text-[11px] text-slate-500 font-mono">
                  ID: {source.id.substring(0, 8)}...
                </span>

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
                  placeholder="e.g. RemoteOK Public Feed"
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
                  placeholder="https://..."
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white outline-none focus:border-cyan-500 font-mono text-[11px]"
                />
              </div>

              <div>
                <label className="text-xs font-bold text-slate-300 uppercase block mb-1">
                  Opportunity Type
                </label>
                <select
                  value={newSource.opportunity_type}
                  onChange={(e) =>
                    setNewSource({ ...newSource, opportunity_type: e.target.value })
                  }
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-slate-200 outline-none focus:border-cyan-500"
                >
                  <option value="full_time">Full Time</option>
                  <option value="internship">Internship</option>
                  <option value="contract">Contract</option>
                  <option value="hackathon">Hackathon</option>
                  <option value="fellowship">Fellowship</option>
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
                  className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white hover:bg-emerald-500"
                >
                  Save Source
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
