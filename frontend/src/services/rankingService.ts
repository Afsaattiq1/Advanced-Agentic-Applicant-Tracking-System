import { api, newIdempotencyKey } from "./api";
import type { PaginatedResponse, RankingResultItem, RankingRun } from "../types/api";

export const rankingService = {
  async startRun(payload: {
    job_id: string;
    candidate_scope?: string;
    top_k_retrieval?: number;
    rrf_k?: number;
  }) {
    const { data } = await api.post<{
      run_id: string;
      status: string;
      status_url: string;
    }>("/rankings/run", payload, {
      headers: { "Idempotency-Key": newIdempotencyKey() },
    });
    return data;
  },
  async getRun(runId: string) {
    const { data } = await api.get<RankingRun>(`/rankings/${runId}`);
    return data;
  },
  async getResults(
    runId: string,
    params?: { min_score?: number; must_have_met?: boolean; page?: number; page_size?: number }
  ) {
    const { data } = await api.get<PaginatedResponse<RankingResultItem>>(
      `/rankings/${runId}/results`,
      { params }
    );
    return data;
  },
  async getRetrieval(runId: string) {
    const { data } = await api.get(`/rankings/${runId}/retrieval`);
    return data;
  },
  async getTraces(runId: string) {
    const { data } = await api.get(`/agents/traces/${runId}`);
    return data;
  },
  async cancelRun(runId: string) {
    const { data } = await api.post(`/rankings/${runId}/cancel`);
    return data;
  },
  async searchCandidates(params?: { q?: string; skill?: string; page?: number }) {
    const { data } = await api.get("/candidates", { params });
    return data;
  },
  async getCandidate(candidateId: string, revealContact = false) {
    const { data } = await api.get(`/candidates/${candidateId}`, {
      params: { reveal_contact: revealContact },
    });
    return data;
  },
  async getCandidateEvidence(candidateId: string) {
    const { data } = await api.get(`/candidates/${candidateId}/evidence`);
    return data;
  },
  async getShortlist(jobId: string) {
    const { data } = await api.get(`/jobs/${jobId}/shortlist`);
    return data;
  },
  async upsertShortlist(
    jobId: string,
    payload: { candidate_id: string; result_id?: string; stage: string; notes?: string }
  ) {
    const { data } = await api.post(`/jobs/${jobId}/shortlist`, payload);
    return data;
  },
};
