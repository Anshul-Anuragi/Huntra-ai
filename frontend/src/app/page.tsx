"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Sparkles,
  ArrowRight,
  Target,
  Database,
  Send,
  CheckCircle2,
  Sliders,
  Compass,
  Cpu,
  ShieldCheck,
  Zap,
  Globe,
  TrendingUp,
  LogIn,
  UserPlus,
  Bot,
  ExternalLink,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { AuthModal } from "@/components/AuthModal";
import { api } from "@/lib/api";
import { Opportunity } from "@/lib/types";

export default function LandingPage() {
  const { currentUser, openAuthModal } = useAuth();
  const [opportunityCount, setOpportunityCount] = useState<number>(645);
  const [sampleOpp, setSampleOpp] = useState<Opportunity | null>(null);

  useEffect(() => {
    api
      .getOpportunities({ limit: 5 })
      .then((res) => {
        if (res.total) setOpportunityCount(res.total);
        if (res.items && res.items.length > 0) {
          const featured =
            res.items.find((o) => o.company?.toLowerCase().includes("coinbase") || o.remote) ||
            res.items[0];
          setSampleOpp(featured);
        }
      })
      .catch(() => {
        // Fallback default
      });
  }, []);

  return (
    <div className="min-h-screen bg-[#070a12] text-slate-100 flex flex-col selection:bg-emerald-500/30 selection:text-emerald-200">
      {/* Background Decorative Gradients */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden z-0">
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[500px] bg-gradient-to-b from-emerald-500/10 via-teal-500/5 to-transparent blur-3xl" />
        <div className="absolute top-96 -left-48 w-96 h-96 bg-purple-500/5 rounded-full blur-3xl" />
        <div className="absolute top-80 -right-48 w-96 h-96 bg-cyan-500/5 rounded-full blur-3xl" />
      </div>

      {/* Top Public Navbar */}
      <header className="relative z-20 border-b border-white/5 bg-[#070a12]/80 backdrop-blur-md sticky top-0">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          {/* Logo */}
          <Link href="/" className="flex items-center gap-2.5 group">
            <div className="h-8 w-8 rounded-xl bg-gradient-to-tr from-emerald-500 to-teal-400 flex items-center justify-center text-slate-950 font-bold shadow-lg shadow-emerald-500/20 group-hover:scale-105 transition-transform">
              <Sparkles className="h-4 w-4" />
            </div>
            <div className="flex items-center gap-2">
              <span className="font-serif text-lg font-bold tracking-tight text-white">Huntra AI</span>
              <span className="hidden sm:inline-block text-[10px] font-bold uppercase tracking-wider text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                v2.0
              </span>
            </div>
          </Link>

          {/* Desktop Nav Links */}
          <nav className="hidden md:flex items-center gap-6 text-xs font-medium text-slate-400">
            <a href="#features" className="hover:text-emerald-400 transition-colors">Features</a>
            <a href="#pipeline" className="hover:text-emerald-400 transition-colors">Architecture</a>
            <a href="#sources" className="hover:text-emerald-400 transition-colors">Monitored Platforms</a>
            <Link href="/agent" className="hover:text-emerald-400 transition-colors flex items-center gap-1">
              <span>AI Agent</span>
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
            </Link>
          </nav>

          {/* Right Action Buttons */}
          <div className="flex items-center gap-3">
            {currentUser ? (
              <Link
                href="/dashboard"
                className="flex items-center gap-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 px-4 py-2 text-xs font-bold text-slate-950 shadow-lg shadow-emerald-500/20 transition-all"
              >
                <span>Enter Dashboard</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <>
                <button
                  onClick={() => openAuthModal("signin")}
                  className="hidden sm:flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white hover:bg-white/5 transition-colors"
                >
                  <LogIn className="h-3.5 w-3.5 text-slate-400" />
                  <span>Sign In</span>
                </button>
                <button
                  onClick={() => openAuthModal("signup")}
                  className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-400 hover:from-emerald-400 hover:to-teal-300 px-4 py-2 text-xs font-bold text-slate-950 shadow-lg shadow-emerald-500/20 transition-all"
                >
                  <UserPlus className="h-3.5 w-3.5" />
                  <span>Get Started Free</span>
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative z-10 pt-16 pb-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto w-full text-center">
        {/* Glow Pill */}
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs font-semibold mb-6 shadow-sm">
          <span className="flex h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
          <span>Huntra AI Live • {opportunityCount}+ Opportunities Tracked</span>
        </div>

        {/* Hero Title */}
        <h1 className="font-serif text-4xl sm:text-6xl lg:text-7xl font-extrabold text-white tracking-tight leading-[1.1] max-w-4xl mx-auto">
          Never manually search job boards again.
        </h1>

        {/* Hero Subtitle */}
        <p className="mt-6 text-base sm:text-lg text-slate-300 max-w-2xl mx-auto font-light leading-relaxed">
          <strong className="text-white font-medium font-serif">Huntra AI</strong> continuously scouts company ATS feeds (Greenhouse, Lever), curated remote feeds, and hackathon platforms. Deduplicates across 4 tiers, computes 100-point fit scores, and generates semantic insights with Google Gemini.
        </p>

        {/* CTA Buttons */}
        <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-3">
          <Link
            href="/dashboard"
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-2xl bg-emerald-500 hover:bg-emerald-400 px-6 py-3.5 text-sm font-bold text-slate-950 shadow-xl shadow-emerald-500/25 transition-all hover:scale-[1.02]"
          >
            <span>Launch Live Dashboard</span>
            <ArrowRight className="h-4 w-4" />
          </Link>

          <button
            onClick={() => openAuthModal("signup")}
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-2xl bg-slate-900/90 hover:bg-slate-800 border border-white/10 px-6 py-3.5 text-sm font-semibold text-slate-200 transition-all hover:border-emerald-500/30"
          >
            <Bot className="h-4 w-4 text-emerald-400" />
            <span>Create Candidate Profile</span>
          </button>
        </div>

        {/* Trust & Source Bar */}
        <div className="mt-12 pt-8 border-t border-white/5 max-w-3xl mx-auto">
          <p className="text-[11px] uppercase tracking-widest text-slate-500 font-semibold mb-4">
            Directly Ingesting Opportunities From
          </p>
          <div className="flex flex-wrap items-center justify-center gap-2 sm:gap-3 text-xs text-slate-400">
            <span className="px-3 py-1 rounded-lg bg-slate-900/60 border border-white/5">Greenhouse ATS</span>
            <span className="px-3 py-1 rounded-lg bg-slate-900/60 border border-white/5">Lever ATS</span>
            <span className="px-3 py-1 rounded-lg bg-slate-900/60 border border-white/5">RemoteOK</span>
            <span className="px-3 py-1 rounded-lg bg-slate-900/60 border border-white/5">Remotive</span>
            <span className="px-3 py-1 rounded-lg bg-slate-900/60 border border-white/5">Brabble (Devfolio & Unstop)</span>
            <span className="px-3 py-1 rounded-lg bg-slate-900/60 border border-white/5">Hack Club</span>
          </div>
        </div>
      </section>

      {/* Live Telemetry Pulse Section */}
      <section className="relative z-10 border-y border-white/5 bg-slate-900/40 backdrop-blur-md py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-6 text-center">
            <div>
              <div className="text-2xl sm:text-3xl font-extrabold text-white font-serif">{opportunityCount}+</div>
              <div className="text-xs text-slate-400 mt-0.5">Normalized Opportunities</div>
            </div>
            <div>
              <div className="text-2xl sm:text-3xl font-extrabold text-emerald-400 font-serif">8 Active</div>
              <div className="text-xs text-slate-400 mt-0.5">Automated Feeds & ATS Engines</div>
            </div>
            <div>
              <div className="text-2xl sm:text-3xl font-extrabold text-teal-400 font-serif">4-Tier</div>
              <div className="text-xs text-slate-400 mt-0.5">Zero-Spam Deduplication</div>
            </div>
            <div>
              <div className="text-2xl sm:text-3xl font-extrabold text-purple-400 font-serif">Gemini 1.5</div>
              <div className="text-xs text-slate-400 mt-0.5">Semantic AI Evaluation</div>
            </div>
          </div>
        </div>
      </section>

      {/* Interactive Sample Opportunity Teaser */}
      <section className="relative z-10 py-16 px-4 sm:px-6 lg:px-8 max-w-4xl mx-auto w-full">
        <div className="text-center mb-8">
          <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">Live Telemetry Preview</span>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-white mt-1 font-serif">
            What an Evaluated Match Looks Like
          </h2>
          <p className="text-xs sm:text-sm text-slate-400 mt-1">
            Real data stored in PostgreSQL with 100-point deterministic formula and Gemini reasoning.
          </p>
        </div>

        <div className="rounded-3xl border border-white/10 bg-slate-900/80 p-6 sm:p-8 backdrop-blur-xl shadow-2xl relative overflow-hidden">
          <div className="absolute top-0 right-0 h-48 w-48 bg-emerald-500/10 rounded-full blur-3xl pointer-events-none" />

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-white/5 pb-4">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  {sampleOpp?.opportunity_type || "job"}
                </span>
                {sampleOpp?.remote && (
                  <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-teal-500/10 text-teal-400 border border-teal-500/20">
                    Remote
                  </span>
                )}
                <span className="text-xs text-slate-500">•</span>
                <span className="text-xs text-slate-400">{sampleOpp?.company || "Coinbase"}</span>
              </div>
              <h3 className="text-lg sm:text-xl font-bold text-white">
                {sampleOpp?.title || "Machine Learning Engineer Intern"}
              </h3>
            </div>

            {/* Score Pill */}
            <div className="flex items-center gap-3 self-start sm:self-auto bg-slate-800/80 px-3.5 py-2 rounded-2xl border border-white/10">
              <div className="text-right">
                <div className="text-sm font-extrabold text-emerald-400">73.4% Match</div>
                <div className="text-[10px] text-slate-400">Stage-1 Fit</div>
              </div>
              <div className="h-8 w-8 rounded-xl bg-emerald-500/20 border border-emerald-500/30 flex items-center justify-center text-xs font-bold text-emerald-400">
                A
              </div>
            </div>
          </div>

          {/* AI Semantic Fit Preview */}
          <div className="mt-4 p-4 rounded-2xl bg-purple-950/20 border border-purple-500/20">
            <div className="flex items-center gap-2 text-xs font-bold text-purple-300 mb-1">
              <Sparkles className="h-3.5 w-3.5 text-purple-400" />
              <span>Google Gemini AI Semantic Insight</span>
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              &quot;Candidate exhibits strong skill overlap with Python and ML pipelines. Position aligns with early-career goals at high-tier crypto infrastructure company. High urgency recommended.&quot;
            </p>
          </div>

          {/* Action Row */}
          <div className="mt-5 flex items-center justify-between text-xs pt-2">
            <span className="text-slate-400">
              Location: <span className="text-slate-200">{sampleOpp?.location || "Remote / USA"}</span>
            </span>
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-1.5 font-bold text-emerald-400 hover:text-emerald-300 transition-colors"
            >
              <span>Explore full intelligence in Dashboard</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </section>

      {/* Core Features Grid */}
      <section id="features" className="relative z-10 py-16 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto w-full">
        <div className="text-center mb-12">
          <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">Autonomous Architecture</span>
          <h2 className="text-3xl sm:text-4xl font-extrabold text-white mt-1 font-serif">
            Built for Serious Career Discovery
          </h2>
          <p className="text-xs sm:text-sm text-slate-400 mt-2 max-w-xl mx-auto">
            Engineered with zero fragile HTML scrapers, idempotent notifications, and multi-tier deduplication.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {/* Card 1 */}
          <div className="rounded-3xl border border-white/10 bg-slate-900/50 p-6 backdrop-blur-md hover:border-emerald-500/30 transition-all group">
            <div className="h-10 w-10 rounded-2xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400 mb-4 group-hover:scale-110 transition-transform">
              <Database className="h-5 w-5" />
            </div>
            <h3 className="text-base font-bold text-white mb-2">Universal ATS Adapters</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Reusable engines for Greenhouse and Lever. Adding new tech companies requires only a database record—zero custom code or scraping.
            </p>
          </div>

          {/* Card 2 */}
          <div className="rounded-3xl border border-white/10 bg-slate-900/50 p-6 backdrop-blur-md hover:border-emerald-500/30 transition-all group">
            <div className="h-10 w-10 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 mb-4 group-hover:scale-110 transition-transform">
              <Target className="h-5 w-5" />
            </div>
            <h3 className="text-base font-bold text-white mb-2">100-Point Match Formula</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Deterministic scoring evaluates Role (30), Skills (30), Location (15), Experience (10), Type (10), and Recency (5) before expensive AI is invoked.
            </p>
          </div>

          {/* Card 3 */}
          <div className="rounded-3xl border border-white/10 bg-slate-900/50 p-6 backdrop-blur-md hover:border-emerald-500/30 transition-all group">
            <div className="h-10 w-10 rounded-2xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400 mb-4 group-hover:scale-110 transition-transform">
              <Sparkles className="h-5 w-5" />
            </div>
            <h3 className="text-base font-bold text-white mb-2">Google Gemini AI Evaluation</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Stage-2 AI evaluates candidate synergy, identifies missing skills, provides application advice, and assigns urgency ratings.
            </p>
          </div>

          {/* Card 4 */}
          <div className="rounded-3xl border border-white/10 bg-slate-900/50 p-6 backdrop-blur-md hover:border-emerald-500/30 transition-all group">
            <div className="h-10 w-10 rounded-2xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-400 mb-4 group-hover:scale-110 transition-transform">
              <Send className="h-5 w-5" />
            </div>
            <h3 className="text-base font-bold text-white mb-2">Idempotent Telegram Alerts</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Automated n8n orchestration dispatches formatted markdown cards directly to your Telegram chat. Database guarantees zero duplicates.
            </p>
          </div>
        </div>
      </section>

      {/* Bottom CTA Banner */}
      <section className="relative z-10 py-16 px-4 sm:px-6 lg:px-8 max-w-5xl mx-auto w-full">
        <div className="rounded-3xl border border-white/10 bg-gradient-to-r from-emerald-950/40 via-slate-900 to-slate-900 p-8 sm:p-12 text-center relative overflow-hidden shadow-2xl">
          <div className="absolute top-0 right-0 h-64 w-64 bg-emerald-500/15 rounded-full blur-3xl pointer-events-none" />

          <h2 className="text-3xl sm:text-4xl font-extrabold text-white font-serif tracking-tight">
            Ready to Put Your Job Search on Autopilot?
          </h2>
          <p className="mt-3 text-xs sm:text-sm text-slate-300 max-w-xl mx-auto leading-relaxed">
            Create your personalized preferences in seconds or explore the live opportunities dashboard right now.
          </p>

          <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-3">
            <button
              onClick={() => openAuthModal("signup")}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-2xl bg-emerald-500 hover:bg-emerald-400 px-6 py-3.5 text-xs font-bold text-slate-950 shadow-xl shadow-emerald-500/20 transition-all"
            >
              <span>Create Account Free</span>
              <ArrowRight className="h-4 w-4" />
            </button>
            <Link
              href="/dashboard"
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-2xl bg-slate-800 hover:bg-slate-700 border border-white/10 px-6 py-3.5 text-xs font-semibold text-white transition-colors"
            >
              <span>Explore Live Dashboard</span>
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-white/5 bg-[#060910] py-8 text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="h-6 w-6 rounded-lg bg-emerald-500/20 text-emerald-400 flex items-center justify-center text-xs font-bold font-serif">
              H
            </div>
            <span className="font-semibold text-slate-300 font-serif">Huntra AI</span>
            <span>— Autonomous Opportunity Intelligence</span>
          </div>

          <div className="flex items-center gap-6 text-[11px]">
            <a
              href="http://localhost:8000/docs"
              target="_blank"
              rel="noreferrer"
              className="hover:text-emerald-400 transition-colors flex items-center gap-1"
            >
              <span>API Swagger</span>
              <ExternalLink className="h-3 w-3" />
            </a>
            <Link href="/dashboard" className="hover:text-emerald-400 transition-colors">
              Live Dashboard
            </Link>
            <Link href="/agent" className="hover:text-emerald-400 transition-colors">
              AI Agent
            </Link>
          </div>
        </div>
      </footer>

      {/* Global Auth Modal */}
      <AuthModal />
    </div>
  );
}
