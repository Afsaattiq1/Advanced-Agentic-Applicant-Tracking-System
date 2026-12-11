import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Download, Eye, FileText, Lock, ScanText } from "lucide-react";
import { rankingService } from "../services/rankingService";
import { api, normalizeApiError } from "../services/api";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { ErrorState, Skeleton } from "../components/ui/Feedback";
import { ResumeSourceViewerModal } from "./ResumeSourceViewerModal";

export const CandidateProfilePage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [tab, setTab] = useState<"overview" | "experience" | "education" | "evidence" | "resume">("overview");
  const [revealContact, setRevealContact] = useState(false);
  const [viewer, setViewer] = useState<{ resumeId: string; page: number; quote?: string } | null>(
    null
  );
  const [fileUrl, setFileUrl] = useState<string | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [fileLoading, setFileLoading] = useState(false);

  const { data: cand, isLoading, error } = useQuery({
    queryKey: ["candidate", id, revealContact],
    queryFn: () => rankingService.getCandidate(id!, revealContact),
    enabled: Boolean(id),
  });

  const { data: evData } = useQuery({
    queryKey: ["candidate-evidence", id],
    queryFn: () => rankingService.getCandidateEvidence(id!),
    enabled: Boolean(id),
  });

  const resume = cand?.resumes?.[0];
  const isPdf =
    Boolean(resume) &&
    (resume.file_type === "pdf" ||
      resume.file_type === "scanned_pdf" ||
      resume.original_filename?.toLowerCase().endsWith(".pdf"));

  useEffect(() => {
    if (!resume?.id) return;
    let objectUrl: string | null = null;
    let cancelled = false;
    setFileLoading(true);
    setFileError(null);
    api
      .get(`/resumes/${resume.id}/file`, { responseType: "blob" })
      .then((res) => {
        if (cancelled) return;
        objectUrl = URL.createObjectURL(res.data);
        setFileUrl(objectUrl);
      })
      .catch((err) => {
        if (cancelled) return;
        setFileUrl(null);
        setFileError(normalizeApiError(err).message);
      })
      .finally(() => {
        if (!cancelled) setFileLoading(false);
      });
    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [resume?.id]);

  if (isLoading) return <Skeleton className="h-64 w-full" />;
  if (error) return <ErrorState message={normalizeApiError(error).message} />;
  if (!cand) return null;

  const sections = resume?.sections || [];
  const evidence = evData?.evidence || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="font-display text-2xl font-bold">{cand.display_name}</h1>
            {resume && <Badge variant="neutral">{resume.file_type}</Badge>}
            {resume?.ocr_used && (
              <Badge variant="warning" icon={<ScanText className="w-3 h-3" />}>
                OCR Derived
              </Badge>
            )}
          </div>
          <p className="text-xs text-text-muted mt-1 font-mono">
            alias: {cand.privacy_alias} · parse confidence:{" "}
            {resume?.parse_confidence != null ? `${Math.round(resume.parse_confidence * 100)}%` : "—"}
          </p>
        </div>

        <div className="flex items-center gap-2">
          {!revealContact && (
            <Button
              size="sm"
              variant="secondary"
              onClick={() => setRevealContact(true)}
              icon={<Lock className="w-3.5 h-3.5" />}
            >
              Reveal Contact (Audited)
            </Button>
          )}
          {resume && (
            <Button
              size="sm"
              onClick={() => setViewer({ resumeId: resume.id, page: 1 })}
              icon={<Eye className="w-3.5 h-3.5" />}
            >
              Open Resume Source
            </Button>
          )}
        </div>
      </div>

      {revealContact && cand.contact_fields && (
        <Card className="p-4 text-xs flex flex-wrap gap-6 bg-surface-2/60">
          <span>
            <strong>Email:</strong> {cand.contact_fields.email || "Not found"}
          </span>
          <span>
            <strong>Phone:</strong> {cand.contact_fields.phone || "Not found"}
          </span>
        </Card>
      )}

      {resume?.warnings?.length > 0 && (
        <div className="rounded-[12px] border border-warning/35 bg-warning/10 p-3.5 text-xs flex items-center gap-2 text-warning">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>Extraction warnings: {resume.warnings.join(", ")}</span>
        </div>
      )}

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-border pb-2 text-sm">
        {(["overview", "resume", "experience", "education", "evidence"] as const).map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`px-3 py-1.5 rounded-[8px] capitalize font-medium ${
              tab === t ? "bg-primary/10 text-primary" : "text-text-muted hover:text-text"
            }`}
          >
            {t === "resume" ? "Complete Resume" : t}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="space-y-4">
          <Card className="space-y-4">
            <h2 className="font-display text-base font-semibold">
              Extracted & Normalized Skills
            </h2>
            <div className="flex flex-wrap gap-2">
              {(cand.skills || []).map((s: any) => (
                <div
                  key={s.id}
                  className={`rounded-full border px-3 py-1 text-xs flex items-center gap-2 ${
                    s.resolved
                      ? "border-accent/30 bg-accent/10 text-accent"
                      : "border-warning/30 bg-warning/10 text-warning"
                  }`}
                >
                  <span className="font-medium">
                    {s.canonical_name || s.original_phrase}
                  </span>
                  {s.canonical_name && s.canonical_name.toLowerCase() !== s.original_phrase.toLowerCase() && (
                    <span className="text-[11px] opacity-75">← “{s.original_phrase}”</span>
                  )}
                  <span className="font-mono text-[10px]">
                    {Math.round(s.confidence * 100)}%
                  </span>
                </div>
              ))}
            </div>
          </Card>

          {resume && (
            <Card className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <FileText className="w-4 h-4 text-primary" />
                  <div>
                    <h2 className="font-display text-base font-semibold">
                      Uploaded Resume: {resume.original_filename || resume.id}
                    </h2>
                    <p className="text-xs text-text-muted">
                      {resume.file_type?.toUpperCase()} · {resume.page_count || 1} page(s) · Status: {resume.parse_status}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {fileUrl && (
                    <a
                      href={fileUrl}
                      download={resume.original_filename || `resume.${resume.file_type || "pdf"}`}
                      className="inline-flex items-center gap-1.5 rounded-[8px] border border-border bg-surface-2 px-3 py-1.5 text-xs font-medium hover:bg-surface"
                    >
                      <Download className="w-3.5 h-3.5" />
                      Download
                    </a>
                  )}
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => setTab("resume")}
                    icon={<Eye className="w-3.5 h-3.5" />}
                  >
                    Full Resume View
                  </Button>
                </div>
              </div>
              {isPdf && fileUrl && (
                <iframe
                  src={fileUrl}
                  title={resume.original_filename || "Uploaded Resume"}
                  className="w-full h-[640px] rounded-[10px] border border-border bg-white"
                />
              )}
            </Card>
          )}
        </div>
      )}

      {tab === "resume" && resume && (
        <Card className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-display text-base font-semibold">
                {resume.original_filename || "Uploaded Resume"}
              </h2>
              <p className="text-xs text-text-muted">
                {resume.file_type?.toUpperCase()} · {resume.page_count || 1} page(s) ·{" "}
                {resume.ocr_used ? "OCR derived" : "Direct text extraction"}
              </p>
            </div>
            <div className="flex items-center gap-2">
              {fileUrl && (
                <a
                  href={fileUrl}
                  download={resume.original_filename || `resume.${resume.file_type || "pdf"}`}
                  className="inline-flex items-center gap-1.5 rounded-[8px] border border-border bg-surface-2 px-3 py-1.5 text-xs font-medium hover:bg-surface"
                >
                  <Download className="w-3.5 h-3.5" />
                  Download Original
                </a>
              )}
              <Button
                size="sm"
                variant="secondary"
                onClick={() => setViewer({ resumeId: resume.id, page: 1 })}
                icon={<Eye className="w-3.5 h-3.5" />}
              >
                Inspect Evidence Spans
              </Button>
            </div>
          </div>

          {fileLoading ? (
            <Skeleton className="h-[680px] w-full" />
          ) : isPdf && fileUrl ? (
            <iframe
              src={fileUrl}
              title={resume.original_filename || "Complete Resume"}
              className="w-full h-[780px] rounded-[12px] border border-border bg-white"
            />
          ) : (
            <div className="space-y-4">
              {fileError && (
                <p className="text-xs text-text-muted">
                  Original file preview unavailable ({fileError}). Showing extracted complete resume text:
                </p>
              )}
              <div className="rounded-[12px] border border-border bg-surface-2/60 p-5 text-sm whitespace-pre-wrap leading-relaxed font-sans">
                {resume.raw_text ||
                  sections.map((s: any) => `${s.section_name.toUpperCase()}\n${s.text}`).join("\n\n") ||
                  "No resume text available."}
              </div>
            </div>
          )}
        </Card>
      )}

      {(tab === "experience" || tab === "education") && (
        <div className="space-y-3">
          {sections.filter((s: any) => s.section_name === tab).length === 0 ? (
            <Card className="p-6 text-center text-sm text-text-muted">
              No dedicated <span className="capitalize font-medium">{tab}</span> section header was detected in this resume. Use <strong>Open Resume Source</strong> or the <strong>Evidence</strong> tab to inspect all extracted spans.
            </Card>
          ) : (
            sections
              .filter((s: any) => s.section_name === tab)
              .map((s: any) => (
                <Card key={s.id} className="space-y-2">
                  <div className="flex items-center justify-between text-xs text-text-muted">
                    <Badge variant="accent">{s.section_name}</Badge>
                    <span>
                      Pages {s.page_start}–{s.page_end}
                    </span>
                  </div>
                  <p className="text-sm whitespace-pre-wrap leading-relaxed break-words">{s.text}</p>
                </Card>
              ))
          )}
        </div>
      )}

      {tab === "evidence" && (
        <div className="space-y-2.5">
          {evidence.map((ev: any) => (
            <Card key={ev.evidence_id} className="p-3.5 flex items-start justify-between gap-4 text-xs">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <Badge variant="accent">{ev.section}</Badge>
                  <span className="font-mono text-text-muted">
                    p.{ev.page} · offsets {ev.start_offset}..{ev.end_offset} · {ev.extraction_method}
                  </span>
                </div>
                <p className="text-sm text-text">“{ev.text}”</p>
              </div>
              <Button
                size="sm"
                variant="ghost"
                onClick={() =>
                  setViewer({ resumeId: ev.resume_id, page: ev.page, quote: ev.text })
                }
                icon={<Eye className="w-3.5 h-3.5" />}
              >
                View
              </Button>
            </Card>
          ))}
        </div>
      )}

      {viewer && (
        <ResumeSourceViewerModal
          resumeId={viewer.resumeId}
          initialPage={viewer.page}
          highlightText={viewer.quote}
          onClose={() => setViewer(null)}
        />
      )}
    </div>
  );
};
