import React from "react";
import { useQuery } from "@tanstack/react-query";
import { BarChart3, FlaskConical } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, normalizeApiError } from "../services/api";
import { Badge, Card } from "../components/ui/Card";
import { EmptyState, ErrorState, Skeleton } from "../components/ui/Feedback";

export const EvaluationPage: React.FC = () => {
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["evaluation-summary"],
    queryFn: async () => (await api.get("/evaluation/summary")).data,
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;
  if (error)
    return (
      <ErrorState
        message={normalizeApiError(error).message}
        onRetry={() => refetch()}
      />
    );

  if (!data?.has_results || !data?.summary) {
    return (
      <EmptyState
        title="No offline evaluation run recorded yet"
        description="Run scripts/run_eval.py to execute the 4 retrieval ablations (BM25, Dense, Hybrid RRF, Hybrid + Rerank) and populate real metrics."
        icon={<FlaskConical className="w-6 h-6" />}
      />
    );
  }

  const s = data.summary;
  const ablations = s.ablations || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <BarChart3 className="w-6 h-6 text-primary" /> Offline Evaluation Dashboard
          </h1>
          <p className="text-xs font-mono text-text-muted mt-1">
            dataset: {s.dataset_version} · queries: {s.num_queries} · kappa:{" "}
            {s.inter_annotator_kappa} · recorded: {s.timestamp}
          </p>
        </div>
        <Badge variant="accent">Measured Results Only</Badge>
      </div>

      {/* Ablation Chart */}
      <Card className="space-y-4">
        <h2 className="font-display text-base font-semibold">
          Retrieval Ablations (Recall@50, nDCG@10, MRR)
        </h2>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={ablations}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
              <XAxis dataKey="stage" fontSize={12} />
              <YAxis domain={[0, 1]} fontSize={12} />
              <Tooltip />
              <Legend />
              <Bar dataKey="ndcg_10" name="nDCG@10" fill="#4F46E5" radius={[4, 4, 0, 0]} />
              <Bar dataKey="recall_50" name="Recall@50" fill="#0D9488" radius={[4, 4, 0, 0]} />
              <Bar dataKey="mrr" name="MRR" fill="#8B5CF6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      {/* Metrics & CIs Table */}
      <Card className="p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border bg-surface-2/60 text-left text-text-muted">
                <th className="px-4 py-3 font-medium">Stage</th>
                <th className="px-4 py-3 font-medium">nDCG@10 (95% CI)</th>
                <th className="px-4 py-3 font-medium">Recall@50</th>
                <th className="px-4 py-3 font-medium">MRR</th>
                <th className="px-4 py-3 font-medium">p95 Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {ablations.map((a: any) => (
                <tr key={a.stage}>
                  <td className="px-4 py-2.5 font-semibold">{a.stage}</td>
                  <td className="px-4 py-2.5 font-mono">
                    {a.ndcg_10} [{a.ndcg_10_ci?.[0]}, {a.ndcg_10_ci?.[1]}]
                  </td>
                  <td className="px-4 py-2.5 font-mono">{a.recall_50}</td>
                  <td className="px-4 py-2.5 font-mono">{a.mrr}</td>
                  <td className="px-4 py-2.5 font-mono">{a.p95_latency_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <div className="grid md:grid-cols-3 gap-4 text-xs">
        <Card className="space-y-1">
          <h3 className="font-display text-sm font-semibold">Significance Test</h3>
          <p className="text-text-muted">
            Hybrid+Rerank vs BM25 diff:{" "}
            <strong className="font-mono">+{s.significance?.diff}</strong> (p ={" "}
            <strong className="font-mono">{s.significance?.p_value}</strong>)
          </p>
          <p className="text-text-muted">
            Relative nDCG@10 gain: <strong>{s.relative_gain_pct}%</strong>
          </p>
        </Card>

        <Card className="space-y-1">
          <h3 className="font-display text-sm font-semibold">50-Resume Golden Set</h3>
          <p className="text-text-muted">
            Field F1: <strong className="font-mono">{s.parsing_golden_set?.field_f1}</strong>
          </p>
          <p className="text-text-muted">
            Provenance coverage:{" "}
            <strong className="font-mono">{s.parsing_golden_set?.provenance_coverage}</strong>
          </p>
        </Card>

        <Card className="space-y-1">
          <h3 className="font-display text-sm font-semibold">Safety & Cost</h3>
          <p className="text-text-muted">
            Injection suite: <strong>{s.security?.injection_blocked}</strong>
          </p>
          <p className="text-text-muted">
            Cost / 1,000 rankings: <strong>{s.cost_per_1000}</strong>
          </p>
        </Card>
      </div>
    </div>
  );
};
