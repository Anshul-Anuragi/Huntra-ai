"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Radar,
  LayoutDashboard,
  Compass,
  Sparkles,
  Sliders,
  Database,
  Bell,
  CheckCircle2,
  AlertCircle,
  User as UserIcon,
} from "lucide-react";
import { api } from "@/lib/api";
import { User } from "@/lib/types";

export const DEFAULT_USER_ID = "704ff98d-3d04-4a05-9f74-fa9b8a82a214";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/opportunities", label: "Opportunities", icon: Compass },
  { href: "/agent", label: "AI Agent", icon: Sparkles },
  { href: "/preferences", label: "Preferences", icon: Sliders },
  { href: "/sources", label: "Sources", icon: Database },
  { href: "/notifications", label: "Notifications", icon: Bell },
];

export function Navbar() {
  const pathname = usePathname();
  const [backendHealthy, setBackendHealthy] = useState<boolean | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [selectedUserId, setSelectedUserId] = useState<string>(DEFAULT_USER_ID);

  useEffect(() => {
    // Check backend health
    api
      .getHealth()
      .then((res) => setBackendHealthy(res.database_connected))
      .catch(() => setBackendHealthy(false));

    // Load available users
    api
      .getUsers()
      .then((userList) => {
        setUsers(userList);
        if (userList.length > 0 && !userList.find((u) => u.id === selectedUserId)) {
          setSelectedUserId(userList[0].id);
        }
      })
      .catch(() => {
        // Fallback user Ans
        setUsers([
          {
            id: DEFAULT_USER_ID,
            name: "Ans",
            email: "ans@opportunityradar.internal",
            created_at: "",
            updated_at: "",
          },
        ]);
      });
  }, [selectedUserId]);

  return (
    <header className="sticky top-0 z-50 w-full border-b border-white/10 bg-[#090d16]/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Brand */}
        <Link href="/" className="flex items-center gap-3 group">
          <div className="relative flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-tr from-emerald-600 to-cyan-500 shadow-lg shadow-emerald-500/20 group-hover:scale-105 transition-transform">
            <Radar className="h-5 w-5 text-white animate-pulse" />
            <span className="absolute -top-0.5 -right-0.5 flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
            </span>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-black tracking-tight text-white text-lg">
                OPPORTUNITY<span className="text-emerald-400">RADAR</span>
              </span>
              <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold text-emerald-400 border border-emerald-500/20">
                v2.0
              </span>
            </div>
            <p className="text-[11px] text-slate-400 -mt-0.5 hidden sm:block">
              Autonomous Ingestion & AI Intelligence
            </p>
          </div>
        </Link>

        {/* Navigation Tabs */}
        <nav className="hidden md:flex items-center space-x-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href);

            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 shadow-sm shadow-emerald-500/10"
                    : "text-slate-400 hover:text-slate-100 hover:bg-white/5"
                }`}
              >
                <Icon className={`h-4 w-4 ${isActive ? "text-emerald-400" : "text-slate-400"}`} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Right Section: System Health & Active User */}
        <div className="flex items-center gap-3">
          {/* Health indicator */}
          <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-slate-900/60 border border-white/10">
            {backendHealthy === true ? (
              <>
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                <span className="text-slate-300">Live API</span>
              </>
            ) : backendHealthy === false ? (
              <>
                <AlertCircle className="h-3.5 w-3.5 text-rose-400" />
                <span className="text-rose-300">Offline</span>
              </>
            ) : (
              <span className="text-slate-400 animate-pulse">Connecting...</span>
            )}
          </div>

          {/* User selector */}
          <div className="flex items-center gap-2 pl-2 border-l border-white/10">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-950/80 border border-emerald-500/30 text-emerald-300 font-semibold text-xs">
              <UserIcon className="h-4 w-4" />
            </div>
            <div className="hidden lg:block text-left">
              <div className="text-xs font-semibold text-slate-200">
                {users.find((u) => u.id === selectedUserId)?.name || "Ans"}
              </div>
              <div className="text-[10px] text-emerald-400 font-medium">ML Candidate</div>
            </div>
          </div>
        </div>
      </div>

      {/* Mobile Navigation bar */}
      <div className="flex md:hidden border-t border-white/5 px-2 py-1.5 overflow-x-auto justify-around bg-[#090d16]">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);

          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex flex-col items-center py-1 px-3 rounded text-[11px] font-medium transition-colors ${
                isActive ? "text-emerald-400" : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Icon className="h-4 w-4 mb-0.5" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </div>
    </header>
  );
}

