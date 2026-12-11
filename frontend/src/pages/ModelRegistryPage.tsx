import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Boxes, FileText, X } from "lucide-react";
import { api, normalizeApiError } from "../services/api";
import type { ModelRegistryItem } from "../types/api";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { ErrorState, Skeleton } from "../components/ui/Feedback";

export const ModelRegistryPage: React.FC = () => {
  const [selected, setSelected] = useState<ModelRegistryItem | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setSelected(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["models"],
    queryFn: async () =>
      (await api.get<{ models: ModelRegistryItem[] }>("/models")).data,
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;
  if (error)
    return (
      <ErrorState
        message={normalizeApiError(error).message}
        onRetry={() => refetch()}
      />
    );

  const models = data?.models || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold flex items-center gap-2">
          <Boxes className="w-6 h-6 text-primary" /> Model Registry & Cards
        </h1>
        <p className="text-sm text-text-muted">
          Every model touching a run (OCR, NER, embedding, reranking, rubric judge, explanation) is registered and versioned here.
        </p>
      </div>

      <Card className="p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border bg-surface-2/60 text-left text-text-muted">
                <th className="px-4 py-3 font-medium">Model ID</th>
                <th className="px-4 py-3 font-medium">Task</th>
                <th className="px-4 py-3 font-medium">Version</th>
                <th className="px-4 py-3 font-medium">Licence</th>
                <th className="px-4 py-3 font-medium">p95 Latency</th>
                <th className="px-4 py-3 font-medium">Dims</th>
                <th className="px-4 py-3 font-medium">Owner</th>
                <th className="px-4 py-3 font-medium text-right">Card</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {models.map((m) => (
                <tr key={m.id} className="hover:bg-surface-2/40">
                  <td className="px-4 py-3 font-mono font-semibold text-primary">
                    {m.id}
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant="accent">{m.task}</Badge>
                  </td>
                  <td className="px-4 py-3 font-mono">{m.version}</td>
                  <td className="px-4 py-3">{m.licence}</td>
                  <td className="px-4 py-3 font-mono">{m.p95_latency_ms} ms</td>
                  <td className="px-4 py-3 font-mono">{m.dimensions ?? "—"}</td>
                  <td className="px-4 py-3 text-text-muted">{m.owner}</td>
                  <td className="px-4 py-3 text-right">
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => setSelected(m)}
                      icon={<FileText className="w-3.5 h-3.5" />}
                    >
                      Model Card
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {selected && (
        <div
          role="dialog"
          aria-modal="true"
          onClick={() => setSelected(null)}
          className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 backdrop-blur-sm p-4"
        >
          <Card
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-2xl max-h-[85vh] overflow-y-auto space-y-4"
          >
            <div className="flex items-start justify-between border-b border-border pb-3">
              <div>
                <h2 className="font-display text-lg font-bold font-mono">{selected.id}</h2>
                <p className="text-xs text-text-muted">
                  {selected.model_key} · {selected.version} · {selected.licence}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSelected(null)}
                aria-label="Close model card"
                className="p-1.5 rounded hover:bg-surface-2"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {selected.card ? (
              <div className="space-y-3 text-xs leading-relaxed">
                <div>
                  <h3 className="font-semibold text-text">Intended Use</h3>
                  <p className="text-text-muted">{selected.card.intended_use}</p>
                </div>
                <div>
                  <h3 className="font-semibold text-danger">Prohibited / Unsupported Use</h3>
                  <p className="text-text-muted">{selected.card.prohibited_use}</p>
                </div>
                <div>
                  <h3 className="font-semibold text-text">Training Summary</h3>
                  <p className="text-text-muted">{selected.card.training_summary}</p>
                </div>
                <div>
                  <h3 className="font-semibold text-text">Evaluation</h3>
                  <p className="text-text-muted">{selected.card.evaluation}</p>
                </div>
                <div>
                  <h3 className="font-semibold text-warning">Known Limits</h3>
                  <p className="text-text-muted">{selected.card.limitations}</p>
                </div>
                <div className="grid grid-cols-2 gap-3 pt-2 border-t border-border">
                  <div>
                    <span className="font-semibold">Cost:</span> {selected.cost}
                  </div>
                  <div>
                    <span className="font-semibold">Fallback:</span>{" "}
                    <code className="font-mono">{selected.fallback || "None"}</code>
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-xs text-text-muted">No model card details recorded.</p>
            )}
          </Card>
        </div>
      )}
    </div>
  );
};
