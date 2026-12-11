import React from "react";
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Layers } from "lucide-react";
import { rankingService } from "../services/rankingService";
import { Badge, Card } from "../components/ui/Card";
import { Skeleton } from "../components/ui/Feedback";

export const RetrievalInspectorPage: React.FC = () => {
  const { runId } = useParams<{ runId: string }>();
  const { data, isLoading } = useQuery({
    queryKey: ["retrieval-inspector", runId],
    queryFn: () => rankingService.getRetrieval(runId!),
    enabled: Boolean(runId),
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;
  const snap = data?.snapshot || {};
  const bm25 = snap.bm25 || [];
  const dense = snap.dense || [];
  const rrf = snap.rrf || [];
  const reranked = snap.reranked || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold flex items-center gap-2">
          <Layers className="w-6 h-6 text-primary" /> Retrieval Pipeline Inspector
        </h1>
        <p className="text-xs font-mono text-text-muted mt-1">
          RRF formula: Σ 1 / (k + rank_r(d)), k = {snap.rrf_k || 60} · rerank latency:{" "}
          {snap.rerank_latency_ms ?? 0}ms · index: {data?.index_version}
        </p>
      </div>

      <div className="grid md:grid-cols-4 gap-4">
        <Card className="space-y-3">
          <h2 className="font-display text-sm font-semibold">1. BM25 (Sparse)</h2>
          <ul className="space-y-1.5 text-xs">
            {bm25.slice(0, 15).map((item: any) => (
              <li key={item.candidate_id} className="flex justify-between font-mono bg-surface-2 px-2 py-1 rounded">
                <span>#{item.rank} {item.candidate_id.slice(0, 8)}</span>
                <span>{item.score?.toFixed(2)}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card className="space-y-3">
          <h2 className="font-display text-sm font-semibold">2. Dense (BGE-M3)</h2>
          <ul className="space-y-1.5 text-xs">
            {dense.slice(0, 15).map((item: any) => (
              <li key={item.candidate_id} className="flex justify-between font-mono bg-surface-2 px-2 py-1 rounded">
                <span>#{item.rank} {item.candidate_id.slice(0, 8)}</span>
                <span>{item.score?.toFixed(3)}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card className="space-y-3">
          <h2 className="font-display text-sm font-semibold">3. RRF Merged</h2>
          <ul className="space-y-1.5 text-xs">
            {rrf.slice(0, 15).map((item: any) => (
              <li key={item.candidate_id} className="flex justify-between font-mono bg-primary/10 px-2 py-1 rounded">
                <span>#{item.rank} {item.candidate_id.slice(0, 8)}</span>
                <span>{item.rrf_score?.toFixed(4)}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card className="space-y-3">
          <h2 className="font-display text-sm font-semibold">4. Cross-Encoder Rerank</h2>
          <ul className="space-y-1.5 text-xs">
            {reranked.slice(0, 15).map((item: any) => (
              <li key={item.candidate_id} className="flex items-center justify-between font-mono bg-accent/10 px-2 py-1 rounded">
                <span>#{item.final_rank} {item.candidate_id.slice(0, 8)}</span>
                <Badge variant="accent">RRF #{item.rrf_rank}</Badge>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
};
