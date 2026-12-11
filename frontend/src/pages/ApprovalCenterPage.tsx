import React, { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  HelpCircle,
  Lock,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { api, newIdempotencyKey, normalizeApiError } from "../services/api";
import { useAppStore } from "../store/useAppStore";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { EmptyState, ErrorState, Skeleton } from "../components/ui/Feedback";

export const ApprovalCenterPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const focusResultId = searchParams.get("resultId");
  const user = useAppStore((s) => s.user);
  const qc = useQueryClient();

  const [tab, setTab] = useState<"queue" | "history">("queue");
  const [modalState, setModalState] = useState<{
    item: any;
    decision: "approved" | "declined" | "needs_review";
  } | null>(null);
  const [reason, setReason] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["approvals"],
    queryFn: async () => (await api.get("/approvals")).data,
  });

  const submitMut = useMutation({
    mutationFn: async () => {
      if (!modalState) return;
      const { data: res } = await api.post(
        "/approvals",
        {
          ranking_result_id: modalState.item.result_id,
          decision: modalState.decision,
          action_type:
            modalState.decision === "declined"
              ? "reject"
              : modalState.decision === "approved"
              ? "offer"
              : "shortlist_review",
          reason,
          confirm_password: confirmPassword || undefined,
        },
        { headers: { "Idempotency-Key": newIdempotencyKey() } }
      );
      return res;
    },
    onSuccess: () => {
      setModalState(null);
      setReason("");
      setConfirmPassword("");
      setErrMsg(null);
      qc.invalidateQueries({ queryKey: ["approvals"] });
    },
    onError: (err) => {
      setErrMsg(normalizeApiError(err).message);
    },
  });

  const canApprove = Boolean(data?.can_approve);
  const pending = data?.pending || [];
  const history = data?.history || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <ShieldCheck className="w-6 h-6 text-primary" /> Approval Center
          </h1>
          <p className="text-sm text-text-muted">
            Agents cannot make or finalise consequential hiring decisions. Only authenticated approvers can record Approve, Decline, or Needs Review.
          </p>
        </div>
        {!canApprove && (
          <Badge variant="warning" icon={<Lock className="w-3 h-3" />}>
            Read-only ({user?.role})
          </Badge>
        )}
      </div>

      <div className="flex gap-2 border-b border-border pb-2 text-sm">
        <button
          type="button"
          onClick={() => setTab("queue")}
          className={`px-3 py-1.5 rounded-[8px] font-medium ${
            tab === "queue" ? "bg-primary/10 text-primary" : "text-text-muted"
          }`}
        >
          Pending Queue ({pending.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("history")}
          className={`px-3 py-1.5 rounded-[8px] font-medium ${
            tab === "history" ? "bg-primary/10 text-primary" : "text-text-muted"
          }`}
        >
          Decision History ({history.length})
        </button>
      </div>

      {isLoading ? (
        <Skeleton className="h-48 w-full" />
      ) : error ? (
        <ErrorState message={normalizeApiError(error).message} onRetry={() => refetch()} />
      ) : tab === "queue" ? (
        pending.length === 0 ? (
          <EmptyState
            title="No pending decisions"
            description="All ranked candidates have been reviewed or no ranking runs have been queued for approval."
          />
        ) : (
          <div className="space-y-4">
            {pending.map((item: any) => (
              <Card
                key={item.result_id}
                className={`space-y-3 ${
                  focusResultId === item.result_id ? "ring-2 ring-primary" : ""
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-display font-bold text-base">
                        #{item.rank} {item.candidate_label}
                      </span>
                      <Badge variant="primary">{item.job_title}</Badge>
                      <Badge variant="neutral">Score {item.overall_score}</Badge>
                    </div>
                    <p className="font-mono text-[11px] text-text-muted mt-0.5">
                      Models: {(item.model_ids || []).join(", ")}
                    </p>
                  </div>

                  {canApprove && (
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        size="sm"
                        variant="accent"
                        onClick={() => setModalState({ item, decision: "approved" })}
                        icon={<CheckCircle2 className="w-3.5 h-3.5" />}
                      >
                        Approve
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => setModalState({ item, decision: "needs_review" })}
                        icon={<HelpCircle className="w-3.5 h-3.5" />}
                      >
                        Needs Review
                      </Button>
                      <Button
                        size="sm"
                        variant="danger"
                        onClick={() => setModalState({ item, decision: "declined" })}
                        icon={<XCircle className="w-3.5 h-3.5" />}
                      >
                        Decline
                      </Button>
                    </div>
                  )}
                </div>

                {/* Evidence summary shown BEFORE action */}
                <div className="rounded-[8px] bg-surface-2/60 p-3 text-xs space-y-1.5 overflow-hidden break-words">
                  <p className="font-semibold text-text-muted">Evidence Summary:</p>
                  {(item.claims || [])
                    .filter((c: any) => c.status === "evidenced")
                    .slice(0, 3)
                    .map((c: any, idx: number) => (
                      <p key={idx} className="text-text break-all sm:break-words">
                        • <strong>{c.criterion}</strong> (p.{c.page}): “{c.quote}”
                      </p>
                    ))}
                  {item.must_have_gaps?.length > 0 && (
                    <p className="text-danger">
                      • <strong>Must-have gaps:</strong> {item.must_have_gaps.join("; ")}
                    </p>
                  )}
                </div>
              </Card>
            ))}
          </div>
        )
      ) : (
        <Card className="p-0 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border bg-surface-2/60 text-left text-text-muted">
                  <th className="px-4 py-3 font-medium">Actor</th>
                  <th className="px-4 py-3 font-medium">Role</th>
                  <th className="px-4 py-3 font-medium">Decision</th>
                  <th className="px-4 py-3 font-medium">Reason</th>
                  <th className="px-4 py-3 font-medium">Supersedes</th>
                  <th className="px-4 py-3 font-medium">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {history.map((h: any) => (
                  <tr key={h.approval_id}>
                    <td className="px-4 py-2.5 font-medium">{h.actor_name}</td>
                    <td className="px-4 py-2.5 capitalize">{h.role_at_time}</td>
                    <td className="px-4 py-2.5">
                      <Badge
                        variant={
                          h.decision === "approved"
                            ? "success"
                            : h.decision === "declined"
                            ? "danger"
                            : "warning"
                        }
                      >
                        {h.decision}
                      </Badge>
                    </td>
                    <td className="px-4 py-2.5 max-w-xs truncate">{h.reason}</td>
                    <td className="px-4 py-2.5 font-mono text-text-muted">
                      {h.supersedes_id ? h.supersedes_id.slice(0, 8) : "—"}
                    </td>
                    <td className="px-4 py-2.5 text-text-muted">
                      {new Date(h.timestamp).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Confirmation Modal */}
      {modalState && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4"
        >
          <Card className="w-full max-w-md space-y-4">
            <h2 className="font-display text-lg font-bold capitalize">
              Confirm {modalState.decision.replace("_", " ")}
            </h2>
            <p className="text-xs text-text-muted">
              You are recording this decision as <strong>{user?.name}</strong> (
              <span className="capitalize">{user?.role}</span>) for{" "}
              <strong>{modalState.item.candidate_label}</strong>.
            </p>

            {errMsg && (
              <div className="rounded bg-danger/10 border border-danger/30 p-2.5 text-xs text-danger">
                {errMsg}
              </div>
            )}

            <div>
              <label htmlFor="approval-reason" className="block text-xs font-medium mb-1">
                Reason (required, audited)
              </label>
              <textarea
                id="approval-reason"
                rows={3}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="State evidence-based rationale..."
                className="w-full rounded-[8px] border border-border bg-surface-2 p-2.5 text-sm"
              />
            </div>

            {modalState.decision === "declined" && (
              <div>
                <label htmlFor="reauth-pw" className="block text-xs font-medium mb-1">
                  Confirm Password (required for adverse decision)
                </label>
                <input
                  id="reauth-pw"
                  type="password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className="w-full rounded-[8px] border border-border bg-surface-2 px-3 py-2 text-sm"
                />
              </div>
            )}

            <div className="flex justify-end gap-2">
              <Button
                variant="secondary"
                onClick={() => {
                  setModalState(null);
                  setErrMsg(null);
                }}
              >
                Cancel
              </Button>
              <Button
                variant={modalState.decision === "declined" ? "danger" : "primary"}
                loading={submitMut.isPending}
                disabled={reason.trim().length < 5}
                onClick={() => submitMut.mutate()}
              >
                Confirm Decision
              </Button>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
};
