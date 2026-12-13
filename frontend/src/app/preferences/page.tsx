"use client";

import React, { useState, useEffect, useCallback } from "react";
import {
  Sliders,
  Save,
  RefreshCw,
  Target,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  HelpCircle,
} from "lucide-react";
import { api } from "@/lib/api";
import { UserPreference, User, MatchResult } from "@/lib/types";
import { TagInput } from "@/components/TagInput";
import { AppLayout } from "@/components/AppLayout";
import { useAuth, DEFAULT_USER_ID } from "@/context/AuthContext";
import { useToast } from "@/components/Toast";
import { MatchScoreBadge } from "@/components/MatchScoreBadge";

const SUGGESTED_ROLES = [
  "Machine Learning Engineer",
  "AI Engineer",
  "Data Scientist",
  "Deep Learning Engineer",
  "Backend Developer",
  "Python Developer",
];

const SUGGESTED_SKILLS = [
  "Python",
  "PyTorch",
  "TensorFlow",
  "FastAPI",
  "PostgreSQL",
  "Docker",
  "Scikit-Learn",
  "SQL",
  "NLP",
  "Computer Vision",
];

const SUGGESTED_LOCATIONS = [
  "Remote",
  "San Francisco, CA",
  "New York, NY",
  "Seattle, WA",
  "Bengaluru, India",
  "London, UK",
];

const ALL_EXPERIENCE_LEVELS = [
  { id: "internship", label: "Internship" },
  { id: "entry_level", label: "Entry Level" },
  { id: "mid_level", label: "Mid Level" },
  { id: "senior", label: "Senior" },
];

const ALL_OPPORTUNITY_TYPES = [
  { id: "internship", label: "Internship" },
  { id: "full_time", label: "Full Time" },
  { id: "contract", label: "Contract" },
  { id: "hackathon", label: "Hackathon" },
  { id: "fellowship", label: "Fellowship" },
];

export default function PreferencesPage() {
  const { showToast } = useToast();
  const { currentUser, users: authUsers, login } = useAuth();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [previewing, setPreviewing] = useState(false);

  const [users, setUsers] = useState<User[]>(authUsers);
  const [selectedUserId, setSelectedUserId] = useState<string>(currentUser?.id || DEFAULT_USER_ID);

  useEffect(() => {
    if (currentUser?.id) {
      setSelectedUserId(currentUser.id);
    }
  }, [currentUser?.id]);

  useEffect(() => {
    if (authUsers.length > 0) {
      setUsers(authUsers);
    }
  }, [authUsers]);

  // Form state
  const [targetRoles, setTargetRoles] = useState<string[]>([]);
  const [targetSkills, setTargetSkills] = useState<string[]>([]);
  const [preferredLocations, setPreferredLocations] = useState<string[]>([]);
  const [experienceLevels, setExperienceLevels] = useState<string[]>([]);
  const [opportunityTypes, setOpportunityTypes] = useState<string[]>([]);
  const [remotePref, setRemotePref] = useState<string>("remote_preferred");
  const [minScore, setMinScore] = useState<number>(70);

  // Preview match state
  const [previewMatches, setPreviewMatches] = useState<MatchResult[]>([]);

  const loadPreferences = useCallback(
    async (userId: string) => {
      setLoading(true);
      setError(null);
      try {
        const [pref, userList] = await Promise.all([
          api.getUserPreferences(userId),
          api.getUsers().catch(() => []),
        ]);

        setUsers(userList);
        if (pref) {
          setTargetRoles(pref.target_roles || []);
          setTargetSkills(pref.target_skills || []);
          setPreferredLocations(pref.preferred_locations || []);
          setExperienceLevels(pref.experience_levels || []);
          setOpportunityTypes(pref.opportunity_types || []);
          setRemotePref(pref.remote_preference || "remote_preferred");
          setMinScore(pref.minimum_match_score || 70);
        }

        // Run match preview
        const matchRes = await api.runUserMatching(userId, { include_ai: false });
        setPreviewMatches(matchRes.matches || matchRes.qualified_matches || []);
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : "Failed to load preferences";
        setError(msg);
        showToast("error", "Error", msg);
      } finally {
        setLoading(false);
      }
    },
    [showToast]
  );

  useEffect(() => {
    loadPreferences(selectedUserId);
  }, [selectedUserId, loadPreferences]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.updateUserPreferences(selectedUserId, {
        target_roles: targetRoles,
        target_skills: targetSkills,
        preferred_locations: preferredLocations,
        experience_levels: experienceLevels,
        opportunity_types: opportunityTypes,
        remote_preference: remotePref,
        minimum_match_score: minScore,
      });

      showToast("success", "Preferences Saved!", "Deterministic matching will evaluate against your updated profile.");

      // Refresh preview
      const matchRes = await api.runUserMatching(selectedUserId, { include_ai: false });
      setPreviewMatches(matchRes.matches || matchRes.qualified_matches || []);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to save preferences";
      showToast("error", "Save Failed", msg);
    } finally {
      setSaving(false);
    }
  };

  const toggleArrayItem = (list: string[], item: string, setter: (val: string[]) => void) => {
    if (list.includes(item)) {
      setter(list.filter((x) => x !== item));
    } else {
      setter([...list, item]);
    }
  };

  const qualifiedCount = previewMatches.filter((m) => m.score >= minScore).length;

  return (
    <AppLayout>
      <div className="space-y-8">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Sliders className="h-6 w-6 text-emerald-400" />
              <h1 className="text-2xl font-extrabold text-white tracking-tight">
                Candidate Preferences & Matching Criteria
              </h1>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Configure the 100-point deterministic matching engine parameters for autonomous discovery.
            </p>
          </div>

          {/* User Switcher */}
          {users.length > 0 && (
            <div className="flex items-center gap-2">
              <label className="text-xs font-medium text-slate-400">Candidate:</label>
              <select
                value={selectedUserId}
                onChange={(e) => {
                  const u = users.find((user) => user.id === e.target.value);
                  if (u) {
                    login(u.id);
                    setSelectedUserId(u.id);
                  }
                }}
                className="rounded-xl border border-white/10 bg-slate-900 px-3 py-1.5 text-xs text-slate-200 outline-none focus:border-emerald-500/50"
              >
                {users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.name} ({u.email})
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

      {/* Error banner if backend connection failed */}
      {error && !loading && (
        <div className="rounded-2xl border border-rose-500/30 bg-rose-950/20 p-4 flex items-center justify-between gap-3 text-xs text-rose-300">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>Unable to load preferences: {error}. Please verify backend status.</span>
          </div>
          <button
            onClick={() => loadPreferences(selectedUserId)}
            className="rounded-lg bg-rose-600/30 hover:bg-rose-600/50 px-3 py-1 font-semibold text-rose-200 border border-rose-500/30 transition-colors"
          >
            Retry
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Form Column */}
        <div className="lg:col-span-2 space-y-6">
          <form
            onSubmit={handleSave}
            className="rounded-3xl border border-white/10 bg-slate-900/70 p-6 sm:p-8 backdrop-blur-md shadow-xl space-y-6"
          >
            {/* Target Roles */}
            <TagInput
              label="Target Roles (Weight: 30 pts)"
              description="Titles to match against ingested listings (e.g. ML Engineer, AI Engineer)."
              tags={targetRoles}
              onChange={setTargetRoles}
              placeholder="Type role title & press Enter..."
              suggestedTags={SUGGESTED_ROLES}
            />

            {/* Target Skills */}
            <TagInput
              label="Candidate Skills (Weight: 30 pts)"
              description="Technical skills, libraries, tools, and methodologies you possess."
              tags={targetSkills}
              onChange={setTargetSkills}
              placeholder="Type skill & press Enter..."
              suggestedTags={SUGGESTED_SKILLS}
            />

            {/* Preferred Locations */}
            <TagInput
              label="Preferred Locations (Weight: 15 pts)"
              description="Cities, countries, or regions you are eligible or prefer to work in."
              tags={preferredLocations}
              onChange={setPreferredLocations}
              placeholder="Type location & press Enter..."
              suggestedTags={SUGGESTED_LOCATIONS}
            />

            {/* Experience Levels */}
            <div className="space-y-2 pt-2 border-t border-white/5">
              <label className="text-xs font-bold text-slate-200 uppercase tracking-wider block">
                Seniority / Experience Levels (Weight: 10 pts)
              </label>
              <div className="flex flex-wrap gap-2">
                {ALL_EXPERIENCE_LEVELS.map((level) => {
                  const active = experienceLevels.includes(level.id);
                  return (
                    <button
                      key={level.id}
                      type="button"
                      onClick={() => toggleArrayItem(experienceLevels, level.id, setExperienceLevels)}
                      className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition-all ${
                        active
                          ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/40 shadow-sm"
                          : "bg-slate-950/60 text-slate-400 border-white/5 hover:border-white/20"
                      }`}
                    >
                      {level.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Opportunity Types */}
            <div className="space-y-2 pt-2 border-t border-white/5">
              <label className="text-xs font-bold text-slate-200 uppercase tracking-wider block">
                Opportunity Types (Weight: 10 pts)
              </label>
              <div className="flex flex-wrap gap-2">
                {ALL_OPPORTUNITY_TYPES.map((type) => {
                  const active = opportunityTypes.includes(type.id);
                  return (
                    <button
                      key={type.id}
                      type="button"
                      onClick={() => toggleArrayItem(opportunityTypes, type.id, setOpportunityTypes)}
                      className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition-all ${
                        active
                          ? "bg-cyan-500/20 text-cyan-300 border-cyan-500/40 shadow-sm"
                          : "bg-slate-950/60 text-slate-400 border-white/5 hover:border-white/20"
                      }`}
                    >
                      {type.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Remote Preference & Min Score */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-white/5">
              <div>
                <label className="text-xs font-bold text-slate-200 uppercase tracking-wider block mb-1">
                  Remote Preference
                </label>
                <select
                  value={remotePref}
                  onChange={(e) => setRemotePref(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-slate-950/70 px-3 py-2 text-xs text-slate-200 outline-none focus:border-emerald-500/50"
                >
                  <option value="remote_only">Remote Only</option>
                  <option value="remote_preferred">Remote Preferred</option>
                  <option value="hybrid_ok">Hybrid / On-site OK</option>
                  <option value="no_preference">No Preference</option>
                </select>
              </div>

              <div>
                <div className="flex justify-between items-center mb-1">
                  <label className="text-xs font-bold text-slate-200 uppercase tracking-wider">
                    Min Score Threshold: {minScore}%
                  </label>
                  <span className="text-[11px] text-emerald-400 font-semibold">
                    {minScore >= 70 ? "AI Eligible" : "Deterministic Only"}
                  </span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={100}
                  step={5}
                  value={minScore}
                  onChange={(e) => setMinScore(Number(e.target.value))}
                  className="w-full accent-emerald-500 cursor-pointer h-2 bg-slate-800 rounded-lg mt-2"
                />
              </div>
            </div>

            {/* Submit Button */}
            <div className="pt-4 border-t border-white/10 flex justify-end">
              <button
                type="submit"
                disabled={saving || loading}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 px-6 py-2.5 text-xs font-bold text-white shadow-lg shadow-emerald-900/30 transition-all disabled:opacity-50"
              >
                <Save className="h-4 w-4" />
                <span>{saving ? "Saving Preferences..." : "Save Preferences"}</span>
              </button>
            </div>
          </form>
        </div>

        {/* Live Preview Column */}
        <div className="space-y-6">
          <div className="rounded-3xl border border-white/10 bg-slate-900/70 p-6 backdrop-blur-md shadow-xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-white/10">
              <div className="flex items-center gap-2">
                <Target className="h-5 w-5 text-emerald-400" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                  Live Match Preview
                </h3>
              </div>
              <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-bold text-emerald-400 border border-emerald-500/30">
                {qualifiedCount} Qualified
              </span>
            </div>

            <p className="text-xs text-slate-400">
              Opportunities currently matching your preferences (&ge; {minScore}%):
            </p>

            {/* Preview List */}
            <div className="space-y-2.5 max-h-[420px] overflow-y-auto pr-1">
              {previewMatches.slice(0, 8).map((m) => (
                <div
                  key={m.opportunity_id}
                  className="rounded-xl border border-white/5 bg-slate-950/40 p-3 flex items-center justify-between gap-2"
                >
                  <div className="min-w-0 flex-1">
                    <h4 className="text-xs font-semibold text-white truncate">
                      {m.opportunity_title}
                    </h4>
                    <p className="text-[11px] text-slate-400 truncate">{m.company}</p>
                  </div>
                  <MatchScoreBadge score={m.score} size="sm" showLabel={false} />
                </div>
              ))}

              {previewMatches.length === 0 && (
                <div className="text-center py-8 text-xs text-slate-500">
                  No opportunities currently in database.
                </div>
              )}
            </div>

            {/* Scoring breakdown explanation */}
            <div className="pt-3 border-t border-white/10 text-[11px] text-slate-400 space-y-1">
              <div className="font-semibold text-slate-300">Deterministic Formula Weights:</div>
              <div className="flex justify-between">
                <span>Role Title:</span>
                <span className="text-emerald-400 font-mono">30 pts</span>
              </div>
              <div className="flex justify-between">
                <span>Skills Overlap:</span>
                <span className="text-emerald-400 font-mono">30 pts</span>
              </div>
              <div className="flex justify-between">
                <span>Location & Remote:</span>
                <span className="text-emerald-400 font-mono">15 pts</span>
              </div>
              <div className="flex justify-between">
                <span>Experience Level:</span>
                <span className="text-emerald-400 font-mono">10 pts</span>
              </div>
              <div className="flex justify-between">
                <span>Opportunity Type:</span>
                <span className="text-emerald-400 font-mono">10 pts</span>
              </div>
              <div className="flex justify-between">
                <span>Publication Recency:</span>
                <span className="text-emerald-400 font-mono">5 pts</span>
              </div>
            </div>
          </div>
        </div>
      </div>
      </div>
    </AppLayout>
  );
}

