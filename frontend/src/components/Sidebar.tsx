"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  LayoutDashboard,
  Sparkles,
  Compass,
  Database,
  Sliders,
  Bell,
  SlidersHorizontal,
  ChevronDown,
  Search,
  CheckCircle2,
  AlertCircle,
  LogOut,
  User as UserIcon,
  RefreshCw,
  ExternalLink,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";

interface SidebarProps {
  collapsed?: boolean;
  onToggleCollapse?: () => void;
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
  onQuickIngest?: () => void;
  isIngesting?: boolean;
}

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/agent", label: "AI Agent", icon: Sparkles, badge: "Gemini" },
  { href: "/opportunities", label: "Opportunities", icon: Compass },
  { href: "/sources", label: "Sources", icon: Database },
  { href: "/preferences", label: "Preferences", icon: Sliders },
  { href: "/notifications", label: "Notifications", icon: Bell },
];

const QUICK_SCOUTS = [
  { label: "Remote Software Roles", query: "/opportunities?remote=true" },
  { label: "ML & AI Internships", query: "/opportunities?opportunity_type=internship" },
  { label: "Top Hackathons", query: "/opportunities?opportunity_type=hackathon" },
  { label: "Greenhouse & Lever Direct", query: "/opportunities?opportunity_type=job" },
];

export function Sidebar({
  collapsed = false,
  onToggleCollapse,
  mobileOpen = false,
  onCloseMobile,
  onQuickIngest,
  isIngesting = false,
}: SidebarProps) {
  const pathname = usePathname();
  const { currentUser, users, login, logout, openAuthModal } = useAuth();

  const [backendHealthy, setBackendHealthy] = useState<boolean | null>(null);
  const [userDropdownOpen, setUserDropdownOpen] = useState(false);

  useEffect(() => {
    api
      .getHealth()
      .then((res: any) => {
        const isHealthy = res.status === "ok" || res.database === "connected" || res.database_connected === true;
        setBackendHealthy(isHealthy);
      })
      .catch(() => setBackendHealthy(false));
  }, []);

  return (
    <>
      {/* Mobile Backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden transition-opacity"
          onClick={onCloseMobile}
        />
      )}

      {/* Sidebar Container */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-40 flex flex-col bg-[#0b0f19] border-r border-white/5 transition-all duration-300 ease-in-out select-none ${
          mobileOpen ? "translate-x-0 w-64" : "-translate-x-full lg:translate-x-0"
        } ${collapsed ? "lg:w-20" : "lg:w-64"}`}
      >
        {/* Top Header / Brand */}
        <div className="flex items-center justify-between px-4 py-4 border-b border-white/5 h-16">
          {!collapsed ? (
            <Link
              href="/"
              className="flex items-center gap-2.5 text-white hover:opacity-90 transition-opacity"
            >
              <div className="h-8 w-8 rounded-xl bg-gradient-to-tr from-emerald-500 to-teal-400 flex items-center justify-center text-slate-950 font-bold shadow-md shadow-emerald-500/20 shrink-0">
                <Sparkles className="h-4 w-4" />
              </div>
              <div className="flex flex-col">
                <span className="font-serif text-base font-bold tracking-tight text-white flex items-center gap-1.5">
                  Huntra AI
                </span>
                <span className="text-[10px] text-emerald-400 font-medium -mt-1">
                  Career Intelligence
                </span>
              </div>
            </Link>
          ) : (
            <Link
              href="/"
              className="mx-auto h-8 w-8 rounded-xl bg-gradient-to-tr from-emerald-500 to-teal-400 flex items-center justify-center text-slate-950 font-bold shadow-md shadow-emerald-500/20"
              title="Huntra AI"
            >
              <Sparkles className="h-4 w-4" />
            </Link>
          )}

          {/* Toggle Button */}
          <button
            onClick={onToggleCollapse}
            className="hidden lg:flex items-center justify-center h-8 w-8 rounded-lg text-slate-400 hover:text-white hover:bg-white/5 transition-colors"
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? (
              <PanelLeftOpen className="h-4 w-4" />
            ) : (
              <PanelLeftClose className="h-4 w-4" />
            )}
          </button>
        </div>

        {/* Quick Action Button (Claude '+ New' style) */}
        <div className="px-3 pt-3 pb-2">
          {onQuickIngest ? (
            <button
              onClick={onQuickIngest}
              disabled={isIngesting}
              className={`w-full flex items-center justify-center gap-2 rounded-xl py-2.5 px-3 text-xs font-semibold text-white bg-slate-800/80 hover:bg-slate-700/80 border border-white/10 shadow-sm transition-all hover:border-emerald-500/30 disabled:opacity-50 ${
                collapsed ? "px-0 justify-center" : ""
              }`}
              title="Ingest Live Opportunities"
            >
              <Plus className={`h-4 w-4 text-emerald-400 shrink-0 ${isIngesting ? "animate-spin" : ""}`} />
              {!collapsed && (
                <span className="truncate">
                  {isIngesting ? "Scouting..." : "Scout Opportunities"}
                </span>
              )}
            </button>
          ) : (
            <Link
              href="/opportunities"
              className={`w-full flex items-center justify-center gap-2 rounded-xl py-2.5 px-3 text-xs font-semibold text-white bg-slate-800/80 hover:bg-slate-700/80 border border-white/10 shadow-sm transition-all hover:border-emerald-500/30 ${
                collapsed ? "px-0 justify-center" : ""
              }`}
              title="Discover Opportunities"
            >
              <Plus className="h-4 w-4 text-emerald-400 shrink-0" />
              {!collapsed && <span className="truncate">Discover Opportunities</span>}
            </Link>
          )}
        </div>

        {/* Navigation Items */}
        <nav className="flex-1 overflow-y-auto px-3 py-2 space-y-1 scrollbar-thin">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive =
              pathname === item.href ||
              (item.href !== "/" && item.href !== "/dashboard" && pathname.startsWith(item.href));

            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onCloseMobile}
                className={`flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-medium transition-all ${
                  isActive
                    ? "bg-emerald-500/10 text-emerald-400 font-semibold border border-emerald-500/20 shadow-sm"
                    : "text-slate-400 hover:text-slate-200 hover:bg-white/5"
                } ${collapsed ? "justify-center px-0" : ""}`}
                title={collapsed ? item.label : undefined}
              >
                <Icon className={`h-4 w-4 shrink-0 ${isActive ? "text-emerald-400" : "text-slate-400"}`} />
                {!collapsed && <span className="truncate flex-1">{item.label}</span>}
                {!collapsed && item.badge && (
                  <span className="text-[9px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded bg-purple-500/20 text-purple-300 border border-purple-500/30">
                    {item.badge}
                  </span>
                )}
              </Link>
            );
          })}

          {/* Quick Scouts / Saved Searches Section (Claude 'Chats and tasks' style) */}
          {!collapsed && (
            <div className="pt-5 pb-2">
              <div className="flex items-center justify-between px-3 text-[11px] font-semibold text-slate-500 tracking-wider mb-2">
                <span>Quick Scouts</span>
                <SlidersHorizontal className="h-3 w-3 text-slate-500" />
              </div>
              <div className="space-y-1">
                {QUICK_SCOUTS.map((qs, i) => (
                  <Link
                    key={i}
                    href={qs.query}
                    onClick={onCloseMobile}
                    className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs text-slate-400 hover:text-white hover:bg-white/5 transition-colors group"
                  >
                    <span className="h-1.5 w-1.5 rounded-full bg-slate-600 group-hover:bg-emerald-400 transition-colors" />
                    <span className="truncate">{qs.label}</span>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </nav>

        {/* Bottom User Profile Section (Claude bottom pill style) */}
        <div className="p-3 border-t border-white/5 relative">
          <div
            onClick={() => setUserDropdownOpen(!userDropdownOpen)}
            className={`flex items-center justify-between p-2 rounded-xl bg-slate-900/60 hover:bg-slate-900 border border-white/5 hover:border-white/10 cursor-pointer transition-all ${
              collapsed ? "justify-center p-2" : ""
            }`}
          >
            <div className="flex items-center gap-2.5 min-w-0">
              {/* User Avatar Circle */}
              <div className="h-7 w-7 rounded-full bg-emerald-500/20 border border-emerald-500/30 flex items-center justify-center text-xs font-bold text-emerald-400 shrink-0">
                {currentUser?.name ? currentUser.name.charAt(0).toUpperCase() : "A"}
              </div>

              {!collapsed && (
                <div className="flex flex-col min-w-0 text-left">
                  <div className="flex items-center gap-1.5">
                    <span className="text-xs font-semibold text-white truncate max-w-[110px]">
                      {currentUser?.name || "Guest"}
                    </span>
                    <span className="text-[10px] text-slate-500">•</span>
                    <span className="text-[10px] font-medium text-emerald-400">Pro</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <span
                      className={`h-1.5 w-1.5 rounded-full ${
                        backendHealthy ? "bg-emerald-400" : "bg-amber-400"
                      }`}
                    />
                    <span className="text-[10px] text-slate-500">
                      {backendHealthy ? "Online" : "Degraded"}
                    </span>
                  </div>
                </div>
              )}
            </div>

            {!collapsed && (
              <ChevronDown
                className={`h-3.5 w-3.5 text-slate-500 transition-transform ${
                  userDropdownOpen ? "rotate-180" : ""
                }`}
              />
            )}
          </div>

          {/* User Switcher Dropdown */}
          {userDropdownOpen && (
            <div className="absolute bottom-16 left-3 right-3 rounded-2xl bg-slate-900 border border-white/10 shadow-2xl p-2 z-50 animate-in fade-in slide-in-from-bottom-2">
              <div className="px-2 py-1.5 text-[10px] uppercase font-bold tracking-wider text-slate-500 border-b border-white/5 mb-1">
                Active Profile
              </div>

              <div className="max-h-40 overflow-y-auto space-y-1">
                {users.map((u) => (
                  <button
                    key={u.id}
                    onClick={() => {
                      login(u.id);
                      setUserDropdownOpen(false);
                    }}
                    className={`w-full flex items-center justify-between px-2 py-1.5 rounded-lg text-xs transition-colors ${
                      currentUser?.id === u.id
                        ? "bg-emerald-500/10 text-emerald-400 font-semibold"
                        : "text-slate-300 hover:bg-white/5"
                    }`}
                  >
                    <span className="truncate">{u.name}</span>
                    {currentUser?.id === u.id && <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />}
                  </button>
                ))}
              </div>

              <div className="pt-2 mt-1 border-t border-white/5 space-y-1">
                <button
                  onClick={() => {
                    setUserDropdownOpen(false);
                    openAuthModal("signup");
                  }}
                  className="w-full flex items-center gap-2 px-2 py-1.5 rounded-lg text-xs text-slate-300 hover:text-white hover:bg-white/5 transition-colors"
                >
                  <Plus className="h-3.5 w-3.5 text-emerald-400" />
                  <span>Add Another Profile</span>
                </button>
                <button
                  onClick={() => {
                    setUserDropdownOpen(false);
                    openAuthModal("signin");
                  }}
                  className="w-full flex items-center gap-2 px-2 py-1.5 rounded-lg text-xs text-slate-300 hover:text-white hover:bg-white/5 transition-colors"
                >
                  <UserIcon className="h-3.5 w-3.5 text-teal-400" />
                  <span>Switch Account</span>
                </button>
              </div>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}

