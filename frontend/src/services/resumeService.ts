import { api, newIdempotencyKey } from "./api";
import type { ResumeItem } from "../types/api";

export const resumeService = {
  async upload(jobId: string, files: File[]) {
    const form = new FormData();
    form.append("job_id", jobId);
    files.forEach((f) => form.append("files", f));
    const { data } = await api.post<{ uploaded: any[] }>("/resumes/upload", form, {
      headers: {
        "Content-Type": "multipart/form-data",
        "Idempotency-Key": newIdempotencyKey(),
      },
    });
    return data;
  },
  async listForJob(jobId: string) {
    const { data } = await api.get<{ items: ResumeItem[]; total: number }>(
      `/jobs/${jobId}/resumes`
    );
    return data;
  },
  async retry(resumeId: string) {
    const { data } = await api.post<ResumeItem>(`/resumes/${resumeId}/retry`);
    return data;
  },
  async getPage(resumeId: string, pageNum: number) {
    const { data } = await api.get<{
      resume_id: string;
      page: number;
      page_count: number;
      ocr_used: boolean;
      parse_confidence: number | null;
      text: string;
      spans: Array<{
        id: string;
        section: string;
        text: string;
        start_offset: number;
        end_offset: number;
        confidence: number;
        extraction_method: string;
      }>;
    }>(`/resumes/${resumeId}/pages/${pageNum}`);
    return data;
  },
};
