import React from "react";
import {
  Sparkles,
  CheckCircle2,
  AlertTriangle,
  Flame,
  ThumbsUp,
  Brain,
} from "lucide-react";
import { Stage2AIEvaluation } from "@/lib/types";
import { getRecommendationBadge, getUrgencyBadge } from "@/lib/utils";

interface AIEvaluationCardProps {
  evaluation?: Stage2AIEvaluation | null;
  stage1Eligible: boolean;
  onTriggerEvaluation?: () => void;
  loading?: boolean;
}

export function AIEvaluationCard({
  evaluation,
  stage1Eligible,
  onTriggerEvaluation,
  loading = false,
}: AIEvaluationCardProps) {
  if (!evaluation) {
    return (
      <div className="rounded-2xl border border-white/10 bg-slate-900/70 p-6 shadow-xl backdrop-blur-md">
        <div className="flex items-center gap-2.5 pb-4 border-b border-white/10">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-500/15 text-purple-400 border border-purple-500/30">
            <Brain className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">
              Stage-2 AI Semantic Evaluation
            </h3>
            <p className="text-xs text-slate-400">
              Deep LLM semantic reasoning and contextual qualification
            </p>
          </div>
        </div>

        <div className="mt-5 text-center py-6">
          <Sparkles className="h-10 w-10 text-slate-600 mx-auto mb-3" />
          <h4 className="text-sm font-semibold text-slate-300">
            {stage1Eligible
              ? "Eligible for AI Deep Evaluation"
              : "Opportunity Below Stage-1 AI Gating Threshold (< 70%)"}
          </h4>
          <p className="mt-1 text-xs text-slate-400 max-w-md mx-auto">
            {stage1Eligible
              ? "This candidate has passed deterministic qualification criteria (score >= 70%). Click below to invoke Google Gemini AI semantic synthesis."
              : "To conserve token costs and enforce deterministic hard constraints, Stage-2 AI evaluation is strictly reserved for opportunities with a Stage-1 fit >= 70%."}
          </p>

          {stage1Eligible && onTriggerEvaluation && (
            <button
              onClick={onTriggerEvaluation}
              disabled={loading}
              className="mt-4 inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 px-5 py-2.5 text-xs font-bold text-white shadow-lg shadow-purple-900/30 transition-all disabled:opacity-50"
            >
              <Sparkles className="h-4 w-4" />
              <span>{loading ? "Evaluating with Gemini..." : "Run Gemini AI Analysis"}</span>
            </button>
          )}
        </div>
      </div>
    );
  }

  const recBadge = getRecommendationBadge(evaluation.recommendation);
  const urgBadge = getUrgencyBadge(evaluation.application_urgency || evaluation.urgency);

  return (
    <div className="relative overflow-hidden rounded-2xl border border-purple-500/30 bg-gradient-to-br from-slate-900/90 via-slate-900/80 to-purple-950/20 p-6 shadow-2xl backdrop-blur-md">
      {/* Background glow */}
      <div className="absolute top-0 right-0 h-40 w-40 bg-purple-500/10 rounded-full blur-3xl -mr-10 -mt-10 pointer-events-none" />

      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-white/10">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-500/20 text-purple-300 border border-purple-500/40 shadow-inner shadow-purple-500/20">
            <Sparkles className="h-5 w-5 animate-pulse" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                Stage-2 AI Semantic Evaluation
              </h3>
              <span className="rounded-full bg-purple-500/15 px-2 py-0.5 text-[10px] font-bold text-purple-300 border border-purple-500/30">
                Google Gemini
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Confidence: {Math.round(evaluation.confidence * 100)}% • Evaluated at{" "}
              {evaluation.evaluated_at
                ? new Date(evaluation.evaluated_at).toLocaleTimeString([], {
                    hour: "2-digit",
                    minute: "2-digit",
                  })
                : "Latest Run"}
            </p>
          </div>
        </div>

        {/* Badges */}
        <div className="flex items-center gap-2">
          <span
            className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-bold border uppercase tracking-wider ${urgBadge.color}`}
          >
            <Flame className="h-3 w-3" />
            <span>{urgBadge.label}</span>
          </span>

          <span
            className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-bold border uppercase tracking-wider ${recBadge.color}`}
          >
            <ThumbsUp className="h-3 w-3" />
            <span>{recBadge.label}</span>
          </span>
        </div>
      </div>

      {/* Synthesis Summary */}
      <div className="mt-4 rounded-xl border border-white/5 bg-slate-950/50 p-4">
        <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
          Executive Fit Synthesis
        </h4>
        <p className="mt-1 text-sm text-slate-200 leading-relaxed">
          {evaluation.evaluation_summary || (evaluation.key_reasons && evaluation.key_reasons[0]) || "Deep semantic evaluation completed by Gemini."}
        </p>
      </div>

      {/* Decision Grid */}
      <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Key Reasons */}
        <div className="rounded-xl border border-white/5 bg-slate-950/40 p-4">
          <h4 className="flex items-center gap-1.5 text-xs font-bold text-emerald-400 uppercase tracking-wider mb-2.5">
            <CheckCircle2 className="h-4 w-4" />
            <span>Key Fit Drivers</span>
          </h4>
          <ul className="space-y-1.5">
            {evaluation.key_reasons?.map((reason, idx) => (
              <li key={idx} className="flex items-start gap-2 text-xs text-slate-300">
                <span className="text-emerald-400 font-bold mt-0.5">•</span>
                <span>{reason}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Potential Concerns */}
        <div className="rounded-xl border border-white/5 bg-slate-950/40 p-4">
          <h4 className="flex items-center gap-1.5 text-xs font-bold text-amber-400 uppercase tracking-wider mb-2.5">
            <AlertTriangle className="h-4 w-4" />
            <span>Considerations & Gaps</span>
          </h4>
          <ul className="space-y-1.5">
            {(evaluation.concerns || evaluation.potential_concerns) && (evaluation.concerns || evaluation.potential_concerns)!.length > 0 ? (
              (evaluation.concerns || evaluation.potential_concerns)!.map((concern, idx) => (
                <li key={idx} className="flex items-start gap-2 text-xs text-slate-300">
                  <span className="text-amber-400 font-bold mt-0.5">•</span>
                  <span>{concern}</span>
                </li>
              ))
            ) : (
              <li className="text-xs text-slate-400 italic">No significant concerns flagged</li>
            )}
          </ul>
        </div>
      </div>
    </div>
  );
}

