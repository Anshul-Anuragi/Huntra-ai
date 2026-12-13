"use client";

import React, { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import {
  Bell,
  CheckCircle2,
  AlertCircle,
  Clock,
  RefreshCw,
  Send,
  Eye,
  ShieldCheck,
  X,
  ExternalLink,
  ChevronDown,
  ChevronUp,
} from "lucide-react";
import { api } from "@/lib/api";
import { NotificationRecord, Opportunity } from "@/lib/types";
import { formatDate } from "@/lib/utils";
import { TableRowSkeleton } from "@/components/LoadingSkeleton";
import { EmptyState } from "@/components/EmptyState";
import { useToast } from "@/components/Toast";
import { AppLayout } from "@/components/AppLayout";

export default function NotificationsPage() {
  const { showToast } = useToast();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notifications, setNotifications] = useState<NotificationRecord[]>([]);
  const [opportunitiesMap, setOpportunitiesMap] = useState<Map<string, Opportunity>>(new Map());
  const [selectedRecord, setSelectedRecord] = useState<NotificationRecord | null>(null);
  const [showRawPayload, setShowRawPayload] = useState(false);

  // Filters
  const [channelFilter, setChannelFilter] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [data, oppsRes] = await Promise.all([
        api.getNotifications({
          channel: channelFilter !== "all" ? channelFilter : undefined,
          status: statusFilter !== "all" ? statusFilter : undefined,
          limit: 100,
        }),
        api.getOpportunities({ limit: 100 }).catch(() => null),
      ]);
      setNotifications(data || []);
      if (oppsRes?.items) {
        const map = new Map<string, Opportunity>();
        oppsRes.items.forEach((opp) => map.set(opp.id, opp));
        setOpportunitiesMap(map);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load audit logs";
      setError(msg);
      showToast("error", "Error", msg);
    } finally {
      setLoading(false);
    }
  }, [channelFilter, statusFilter, showToast]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const totalSent = notifications.filter((n) => n.status === "sent").length;
  const totalFailed = notifications.filter((n) => n.status === "failed").length;
  const successRate =
    notifications.length > 0
      ? Math.round((totalSent / notifications.length) * 100)
      : 100;

  return (
    <AppLayout>
      <div className="space-y-8">
        {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Bell className="h-6 w-6 text-amber-400" />
            <h1 className="text-2xl font-extrabold text-white tracking-tight">
              Notification Delivery Audit Log
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Complete idempotent delivery trail. Records all notifications dispatched to Telegram and external channels.
          </p>
        </div>

        <button
          onClick={loadNotifications}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl bg-slate-800 hover:bg-slate-700 px-3.5 py-2 text-xs font-medium text-slate-200 border border-white/10 transition-colors self-start sm:self-auto"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          <span>Refresh Log</span>
        </button>
      </div>

      {/* Error banner if backend connection failed */}
      {error && !loading && (
        <div className="rounded-2xl border border-rose-500/30 bg-rose-950/20 p-4 flex items-center justify-between gap-3 text-xs text-rose-300">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>Unable to load notification logs: {error}. Please verify backend status.</span>
          </div>
          <button
            onClick={loadNotifications}
            className="rounded-lg bg-rose-600/30 hover:bg-rose-600/50 px-3 py-1 font-semibold text-rose-200 border border-rose-500/30 transition-colors"
          >
            Retry
          </button>
        </div>
      )}

      {/* Metrics Row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-4">
          <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
            Total Dispatches Logged
          </span>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-white">{notifications.length}</span>
            <span className="text-xs text-slate-500 font-mono">records</span>
          </div>
        </div>

        <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-4">
          <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
            Delivered Successfully
          </span>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-emerald-400">{totalSent}</span>
            <span className="text-xs text-emerald-400/70 font-mono">sent</span>
          </div>
        </div>

        <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-4">
          <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
            Delivery Success Rate
          </span>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-cyan-400">{successRate}%</span>
            <span className="text-xs text-cyan-400/70 font-mono">rate</span>
          </div>
        </div>
      </div>

      {/* Table & Filters Card */}
      <div className="rounded-3xl border border-white/10 bg-slate-900/70 shadow-xl backdrop-blur-md overflow-hidden">
        {/* Filter bar */}
        <div className="p-4 border-b border-white/10 flex flex-wrap items-center justify-between gap-3 bg-slate-950/40">
          <div className="flex items-center gap-3">
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">
              Filter:
            </span>

            {/* Status Filter */}
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-xl border border-white/10 bg-slate-900 px-3 py-1.5 text-xs text-slate-200 outline-none focus:border-amber-500/50"
            >
              <option value="all">All Statuses</option>
              <option value="sent">Sent</option>
              <option value="pending">Pending</option>
              <option value="failed">Failed</option>
            </select>

            {/* Channel Filter */}
            <select
              value={channelFilter}
              onChange={(e) => setChannelFilter(e.target.value)}
              className="rounded-xl border border-white/10 bg-slate-900 px-3 py-1.5 text-xs text-slate-200 outline-none focus:border-amber-500/50"
            >
              <option value="all">All Channels</option>
              <option value="telegram">Telegram</option>
              <option value="email">Email</option>
              <option value="discord">Discord</option>
            </select>
          </div>

          <span className="text-xs text-slate-400">
            Showing {notifications.length} audit entries
          </span>
        </div>

        {/* Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950/60 text-[11px] font-bold uppercase tracking-wider text-slate-400 border-b border-white/5">
              <tr>
                <th className="py-3.5 px-4">Sent Time</th>
                <th className="py-3.5 px-4">Channel</th>
                <th className="py-3.5 px-4">Opportunity</th>
                <th className="py-3.5 px-4">Status</th>
                <th className="py-3.5 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {loading ? (
                <>
                  <TableRowSkeleton />
                  <TableRowSkeleton />
                  <TableRowSkeleton />
                  <TableRowSkeleton />
                </>
              ) : notifications.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-12 text-center text-slate-500">
                    <EmptyState
                      title="No Notifications Recorded Yet"
                      description="When matching opportunities are evaluated and alerts are triggered, delivery audit trails will appear here."
                      icon={Bell}
                    />
                  </td>
                </tr>
              ) : (
                notifications.map((record) => {
                  const opp = opportunitiesMap.get(record.opportunity_id);
                  return (
                    <tr key={record.id} className="hover:bg-white/[0.02] transition-colors">
                      <td className="py-3.5 px-4 font-mono text-[11px] text-slate-400">
                        {formatDate(record.sent_at || record.created_at)}
                      </td>
                      <td className="py-3.5 px-4">
                        <span className="inline-flex items-center gap-1 rounded-md bg-slate-800 px-2 py-0.5 text-[11px] font-semibold text-slate-300 capitalize">
                          <Send className="h-3 w-3 text-cyan-400" />
                          <span>{record.channel}</span>
                        </span>
                      </td>
                      <td className="py-3.5 px-4">
                        {opp ? (
                          <div>
                            <Link
                              href={`/opportunities/${opp.id}`}
                              className="font-semibold text-white hover:text-emerald-400 transition-colors line-clamp-1 inline-flex items-center gap-1"
                            >
                              <span>{opp.title}</span>
                              <ExternalLink className="h-3 w-3 text-slate-400 shrink-0" />
                            </Link>
                            <span className="text-[11px] text-slate-400 block">{opp.company}</span>
                          </div>
                        ) : (
                          <div>
                            <Link
                              href={`/opportunities/${record.opportunity_id}`}
                              className="font-mono text-[11px] text-emerald-400 hover:underline"
                            >
                              {record.opportunity_id.substring(0, 8)}...
                            </Link>
                            <span className="text-[11px] text-slate-500 block">Candidate Opportunity</span>
                          </div>
                        )}
                      </td>
                      <td className="py-3.5 px-4">
                        {record.status === "sent" ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-[11px] font-bold text-emerald-400 border border-emerald-500/20">
                            <CheckCircle2 className="h-3 w-3" />
                            <span>Sent</span>
                          </span>
                        ) : record.status === "failed" ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-rose-500/10 px-2.5 py-0.5 text-[11px] font-bold text-rose-400 border border-rose-500/20">
                            <AlertCircle className="h-3 w-3" />
                            <span>Failed</span>
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/10 px-2.5 py-0.5 text-[11px] font-bold text-amber-400 border border-amber-500/20">
                            <Clock className="h-3 w-3" />
                            <span>Pending</span>
                          </span>
                        )}
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        <button
                          onClick={() => setSelectedRecord(record)}
                          className="inline-flex items-center gap-1 rounded-lg bg-slate-800 hover:bg-slate-700 px-2.5 py-1 text-[11px] font-medium text-slate-300 transition-colors"
                        >
                          <Eye className="h-3 w-3" />
                          <span>Inspect</span>
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Payload Inspector Modal */}
      {selectedRecord && (() => {
        const selectedOpp = opportunitiesMap.get(selectedRecord.opportunity_id);
        return (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
            <div className="w-full max-w-xl rounded-3xl border border-white/10 bg-slate-900 p-6 shadow-2xl space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-white/10">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-5 w-5 text-emerald-400" />
                  <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                    Notification Dispatch Audit Details
                  </h3>
                </div>
                <button
                  onClick={() => {
                    setSelectedRecord(null);
                    setShowRawPayload(false);
                  }}
                  className="text-slate-400 hover:text-white p-1"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              {/* Human-Readable Delivery Summary */}
              <div className="rounded-2xl border border-white/5 bg-slate-950/60 p-4 space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h4 className="text-sm font-bold text-white">
                      {selectedOpp ? selectedOpp.title : "Candidate Opportunity"}
                    </h4>
                    <p className="text-xs text-slate-400 mt-0.5">
                      {selectedOpp ? selectedOpp.company : "Huntra AI Match"}
                    </p>
                  </div>
                  {selectedOpp && (
                    <Link
                      href={`/opportunities/${selectedOpp.id}`}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-400 hover:underline shrink-0"
                    >
                      <span>View Listing</span>
                      <ExternalLink className="h-3 w-3" />
                    </Link>
                  )}
                </div>

                <div className="grid grid-cols-2 gap-2 pt-2 border-t border-white/5 text-xs">
                  <div>
                    <span className="text-slate-400 block text-[11px]">Channel:</span>
                    <span className="font-semibold text-cyan-400 uppercase">{selectedRecord.channel}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block text-[11px]">Delivery Status:</span>
                    <span
                      className={`font-semibold capitalize ${
                        selectedRecord.status === "sent"
                          ? "text-emerald-400"
                          : selectedRecord.status === "failed"
                          ? "text-rose-400"
                          : "text-amber-400"
                      }`}
                    >
                      {selectedRecord.status}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-400 block text-[11px]">Dispatched At:</span>
                    <span className="text-slate-200">
                      {formatDate(selectedRecord.sent_at || selectedRecord.created_at)}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-400 block text-[11px]">Target User:</span>
                    <span className="font-mono text-[11px] text-slate-300">
                      {selectedRecord.user_id.substring(0, 8)}...
                    </span>
                  </div>
                </div>
              </div>

              {/* Technical / Raw payload collapsible */}
              <div className="pt-2 border-t border-white/5">
                <button
                  type="button"
                  onClick={() => setShowRawPayload(!showRawPayload)}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-400 hover:text-slate-200 transition-colors"
                >
                  {showRawPayload ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                  <span>{showRawPayload ? "Hide Technical Raw Record" : "View Technical Raw Record (Debug)"}</span>
                </button>

                {showRawPayload && (
                  <pre className="mt-2 max-h-48 overflow-y-auto rounded-xl border border-white/10 bg-slate-950 p-3 font-mono text-[11px] text-emerald-300 leading-relaxed whitespace-pre-wrap">
                    {JSON.stringify(selectedRecord, null, 2)}
                  </pre>
                )}
              </div>

              <div className="flex justify-end pt-2">
                <button
                  onClick={() => {
                    setSelectedRecord(null);
                    setShowRawPayload(false);
                  }}
                  className="rounded-xl bg-slate-800 hover:bg-slate-700 px-4 py-2 text-xs font-semibold text-slate-200"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        );
      })()}
      </div>
    </AppLayout>
  );
}

