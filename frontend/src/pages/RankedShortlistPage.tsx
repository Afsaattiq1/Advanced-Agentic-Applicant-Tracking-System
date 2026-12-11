import React, { useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Download,
  GitBranch,
  Layers,
  Play,
  SlidersHorizontal,
  Sparkles,
  XCircle,
} from "lucide-react";
import { rankingService } from "../services/rankingService";
import { normalizeApiError } from "../services/api";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { EmptyState, ErrorState, Skeleton } from "../components/ui/Feedback";
import { ModelChip, ScoreRing } from "../components/ui/ScoreRing";
import { ExplanationDrawer } from "../components/ExplanationDrawer";
import type { RankingResultItem } from "../types/api";

const PIPELINE_STAGES = [
  "REQUEST_RECEIVED",
  "PLAN_CREATED",
  "INDEX_READY",
  "RETRIEVAL_BM25_AND_DENSE",
  "RRF_MERGED",
  "RERANKING",
  "CRITIC_VALIDATION",
  "COMPLETED",
];

export const RankedShortlistPage: React.FC = () => {
  const { id: jobId, runId } = useParams<{ id: string; runId: string }>();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const [selectedItem, setSelectedItem] = useState<RankingResultItem | null>(null);
  const [mustHaveOnly, setMustHaveOnly] = useState(false);
  const [minScore, setMinScore] = useState(0);
  const [stageMode, setStageMode] = useState<"final" | "bm25" | "dense" | "rrf">("final");
  const [topK, setTopK] = useState(50);
  const [shortlistToast, setShortlistToast] = useState<string | null>(null);

  const isNewRun = !runId || runId === "new";

  const startRunMut = useMutation({
    mutationFn: () =>
      rankingService.startRun({
        job_id: jobId!,
        candidate_scope: "all_eligible",
        top_k_retrieval: topK,
      }),
    onSuccess: (res) => {
      navigate(`/jobs/${jobId}/rankings/${res.run_id}`, { replace: true });
    },
  });

  const { data: run, error: runErr } = useQuery({
    queryKey: ["ranking-run", runId],
    queryFn: () => rankingService.getRun(runId!),
    enabled: !isNewRun,
    refetchInterval: (q) => {
      const st = q.state.data?.status;
      return st === "queued" || st === "running" ? 1500 : false;
    },
  });

  const {
    data: resultsPage,
    isLoading: resLoading,
    error: resErr,
    refetch,
  } = useQuery({
    queryKey: ["ranking-results", runId, minScore, mustHaveOnly],
    queryFn: () =>
      rankingService.getResults(runId!, {
        min_score: minScore > 0 ? minScore : undefined,
        must_have_met: mustHaveOnly ? true : undefined,
        page: 1,
        page_size: 50,
      }),
    enabled: !isNewRun && run?.status === "completed",
  });

  const { data: retrievalData } = useQuery({
    queryKey: ["ranking-retrieval", runId],
    queryFn: () => rankingService.getRetrieval(runId!),
    enabled: !isNewRun && run?.status === "completed" && stageMode !== "final",
  });

  const addShortlistMut = useMutation({
    mutationFn: (item: RankingResultItem) =>
      rankingService.upsertShortlist(jobId!, {
        candidate_id: item.candidate_id,
        result_id: item.result_id,
        stage: "shortlisted",
      }),
    onSuccess: (_, item) => {
      setShortlistToast(`Added ${item.candidate_label} to shortlist.`);
      setTimeout(() => setShortlistToast(null), 2500);
    },
  });

  const displayedItems = useMemo(() => {
    const base = resultsPage?.items || [];
    if (stageMode === "final" || !retrievalData?.snapshot) return base;
    const snap = retrievalData.snapshot;
    const list: Array<{ candidate_id: string; rank: number }> = snap[stageMode] || [];
    const rankMap = new Map(list.map((x) => [x.candidate_id, x.rank]));
    return [...base].sort((a, b) => {
      const ra = rankMap.get(a.candidate_id) ?? 9999;
      const rb = rankMap.get(b.candidate_id) ?? 9999;
      return ra - rb;
    });
  }, [resultsPage, stageMode, retrievalData]);

  const exportCsv = () => {
    if (!displayedItems.length) return;
    const headers = [
      "rank",
      "candidate_label",
      "overall_score",
      "skill_match",
      "experience_relevance",
      "education_match",
      "semantic_relevance",
      "must_have_match",
      "must_have_gaps",
      "decision_status",
    ];
    const rows = displayedItems.map((r) => [
      r.rank,
      r.candidate_label,
      r.overall_score,
      r.subscores.skill_match,
      r.subscores.experience_relevance,
      r.subscores.education_match,
      r.subscores.semantic_relevance,
      r.subscores.must_have_match,
      `"${r.must_have_gaps.join("; ")}"`,
      r.decision_status,
    ]);
    const csv = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `shortlist_${runId}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (isNewRun) {
    return (
      <div className="max-w-xl mx-auto space-y-6 py-8">
        <Card className="space-y-5">
          <div className="flex items-center gap-3">
            <div className="p-3 rounded-xl primary-gradient text-white">
              <Bot className="w-6 h-6" />
            </div>
            <div>
              <h1 className="font-display text-xl font-bold">Start Ranking Run</h1>
              <p className="text-xs text-text-muted">
                Executes BM25 + BGE-M3 dense retrieval, RRF fusion, bounded cross-encoder reranking, and Critic validation.
              </p>
            </div>
          </div>

          <div>
            <label htmlFor="top-k" className="block text-xs font-medium mb-1">
              Top-K Retrieval Window (bounded rerank)
            </label>
            <input
              id="top-k"
              type="number"
              min={5}
              max={100}
              value={topK}
              onChange={(e) => setTopK(Number(e.target.value) || 50)}
              className="w-full rounded-[8px] border border-border bg-surface-2 px-3 py-2 text-sm"
            />
          </div>

          {startRunMut.error && (
            <ErrorState message={normalizeApiError(startRunMut.error).message} />
          )}

          <div className="flex items-center justify-end gap-3">
            <Button variant="secondary" onClick={() => navigate(`/jobs/${jobId}/edit`)}>
              Back to Job
            </Button>
            <Button
              loading={startRunMut.isPending}
              onClick={() => startRunMut.mutate()}
              icon={<Play className="w-4 h-4" />}
            >
              Launch Agentic Ranking
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  if (runErr) {
    return <ErrorState message={normalizeApiError(runErr).message} />;
  }

  return (
    <div className="space-y-6">
      {/* Header + Metadata Strip */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="font-display text-2xl font-bold">Ranked Shortlist</h1>
            <Badge variant="primary">Recommendation, not a hiring decision</Badge>
            {run && (
              <Badge
                variant={
                  run.status === "completed"
                    ? "success"
                    : run.status === "failed"
                    ? "danger"
                    : "info"
                }
              >
                {run.status}
              </Badge>
            )}
          </div>
          {run && (
            <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-text-muted">
              <span className="font-mono">run:{run.run_id.slice(0, 10)}</span>
              <span>·</span>
              <span className="font-mono">{run.index_version}</span>
              <span>·</span>
              <span className="font-mono">{run.config_version}</span>
              {(run.model_ids || []).map((m) => (
                <ModelChip key={m} modelId={m} />
              ))}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            size="sm"
            variant="secondary"
            onClick={() => navigate(`/runs/${runId}/retrieval`)}
            icon={<Layers className="w-3.5 h-3.5" />}
          >
            Retrieval Inspector
          </Button>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => navigate(`/runs/${runId}/trace`)}
            icon={<GitBranch className="w-3.5 h-3.5" />}
          >
            Agent Trace
          </Button>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => navigate(`/jobs/${jobId}/shortlist`)}
          >
            Shortlist Board
          </Button>
          <Button
            size="sm"
            variant="secondary"
            onClick={exportCsv}
            icon={<Download className="w-3.5 h-3.5" />}
          >
            Export CSV (No PII)
          </Button>
          <Button
            size="sm"
            onClick={() => startRunMut.mutate()}
            loading={startRunMut.isPending}
            icon={<Play className="w-3.5 h-3.5" />}
          >
            Re-run
          </Button>
        </div>
      </div>

      {shortlistToast && (
        <div className="rounded-[8px] border border-success/30 bg-success/10 px-4 py-2 text-xs text-success font-medium">
          {shortlistToast}
        </div>
      )}

      {/* Live Agent Stepper while queued/running */}
      {run && (run.status === "queued" || run.status === "running") && (
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-primary animate-pulse" />
              <span className="font-display text-sm font-semibold">
                Agent Pipeline Running — State: <code className="font-mono">{run.current_state}</code>
              </span>
            </div>
            <Link to={`/runs/${runId}/trace`} className="text-xs text-primary hover:underline">
              Watch live trace →
            </Link>
          </div>
          <div className="grid grid-cols-4 sm:grid-cols-8 gap-2">
            {PIPELINE_STAGES.map((st) => {
              const active = run.current_state === st;
              return (
                <div key={st} className="space-y-1">
                  <div
                    className={`h-1.5 rounded-full ${
                      active ? "primary-gradient animate-pulse" : "bg-surface-2"
                    }`}
                  />
                  <p className="text-[10px] font-mono text-text-muted truncate">{st}</p>
                </div>
              );
            })}
          </div>
        </Card>
      )}

      {run?.status === "failed" && (
        <ErrorState
          title="Ranking Run Failed"
          message={run.error_message || "The workflow reached a terminal failure state."}
          requestId={run.run_id}
        />
      )}

      {/* Filters & Stage Comparison Toggle */}
      {run?.status === "completed" && (
        <Card className="p-4 flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-4 text-xs">
            <div className="flex items-center gap-2">
              <SlidersHorizontal className="w-3.5 h-3.5 text-text-muted" />
              <label className="flex items-center gap-1.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={mustHaveOnly}
                  onChange={(e) => setMustHaveOnly(e.target.checked)}
                />
                Must-have met only
              </label>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-text-muted">Min score:</span>
              <input
                type="number"
                min={0}
                max={100}
                value={minScore}
                onChange={(e) => setMinScore(Number(e.target.value) || 0)}
                className="w-16 rounded border border-border bg-surface-2 px-2 py-1 text-xs"
              />
            </div>
          </div>

          <div className="flex items-center gap-1 rounded-[8px] bg-surface-2 p-1 text-xs">
            {(
              [
                ["final", "Hybrid + Rerank"],
                ["rrf", "Hybrid (RRF)"],
                ["dense", "Dense"],
                ["bm25", "BM25"],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setStageMode(key)}
                className={`px-2.5 py-1 rounded transition-colors ${
                  stageMode === key
                    ? "bg-surface shadow-sm font-semibold text-primary"
                    : "text-text-muted hover:text-text"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </Card>
      )}

      {/* Results Table */}
      {run?.status === "completed" && (
        resLoading ? (
          <Skeleton className="h-64 w-full" />
        ) : resErr ? (
          <ErrorState message={normalizeApiError(resErr).message} onRetry={() => refetch()} />
        ) : displayedItems.length === 0 ? (
          <EmptyState
            title="No candidates match current filters"
            description="Adjust minimum score or must-have filter to inspect all ranked candidates."
          />
        ) : (
          <Card className="p-0 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border bg-surface-2/60 text-left text-xs text-text-muted">
                    <th className="px-4 py-3 font-medium">Rank</th>
                    <th className="px-4 py-3 font-medium">Candidate</th>
                    <th className="px-4 py-3 font-medium">Score</th>
                    <th className="px-4 py-3 font-medium">Skill / Exp</th>
                    <th className="px-4 py-3 font-medium">Must-Haves</th>
                    <th className="px-4 py-3 font-medium">Matched Skills</th>
                    <th className="px-4 py-3 font-medium">Status</th>
                    <th className="px-4 py-3 font-medium text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {displayedItems.map((item) => (
                    <motion.tr
                      layout
                      key={item.candidate_id}
                      className="hover:bg-surface-2/40 transition-colors"
                    >
                      <td className="px-4 py-3 font-mono font-bold text-text">
                        #{item.rank}
                      </td>
                      <td className="px-4 py-3">
                        <Link
                          to={`/candidates/${item.candidate_id}`}
                          className="font-medium hover:text-primary"
                        >
                          {item.candidate_label}
                        </Link>
                        {item.warnings.length > 0 && (
                          <div className="mt-0.5 flex items-center gap-1 text-[11px] text-warning">
                            <AlertTriangle className="w-3 h-3" />
                            <span>{item.warnings[0]}</span>
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2.5">
                          <ScoreRing score={item.overall_score} size={42} strokeWidth={4} />
                          <span className="font-mono text-xs font-semibold">
                            {item.overall_score.toFixed(1)}
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs tabular-nums text-text-muted">
                        <div>Skill: {item.subscores.skill_match?.toFixed(0) ?? 0}%</div>
                        <div>Exp: {item.subscores.experience_relevance?.toFixed(0) ?? 0}%</div>
                      </td>
                      <td className="px-4 py-3">
                        {item.must_have_gaps.length === 0 ? (
                          <Badge variant="accent" icon={<CheckCircle2 className="w-3 h-3" />}>
                            All evidenced
                          </Badge>
                        ) : (
                          <Badge variant="danger" icon={<XCircle className="w-3 h-3" />}>
                            {item.must_have_gaps.length} gap{item.must_have_gaps.length > 1 ? "s" : ""}
                          </Badge>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1 max-w-[220px]">
                          {item.matched_skills.slice(0, 4).map((s) => (
                            <Badge key={s} variant="accent">
                              {s}
                            </Badge>
                          ))}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <Badge
                          variant={
                            item.decision_status === "approved"
                              ? "success"
                              : item.decision_status === "declined"
                              ? "danger"
                              : "neutral"
                          }
                        >
                          {item.decision_status}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-right space-x-2 whitespace-nowrap">
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => addShortlistMut.mutate(item)}
                        >
                          Shortlist
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => setSelectedItem(item)}
                        >
                          Explanation
                        </Button>
                      </td>
                    </motion.tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )
      )}

      <ExplanationDrawer
        item={selectedItem}
        jobId={jobId}
        onClose={() => setSelectedItem(null)}
        onAddToShortlist={(item) => addShortlistMut.mutate(item)}
      />
    </div>
  );
};
