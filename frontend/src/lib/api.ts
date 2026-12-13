import {
  AgentRecommendationResponse,
  HealthResponse,
  IngestionSummary,
  MatchResult,
  NotificationDispatchSummary,
  NotificationRecord,
  Opportunity,
  OpportunityListResponse,
  OpportunityRecommendationItem,
  Source,
  SourceCreate,
  SourceUpdate,
  Stage2AIEvaluation,
  User,
  UserCreate,
  UserMatchingResponse,
  UserPreference,
  UserPreferenceUpdate,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

class ApiError extends Error {
  status: number;
  data: unknown;

  constructor(message: string, status: number, data?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

async function request<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  try {
    const res = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        ...options?.headers,
      },
      ...options,
      // Avoid browser cache issues for dynamic feeds
      cache: "no-store",
    });

    if (!res.ok) {
      let errorDetail = `Request failed with status ${res.status}`;
      let data: unknown = null;
      try {
        data = await res.json();
        if (data && typeof data === "object" && "detail" in data) {
          const detail = (data as { detail: unknown }).detail;
          if (typeof detail === "string") {
            errorDetail = detail;
          } else if (Array.isArray(detail)) {
            errorDetail = detail.map((e) => e.msg || JSON.stringify(e)).join(", ");
          }
        }
      } catch {
        // Body was not JSON
      }
      throw new ApiError(errorDetail, res.status, data);
    }

    if (res.status === 204) {
      return {} as T;
    }

    return (await res.json()) as T;
  } catch (err: unknown) {
    if (err instanceof ApiError) {
      throw err;
    }
    const message = err instanceof Error ? err.message : "Network error or backend unreachable";
    throw new ApiError(message, 503);
  }
}

function normalizeOpportunity(opp: any): Opportunity {
  if (!opp) return opp;
  const rawSkills = opp.skills || [];
  const normalizedSkills: string[] = rawSkills
    .map((s: any) => (typeof s === "string" ? s : s?.skill_name || ""))
    .filter(Boolean);

  const url = opp.url || opp.source_url || "";
  return {
    ...opp,
    url,
    source_url: url,
    skills: normalizedSkills,
  };
}

export const api = {
  // System Health
  async getHealth(): Promise<HealthResponse> {
    return request<HealthResponse>("/health");
  },

  // Users & Preferences
  async getUsers(): Promise<User[]> {
    return request<User[]>("/users");
  },

  async createUser(data: UserCreate): Promise<User> {
    return request<User>("/users", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  async getUser(userId: string): Promise<User> {
    return request<User>(`/users/${userId}`);
  },

  async getUserPreferences(userId: string): Promise<UserPreference> {
    return request<UserPreference>(`/users/${userId}/preferences`);
  },

  async updateUserPreferences(
    userId: string,
    pref: UserPreferenceUpdate
  ): Promise<UserPreference> {
    return request<UserPreference>(`/users/${userId}/preferences`, {
      method: "PUT",
      body: JSON.stringify(pref),
    });
  },

  // Opportunities
  async getOpportunities(params?: {
    source_id?: string;
    opportunity_type?: string;
    status?: string;
    location?: string;
    remote?: boolean;
    limit?: number;
    offset?: number;
  }): Promise<OpportunityListResponse> {
    const query = new URLSearchParams();
    if (params?.source_id) query.set("source_id", params.source_id);
    if (params?.opportunity_type) query.set("opportunity_type", params.opportunity_type);
    if (params?.status) query.set("status", params.status);
    if (params?.location) query.set("location", params.location);
    if (params?.remote !== undefined) query.set("remote", String(params.remote));
    if (params?.limit) query.set("limit", String(params.limit));
    if (params?.offset !== undefined) query.set("offset", String(params.offset));

    const qs = query.toString() ? `?${query.toString()}` : "";
    const res = await request<any>(`/opportunities${qs}`);
    const items = (res.items || []).map(normalizeOpportunity);
    return {
      total: res.total ?? items.length,
      limit: res.limit ?? items.length,
      offset: res.offset ?? 0,
      items,
    };
  },

  async getOpportunity(opportunityId: string): Promise<Opportunity> {
    const raw = await request<any>(`/opportunities/${opportunityId}`);
    return normalizeOpportunity(raw);
  },

  // Matching & AI Evaluation
  async runUserMatching(
    userId: string,
    params?: {
      opportunity_id?: string;
      include_ai?: boolean;
    }
  ): Promise<UserMatchingResponse> {
    const query = new URLSearchParams();
    if (params?.opportunity_id) query.set("opportunity_id", params.opportunity_id);
    if (params?.include_ai !== undefined) query.set("include_ai", String(params.include_ai));

    const qs = query.toString() ? `?${query.toString()}` : "";
    const raw = await request<any>(`/matching/users/${userId}${qs}`, {
      method: "POST",
    });

    const rawList = raw.qualified_matches || raw.matches || [];
    const normalizedMatches: MatchResult[] = rawList.map((m: any) => {
      const s1 = m.stage1_rule_match || {};
      const sb = s1.score_breakdown || {};
      const s2 = m.stage2_ai_evaluation;
      const skillsScore = sb.skills_score ?? sb.skill_score ?? 0;

      const normalizedAI: Stage2AIEvaluation | null = s2
        ? {
            relevance_score: s2.relevance_score,
            recommendation: s2.recommendation,
            confidence: s2.confidence ?? 1.0,
            application_urgency: s2.application_urgency ?? s2.urgency ?? "unknown",
            urgency: s2.application_urgency ?? s2.urgency ?? "unknown",
            matched_requirements: s2.matched_requirements || [],
            missing_requirements: s2.missing_requirements || [],
            key_reasons: s2.key_reasons || [],
            concerns: s2.concerns || s2.potential_concerns || [],
            potential_concerns: s2.concerns || s2.potential_concerns || [],
            evaluation_summary:
              s2.evaluation_summary ||
              (s2.key_reasons && s2.key_reasons.length > 0
                ? s2.key_reasons.join(". ") + "."
                : "Deep semantic evaluation completed by Gemini."),
            evaluated_at: s2.evaluated_at || new Date().toISOString(),
          }
        : null;

      return {
        opportunity_id: m.opportunity_id,
        opportunity_title: m.title || m.opportunity_title || "",
        company: m.company || "",
        opportunity_type: m.opportunity_type,
        location: m.location,
        remote: m.remote,
        score: s1.total_score ?? m.score ?? 0,
        score_breakdown: {
          role_score: sb.role_score ?? 0,
          skills_score: skillsScore,
          skill_score: skillsScore,
          location_score: sb.location_score ?? 0,
          experience_score: sb.experience_score ?? 0,
          type_score: sb.type_score ?? 0,
          recency_score: sb.recency_score ?? 0,
          max_role: 30,
          max_skill: 30,
          max_location: 15,
          max_experience: 10,
          max_type: 10,
          max_recency: 5,
          matched_skills: s1.matched_skills || [],
          missing_skills: s1.missing_skills || [],
          role_match_type: s1.role_match ? "Matched" : "Unmatched",
        },
        threshold_met: s1.stage_2_eligible ?? m.threshold_met ?? false,
        stage_2_eligible: s1.stage_2_eligible ?? m.stage_2_eligible ?? false,
        stage2_ai_evaluation: normalizedAI,
      };
    });

    return {
      user_id: raw.user_id,
      total_evaluated: raw.evaluated_count ?? raw.total_evaluated ?? rawList.length,
      evaluated_count: raw.evaluated_count ?? raw.total_evaluated ?? rawList.length,
      threshold_met_count: normalizedMatches.length,
      matches: normalizedMatches,
      qualified_matches: normalizedMatches,
      evaluated_at: new Date().toISOString(),
    };
  },

  // Sources & Ingestion
  async getSources(params?: { active?: boolean; type?: string }): Promise<Source[]> {
    const query = new URLSearchParams();
    if (params?.active !== undefined) query.set("active", String(params.active));
    if (params?.type) query.set("type", params.type);

    const qs = query.toString() ? `?${query.toString()}` : "";
    return request<Source[]>(`/sources${qs}`);
  },

  async getSource(sourceId: string): Promise<Source> {
    return request<Source>(`/sources/${sourceId}`);
  },

  async createSource(source: SourceCreate): Promise<Source> {
    return request<Source>("/sources", {
      method: "POST",
      body: JSON.stringify(source),
    });
  },

  async updateSource(sourceId: string, source: SourceUpdate): Promise<Source> {
    return request<Source>(`/sources/${sourceId}`, {
      method: "PATCH",
      body: JSON.stringify(source),
    });
  },

  async deleteSource(sourceId: string): Promise<void> {
    return request<void>(`/sources/${sourceId}`, {
      method: "DELETE",
    });
  },

  async triggerIngestSource(sourceId: string): Promise<IngestionSummary> {
    return request<IngestionSummary>(`/sources/${sourceId}/ingest`, {
      method: "POST",
    });
  },

  // Notifications
  async getNotifications(params?: {
    user_id?: string;
    status?: string;
    channel?: string;
    limit?: number;
    offset?: number;
  }): Promise<NotificationRecord[]> {
    const query = new URLSearchParams();
    if (params?.user_id) query.set("user_id", params.user_id);
    if (params?.status) query.set("status", params.status);
    if (params?.channel) query.set("channel", params.channel);
    if (params?.limit) query.set("limit", String(params.limit));
    if (params?.offset !== undefined) query.set("offset", String(params.offset));

    const qs = query.toString() ? `?${query.toString()}` : "";
    return request<NotificationRecord[]>(`/notifications${qs}`);
  },

  async dispatchNotifications(params: {
    user_id: string;
    opportunity_id?: string;
    include_ai?: boolean;
    channel?: string;
    recipient?: string;
  }): Promise<NotificationDispatchSummary> {
    const query = new URLSearchParams({
      user_id: params.user_id,
      channel: params.channel || "telegram",
    });
    if (params.opportunity_id) query.set("opportunity_id", params.opportunity_id);
    if (params.include_ai !== undefined) query.set("include_ai", String(params.include_ai));
    if (params.recipient) query.set("recipient", params.recipient);

    return request<NotificationDispatchSummary>(`/notifications/dispatch?${query.toString()}`, {
      method: "POST",
    });
  },

  // AI Agent Intelligence & Recommendations
  async getAgentRecommendations(params: {
    user_id: string;
    query?: string;
    opportunity_id?: string;
    limit?: number;
    include_stage2_ai?: boolean;
  }): Promise<AgentRecommendationResponse> {
    return request<AgentRecommendationResponse>("/agent/recommendations", {
      method: "POST",
      body: JSON.stringify({
        user_id: params.user_id,
        query: params.query || null,
        opportunity_id: params.opportunity_id || null,
        limit: params.limit ?? 5,
        include_stage2_ai: params.include_stage2_ai ?? true,
      }),
    });
  },
};

