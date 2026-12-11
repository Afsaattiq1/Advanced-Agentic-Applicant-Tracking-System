import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { resumeService } from "../services/resumeService";
import { jobService } from "../services/jobService";
import { normalizeApiError } from "../services/api";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";

interface QueuedFile {
  file: File;
  error?: string;
}

const MAX_BYTES = 10 * 1024 * 1024;

export const ResumeUploadPage: React.FC = () => {
  const { id: routeJobId } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [selectedJobId, setSelectedJobId] = useState<string>(routeJobId || "");
  const [files, setFiles] = useState<QueuedFile[]>([]);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<any[] | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: jobsData } = useQuery({
    queryKey: ["jobs", "upload-selector"],
    queryFn: () => jobService.list({ page: 1, page_size: 50 }),
    enabled: !routeJobId,
  });

  useEffect(() => {
    if (routeJobId) {
      setSelectedJobId(routeJobId);
    } else if (!selectedJobId && jobsData?.items && jobsData.items.length > 0) {
      setSelectedJobId(jobsData.items[0].id);
    }
  }, [routeJobId, jobsData, selectedJobId]);

  const activeJobId = routeJobId || selectedJobId;

  const validateFile = (f: File): string | undefined => {
    const low = f.name.toLowerCase();
    if (!low.endsWith(".pdf") && !low.endsWith(".docx")) {
      return "Only PDF and DOCX files are supported.";
    }
    if (f.size === 0) return "File is empty (0 bytes).";
    if (f.size > MAX_BYTES) return "File exceeds 10 MB limit.";
    return undefined;
  };

  const addFiles = (incoming: FileList | null) => {
    if (!incoming) return;
    const next: QueuedFile[] = Array.from(incoming).map((file) => ({
      file,
      error: validateFile(file),
    }));
    setFiles((prev) => [...prev, ...next]);
  };

  const validFiles = files.filter((f) => !f.error).map((f) => f.file);

  const handleUpload = async () => {
    if (!activeJobId) {
      setErrorMsg("Please select a target job vacancy first (or create a job).");
      return;
    }
    if (validFiles.length === 0) return;
    setErrorMsg(null);
    setUploading(true);
    try {
      const res = await resumeService.upload(activeJobId, validFiles);
      setUploadResult(res.uploaded);
      setFiles([]);
      setTimeout(() => {
        navigate(`/jobs/${activeJobId}/processing`);
      }, 650);
    } catch (err) {
      setErrorMsg(normalizeApiError(err).message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold">Upload Resumes</h1>
          <p className="text-sm text-text-muted">
            Upload PDF, DOCX, or scanned PDF resumes for layout-aware parsing, OCR fallback, and skill normalization.
          </p>
        </div>
        {activeJobId && (
          <Button
            variant="secondary"
            onClick={() => navigate(`/jobs/${activeJobId}/processing`)}
          >
            View Processing Status
          </Button>
        )}
      </div>

      {!routeJobId && (
        <Card className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex-1">
            <label htmlFor="target-job" className="block text-xs font-medium mb-1">
              Target Job Vacancy
            </label>
            <select
              id="target-job"
              value={selectedJobId}
              onChange={(e) => setSelectedJobId(e.target.value)}
              className="w-full max-w-md rounded-[8px] border border-border bg-surface-2 px-3 py-2 text-sm"
            >
              {(jobsData?.items || []).length === 0 ? (
                <option value="">No jobs found — create a job first</option>
              ) : (
                (jobsData?.items || []).map((j) => (
                  <option key={j.id} value={j.id}>
                    {j.title} ({j.status})
                  </option>
                ))
              )}
            </select>
            {selectedJobId && jobsData?.items && (
              <p className="mt-2 text-xs text-text-muted line-clamp-2 max-w-2xl">
                {jobsData.items.find((j) => j.id === selectedJobId)?.description}
              </p>
            )}
          </div>
          {(jobsData?.items || []).length === 0 && (
            <Button size="sm" onClick={() => navigate("/jobs/new")}>
              Create Job
            </Button>
          )}
        </Card>
      )}

      <div className="rounded-[12px] border border-info/30 bg-info/5 p-3.5 text-xs text-text-muted">
        <strong>Synthetic & Privacy Notice:</strong> Upload only authorized synthetic or anonymized resumes. Files are validated by magic bytes, stored outside the web root by SHA-256 checksum, and indexed with provenance.
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-[8px] border border-danger/30 bg-danger/10 p-3 text-sm text-danger">
          {errorMsg}
        </div>
      )}

      {/* Dropzone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          addFiles(e.dataTransfer.files);
        }}
        className={`card-surface border-2 border-dashed p-10 text-center transition-all ${
          dragOver ? "border-primary bg-primary/5 shadow-lg" : "border-border"
        }`}
      >
        <UploadCloud className="w-10 h-10 mx-auto text-primary mb-3" />
        <h2 className="font-display text-base font-semibold">
          Drag & drop resumes here
        </h2>
        <p className="text-xs text-text-muted mt-1">
          Supports PDF (text or scanned) and DOCX up to 10 MB per file.
        </p>
        <label className="mt-4 inline-block cursor-pointer rounded-[8px] border border-border bg-surface-2 px-4 py-2 text-xs font-medium hover:bg-border/40">
          Browse files
          <input
            type="file"
            multiple
            accept=".pdf,.docx"
            onChange={(e) => addFiles(e.target.files)}
            className="hidden"
          />
        </label>
      </div>

      {files.length > 0 && (
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-display text-sm font-semibold">
              Selected Files ({files.length})
            </h3>
            <Button
              onClick={handleUpload}
              loading={uploading}
              disabled={validFiles.length === 0}
            >
              Upload {validFiles.length} valid file{validFiles.length === 1 ? "" : "s"}
            </Button>
          </div>
          <ul className="divide-y divide-border">
            {files.map((item, idx) => (
              <li key={`${item.file.name}-${idx}`} className="py-2.5 flex items-center justify-between gap-3">
                <div className="flex items-center gap-3 min-w-0">
                  <FileText className="w-4 h-4 text-text-muted shrink-0" />
                  <div className="min-w-0">
                    <p className="text-sm font-medium truncate">{item.file.name}</p>
                    <p className="text-xs text-text-muted">
                      {(item.file.size / 1024).toFixed(1)} KB
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {item.error ? (
                    <Badge variant="danger">{item.error}</Badge>
                  ) : (
                    <Badge variant="accent">Ready</Badge>
                  )}
                  <button
                    type="button"
                    aria-label={`Remove ${item.file.name}`}
                    onClick={() => setFiles((prev) => prev.filter((_, i) => i !== idx))}
                    className="p-1 text-text-muted hover:text-danger"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {uploadResult && (
        <Card className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-display text-base font-semibold">Upload Results</h3>
            {activeJobId && (
              <Button size="sm" onClick={() => navigate(`/jobs/${activeJobId}/processing`)}>
                Go to Processing Status →
              </Button>
            )}
          </div>
          <ul className="space-y-2">
            {uploadResult.map((r, idx) => (
              <li
                key={idx}
                className="flex items-center justify-between rounded-[8px] bg-surface-2 px-3.5 py-2 text-xs"
              >
                <div className="flex items-center gap-2">
                  {r.status === "rejected" || r.status === "failed" ? (
                    <AlertTriangle className="w-4 h-4 text-danger" />
                  ) : (
                    <CheckCircle2 className="w-4 h-4 text-success" />
                  )}
                  <span className="font-medium">{r.original_filename}</span>
                  {r.duplicate_warning && <Badge variant="warning">Duplicate checksum</Badge>}
                </div>
                <Badge variant={r.status === "indexed" ? "success" : "warning"}>
                  {r.error || r.status}
                </Badge>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
};
