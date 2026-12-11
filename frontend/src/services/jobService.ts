import { api } from "./api";
import type { Job, JobRequirement, PaginatedResponse } from "../types/api";

export const jobService = {
  async list(params?: { status?: string; q?: string; page?: number; page_size?: number }) {
    const { data } = await api.get<PaginatedResponse<Job>>("/jobs", { params });
    return data;
  },
  async get(jobId: string) {
    const { data } = await api.get<Job>(`/jobs/${jobId}`);
    return data;
  },
  async create(payload: { title: string; description: string; status?: string }) {
    const { data } = await api.post<Job>("/jobs", payload);
    return data;
  },
  async uploadJd(title: string, file: File) {
    const form = new FormData();
    form.append("title", title);
    form.append("file", file);
    const { data } = await api.post<Job>("/jobs/upload-jd", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },
  async update(jobId: string, payload: { title?: string; description?: string; status?: string }) {
    const { data } = await api.patch<Job>(`/jobs/${jobId}`, payload);
    return data;
  },
  async analyze(jobId: string) {
    const { data } = await api.post<{
      job_id: string;
      model_id: string;
      requirements: JobRequirement[];
    }>(`/jobs/${jobId}/analyze`);
    return data;
  },
  async confirmRequirements(
    jobId: string,
    requirements: Array<{
      criterion: string;
      normalized_value?: string | null;
      type: "skill" | "experience" | "education" | "other";
      importance: "must_have" | "preferred";
      source_span?: string | null;
    }>
  ) {
    const { data } = await api.post<Job>(`/jobs/${jobId}/requirements/confirm`, {
      requirements,
    });
    return data;
  },
};
