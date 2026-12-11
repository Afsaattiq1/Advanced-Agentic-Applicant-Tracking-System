import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ScrollText, Settings, Trash2, Users } from "lucide-react";
import { api, normalizeApiError } from "../services/api";
import { useAppStore } from "../store/useAppStore";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { ErrorState, Skeleton } from "../components/ui/Feedback";

export const AdminSettingsPage: React.FC = () => {
  const user = useAppStore((s) => s.user);
  const qc = useQueryClient();
  const [tab, setTab] = useState<"audit" | "retention" | "deletions" | "users">("audit");
  const [candToDelete, setCandToDelete] = useState("");
  const [retentionDays, setRetentionDays] = useState(180);

  const { data: auditData, isLoading: auditLoading } = useQuery({
    queryKey: ["audit-logs"],
    queryFn: async () => (await api.get("/audit-logs")).data,
    enabled: tab === "audit",
  });

  const { data: delData } = useQuery({
    queryKey: ["deletion-requests"],
    queryFn: async () => (await api.get("/deletion-requests")).data,
    enabled: tab === "deletions",
  });

  const { data: retData } = useQuery({
    queryKey: ["retention"],
    queryFn: async () => (await api.get("/admin/retention")).data,
    enabled: tab === "retention",
  });

  const { data: usersData } = useQuery({
    queryKey: ["admin-users"],
    queryFn: async () => (await api.get("/admin/users")).data,
    enabled: tab === "users" && user?.role === "admin",
  });

  const delMut = useMutation({
    mutationFn: (candidateId: string) =>
      api.post("/deletion-requests", { candidate_id: candidateId }),
    onSuccess: () => {
      setCandToDelete("");
      qc.invalidateQueries({ queryKey: ["deletion-requests"] });
    },
  });

  const retMut = useMutation({
    mutationFn: (days: number) =>
      api.put("/admin/retention", { retention_days: days, auto_erase_on_expiry: true }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["retention"] }),
  });

  const roleMut = useMutation({
    mutationFn: ({ id, role }: { id: string; role: string }) =>
      api.patch(`/admin/users/${id}/role`, { role }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin-users"] }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold">Audit, Privacy & Settings</h1>
        <p className="text-sm text-text-muted">
          Append-only audit trail, data retention policy, end-to-end erasure requests, and RBAC management.
        </p>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-border pb-2 text-sm">
        <button
          type="button"
          onClick={() => setTab("audit")}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-[8px] font-medium ${
            tab === "audit" ? "bg-primary/10 text-primary" : "text-text-muted"
          }`}
        >
          <ScrollText className="w-4 h-4" /> Audit Logs
        </button>
        <button
          type="button"
          onClick={() => setTab("deletions")}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-[8px] font-medium ${
            tab === "deletions" ? "bg-primary/10 text-primary" : "text-text-muted"
          }`}
        >
          <Trash2 className="w-4 h-4" /> Deletion Requests
        </button>
        <button
          type="button"
          onClick={() => setTab("retention")}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-[8px] font-medium ${
            tab === "retention" ? "bg-primary/10 text-primary" : "text-text-muted"
          }`}
        >
          <Settings className="w-4 h-4" /> Retention
        </button>
        {user?.role === "admin" && (
          <button
            type="button"
            onClick={() => setTab("users")}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-[8px] font-medium ${
              tab === "users" ? "bg-primary/10 text-primary" : "text-text-muted"
            }`}
          >
            <Users className="w-4 h-4" /> Users & Roles
          </button>
        )}
      </div>

      {tab === "audit" && (
        auditLoading ? (
          <Skeleton className="h-48 w-full" />
        ) : (
          <Card className="p-0 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border bg-surface-2/60 text-left text-text-muted">
                    <th className="px-4 py-3 font-medium">Action</th>
                    <th className="px-4 py-3 font-medium">Actor</th>
                    <th className="px-4 py-3 font-medium">Target</th>
                    <th className="px-4 py-3 font-medium">Metadata (Sanitized)</th>
                    <th className="px-4 py-3 font-medium">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {(auditData?.items || []).map((a: any) => (
                    <tr key={a.id}>
                      <td className="px-4 py-2.5 font-mono text-primary">{a.action}</td>
                      <td className="px-4 py-2.5 font-mono text-text-muted">
                        {a.actor_id ? a.actor_id.slice(0, 8) : "system"}
                      </td>
                      <td className="px-4 py-2.5">
                        {a.target_type} {a.target_id ? `(${a.target_id.slice(0, 8)})` : ""}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-[11px] text-text-muted max-w-xs truncate">
                        {JSON.stringify(a.metadata)}
                      </td>
                      <td className="px-4 py-2.5 text-text-muted">
                        {new Date(a.timestamp).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )
      )}

      {tab === "deletions" && (
        <div className="space-y-4">
          <Card className="flex flex-wrap items-end gap-3">
            <div className="flex-1 min-w-[240px]">
              <label htmlFor="del-cand" className="block text-xs font-medium mb-1">
                Candidate ID to Erase (removes file, spans, embeddings, skills)
              </label>
              <input
                id="del-cand"
                value={candToDelete}
                onChange={(e) => setCandToDelete(e.target.value)}
                placeholder="Paste candidate UUID…"
                className="w-full rounded-[8px] border border-border bg-surface-2 px-3 py-2 text-sm font-mono"
              />
            </div>
            <Button
              variant="danger"
              loading={delMut.isPending}
              disabled={!candToDelete.trim()}
              onClick={() => delMut.mutate(candToDelete.trim())}
            >
              Execute Erasure
            </Button>
          </Card>
          {delMut.error && <ErrorState message={normalizeApiError(delMut.error).message} />}

          <Card className="space-y-2">
            <h2 className="font-display text-sm font-semibold">Deletion Requests</h2>
            {(delData?.items || []).map((d: any) => (
              <div
                key={d.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-[8px] bg-surface-2 px-3 py-2 text-xs"
              >
                <span className="font-mono">candidate: {d.candidate_id}</span>
                <div className="flex items-center gap-2">
                  <Badge variant="success">{d.status}</Badge>
                  <span className="font-mono text-text-muted">
                    verified: {String(d.verification_summary?.verified_erased ?? false)}
                  </span>
                </div>
              </div>
            ))}
          </Card>
        </div>
      )}

      {tab === "retention" && (
        <Card className="max-w-lg space-y-4">
          <h2 className="font-display text-base font-semibold">Data Retention Policy</h2>
          <p className="text-xs text-text-muted">
            Current configured retention:{" "}
            <strong>{retData?.retention_days ?? retentionDays} days</strong>
          </p>
          <div className="flex items-center gap-3">
            <input
              type="number"
              min={7}
              max={3650}
              value={retentionDays}
              onChange={(e) => setRetentionDays(Number(e.target.value))}
              className="w-32 rounded-[8px] border border-border bg-surface-2 px-3 py-2 text-sm"
            />
            <Button
              loading={retMut.isPending}
              onClick={() => retMut.mutate(retentionDays)}
            >
              Update Policy
            </Button>
          </div>
        </Card>
      )}

      {tab === "users" && user?.role === "admin" && (
        <Card className="p-0 overflow-hidden">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border bg-surface-2/60 text-left text-text-muted">
                <th className="px-4 py-3 font-medium">Name</th>
                <th className="px-4 py-3 font-medium">Email</th>
                <th className="px-4 py-3 font-medium">Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {(usersData?.items || []).map((u: any) => (
                <tr key={u.id}>
                  <td className="px-4 py-2.5 font-medium">{u.name}</td>
                  <td className="px-4 py-2.5 font-mono">{u.email}</td>
                  <td className="px-4 py-2.5">
                    <select
                      value={u.role}
                      onChange={(e) => roleMut.mutate({ id: u.id, role: e.target.value })}
                      className="rounded border border-border bg-surface-2 px-2 py-1 text-xs"
                    >
                      <option value="recruiter">recruiter</option>
                      <option value="approver">approver</option>
                      <option value="admin">admin</option>
                      <option value="evaluator">evaluator</option>
                      <option value="operator">operator</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
};
