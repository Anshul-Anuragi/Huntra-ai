export interface User {
  id: string;
  name: string;
  email: string;
  created_at: string;
  updated_at: string;
}

export interface UserCreate {
  name: string;
  email: string;
}

export interface UserPreference {
  id: string;
  user_id: string;
  target_roles: string[];
  target_skills: string[];
  preferred_locations: string[];
  experience_levels: string[];
  opportunity_types: string[];
  remote_preference: string;
  minimum_match_score: number;
  created_at: string;
  updated_at: string;
}

export interface UserPreferenceUpdate {
  target_roles?: string[];
  target_skills?: string[];
  preferred_locations?: string[];
  experience_levels?: string[];
  opportunity_types?: string[];
  remote_preference?: string;
  minimum_match_score?: number;
}

export interface OpportunitySkill {
  id?: string;
  skill_name: string;
  is_required?: boolean;
  confidence_score?: number;
}

export interface Opportunity {
  id: string;
  external_id?: string | null;
  title: string;
  company: string;
  location?: string | null;
  remote?: boolean | null;
  opportunity_type: string;
  description?: string | null;
  url: string;
  source_url?: string;
  source_id: string;
  status: string;
  compensation?: string | null;
  salary_min?: string | number | null;
  salary_max?: string | number | null;
  currency?: string | null;
  experience_level?: string | null;
  application_deadline?: string | null;
  deadline?: string | null;
  published_at?: string | null;
  skills: string[];
  created_at: string;
  updated_at: string;
}

export interface OpportunityListResponse {
  total: number;
  limit: number;
  offset: number;
  items: Opportunity[];
}

export interface Source {
  id: string;
  name: string;
  type: string;
  base_url: string;
  active: boolean;
  last_checked_at?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface SourceCreate {
  name: string;
  type: string;
  base_url: string;
  active?: boolean;
}

export interface SourceUpdate {
  name?: string;
  type?: string;
  base_url?: string;
  active?: boolean;
}


export interface IngestionSummary {
  source_id: string;
  source_name: string;
  total_fetched: number;
  new_opportunities: number;
  updated_opportunities: number;
  skipped_duplicates: number;
  errors: number;
  timestamp: string;
}

export interface ScoreBreakdown {
  role_score: number;
  skills_score: number;
  skill_score?: number;
  location_score: number;
  experience_score: number;
  type_score: number;
  recency_score: number;
  max_role?: number;
  max_skill?: number;
  max_location?: number;
  max_experience?: number;
  max_type?: number;
  max_recency?: number;
  matched_skills?: string[];
  missing_skills?: string[];
  role_match_type?: string;
}

export type AIRecommendation =
  | "strong_match"
  | "good_match"
  | "borderline"
  | "not_recommended"
  | "strongly_recommend"
  | "recommend"
  | "consider"
  | "skip";

export type AIUrgency = "high" | "medium" | "low" | "unknown";

export interface Stage2AIEvaluation {
  relevance_score: number;
  recommendation: AIRecommendation;
  confidence: number;
  application_urgency?: AIUrgency;
  urgency?: AIUrgency;
  matched_requirements: string[];
  missing_requirements: string[];
  key_reasons: string[];
  concerns?: string[];
  potential_concerns?: string[];
  evaluation_summary?: string;
  evaluated_at?: string;
}

export interface MatchResult {
  opportunity_id: string;
  opportunity_title: string;
  company: string;
  opportunity_type?: string;
  location?: string | null;
  remote?: boolean | null;
  score: number;
  score_breakdown: ScoreBreakdown;
  threshold_met: boolean;
  stage_2_eligible: boolean;
  stage2_ai_evaluation?: Stage2AIEvaluation | null;
}

export interface UserMatchingResponse {
  user_id: string;
  total_evaluated: number;
  evaluated_count?: number;
  threshold_met_count: number;
  matches: MatchResult[];
  qualified_matches?: MatchResult[];
  evaluated_at?: string;
}

export interface NotificationRecord {
  id: string;
  user_id: string;
  opportunity_id: string;
  channel: string;
  recipient?: string;
  status: "pending" | "sent" | "failed";
  sent_at?: string | null;
  payload?: Record<string, unknown> | null;
  error_message?: string | null;
  created_at: string;
  updated_at?: string;
}

export interface NotificationDispatchSummary {
  user_id: string;
  evaluated_count: number;
  qualified_count: number;
  sent_count: number;
  skipped_duplicate_count: number;
  failed_count: number;
  notifications: NotificationRecord[];
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  database_connected: boolean;
}

export interface OpportunityRecommendationItem {
  opportunity_id: string;
  title: string;
  company?: string | null;
  opportunity_type: string;
  location?: string | null;
  remote?: boolean;
  source_name?: string | null;
  platform?: string | null;
  stage1_score: number;
  stage2_relevance?: number | null;
  recommendation: string;
  confidence: number;
  key_strengths: string[];
  growth_areas: string[];
  fit_reasoning: string;
  actionable_next_steps: string[];
  url?: string | null;
  application_deadline?: string | null;
}

export interface AgentRecommendationResponse {
  user_id: string;
  user_name?: string | null;
  query?: string | null;
  executive_summary: string;
  total_evaluated: number;
  recommendations: OpportunityRecommendationItem[];
  skills_gap_analysis: string[];
  strategic_advice: string;
  generated_at: string;
  provider: string;
}

