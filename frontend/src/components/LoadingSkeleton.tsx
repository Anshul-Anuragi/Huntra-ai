import React from "react";

export function OpportunityCardSkeleton() {
  return (
    <div className="rounded-2xl border border-white/5 bg-slate-900/40 p-5 animate-pulse">
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-slate-800" />
          <div className="space-y-2">
            <div className="h-3 w-20 rounded bg-slate-800" />
            <div className="h-4 w-32 rounded bg-slate-800" />
          </div>
        </div>
        <div className="h-6 w-16 rounded-full bg-slate-800" />
      </div>

      <div className="mt-4 space-y-2">
        <div className="h-4 w-3/4 rounded bg-slate-800" />
        <div className="h-3 w-1/2 rounded bg-slate-800" />
      </div>

      <div className="mt-4 flex gap-1.5">
        <div className="h-5 w-12 rounded bg-slate-800" />
        <div className="h-5 w-16 rounded bg-slate-800" />
        <div className="h-5 w-14 rounded bg-slate-800" />
      </div>

      <div className="mt-4 pt-3 border-t border-white/5 flex justify-between">
        <div className="h-4 w-24 rounded bg-slate-800" />
        <div className="h-6 w-16 rounded bg-slate-800" />
      </div>
    </div>
  );
}

export function StatCardSkeleton() {
  return (
    <div className="rounded-2xl border border-white/5 bg-slate-900/40 p-5 animate-pulse">
      <div className="flex items-start justify-between">
        <div className="space-y-2">
          <div className="h-3 w-24 rounded bg-slate-800" />
          <div className="h-8 w-16 rounded bg-slate-800" />
        </div>
        <div className="h-10 w-10 rounded-xl bg-slate-800" />
      </div>
    </div>
  );
}

export function TableRowSkeleton() {
  return (
    <tr className="border-b border-white/5 animate-pulse">
      <td className="py-3 px-4"><div className="h-4 w-32 rounded bg-slate-800" /></td>
      <td className="py-3 px-4"><div className="h-4 w-20 rounded bg-slate-800" /></td>
      <td className="py-3 px-4"><div className="h-4 w-24 rounded bg-slate-800" /></td>
      <td className="py-3 px-4"><div className="h-4 w-16 rounded bg-slate-800" /></td>
      <td className="py-3 px-4"><div className="h-6 w-12 rounded-full bg-slate-800" /></td>
    </tr>
  );
}

