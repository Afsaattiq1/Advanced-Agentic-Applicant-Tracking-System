import React from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { rankingService } from "../services/rankingService";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { EmptyState, Skeleton } from "../components/ui/Feedback";

const STAGES = [
  { key: "recommended", label: "Recommended" },
  { key: "in_review", label: "In Review" },
  { key: "shortlisted", label: "Shortlisted" },
  { key: "decision_pending", label: "Decision Pending" },
];

export const ShortlistPage: React.FC = () => {
  const { id: jobId } = useParams<{ id: string }>();
  const qc = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["shortlist", jobId],
    queryFn: () => rankingService.getShortlist(jobId!),
    enabled: Boolean(jobId),
  });

  const moveMut = useMutation({
    mutationFn: (payload: { candidate_id: string; stage: string }) =>
      rankingService.upsertShortlist(jobId!, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["shortlist", jobId] }),
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;
  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold">Shortlist Management</h1>
        <p className="text-sm text-text-muted">
          Organize recruiter review stages (audited). Consequential decisions must go to the Approval Center.
        </p>
      </div>

      {items.length === 0 ? (
        <EmptyState
          title="Shortlist is empty"
          description="Add candidates from the Ranked Shortlist table to manage their review stage."
        />
      ) : (
        <div className="grid md:grid-cols-4 gap-4">
          {STAGES.map((st) => {
            const colItems = items.filter((i: any) => i.stage === st.key);
            return (
              <Card key={st.key} className="space-y-3 bg-surface-2/40">
                <div className="flex items-center justify-between">
                  <h2 className="font-display text-sm font-semibold">{st.label}</h2>
                  <Badge variant="neutral">{colItems.length}</Badge>
                </div>
                <div className="space-y-2">
                  {colItems.map((c: any) => (
                    <div key={c.id} className="card-surface p-3 space-y-2 text-xs">
                      <Link
                        to={`/candidates/${c.candidate_id}`}
                        className="font-semibold text-sm hover:text-primary block"
                      >
                        {c.candidate_label}
                      </Link>
                      <select
                        value={c.stage}
                        aria-label={`Move ${c.candidate_label} stage`}
                        onChange={(e) =>
                          moveMut.mutate({
                            candidate_id: c.candidate_id,
                            stage: e.target.value,
                          })
                        }
                        className="w-full rounded border border-border bg-surface-2 px-2 py-1 text-xs"
                      >
                        {STAGES.map((opt) => (
                          <option key={opt.key} value={opt.key}>
                            {opt.label}
                          </option>
                        ))}
                      </select>
                      {c.result_id && (
                        <Link to={`/approvals?resultId=${c.result_id}`}>
                          <Button size="sm" variant="secondary" className="w-full mt-1">
                            Request Approval
                          </Button>
                        </Link>
                      )}
                    </div>
                  ))}
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
};
