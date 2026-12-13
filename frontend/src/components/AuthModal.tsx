"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { X, Sparkles, User as UserIcon, Mail, ArrowRight, CheckCircle2, ShieldCheck, LogIn, UserPlus } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/components/Toast";

export function AuthModal() {
  const router = useRouter();
  const { isAuthModalOpen, authModalTab, closeAuthModal, users, login, signup, currentUser } = useAuth();
  const { showToast } = useToast();

  const [tab, setTab] = useState<"signin" | "signup">(authModalTab);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [selectedUserId, setSelectedUserId] = useState<string>("");
  const [submitting, setSubmitting] = useState(false);

  // Sync tab with context when modal opens
  React.useEffect(() => {
    setTab(authModalTab);
    if (users.length > 0 && !selectedUserId) {
      setSelectedUserId(users[0].id);
    }
  }, [authModalTab, users, selectedUserId]);

  if (!isAuthModalOpen) return null;

  const handleSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedUserId) {
      showToast("error", "Selection Required", "Please choose a user profile to sign in.");
      return;
    }
    setSubmitting(true);
    try {
      login(selectedUserId);
      const user = users.find((u) => u.id === selectedUserId);
      showToast("success", "Welcome Back!", `Signed in as ${user?.name || "User"}.`);
      closeAuthModal();
      router.push("/dashboard");
    } catch {
      showToast("error", "Sign In Failed", "Unable to complete sign in.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSignUp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      showToast("error", "Name Required", "Please enter your full name.");
      return;
    }
    if (!email.trim() || !email.includes("@")) {
      showToast("error", "Valid Email Required", "Please enter a valid email address.");
      return;
    }

    setSubmitting(true);
    try {
      const newUser = await signup(name.trim(), email.trim().toLowerCase());
      showToast("success", "Account Created!", `Welcome to Huntra AI, ${newUser.name}!`);
      closeAuthModal();
      router.push("/dashboard");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Registration failed";
      showToast("error", "Sign Up Error", msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/70 backdrop-blur-md transition-opacity"
        onClick={closeAuthModal}
      />

      {/* Modal Container */}
      <div className="relative w-full max-w-md overflow-hidden rounded-3xl border border-white/10 bg-[#0f172a] shadow-2xl transition-all">
        {/* Top Glow Accent */}
        <div className="absolute -top-24 left-1/2 -translate-x-1/2 h-40 w-64 rounded-full bg-emerald-500/20 blur-3xl pointer-events-none" />

        {/* Close Button */}
        <button
          onClick={closeAuthModal}
          className="absolute top-4 right-4 p-2 text-slate-400 hover:text-white rounded-full hover:bg-white/5 transition-colors z-10"
        >
          <X className="h-5 w-5" />
        </button>

        <div className="p-6 sm:p-8">
          {/* Brand Header */}
          <div className="flex items-center gap-2 mb-2">
            <div className="h-8 w-8 rounded-xl bg-gradient-to-tr from-emerald-500 to-teal-400 flex items-center justify-center text-slate-950 font-bold shadow-lg shadow-emerald-500/20">
              <Sparkles className="h-4 w-4" />
            </div>
            <div>
              <span className="text-lg font-extrabold tracking-tight text-white font-serif">Huntra AI</span>
              <span className="ml-2 text-[10px] font-bold uppercase tracking-wider text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                v2.0
              </span>
            </div>
          </div>
          <p className="text-xs text-slate-400 mb-6">
            Autonomous career intelligence monitoring top tech employers, remote job feeds, and hackathon platforms.
          </p>

          {/* Tab Switcher */}
          <div className="flex rounded-xl bg-slate-900/80 p-1 border border-white/5 mb-6">
            <button
              onClick={() => setTab("signin")}
              className={`flex-1 flex items-center justify-center gap-2 py-2 text-xs font-semibold rounded-lg transition-all ${
                tab === "signin"
                  ? "bg-slate-800 text-white shadow-md border border-white/10"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <LogIn className="h-3.5 w-3.5 text-emerald-400" />
              <span>Sign In</span>
            </button>
            <button
              onClick={() => setTab("signup")}
              className={`flex-1 flex items-center justify-center gap-2 py-2 text-xs font-semibold rounded-lg transition-all ${
                tab === "signup"
                  ? "bg-slate-800 text-white shadow-md border border-white/10"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <UserPlus className="h-3.5 w-3.5 text-teal-400" />
              <span>Create Account</span>
            </button>
          </div>

          {/* Sign In Form */}
          {tab === "signin" && (
            <form onSubmit={handleSignIn} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-2">
                  Select User Profile
                </label>
                <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
                  {users.map((u) => {
                    const isSelected = selectedUserId === u.id;
                    return (
                      <div
                        key={u.id}
                        onClick={() => setSelectedUserId(u.id)}
                        className={`flex items-center justify-between p-3 rounded-xl border cursor-pointer transition-all ${
                          isSelected
                            ? "border-emerald-500 bg-emerald-500/10 shadow-sm"
                            : "border-white/5 bg-slate-900/50 hover:bg-slate-900 hover:border-white/10"
                        }`}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <div className="h-8 w-8 rounded-full bg-slate-800 border border-white/10 flex items-center justify-center text-xs font-bold text-emerald-400">
                            {u.name.charAt(0).toUpperCase()}
                          </div>
                          <div className="min-w-0">
                            <p className="text-xs font-semibold text-white truncate">{u.name}</p>
                            <p className="text-[11px] text-slate-400 truncate">{u.email}</p>
                          </div>
                        </div>
                        {isSelected && <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />}
                      </div>
                    );
                  })}
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full flex items-center justify-center gap-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 py-2.5 px-4 text-xs font-bold text-slate-950 transition-all shadow-lg shadow-emerald-500/20 disabled:opacity-50"
              >
                <span>{submitting ? "Signing In..." : "Continue to Dashboard"}</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>
          )}

          {/* Sign Up Form */}
          {tab === "signup" && (
            <form onSubmit={handleSignUp} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Full Name
                </label>
                <div className="relative">
                  <UserIcon className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500" />
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g. Sarah Connor"
                    required
                    className="w-full rounded-xl bg-slate-900/90 border border-white/10 pl-10 pr-4 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 transition-colors"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Email Address
                </label>
                <div className="relative">
                  <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="e.g. sarah@example.com"
                    required
                    className="w-full rounded-xl bg-slate-900/90 border border-white/10 pl-10 pr-4 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 transition-colors"
                  />
                </div>
              </div>

              <div className="p-3 rounded-xl bg-slate-900/60 border border-white/5 flex items-start gap-2.5">
                <ShieldCheck className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                <p className="text-[11px] text-slate-400 leading-relaxed">
                  Default tech preferences (Machine Learning & Software Engineering) will be automatically configured. You can customize them anytime in Preferences.
                </p>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-400 hover:from-emerald-400 hover:to-teal-300 py-2.5 px-4 text-xs font-bold text-slate-950 transition-all shadow-lg shadow-emerald-500/20 disabled:opacity-50"
              >
                <span>{submitting ? "Creating Account..." : "Create Account & Start Scouting"}</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>
          )}

          {/* Quick Notice */}
          <div className="mt-6 pt-4 border-t border-white/5 text-center text-[11px] text-slate-500">
            Current active profile: <span className="text-slate-300 font-medium">{currentUser?.name || "Ans"}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

