import React from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Briefcase,
  FilePlus2,
  FileText,
  ListOrdered,
  Play,
  ShieldCheck,
  UploadCloud,
} from "lucide-react";
import { authService } from "../services/authService";
import { useAppStore } from "../store/useAppStore";
import { normalizeApiError } from "../services/api";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { EmptyState, ErrorState, Skeleton } from "../components/ui/Feedback";
import { KpiCard as Kpi } from "../components/ui/ScoreRing";

const ROLE_HEADERS: Record<string, { title: string; subtitle: string }> = {
  recruiter: {
    title: "Recruiter Dashboard",
    subtitle: "Overview of active vacancies, resume ingestion, ranking runs, and pending human approvals.",
  },
  approver: {
    title: "Approver Dashboard",
    subtitle: "Overview of pending human-in-the-loop hiring approvals, ranking runs, and audit activity.",
  },
  admin: {
    title: "Admin Dashboard",
    subtitle: "System-wide overview of vacancies, resume processing, approvals, and governance.",
  },
  evaluator: {
    title: "Evaluator Dashboard",
    subtitle: "Read-only overview of ranking runs, model evaluation, and system audit activity.",
  },
  operator: {
    title: "Operator Dashboard",
    subtitle: "Operational overview of ranking run status, system health, and processing alerts.",
  },
};

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const user = useAppStore((s) => s.user);
  const role = user?.role || "recruiter";
  const headerCopy = ROLE_HEADERS[role] || ROLE_HEADERS.recruiter;
  const canManageJobs = role === "recruiter" || role === "admin";
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => authService.dashboard(),
  });

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-28 w-full" />
          ))}
        </div>
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (error) {
    const err = normalizeApiError(error);
    return <ErrorState message={err.message} requestId={err.requestId} onRetry={() => refetch()} />;
  }

  const kpis = data?.kpis || {
    open_vacancies: 0,
    resumes_processed: 0,
    ranking_runs_count: 0,
    pending_approvals: 0,
  };
  const recentRuns = data?.recent_runs || [];
  const jobShortlists = data?.job_shortlists || [];
  const alerts = data?.alerts || [];
  const recentActivity = data?.recent_activity || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-text">
            {headerCopy.title}
          </h1>
          <p className="text-sm text-text-muted">
            {headerCopy.subtitle}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {canManageJobs && (
            <>
              <Button
                variant="secondary"
                icon={<UploadCloud className="w-4 h-4" />}
                onClick={() => navigate("/resumes/upload")}
              >
                Upload Resumes
              </Button>
              <Button
                icon={<FilePlus2 className="w-4 h-4" />}
                onClick={() => navigate("/jobs/new")}
              >
                New Job
              </Button>
            </>
          )}
          {role === "approver" && (
            <Button
              icon={<ShieldCheck className="w-4 h-4" />}
              onClick={() => navigate("/approvals")}
            >
              Open Approvals
            </Button>
          )}
          {role === "evaluator" && (
            <Button
              variant="secondary"
              icon={<ListOrdered className="w-4 h-4" />}
              onClick={() => navigate("/evaluation")}
            >
              View Evaluation
            </Button>
          )}
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Kpi
          label="Open Vacancies"
          value={kpis.open_vacancies}
          icon={<Briefcase className="w-5 h-5" />}
          hint="Active roles"
        />
        <Kpi
          label="Resumes Processed"
          value={kpis.resumes_processed}
          icon={<FileText className="w-5 h-5" />}
          hint="Parsed & indexed"
        />
        <Kpi
          label="Ranking Runs"
          value={kpis.ranking_runs_count}
          icon={<ListOrdered className="w-5 h-5" />}
          hint="Hybrid + Rerank"
        />
        <Kpi
          label="Pending Approvals"
          value={kpis.pending_approvals}
          icon={<ShieldCheck className="w-5 h-5" />}
          hint="Awaiting human decision"
        />
      </div>

      {jobShortlists.length === 0 ? (
        <EmptyState
          title="No vacancies yet"
          description="Create your first job vacancy, extract structured requirements, and upload resumes to start an evidence-linked ranking run."
          actionLabel={canManageJobs ? "Create your first vacancy" : undefined}
          onAction={canManageJobs ? () => navigate("/jobs/new") : undefined}
        />
      ) : (
        <div className="grid lg:grid-cols-3 gap-6">
          {/* Recent Ranking Runs */}
          <Card className="lg:col-span-2 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-base font-semibold">Recent Ranking Runs</h2>
              <Link to="/jobs" className="text-xs font-medium text-primary hover:underline">
                View all jobs
              </Link>
            </div>
            {recentRuns.length === 0 ? (
              <p className="text-sm text-text-muted py-6 text-center">
                No ranking runs executed yet. Open a job to start a run.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border text-left text-xs text-text-muted">
                      <th className="pb-2 font-medium">Run ID</th>
                      <th className="pb-2 font-medium">Job</th>
                      <th className="pb-2 font-medium">Status</th>
                      <th className="pb-2 font-medium">Results</th>
                      <th className="pb-2 font-medium">Duration</th>
                      <th className="pb-2 font-medium text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {recentRuns.map((run: any) => (
                      <tr key={run.run_id} className="hover:bg-surface-2/50">
                        <td className="py-2.5 font-mono text-xs">{run.run_id.slice(0, 10)}</td>
                        <td className="py-2.5 font-medium">{run.job_title}</td>
                        <td className="py-2.5">
                          <Badge
                            variant={
                              run.status === "completed"
                                ? "success"
                                : run.status === "failed"
                                ? "danger"
                                : "primary"
                            }
                          >
                            {run.status}
                          </Badge>
                        </td>
                        <td className="py-2.5 tabular-nums">{run.result_count}</td>
                        <td className="py-2.5 font-mono text-xs text-text-muted">
                          {run.duration_ms != null ? `${run.duration_ms}ms` : "—"}
                        </td>
                        <td className="py-2.5 text-right">
                          <Link
                            to={`/jobs/${run.job_id}/rankings/${run.run_id}`}
                            className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                          >
                            <Play className="w-3 h-3" /> Open
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>

          {/* Processing Alerts & Activity */}
          <div className="space-y-6">
            <Card className="space-y-3">
              <h2 className="font-display text-base font-semibold">Processing Alerts</h2>
              {alerts.length === 0 ? (
                <p className="text-xs text-text-muted">
                  All uploaded resumes parsed without warnings.
                </p>
              ) : (
                <ul className="space-y-2">
                  {alerts.slice(0, 5).map((a: any) => (
                    <li
                      key={a.resume_id}
                      className="flex items-start gap-2 rounded-[8px] border border-warning/30 bg-warning/5 p-2.5 text-xs"
                    >
                      <AlertTriangle className="w-4 h-4 text-warning shrink-0 mt-0.5" />
                      <div className="min-w-0">
                        <p className="font-medium truncate">{a.filename}</p>
                        <p className="text-text-muted">
                          {a.parse_status} · {(a.warnings || []).join(", ")}
                        </p>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card className="space-y-3">
              <h2 className="font-display text-base font-semibold">Recent Activity</h2>
              {recentActivity.length === 0 ? (
                <p className="text-xs text-text-muted">No recent audit events.</p>
              ) : (
                <ul className="space-y-2 text-xs">
                  {recentActivity.slice(0, 6).map((ev: any) => (
                    <li key={ev.id} className="flex items-center justify-between gap-2 py-1 border-b border-border/60 last:border-0">
                      <span className="font-mono text-[11px] text-primary">{ev.action}</span>
                      <span className="text-text-muted truncate">{ev.target_type}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
        </div>
      )}
    </div>
  );
};
