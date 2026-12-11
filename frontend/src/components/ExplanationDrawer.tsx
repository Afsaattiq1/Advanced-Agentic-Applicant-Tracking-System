import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  Quote,
  ShieldAlert,
  ShieldCheck,
  X,
  XCircle,
} from "lucide-react";
import type { RankingResultItem } from "../types/api";
import { Badge } from "./ui/Card";
import { Button } from "./ui/Button";
import { ModelChip, ScoreRing } from "./ui/ScoreRing";
import { ResumeSourceViewerModal } from "../pages/ResumeSourceViewerModal";

const CRITERIA_LABELS: Record<string, string> = {
  skill_match: "Skill Match",
  experience_relevance: "Experience",
  education_match: "Education",
  semantic_relevance: "Semantic",
  must_have_match: "Must-Have",
};

const SEGMENT_COLORS: Record<string, string> = {
  skill_match: "bg-primary",
  experience_relevance: "bg-accent",
  education_match: "bg-info",
  semantic_relevance: "bg-purple-500",
  must_have_match: "bg-success",
};

export const ExplanationDrawer: React.FC<{
  item: RankingResultItem | null;
  jobId?: string;
  onClose: () => void;
  onAddToShortlist?: (item: RankingResultItem) => void;
}> = ({ item, jobId, onClose, onAddToShortlist }) => {
  const navigate = useNavigate();
  const [sourceModal, setSourceModal] = useState<{
    resumeId: string;
    page: number;
    quote: string;
  } | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const expl = (item?.explanation || {}) as {
    claims?: Array<{
      criterion: string;
      importance: string;
      status: string;
      evidence_id?: string | null;
      quote?: string | null;
      page?: number | null;
      section?: string | null;
      confidence?: number | null;
    }>;
  };

  return (
    <AnimatePresence>
      {item && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40 bg-black/40 backdrop-blur-sm"
          />
          <motion.aside
            role="dialog"
            aria-modal="true"
            aria-label="Candidate Score Explanation"
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", damping: 28, stiffness: 280 }}
            className="fixed right-0 top-0 bottom-0 z-50 w-full max-w-2xl bg-surface border-l border-border shadow-2xl flex flex-col"
          >
            {/* Header */}
            <div className="px-6 py-4 border-b border-border flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <ScoreRing score={item.overall_score} size={52} />
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="font-display text-lg font-bold">
                      Rank #{item.rank} · {item.candidate_label}
                    </h2>
                    <Badge variant="primary">Recommendation only</Badge>
                  </div>
                  <p className="font-mono text-[11px] text-text-muted mt-0.5">
                    run {item.ranking_run_id.slice(0, 10)} · {item.score_version} · {item.index_version}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={onClose}
                aria-label="Close explanation drawer"
                className="p-2 rounded-[8px] text-text-muted hover:text-text hover:bg-surface-2"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Body */}
            <div className="flex-1 overflow-y-auto p-6 space-y-6">
              {/* Warnings / Critic flags */}
              {item.warnings.length > 0 && (
                <div className="rounded-[12px] border border-warning/35 bg-warning/10 p-3.5 text-xs space-y-1">
                  <div className="flex items-center gap-2 font-semibold text-warning">
                    <ShieldAlert className="w-4 h-4" />
                    <span>Critic & Extraction Warnings</span>
                  </div>
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {item.warnings.map((w) => (
                      <span key={w} className="font-mono bg-surface px-2 py-0.5 rounded border border-warning/25">
                        {w}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Score Breakdown */}
              <div className="space-y-3">
                <h3 className="font-display text-sm font-semibold">
                  Decomposed Score Breakdown
                </h3>
                {/* Stacked contribution bar */}
                <div className="h-3 w-full rounded-full bg-surface-2 overflow-hidden flex">
                  {Object.entries(item.subscores).map(([k, val]) => {
                    const w = (item.weights as Record<string, number>)[k] || 0;
                    const contrib = val * w;
                    return (
                      <div
                        key={k}
                        style={{ width: `${contrib}%` }}
                        title={`${CRITERIA_LABELS[k] || k}: ${contrib.toFixed(1)} pts`}
                        className={`${SEGMENT_COLORS[k] || "bg-primary"} h-full`}
                      />
                    );
                  })}
                </div>
                <p className="font-mono text-[11px] text-text-muted">
                  Formula: S ={" "}
                  {Object.entries(item.weights)
                    .map(([k, w]) => `${w}·${CRITERIA_LABELS[k] || k}`)
                    .join(" + ")}{" "}
                  = <strong>{item.overall_score}</strong>
                </p>

                <div className="rounded-[10px] border border-border overflow-hidden">
                  <table className="w-full text-xs">
                    <thead className="bg-surface-2 text-text-muted">
                      <tr>
                        <th className="px-3 py-2 text-left font-medium">Criterion</th>
                        <th className="px-3 py-2 text-right font-medium">Score</th>
                        <th className="px-3 py-2 text-right font-medium">Weight</th>
                        <th className="px-3 py-2 text-right font-medium">Contribution</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {Object.entries(item.subscores).map(([k, val]) => {
                        const w = (item.weights as Record<string, number>)[k] || 0;
                        return (
                          <tr key={k}>
                            <td className="px-3 py-2 font-medium">{CRITERIA_LABELS[k] || k}</td>
                            <td className="px-3 py-2 text-right tabular-nums">{val.toFixed(1)}</td>
                            <td className="px-3 py-2 text-right font-mono">{(w * 100).toFixed(0)}%</td>
                            <td className="px-3 py-2 text-right font-mono font-semibold">
                              +{(val * w).toFixed(2)}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Must-have gaps */}
              {item.must_have_gaps.length > 0 && (
                <div className="space-y-2">
                  <h3 className="font-display text-sm font-semibold text-danger flex items-center gap-1.5">
                    <XCircle className="w-4 h-4" /> Must-Have Gaps (Not Evidenced)
                  </h3>
                  <p className="text-xs text-text-muted">
                    “Evidence not found” indicates the criterion was not detected in parsed spans, not necessarily confirmed absent.
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {item.must_have_gaps.map((g) => (
                      <Badge key={g} variant="danger" icon={<AlertTriangle className="w-3 h-3" />}>
                        {g}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}

              {/* Criterion Evidence Cards */}
              <div className="space-y-2.5">
                <h3 className="font-display text-sm font-semibold">
                  Evidence-Linked Criteria
                </h3>
                {(expl.claims || []).map((c, idx) => (
                  <div
                    key={`${c.criterion}-${idx}`}
                    className={`rounded-[10px] border p-3.5 text-xs space-y-2 ${
                      c.status === "evidenced"
                        ? "border-accent/30 bg-accent/5"
                        : "border-border bg-surface-2/40"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        {c.status === "evidenced" ? (
                          <CheckCircle2 className="w-4 h-4 text-accent shrink-0" />
                        ) : (
                          <XCircle className="w-4 h-4 text-text-muted shrink-0" />
                        )}
                        <span className="font-semibold text-sm">{c.criterion}</span>
                        <Badge variant={c.importance === "must_have" ? "danger" : "neutral"}>
                          {c.importance}
                        </Badge>
                      </div>
                      {c.confidence != null && (
                        <span className="font-mono text-[11px] text-accent">
                          {Math.round(c.confidence * 100)}% conf
                        </span>
                      )}
                    </div>

                    {c.quote ? (
                      <div className="flex items-start justify-between gap-3 pl-6">
                        <p className="text-text flex items-start gap-1.5 italic">
                          <Quote className="w-3.5 h-3.5 text-accent shrink-0 mt-0.5" />
                          <span>“{c.quote}”</span>
                        </p>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => navigate(`/candidates/${item.candidate_id}`)}
                          icon={<Eye className="w-3.5 h-3.5" />}
                        >
                          p.{c.page} ({c.section})
                        </Button>
                      </div>
                    ) : (
                      <p className="pl-6 text-text-muted">
                        Not evidenced in extracted resume spans.
                      </p>
                    )}
                  </div>
                ))}
              </div>

              {/* Models Used */}
              <div className="space-y-2">
                <h3 className="font-display text-xs font-semibold uppercase tracking-wider text-text-muted">
                  Models Used in This Item
                </h3>
                <div className="flex flex-wrap gap-2">
                  {item.model_ids.map((m) => (
                    <ModelChip key={m} modelId={m} />
                  ))}
                </div>
              </div>
            </div>

            {/* Footer Actions */}
            <div className="px-6 py-4 border-t border-border bg-surface-2/50 flex flex-wrap items-center justify-between gap-3">
              <Button
                variant="secondary"
                size="sm"
                onClick={() => navigate(`/candidates/${item.candidate_id}`)}
              >
                Open Full Profile
              </Button>
              <div className="flex items-center gap-2">
                {onAddToShortlist && (
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => onAddToShortlist(item)}
                  >
                    Add to Shortlist
                  </Button>
                )}
                <Button
                  size="sm"
                  icon={<ShieldCheck className="w-4 h-4" />}
                  onClick={() =>
                    navigate(`/approvals?resultId=${item.result_id}`)
                  }
                >
                  Send to Approval Center
                </Button>
              </div>
            </div>
          </motion.aside>

          {sourceModal && (
            <ResumeSourceViewerModal
              resumeId={sourceModal.resumeId}
              initialPage={sourceModal.page}
              highlightText={sourceModal.quote}
              onClose={() => setSourceModal(null)}
            />
          )}
        </>
      )}
    </AnimatePresence>
  );
};
