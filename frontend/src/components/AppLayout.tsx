"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Menu, Sparkles, User as UserIcon } from "lucide-react";
import { Sidebar } from "@/components/Sidebar";
import { AuthModal } from "@/components/AuthModal";
import { useAuth } from "@/context/AuthContext";

interface AppLayoutProps {
  children: React.ReactNode;
  onQuickIngest?: () => void;
  isIngesting?: boolean;
}

export function AppLayout({ children, onQuickIngest, isIngesting }: AppLayoutProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { currentUser, openAuthModal } = useAuth();

  return (
    <div className="min-h-screen bg-[#090d16] text-slate-100 flex flex-col">
      {/* Sidebar Navigation */}
      <Sidebar
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed(!collapsed)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
        onQuickIngest={onQuickIngest}
        isIngesting={isIngesting}
      />

      {/* Top Mobile Bar (only visible on mobile screens) */}
      <header className="lg:hidden sticky top-0 z-30 flex items-center justify-between px-4 py-3 bg-[#0b0f19]/90 backdrop-blur-md border-b border-white/5">
        <div className="flex items-center gap-3">
          <button
            onClick={() => setMobileOpen(true)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/5 transition-colors"
            aria-label="Open navigation menu"
          >
            <Menu className="h-5 w-5" />
          </button>
          <Link href="/" className="flex items-center gap-2">
            <div className="h-7 w-7 rounded-lg bg-gradient-to-tr from-emerald-500 to-teal-400 flex items-center justify-center text-slate-950 font-bold shadow-sm">
              <Sparkles className="h-3.5 w-3.5" />
            </div>
            <span className="font-serif text-sm font-bold text-white tracking-tight">Huntra AI</span>
          </Link>
        </div>

        <button
          onClick={() => openAuthModal("signin")}
          className="flex items-center gap-2 py-1 px-2.5 rounded-xl bg-slate-800/80 border border-white/10 text-xs text-slate-300 hover:text-white transition-colors"
        >
          <div className="h-5 w-5 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center text-[10px] font-bold">
            {currentUser?.name ? currentUser.name.charAt(0).toUpperCase() : "A"}
          </div>
          <span className="truncate max-w-[80px]">{currentUser?.name || "Guest"}</span>
        </button>
      </header>

      {/* Main Content Area */}
      <div
        className={`flex-1 flex flex-col transition-all duration-300 ease-in-out ${
          collapsed ? "lg:ml-20" : "lg:ml-64"
        }`}
      >
        <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {children}
        </main>

        {/* Global Clean Footer */}
        <footer className="border-t border-white/5 bg-[#060910] py-6 text-center text-xs text-slate-500">
          <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
            <div>
              <span className="font-semibold text-slate-400 font-serif">Huntra AI</span> —
              Autonomous Opportunity Intelligence • FastAPI + Next.js + PostgreSQL + n8n + Gemini AI
            </div>
            <div className="flex items-center gap-4 text-[11px]">
              <a
                href="http://localhost:8000/docs"
                target="_blank"
                rel="noreferrer"
                className="hover:text-emerald-400 transition-colors"
              >
                API Documentation (Swagger)
              </a>
              <span>•</span>
              <span className="text-emerald-500 font-medium flex items-center gap-1">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
                Pipeline Active
              </span>
            </div>
          </div>
        </footer>
      </div>

      {/* Global Auth Modal */}
      <AuthModal />
    </div>
  );
}

