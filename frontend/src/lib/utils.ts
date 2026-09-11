import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import { AIRecommendation, AIUrgency } from "./types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(dateString?: string | null): string {
  if (!dateString) return "N/A";
  try {
    const d = new Date(dateString);
    if (isNaN(d.getTime())) return dateString;
    return d.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  } catch {
    return dateString;
  }
}

export function formatRelativeTime(dateString?: string | null): string {
  if (!dateString) return "N/A";
  try {
    const d = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - d.getTime();
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffHours / 24);

    if (diffHours < 1) return "Just now";
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays === 1) return "Yesterday";
    if (diffDays < 30) return `${diffDays}d ago`;
    return formatDate(dateString);
  } catch {
    return dateString;
  }
}

export function getScoreColor(score: number): {
  badge: string;
  text: string;
  bg: string;
  border: string;
  label: string;
} {
  if (score >= 85) {
    return {
      badge: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
      text: "text-emerald-400",
      bg: "bg-emerald-500",
      border: "border-emerald-500",
      label: "Excellent Match",
    };
  }
  if (score >= 70) {
    return {
      badge: "bg-green-500/10 text-green-400 border-green-500/30",
      text: "text-green-400",
      bg: "bg-green-500",
      border: "border-green-500",
      label: "Qualified Match",
    };
  }
  if (score >= 50) {
    return {
      badge: "bg-cyan-500/10 text-cyan-400 border-cyan-500/30",
      text: "text-cyan-400",
      bg: "bg-cyan-500",
      border: "border-cyan-500",
      label: "Moderate Match",
    };
  }
  return {
    badge: "bg-slate-500/10 text-slate-400 border-slate-500/30",
    text: "text-slate-400",
    bg: "bg-slate-500",
    border: "border-slate-500",
    label: "Low Match",
  };
}

export function getRecommendationBadge(rec?: AIRecommendation | string | null): {
  color: string;
  label: string;
} {
  const normalized = (rec || "").toLowerCase().replace(/[- ]/g, "_");
  switch (normalized) {
    case "strong_match":
    case "strongly_recommend":
      return {
        color: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
        label: "Strong Match",
      };
    case "good_match":
    case "recommend":
      return {
        color: "bg-teal-500/15 text-teal-300 border-teal-500/40",
        label: "Good Match",
      };
    case "borderline":
    case "consider":
      return {
        color: "bg-amber-500/15 text-amber-300 border-amber-500/40",
        label: "Borderline",
      };
    case "not_recommended":
    case "skip":
      return {
        color: "bg-rose-500/15 text-rose-300 border-rose-500/40",
        label: "Not Recommended",
      };
    default:
      return {
        color: "bg-slate-500/15 text-slate-300 border-slate-500/40",
        label: "Pending AI Review",
      };
  }
}

export function getUrgencyBadge(urgency?: AIUrgency | string | null): {
  color: string;
  label: string;
} {
  const normalized = (urgency || "").toLowerCase().trim();
  switch (normalized) {
    case "high":
    case "urgent":
    case "critical":
      return { color: "bg-rose-500/20 text-rose-300 border-rose-500/40", label: "High Urgency" };
    case "medium":
    case "moderate":
      return { color: "bg-amber-500/20 text-amber-300 border-amber-500/40", label: "Medium Urgency" };
    case "low":
      return { color: "bg-blue-500/20 text-blue-300 border-blue-500/40", label: "Low Urgency" };
    default:
      return { color: "bg-slate-500/20 text-slate-300 border-slate-500/40", label: "Normal" };
  }
}

