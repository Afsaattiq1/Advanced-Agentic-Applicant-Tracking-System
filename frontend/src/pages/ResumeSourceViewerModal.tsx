import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, ScanText, X } from "lucide-react";
import { resumeService } from "../services/resumeService";
import { Badge } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Skeleton } from "../components/ui/Feedback";

export const ResumeSourceViewerModal: React.FC<{
  resumeId: string;
  initialPage?: number;
  highlightText?: string;
  onClose: () => void;
}> = ({ resumeId, initialPage = 1, highlightText, onClose }) => {
  const [page, setPage] = useState(initialPage);
  const [showOverlay, setShowOverlay] = useState(true);
  const [activeQuote, setActiveQuote] = useState<string | undefined>(highlightText);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const { data, isLoading } = useQuery({
    queryKey: ["resume-page", resumeId, page],
    queryFn: () => resumeService.getPage(resumeId, page),
  });

  const totalPages = data?.page_count || 1;

  const renderHighlighted = (text: string) => {
    if (!activeQuote) return text;
    const idx = text.toLowerCase().indexOf(activeQuote.toLowerCase());
    if (idx === -1) return text;
    return (
      <>
        {text.slice(0, idx)}
        <mark className="bg-accent/30 text-text px-1 rounded font-semibold">
          {text.slice(idx, idx + activeQuote.length)}
        </mark>
        {text.slice(idx + activeQuote.length)}
      </>
    );
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Resume Source Viewer"
      onClick={onClose}
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 backdrop-blur-sm p-4"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="card-surface w-full max-w-4xl max-h-[88vh] flex flex-col overflow-hidden"
      >
        <div className="px-5 py-3.5 border-b border-border flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <h2 className="font-display text-base font-semibold">Resume Source Viewer</h2>
            {data?.ocr_used && (
              <Badge variant="warning" icon={<ScanText className="w-3 h-3" />}>
                OCR Derived ({Math.round((data.parse_confidence || 0) * 100)}%)
              </Badge>
            )}
          </div>
          <div className="flex items-center gap-2">
            <label className="flex items-center gap-1.5 text-xs text-text-muted cursor-pointer">
              <input
                type="checkbox"
                checked={showOverlay}
                onChange={(e) => setShowOverlay(e.target.checked)}
              />
              Evidence spans
            </label>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close source viewer"
              className="p-1.5 rounded-md text-text-muted hover:text-text hover:bg-surface-2"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-5 grid md:grid-cols-3 gap-5">
          <div className="md:col-span-2 rounded-[8px] border border-border bg-surface-2/40 p-4 font-mono text-xs whitespace-pre-wrap leading-relaxed">
            {isLoading ? (
              <Skeleton className="h-64 w-full" />
            ) : (
              renderHighlighted(data?.text || "No text extracted for this page.")
            )}
          </div>

          {showOverlay && (
            <div className="space-y-2.5">
              <h3 className="font-display text-xs font-semibold uppercase tracking-wider text-text-muted">
                Stored Spans (Page {page})
              </h3>
              {(data?.spans || []).length === 0 ? (
                <p className="text-xs text-text-muted">No spans recorded on this page.</p>
              ) : (
                <div className="space-y-2 max-h-[55vh] overflow-y-auto">
                  {data?.spans.map((sp) => (
                    <button
                      type="button"
                      key={sp.id}
                      onClick={() => setActiveQuote(sp.text)}
                      className={`w-full text-left rounded-[8px] border p-2.5 text-xs space-y-1 transition-colors ${
                        activeQuote === sp.text
                          ? "border-primary bg-primary/10"
                          : "border-accent/25 bg-accent/5 hover:border-accent/60"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <Badge variant="accent">{sp.section}</Badge>
                        <span className="font-mono text-[11px] text-text-muted">
                          {Math.round(sp.confidence * 100)}% · {sp.extraction_method}
                        </span>
                      </div>
                      <p className="text-text">{sp.text}</p>
                      <p className="font-mono text-[10px] text-text-muted">
                        offsets {sp.start_offset}..{sp.end_offset}
                      </p>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="px-5 py-3 border-t border-border flex items-center justify-between text-xs">
          <span className="text-text-muted">
            Page {page} of {totalPages}
          </span>
          <div className="flex items-center gap-2">
            {totalPages > 1 && (
              <>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  icon={<ChevronLeft className="w-3.5 h-3.5" />}
                >
                  Prev
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                  icon={<ChevronRight className="w-3.5 h-3.5" />}
                >
                  Next
                </Button>
              </>
            )}
            <Button size="sm" variant="ghost" onClick={onClose}>
              Close
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};
