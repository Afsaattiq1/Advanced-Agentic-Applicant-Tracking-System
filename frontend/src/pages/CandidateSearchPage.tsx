import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, FileText, Search, Users } from "lucide-react";
import { rankingService } from "../services/rankingService";
import { normalizeApiError } from "../services/api";
import { Badge, Card } from "../components/ui/Card";
import { EmptyState, ErrorState, Skeleton } from "../components/ui/Feedback";

export const CandidateSearchPage: React.FC = () => {
  const [q, setQ] = useState("");
  const [skill, setSkill] = useState("");

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["candidates", q, skill],
    queryFn: () =>
      rankingService.searchCandidates({
        q: q || undefined,
        skill: skill || undefined,
      }),
  });

  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold">Candidate Search</h1>
        <p className="text-sm text-text-muted">
          Privacy-safe candidate directory. Contact details remain hidden unless explicitly revealed with audit logging.
        </p>
      </div>

      <Card className="p-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-text-muted absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search by privacy alias or name…"
            className="w-full rounded-[8px] border border-border bg-surface-2 pl-9 pr-3 py-2 text-sm"
          />
        </div>
        <input
          type="text"
          value={skill}
          onChange={(e) => setSkill(e.target.value)}
          placeholder="Filter by skill (e.g. FastAPI)…"
          className="rounded-[8px] border border-border bg-surface-2 px-3 py-2 text-sm min-w-[200px]"
        />
      </Card>

      {isLoading ? (
        <Skeleton className="h-48 w-full" />
      ) : error ? (
        <ErrorState message={normalizeApiError(error).message} onRetry={() => refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          title="No candidates found"
          description="Upload resumes to a job to index candidate profiles."
          icon={<Users className="w-6 h-6" />}
        />
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((c: any) => (
            <Link key={c.id} to={`/candidates/${c.id}`} className="block">
              <Card className="h-full hover:border-primary/40 transition-colors space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <FileText className="w-4 h-4 text-primary" />
                    <h2 className="font-display font-semibold text-sm">{c.privacy_alias}</h2>
                  </div>
                  <Badge variant="neutral">{c.file_type}</Badge>
                </div>

                {c.warnings && c.warnings.length > 0 && (
                  <div className="flex items-center gap-1.5 text-xs text-warning">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    <span>{c.warnings[0]}</span>
                  </div>
                )}

                <div className="flex flex-wrap gap-1.5">
                  {(c.skills || []).slice(0, 6).map((s: any, idx: number) => (
                    <Badge key={idx} variant={s.resolved ? "accent" : "warning"}>
                      {s.canonical_name || s.original_phrase}
                    </Badge>
                  ))}
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
};
