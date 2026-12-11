import React, { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Bot, CheckCircle2, GitBranch } from "lucide-react";
import { rankingService } from "../services/rankingService";
import { Badge, Card } from "../components/ui/Card";
import { ModelChip } from "../components/ui/ScoreRing";
import { Skeleton } from "../components/ui/Feedback";

const STATE_NODES = [
  "REQUEST_RECEIVED",
  "PLAN_CREATED",
  "JOB_REQUIREMENTS_REVIEWED",
  "INDEX_READY",
  "RETRIEVAL_BM25_AND_DENSE",
  "RRF_MERGED",
  "RERANKING",
  "CRITIC_VALIDATION",
  "VALIDATION_PASSED",
  "EXPLANATION_BUILD",
  "COMPLETED",
];

export const AgentTracePage: React.FC = () => {
  const { runId } = useParams<{ runId: string }>();
  const [agentFilter, setAgentFilter] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["agent-traces", runId],
    queryFn: () => rankingService.getTraces(runId!),
    enabled: Boolean(runId),
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  const traces = data?.traces || [];
  const checkpoints = data?.checkpoints || [];
  const visitedStates = new Set([
    ...checkpoints.map((c: any) => c.state),
    ...traces.map((t: any) => t.state),
  ]);
  if (data?.status === "completed") {
    visitedStates.add("VALIDATION_PASSED");
    visitedStates.add("COMPLETED");
  }
  const filteredTraces = agentFilter
    ? traces.filter((t: any) => t.agent_name === agentFilter)
    : traces;
  const agents = Array.from(new Set(traces.map((t: any) => t.agent_name))) as string[];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <GitBranch className="w-6 h-6 text-primary" /> Agent Run Trace Viewer
          </h1>
          <p className="text-xs font-mono text-text-muted mt-1">
            run:{runId} · terminal state: {data?.current_state} · checkpoints: {checkpoints.length}
          </p>
        </div>
        <Badge variant={data?.status === "completed" ? "success" : "danger"}>
          {data?.status}
        </Badge>
      </div>

      {/* State Machine Graph */}
      <Card className="space-y-3">
        <h2 className="font-display text-sm font-semibold">Explicit State Machine Graph</h2>
        <div className="flex flex-wrap items-center gap-2">
          {STATE_NODES.map((node, idx) => {
            const done = visitedStates.has(node);
            return (
              <React.Fragment key={node}>
                <div
                  className={`rounded-[8px] border px-2.5 py-1.5 font-mono text-[11px] flex items-center gap-1.5 ${
                    done
                      ? "border-accent/40 bg-accent/10 text-accent font-semibold"
                      : "border-border bg-surface-2 text-text-muted"
                  }`}
                >
                  {done && <CheckCircle2 className="w-3 h-3" />}
                  {node}
                </div>
                {idx < STATE_NODES.length - 1 && (
                  <span className="text-text-muted text-xs">→</span>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </Card>

      {/* Trace Timeline */}
      <Card className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-display text-sm font-semibold">Sanitized Agent Event Timeline</h2>
          <select
            value={agentFilter}
            onChange={(e) => setAgentFilter(e.target.value)}
            aria-label="Filter by agent"
            className="rounded border border-border bg-surface-2 px-2.5 py-1 text-xs"
          >
            <option value="">All agents</option>
            {agents.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border text-left text-text-muted">
                <th className="pb-2 font-medium">Agent</th>
                <th className="pb-2 font-medium">State</th>
                <th className="pb-2 font-medium">Tool</th>
                <th className="pb-2 font-medium">Input Summary</th>
                <th className="pb-2 font-medium">Output Summary</th>
                <th className="pb-2 font-medium">Model</th>
                <th className="pb-2 font-medium">Retries</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {filteredTraces.map((t: any) => (
                <tr key={t.id}>
                  <td className="py-2.5 font-medium flex items-center gap-1.5">
                    <Bot className="w-3.5 h-3.5 text-primary" />
                    {t.agent_name}
                  </td>
                  <td className="py-2.5 font-mono">{t.state}</td>
                  <td className="py-2.5 font-mono text-accent">{t.tool_name || "—"}</td>
                  <td className="py-2.5 text-text-muted max-w-[200px] truncate">{t.input_summary}</td>
                  <td className="py-2.5 text-text-muted max-w-[220px] truncate">{t.output_summary}</td>
                  <td className="py-2.5">
                    {t.model_id ? <ModelChip modelId={t.model_id} /> : "—"}
                  </td>
                  <td className="py-2.5 font-mono">{t.retry_count}/2</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
