"use client";

import React, { useState, useEffect, useCallback } from "react";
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
} from "lucide-react";
import { api } from "@/lib/api";
import { NotificationRecord } from "@/lib/types";
import { formatDate } from "@/lib/utils";
import { TableRowSkeleton } from "@/components/LoadingSkeleton";
import { EmptyState } from "@/components/EmptyState";
import { useToast } from "@/components/Toast";

export default function NotificationsPage() {
  const { showToast } = useToast();
  const [loading, setLoading] = useState(true);
  const [notifications, setNotifications] = useState<NotificationRecord[]>([]);
  const [selectedRecord, setSelectedRecord] = useState<NotificationRecord | null>(null);

  // Filters
  const [channelFilter, setChannelFilter] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getNotifications({
        channel: channelFilter !== "all" ? channelFilter : undefined,
        status: statusFilter !== "all" ? statusFilter : undefined,
        limit: 100,
      });
      setNotifications(data || []);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load audit logs";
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
                <th className="py-3.5 px-4">Timestamp</th>
                <th className="py-3.5 px-4">Channel</th>
                <th className="py-3.5 px-4">Recipient</th>
                <th className="py-3.5 px-4">Opportunity ID</th>
                <th className="py-3.5 px-4">Status</th>
                <th className="py-3.5 px-4 text-right">Payload</th>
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
                  <td colSpan={6} className="py-12 text-center text-slate-500">
                    <EmptyState
                      title="No Notifications Recorded Yet"
                      description="When matching opportunities are evaluated and alerts are triggered, delivery audit trails will appear here."
                      icon={Bell}
                    />
                  </td>
                </tr>
              ) : (
                notifications.map((record) => (
                  <tr key={record.id} className="hover:bg-white/[0.02] transition-colors">
                    <td className="py-3.5 px-4 font-mono text-[11px] text-slate-400">
                      {formatDate(record.created_at)}
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="inline-flex items-center gap-1 rounded-md bg-slate-800 px-2 py-0.5 text-[11px] font-semibold text-slate-300 capitalize">
                        <Send className="h-3 w-3 text-cyan-400" />
                        <span>{record.channel}</span>
                      </span>
                    </td>
                    <td className="py-3.5 px-4 font-mono text-slate-300">
                      {record.recipient}
                    </td>
                    <td className="py-3.5 px-4 font-mono text-[11px] text-slate-400">
                      {record.opportunity_id.substring(0, 8)}...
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
                        className="inline-flex items-center gap-1 rounded-lg bg-slate-800 hover:bg-slate-700 px-2 py-1 text-[11px] font-medium text-slate-300 transition-colors"
                      >
                        <Eye className="h-3 w-3" />
                        <span>Inspect</span>
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Payload Inspector Modal */}
      {selectedRecord && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-xl rounded-3xl border border-white/10 bg-slate-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-white/10">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-emerald-400" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                  Notification Payload Inspection
                </h3>
              </div>
              <button
                onClick={() => setSelectedRecord(null)}
                className="text-slate-400 hover:text-white p-1"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="space-y-2 text-xs">
              <div className="flex justify-between py-1 border-b border-white/5">
                <span className="text-slate-400">Record ID:</span>
                <span className="font-mono text-slate-200">{selectedRecord.id}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-white/5">
                <span className="text-slate-400">Channel:</span>
                <span className="font-semibold text-cyan-400 uppercase">{selectedRecord.channel}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-white/5">
                <span className="text-slate-400">Recipient:</span>
                <span className="font-mono text-slate-200">{selectedRecord.recipient}</span>
              </div>
              {selectedRecord.error_message && (
                <div className="py-1 text-rose-400">
                  <span className="font-bold">Error:</span> {selectedRecord.error_message}
                </div>
              )}
            </div>

            <div>
              <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-1">
                Raw Formatted Payload:
              </label>
              <pre className="max-h-60 overflow-y-auto rounded-xl border border-white/10 bg-slate-950 p-3 font-mono text-[11px] text-emerald-300 leading-relaxed whitespace-pre-wrap">
                {JSON.stringify(selectedRecord.payload, null, 2)}
              </pre>
            </div>

            <div className="flex justify-end pt-2">
              <button
                onClick={() => setSelectedRecord(null)}
                className="rounded-xl bg-slate-800 hover:bg-slate-700 px-4 py-2 text-xs font-semibold text-slate-200"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

