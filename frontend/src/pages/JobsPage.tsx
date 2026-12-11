import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Archive,
  Briefcase,
  CheckCircle2,
  FilePlus2,
  LayoutGrid,
  List,
  Pencil,
  RotateCcw,
  Search,
  UploadCloud,
} from "lucide-react";
import { jobService } from "../services/jobService";
import { normalizeApiError } from "../services/api";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { EmptyState, ErrorState, Skeleton } from "../components/ui/Feedback";

export const JobsPage: React.FC = () => {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [viewMode, setViewMode] = useState<"table" | "cards">("table");
  const [page, setPage] = useState(1);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["jobs", statusFilter, search, page],
    queryFn: () =>
      jobService.list({
        status: statusFilter || undefined,
        q: search || undefined,
        page,
        page_size: 12,
      }),
  });

  const archiveMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      jobService.update(id, { status }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["jobs"] }),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold">Jobs Management</h1>
          <p className="text-sm text-text-muted">
            Create vacancies, analyze structured criteria, and manage resume pipelines.
          </p>
        </div>
        <Button icon={<FilePlus2 className="w-4 h-4" />} onClick={() => navigate("/jobs/new")}>
          Create Job
        </Button>
      </div>

      {/* Filters */}
      <Card className="p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 flex-1">
          <div className="relative flex-1 min-w-[220px] max-w-sm">
            <Search className="w-4 h-4 text-text-muted absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="search"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search job titles…"
              aria-label="Search jobs"
              className="w-full rounded-[8px] border border-border bg-surface-2 pl-9 pr-3 py-2 text-sm"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by status"
            className="rounded-[8px] border border-border bg-surface-2 px-3 py-2 text-sm"
          >
            <option value="">All statuses</option>
            <option value="draft">Draft</option>
            <option value="active">Active</option>
            <option value="archived">Archived</option>
          </select>
        </div>
        <div className="flex items-center gap-1 border border-border rounded-[8px] p-1 bg-surface-2">
          <button
            type="button"
            onClick={() => setViewMode("table")}
            aria-label="Table view"
            className={`p-1.5 rounded ${viewMode === "table" ? "bg-surface shadow-sm text-primary" : "text-text-muted"}`}
          >
            <List className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => setViewMode("cards")}
            aria-label="Card view"
            className={`p-1.5 rounded ${viewMode === "cards" ? "bg-surface shadow-sm text-primary" : "text-text-muted"}`}
          >
            <LayoutGrid className="w-4 h-4" />
          </button>
        </div>
      </Card>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-16 w-full" />
          ))}
        </div>
      ) : error ? (
        <ErrorState
          message={normalizeApiError(error).message}
          requestId={normalizeApiError(error).requestId}
          onRetry={() => refetch()}
        />
      ) : !data || data.items.length === 0 ? (
        <EmptyState
          title="No matching jobs"
          description="Create a job vacancy to extract must-have and preferred criteria."
          actionLabel="Create Job"
          onAction={() => navigate("/jobs/new")}
          icon={<Briefcase className="w-6 h-6" />}
        />
      ) : viewMode === "cards" ? (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {data.items.map((job) => (
            <Card key={job.id} className="flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <h2 className="font-display font-semibold text-base">{job.title}</h2>
                  <Badge
                    variant={
                      job.status === "active"
                        ? "success"
                        : job.status === "archived"
                        ? "neutral"
                        : "warning"
                    }
                  >
                    {job.status}
                  </Badge>
                </div>
                <p className="mt-2 text-xs text-text-muted line-clamp-2">{job.description}</p>
                <div className="mt-3 flex flex-wrap gap-2 text-xs">
                  <Badge variant={job.requirements_confirmed ? "accent" : "warning"}>
                    {job.requirements_confirmed ? "Requirements Confirmed" : "Needs Confirmation"}
                  </Badge>
                  <Badge variant="neutral">v{job.version}</Badge>
                  <Badge variant="neutral">{job.resume_count || 0} resumes</Badge>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 pt-3 border-t border-border">
                <Button size="sm" variant="secondary" onClick={() => navigate(`/jobs/${job.id}/edit`)}>
                  <Pencil className="w-3.5 h-3.5" /> Analyze
                </Button>
                <Button size="sm" variant="secondary" onClick={() => navigate(`/jobs/${job.id}/resumes/upload`)}>
                  <UploadCloud className="w-3.5 h-3.5" /> Resumes
                </Button>
                {job.last_run_id && (
                  <Link
                    to={`/jobs/${job.id}/rankings/${job.last_run_id}`}
                    className="ml-auto text-xs font-medium text-primary hover:underline"
                  >
                    View Ranking →
                  </Link>
                )}
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <Card className="p-0 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border bg-surface-2/60 text-left text-xs text-text-muted">
                  <th className="px-4 py-3 font-medium">Title</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Requirements</th>
                  <th className="px-4 py-3 font-medium">Resumes</th>
                  <th className="px-4 py-3 font-medium">Version</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {data.items.map((job) => (
                  <tr key={job.id} className="hover:bg-surface-2/40">
                    <td className="px-4 py-3 font-medium">
                      <Link to={`/jobs/${job.id}/edit`} className="hover:text-primary">
                        {job.title}
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      <Badge
                        variant={
                          job.status === "active"
                            ? "success"
                            : job.status === "archived"
                            ? "neutral"
                            : "warning"
                        }
                      >
                        {job.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      {job.requirements_confirmed ? (
                        <Badge variant="accent" icon={<CheckCircle2 className="w-3 h-3" />}>
                          Confirmed
                        </Badge>
                      ) : (
                        <Badge variant="warning">Pending review</Badge>
                      )}
                    </td>
                    <td className="px-4 py-3 tabular-nums">{job.resume_count || 0}</td>
                    <td className="px-4 py-3 font-mono text-xs">v{job.version}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-2">
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => navigate(`/jobs/${job.id}/edit`)}
                        >
                          Edit & Analyze
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => navigate(`/jobs/${job.id}/resumes/upload`)}
                        >
                          Upload
                        </Button>
                        {job.last_run_id && (
                          <Button
                            size="sm"
                            onClick={() =>
                              navigate(`/jobs/${job.id}/rankings/${job.last_run_id}`)
                            }
                          >
                            Shortlist
                          </Button>
                        )}
                        <button
                          type="button"
                          title={job.status === "archived" ? "Restore" : "Archive"}
                          onClick={() =>
                            archiveMutation.mutate({
                              id: job.id,
                              status: job.status === "archived" ? "active" : "archived",
                            })
                          }
                          className="p-1.5 rounded text-text-muted hover:text-text hover:bg-surface-2"
                        >
                          {job.status === "archived" ? (
                            <RotateCcw className="w-4 h-4" />
                          ) : (
                            <Archive className="w-4 h-4" />
                          )}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
};
