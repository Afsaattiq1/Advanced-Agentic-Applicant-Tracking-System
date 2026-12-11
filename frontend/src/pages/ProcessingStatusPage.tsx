import React, { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  Play,
  RefreshCw,
  ScanText,
  UploadCloud,
} from "lucide-react";
import { resumeService } from "../services/resumeService";
import { normalizeApiError } from "../services/api";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { EmptyState, ErrorState, Skeleton } from "../components/ui/Feedback";
import { ResumeSourceViewerModal } from "./ResumeSourceViewerModal";

const PIPELINE_STEPS = ["Uploaded", "OCR / Text", "Parsed", "Normalized", "Indexed"];

function stepIndexForStatus(status: string): number {
  switch (status) {
    case "queued":
      return 0;
    case "extracting":
      return 1;
    case "parsing":
      return 2;
    case "normalizing":
      return 3;
    case "parsed":
    case "indexed":
      return 4;
    default:
      return 1;
  }
}

export const ProcessingStatusPage: React.FC = () => {
  const { id: jobId } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [viewerResumeId, setViewerResumeId] = useState<string | null>(null);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["job-resumes", jobId],
    queryFn: () => resumeService.listForJob(jobId!),
    enabled: Boolean(jobId),
    refetchInterval: (query) => {
      const items = query.state.data?.items || [];
      const active = items.some((r) =>
        ["queued", "extracting", "parsing", "normalizing"].includes(r.parse_status)
      );
      return active ? 2000 : false;
    },
  });

  const retryMut = useMutation({
    mutationFn: (resumeId: string) => resumeService.retry(resumeId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["job-resumes", jobId] }),
  });

  const items = data?.items || [];
  const succeeded = items.filter((r) => r.parse_status === "indexed").length;
  const failed = items.filter((r) => r.parse_status === "failed").length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold">Processing Status</h1>
          <p className="text-sm text-text-muted">
            Per-file extraction, OCR fallback, section parsing, skill normalization, and vector indexing.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            onClick={() => navigate(`/jobs/${jobId}/resumes/upload`)}
            icon={<UploadCloud className="w-4 h-4" />}
          >
            Upload More
          </Button>
          <Button
            onClick={() => navigate(`/jobs/${jobId}/rankings/new`)}
            disabled={succeeded === 0}
            icon={<Play className="w-4 h-4" />}
          >
            Proceed to Ranking
          </Button>
        </div>
      </div>

      {failed > 0 && (
        <div className="rounded-[12px] border border-warning/40 bg-warning/10 p-4 flex items-center gap-3 text-sm">
          <AlertTriangle className="w-5 h-5 text-warning shrink-0" />
          <span>
            <strong>Partial failure:</strong> {succeeded} succeeded, {failed} failed. Expand failed rows to inspect warnings and retry.
          </span>
        </div>
      )}

      {isLoading ? (
        <Skeleton className="h-48 w-full" />
      ) : error ? (
        <ErrorState message={normalizeApiError(error).message} onRetry={() => refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          title="No resumes uploaded for this job"
          description="Upload PDF or DOCX resumes to begin parsing and indexing."
          actionLabel="Upload Resumes"
          onAction={() => navigate(`/jobs/${jobId}/resumes/upload`)}
        />
      ) : (
        <div className="space-y-3">
          {items.map((r) => {
            const activeStep = stepIndexForStatus(r.parse_status);
            const isFailed = r.parse_status === "failed";
            const lowConf = (r.parse_confidence ?? 1) < 0.7;

            return (
              <Card key={r.id} className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <span className="font-medium text-sm truncate">{r.original_filename}</span>
                    <Badge variant="neutral">{r.file_type}</Badge>
                    {r.ocr_used && (
                      <Badge variant="info" icon={<ScanText className="w-3 h-3" />}>
                        OCR used
                      </Badge>
                    )}
                    {lowConf && (
                      <Badge variant="warning">
                        Low confidence ({Math.round((r.parse_confidence || 0) * 100)}%)
                      </Badge>
                    )}
                    {isFailed ? (
                      <Badge variant="danger">Failed</Badge>
                    ) : (
                      <Badge variant="accent" icon={<CheckCircle2 className="w-3 h-3" />}>
                        {r.parse_status}
                      </Badge>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => setViewerResumeId(r.id)}
                      icon={<Eye className="w-3.5 h-3.5" />}
                    >
                      Inspect Source
                    </Button>
                    {isFailed && (
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => retryMut.mutate(r.id)}
                        icon={<RefreshCw className="w-3.5 h-3.5" />}
                      >
                        Retry
                      </Button>
                    )}
                  </div>
                </div>

                {/* 5-step mini pipeline */}
                <div className="grid grid-cols-5 gap-2">
                  {PIPELINE_STEPS.map((label, idx) => {
                    const done = !isFailed && idx <= activeStep;
                    return (
                      <div key={label} className="space-y-1">
                        <div
                          className={`h-1.5 rounded-full ${
                            isFailed && idx === activeStep
                              ? "bg-danger"
                              : done
                              ? "primary-gradient"
                              : "bg-surface-2"
                          }`}
                        />
                        <p className="text-[11px] text-text-muted">{label}</p>
                      </div>
                    );
                  })}
                </div>

                {r.warnings && r.warnings.length > 0 && (
                  <div className="text-xs text-warning flex flex-wrap gap-2 pt-1">
                    <span className="font-medium">Warnings:</span>
                    {r.warnings.map((w) => (
                      <span key={w} className="font-mono bg-warning/10 px-2 py-0.5 rounded">
                        {w}
                      </span>
                    ))}
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}

      {viewerResumeId && (
        <ResumeSourceViewerModal
          resumeId={viewerResumeId}
          onClose={() => setViewerResumeId(null)}
        />
      )}
    </div>
  );
};
