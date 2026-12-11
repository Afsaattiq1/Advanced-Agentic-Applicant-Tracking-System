import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bot,
  CheckCircle2,
  FileText,
  Plus,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { jobService } from "../services/jobService";
import { normalizeApiError } from "../services/api";
import { Badge, Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { ErrorState } from "../components/ui/Feedback";

interface EditableReq {
  criterion: string;
  normalized_value?: string | null;
  type: "skill" | "experience" | "education" | "other";
  importance: "must_have" | "preferred";
  source_span?: string | null;
}

export const JobEditorPage: React.FC = () => {
  const { id } = useParams();
  const isNew = !id;
  const navigate = useNavigate();
  const qc = useQueryClient();

  const [inputTab, setInputTab] = useState<"paste" | "upload">("paste");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [jdFile, setJdFile] = useState<File | null>(null);
  const [reqs, setReqs] = useState<EditableReq[]>([]);
  const [newCriterion, setNewCriterion] = useState("");
  const [newType, setNewType] = useState<EditableReq["type"]>("skill");
  const [newImportance, setNewImportance] = useState<EditableReq["importance"]>("must_have");
  const [saving, setSaving] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: job, error } = useQuery({
    queryKey: ["job", id],
    queryFn: () => jobService.get(id!),
    enabled: !isNew,
  });

  useEffect(() => {
    if (job) {
      setTitle(job.title);
      setDescription(job.description);
      setReqs(
        (job.requirements || []).map((r) => ({
          criterion: r.criterion,
          normalized_value: r.normalized_value,
          type: r.type,
          importance: r.importance,
          source_span: r.source_span,
        }))
      );
    }
  }, [job]);

  const handleSave = async () => {
    setErrorMsg(null);
    setStatusMsg(null);
    setSaving(true);
    try {
      if (isNew) {
        const created =
          inputTab === "upload" && jdFile
            ? await jobService.uploadJd(title, jdFile)
            : await jobService.create({ title, description, status: "draft" });
        qc.invalidateQueries({ queryKey: ["jobs"] });
        navigate(`/jobs/${created.id}/edit`, { replace: true });
      } else {
        await jobService.update(id!, { title, description });
        qc.invalidateQueries({ queryKey: ["job", id] });
        setStatusMsg("Draft saved.");
      }
    } catch (err) {
      setErrorMsg(normalizeApiError(err).message);
    } finally {
      setSaving(false);
    }
  };

  const handleAnalyze = async () => {
    if (!id) return;
    setErrorMsg(null);
    setAnalyzing(true);
    try {
      const res = await jobService.analyze(id);
      setReqs(
        res.requirements.map((r) => ({
          criterion: r.criterion,
          normalized_value: r.normalized_value,
          type: r.type,
          importance: r.importance,
          source_span: r.source_span,
        }))
      );
      setStatusMsg(`Analyzed with ${res.model_id}. Review and confirm requirements below.`);
    } catch (err) {
      setErrorMsg(normalizeApiError(err).message);
    } finally {
      setAnalyzing(false);
    }
  };

  const handleConfirm = async () => {
    if (!id || reqs.length === 0) return;
    setErrorMsg(null);
    setConfirming(true);
    try {
      await jobService.confirmRequirements(id, reqs);
      qc.invalidateQueries({ queryKey: ["job", id] });
      qc.invalidateQueries({ queryKey: ["jobs"] });
      setStatusMsg("Requirements confirmed! You can now upload resumes and run ranking.");
    } catch (err) {
      setErrorMsg(normalizeApiError(err).message);
    } finally {
      setConfirming(false);
    }
  };

  const addCustomReq = () => {
    if (!newCriterion.trim()) return;
    setReqs((prev) => [
      ...prev,
      {
        criterion: newCriterion.trim(),
        type: newType,
        importance: newImportance,
        source_span: "Added manually by recruiter",
      },
    ]);
    setNewCriterion("");
  };

  if (error) {
    return <ErrorState message={normalizeApiError(error).message} />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-bold">
              {isNew ? "Create Vacancy" : `Edit Job: ${job?.title || ""}`}
            </h1>
            {job && <Badge variant="neutral">v{job.version}</Badge>}
            {job && (
              <Badge variant={job.requirements_confirmed ? "accent" : "warning"}>
                {job.requirements_confirmed ? "Confirmed" : "Unconfirmed"}
              </Badge>
            )}
          </div>
          <p className="text-sm text-text-muted">
            Provide a job description, run the Job Analyzer agent, and confirm must-have vs preferred criteria.
          </p>
        </div>

        {!isNew && (
          <div className="flex items-center gap-2">
            <Button
              variant="secondary"
              onClick={() => navigate(`/jobs/${id}/resumes/upload`)}
              icon={<UploadCloud className="w-4 h-4" />}
            >
              Upload Resumes
            </Button>
          </div>
        )}
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-[8px] border border-danger/30 bg-danger/10 p-3 text-sm text-danger">
          {errorMsg}
        </div>
      )}
      {statusMsg && (
        <div className="rounded-[8px] border border-accent/30 bg-accent/10 p-3 text-sm text-accent">
          {statusMsg}
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Left Pane: JD Input / Document Upload */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-semibold">1. Job Description</h2>
            {isNew && (
              <div className="flex rounded-[8px] bg-surface-2 p-1 text-xs">
                <button
                  type="button"
                  onClick={() => setInputTab("paste")}
                  className={`px-3 py-1 rounded ${inputTab === "paste" ? "bg-surface shadow-sm font-medium" : "text-text-muted"}`}
                >
                  Paste Text
                </button>
                <button
                  type="button"
                  onClick={() => setInputTab("upload")}
                  className={`px-3 py-1 rounded ${inputTab === "upload" ? "bg-surface shadow-sm font-medium" : "text-text-muted"}`}
                >
                  Upload Doc
                </button>
              </div>
            )}
          </div>

          <div>
            <label htmlFor="job-title" className="block text-xs font-medium mb-1">
              Job Title
            </label>
            <input
              id="job-title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Senior Backend Engineer (Python / FastAPI)"
              className="w-full rounded-[8px] border border-border bg-surface-2 px-3.5 py-2 text-sm"
            />
          </div>

          {isNew && inputTab === "upload" ? (
            <div className="border-2 border-dashed border-border rounded-xl p-6 text-center space-y-2">
              <FileText className="w-8 h-8 mx-auto text-text-muted" />
              <p className="text-sm font-medium">Upload JD (.pdf, .docx, .txt)</p>
              <input
                type="file"
                accept=".pdf,.docx,.txt,.md"
                onChange={(e) => setJdFile(e.target.files?.[0] || null)}
                className="text-xs"
              />
            </div>
          ) : (
            <div>
              <label htmlFor="job-desc" className="block text-xs font-medium mb-1">
                Description
              </label>
              <textarea
                id="job-desc"
                rows={12}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Paste the full job description including required skills, experience, and preferred qualifications..."
                className="w-full rounded-[8px] border border-border bg-surface-2 p-3.5 text-sm leading-relaxed"
              />
            </div>
          )}

          <div className="flex items-center justify-between pt-2">
            <Button onClick={handleSave} loading={saving}>
              {isNew ? "Create Draft" : "Save Changes"}
            </Button>
            {!isNew && (
              <Button
                variant="secondary"
                onClick={handleAnalyze}
                loading={analyzing}
                icon={<Bot className="w-4 h-4 text-primary" />}
              >
                {analyzing ? "Agent Analyzing…" : "Analyze Requirements"}
              </Button>
            )}
          </div>
        </Card>

        {/* Right Pane: Structured Requirements Editor */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-display text-base font-semibold">
                2. Structured Requirements
              </h2>
              <p className="text-xs text-text-muted">
                Ranking is blocked until a human recruiter confirms these criteria.
              </p>
            </div>
            {!isNew && (
              <Button
                variant="accent"
                size="sm"
                onClick={handleConfirm}
                loading={confirming}
                disabled={reqs.length === 0}
                icon={<CheckCircle2 className="w-4 h-4" />}
              >
                Confirm Requirements
              </Button>
            )}
          </div>

          {isNew ? (
            <div className="rounded-xl bg-surface-2 p-6 text-center text-sm text-text-muted">
              <Sparkles className="w-6 h-6 mx-auto mb-2 text-primary" />
              Save the job draft first, then run the Job Analyzer agent to extract structured criteria.
            </div>
          ) : (
            <>
              {/* Add custom criterion */}
              <div className="flex flex-wrap gap-2 items-center bg-surface-2 p-2.5 rounded-[8px]">
                <input
                  value={newCriterion}
                  onChange={(e) => setNewCriterion(e.target.value)}
                  placeholder="Add requirement…"
                  className="flex-1 min-w-[140px] rounded bg-surface px-2.5 py-1.5 text-xs border border-border"
                />
                <select
                  value={newType}
                  onChange={(e) => setNewType(e.target.value as EditableReq["type"])}
                  className="rounded bg-surface px-2 py-1.5 text-xs border border-border"
                >
                  <option value="skill">Skill</option>
                  <option value="experience">Experience</option>
                  <option value="education">Education</option>
                  <option value="other">Other</option>
                </select>
                <select
                  value={newImportance}
                  onChange={(e) => setNewImportance(e.target.value as EditableReq["importance"])}
                  className="rounded bg-surface px-2 py-1.5 text-xs border border-border"
                >
                  <option value="must_have">Must-have</option>
                  <option value="preferred">Preferred</option>
                </select>
                <Button size="sm" variant="secondary" onClick={addCustomReq} icon={<Plus className="w-3.5 h-3.5" />}>
                  Add
                </Button>
              </div>

              {reqs.length === 0 ? (
                <p className="text-sm text-text-muted py-8 text-center">
                  No requirements extracted yet. Click <strong>Analyze Requirements</strong>.
                </p>
              ) : (
                <div className="space-y-2.5 max-h-[420px] overflow-y-auto pr-1">
                  {reqs.map((r, idx) => (
                    <div
                      key={`${r.criterion}-${idx}`}
                      className="rounded-[8px] border border-border bg-surface-2/50 p-3 flex items-start justify-between gap-3"
                    >
                      <div className="space-y-1 min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-medium text-sm">{r.criterion}</span>
                          <Badge variant="neutral">{r.type}</Badge>
                          <button
                            type="button"
                            onClick={() =>
                              setReqs((prev) =>
                                prev.map((item, i) =>
                                  i === idx
                                    ? {
                                        ...item,
                                        importance:
                                          item.importance === "must_have"
                                            ? "preferred"
                                            : "must_have",
                                      }
                                    : item
                                )
                              )
                            }
                            className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold border ${
                              r.importance === "must_have"
                                ? "bg-danger/10 text-danger border-danger/25"
                                : "bg-info/10 text-info border-info/25"
                            }`}
                          >
                            {r.importance === "must_have" ? "must-have" : "preferred"}
                          </button>
                        </div>
                        {r.source_span && (
                          <p className="text-xs text-text-muted italic truncate">
                            “{r.source_span}”
                          </p>
                        )}
                      </div>
                      <button
                        type="button"
                        aria-label={`Remove ${r.criterion}`}
                        onClick={() => setReqs((prev) => prev.filter((_, i) => i !== idx))}
                        className="text-text-muted hover:text-danger p-1"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </Card>
      </div>
    </div>
  );
};
