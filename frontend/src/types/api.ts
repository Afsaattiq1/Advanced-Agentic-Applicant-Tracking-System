export type UserRole = "recruiter" | "approver" | "admin" | "evaluator" | "operator";

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  status: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface ApiErrorPayload {
  code: string;
  message: string;
  request_id: string;
  details: unknown[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface JobRequirement {
  id: string;
  job_id: string;
  criterion: string;
  normalized_value?: string | null;
  type: "skill" | "experience" | "education" | "other";
  importance: "must_have" | "preferred";
  source_span?: string | null;
  confirmed_by?: string | null;
  confirmed_at?: string | null;
}

export interface Job {
  id: string;
  recruiter_id: string;
  title: string;
  description: string;
  status: "draft" | "active" | "archived";
  version: number;
  requirements_confirmed: boolean;
  created_at: string;
  updated_at: string;
  requirements?: JobRequirement[];
  resume_count?: number;
  last_run_id?: string | null;
}

export interface EvidenceSource {
  resume_id: string;
  page: number;
  section: string;
  start_offset: number;
  end_offset: number;
  text: string;
}

export interface EvidenceSpan {
  id: string;
  resume_id: string;
  page: number;
  section: string;
  text: string;
  start_offset: number;
  end_offset: number;
  bbox?: number[] | null;
  confidence: number;
  extraction_method: "text" | "ocr";
}

export interface ResumeItem {
  id: string;
  candidate_id: string;
  job_id?: string | null;
  original_filename: string;
  file_type: string;
  checksum: string;
  parse_status: "queued" | "extracting" | "parsing" | "normalizing" | "indexed" | "parsed" | "failed";
  parser_version: string;
  ocr_used: boolean;
  parse_confidence?: number | null;
  warnings: string[];
  page_count: number;
  uploaded_at: string;
}

export interface RankingResultItem {
  result_id: string;
  candidate_id: string;
  candidate_label: string;
  rank: number;
  overall_score: number;
  score_version: string;
  subscores: {
    skill_match: number;
    experience_relevance: number;
    education_match: number;
    semantic_relevance: number;
    must_have_match: number;
  };
  weights: {
    skill_match: number;
    experience_relevance: number;
    education_match: number;
    semantic_relevance: number;
    must_have_match: number;
  };
  must_have_gaps: string[];
  matched_skills: string[];
  evidence_ids: string[];
  model_ids: string[];
  index_version: string;
  ranking_run_id: string;
  warnings: string[];
  decision_status: string;
  explanation?: Record<string, unknown> | null;
}

export interface RankingRun {
  run_id: string;
  job_id: string;
  status: "queued" | "running" | "completed" | "failed" | "cancelled" | "timed_out";
  current_state: string;
  job_version: number;
  index_version: string;
  config_version: string;
  started_at?: string | null;
  completed_at?: string | null;
  result_count: number;
  error_message?: string | null;
  model_ids?: string[];
}

export interface ModelCard {
  training_summary: string;
  evaluation: string;
  limitations: string;
  intended_use: string;
  prohibited_use: string;
  dataset_info?: string;
  hardware_info?: string;
  preprocessing?: string;
  change_history?: string;
  updated_at: string;
}

export interface ModelRegistryItem {
  id: string;
  model_key: string;
  version: string;
  task: string;
  licence: string;
  cost: string;
  latency: string;
  p95_latency_ms: number;
  dimensions?: number | null;
  fallback?: string | null;
  owner: string;
  active: boolean;
  card?: ModelCard | null;
}
