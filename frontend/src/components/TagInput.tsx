"use client";

import React, { useState, KeyboardEvent } from "react";
import { X, Plus } from "lucide-react";

interface TagInputProps {
  label: string;
  description?: string;
  tags: string[];
  onChange: (tags: string[]) => void;
  placeholder?: string;
  suggestedTags?: string[];
}

export function TagInput({
  label,
  description,
  tags,
  onChange,
  placeholder = "Add and press Enter...",
  suggestedTags,
}: TagInputProps) {
  const [inputVal, setInputVal] = useState("");

  const addTag = (text: string) => {
    const trimmed = text.trim();
    if (trimmed && !tags.some((t) => t.toLowerCase() === trimmed.toLowerCase())) {
      onChange([...tags, trimmed]);
    }
    setInputVal("");
  };

  const removeTag = (indexToRemove: number) => {
    onChange(tags.filter((_, idx) => idx !== indexToRemove));
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      addTag(inputVal);
    } else if (e.key === "Backspace" && !inputVal && tags.length > 0) {
      removeTag(tags.length - 1);
    }
  };

  return (
    <div className="space-y-2">
      <div className="flex items-baseline justify-between">
        <label className="text-xs font-bold text-slate-200 uppercase tracking-wider">
          {label}
        </label>
        <span className="text-[11px] text-slate-400">{tags.length} selected</span>
      </div>

      {description && <p className="text-xs text-slate-400">{description}</p>}

      {/* Input container */}
      <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-white/10 bg-slate-950/60 p-2 focus-within:border-emerald-500/50 focus-within:ring-1 focus-within:ring-emerald-500/30 transition-all">
        {tags.map((tag, idx) => (
          <span
            key={idx}
            className="inline-flex items-center gap-1 rounded-lg bg-emerald-500/15 border border-emerald-500/30 px-2.5 py-1 text-xs font-medium text-emerald-300 shadow-sm"
          >
            <span>{tag}</span>
            <button
              type="button"
              onClick={() => removeTag(idx)}
              className="hover:text-emerald-100 transition-colors p-0.5"
            >
              <X className="h-3 w-3" />
            </button>
          </span>
        ))}

        <div className="flex-1 flex items-center min-w-[140px]">
          <input
            type="text"
            value={inputVal}
            onChange={(e) => setInputVal(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={tags.length === 0 ? placeholder : "Add more..."}
            className="w-full bg-transparent px-2 py-1 text-xs text-white placeholder-slate-500 outline-none"
          />
          {inputVal.trim() && (
            <button
              type="button"
              onClick={() => addTag(inputVal)}
              className="rounded-md bg-emerald-600 hover:bg-emerald-500 text-white p-1 text-xs font-semibold"
            >
              <Plus className="h-3 w-3" />
            </button>
          )}
        </div>
      </div>

      {/* Quick Suggestions */}
      {suggestedTags && suggestedTags.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 pt-1">
          <span className="text-[10px] uppercase font-semibold text-slate-500">
            Quick Add:
          </span>
          {suggestedTags
            .filter((st) => !tags.some((t) => t.toLowerCase() === st.toLowerCase()))
            .slice(0, 6)
            .map((suggestion, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => addTag(suggestion)}
                className="rounded-md bg-slate-800/80 hover:bg-slate-700 hover:text-emerald-400 px-2 py-0.5 text-[11px] font-medium text-slate-300 border border-white/5 transition-colors"
              >
                + {suggestion}
              </button>
            ))}
        </div>
      )}
    </div>
  );
}

