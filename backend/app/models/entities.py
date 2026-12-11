import json
import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    TypeDecorator,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class PortableVector(TypeDecorator):
    """Uses pgvector Vector on PostgreSQL and JSON text on SQLite."""

    impl = Text
    cache_ok = True

    def __init__(self, dim: int = 1024) -> None:
        super().__init__()
        self.dim = dim

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from pgvector.sqlalchemy import Vector

            return dialect.type_descriptor(Vector(self.dim))
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value: Optional[List[float]], dialect) -> Any:
        if value is None:
            return None
        if dialect.name == "postgresql":
            return value
        return json.dumps(value)

    def process_result_value(self, value: Any, dialect) -> Optional[List[float]]:
        if value is None:
            return None
        if isinstance(value, str):
            return json.loads(value)
        return list(value)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="recruiter", nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    jobs: Mapped[List["Job"]] = relationship("Job", back_populates="recruiter")


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    recruiter_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    requirements_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    recruiter: Mapped["User"] = relationship("User", back_populates="jobs")
    requirements: Mapped[List["JobRequirement"]] = relationship(
        "JobRequirement", back_populates="job", cascade="all, delete-orphan"
    )
    ranking_runs: Mapped[List["RankingRun"]] = relationship(
        "RankingRun", back_populates="job", cascade="all, delete-orphan"
    )


class JobRequirement(Base):
    __tablename__ = "job_requirements"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    job_id: Mapped[str] = mapped_column(String(64), ForeignKey("jobs.id"), index=True)
    criterion: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_value: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    type: Mapped[str] = mapped_column(String(32), default="skill")  # skill|experience|education|other
    importance: Mapped[str] = mapped_column(String(32), default="must_have")  # must_have|preferred
    source_span: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confirmed_by: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("users.id"), nullable=True)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    job: Mapped["Job"] = relationship("Job", back_populates="requirements")


class Candidate(Base):
    __tablename__ = "candidates"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    privacy_alias: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    contact_fields: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    erased: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    resumes: Mapped[List["Resume"]] = relationship(
        "Resume", back_populates="candidate", cascade="all, delete-orphan"
    )
    skills: Mapped[List["CandidateSkill"]] = relationship(
        "CandidateSkill", back_populates="candidate", cascade="all, delete-orphan"
    )


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    candidate_id: Mapped[str] = mapped_column(String(64), ForeignKey("candidates.id"), index=True)
    job_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("jobs.id"), index=True, nullable=True)
    uploaded_by: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_key: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(32), nullable=False)  # pdf|docx|scanned_pdf
    checksum: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    parse_status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    parser_version: Mapped[str] = mapped_column(String(64), default="parser-v1.0")
    ocr_used: Mapped[bool] = mapped_column(Boolean, default=False)
    parse_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    warnings: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    page_count: Mapped[int] = mapped_column(Integer, default=1)
    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    candidate: Mapped["Candidate"] = relationship("Candidate", back_populates="resumes")
    sections: Mapped[List["ResumeSection"]] = relationship(
        "ResumeSection", back_populates="resume", cascade="all, delete-orphan"
    )
    evidence_spans: Mapped[List["EvidenceSpan"]] = relationship(
        "EvidenceSpan", back_populates="resume", cascade="all, delete-orphan"
    )
    embeddings: Mapped[List["Embedding"]] = relationship(
        "Embedding", back_populates="resume", cascade="all, delete-orphan"
    )


class ResumeSection(Base):
    __tablename__ = "resume_sections"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    resume_id: Mapped[str] = mapped_column(String(64), ForeignKey("resumes.id"), index=True)
    section_name: Mapped[str] = mapped_column(String(64), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    page_start: Mapped[int] = mapped_column(Integer, default=1)
    page_end: Mapped[int] = mapped_column(Integer, default=1)
    offsets: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    resume: Mapped["Resume"] = relationship("Resume", back_populates="sections")


class EvidenceSpan(Base):
    __tablename__ = "evidence_spans"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    resume_id: Mapped[str] = mapped_column(String(64), ForeignKey("resumes.id"), index=True)
    page: Mapped[int] = mapped_column(Integer, default=1)
    section: Mapped[str] = mapped_column(String(64), default="unknown")
    text: Mapped[str] = mapped_column(Text, nullable=False)
    start_offset: Mapped[int] = mapped_column(Integer, default=0)
    end_offset: Mapped[int] = mapped_column(Integer, default=0)
    bbox: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    extraction_method: Mapped[str] = mapped_column(String(32), default="text")  # text|ocr

    resume: Mapped["Resume"] = relationship("Resume", back_populates="evidence_spans")


class CandidateSkill(Base):
    __tablename__ = "candidate_skills"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    candidate_id: Mapped[str] = mapped_column(String(64), ForeignKey("candidates.id"), index=True)
    original_phrase: Mapped[str] = mapped_column(String(255), nullable=False)
    canonical_skill_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    canonical_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    taxonomy_version: Mapped[str] = mapped_column(String(64), default="ats-skills-v1")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    evidence_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("evidence_spans.id"), nullable=True)

    candidate: Mapped["Candidate"] = relationship("Candidate", back_populates="skills")


class Embedding(Base):
    __tablename__ = "embeddings"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    resume_id: Mapped[str] = mapped_column(String(64), ForeignKey("resumes.id"), index=True)
    chunk_id: Mapped[str] = mapped_column(String(128), nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    model_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    vector: Mapped[Optional[List[float]]] = mapped_column(PortableVector(1024), nullable=True)
    index_version: Mapped[str] = mapped_column(String(64), default="resume-index-v1", index=True)

    resume: Mapped["Resume"] = relationship("Resume", back_populates="embeddings")


class RankingRun(Base):
    __tablename__ = "ranking_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    job_id: Mapped[str] = mapped_column(String(64), ForeignKey("jobs.id"), index=True)
    requested_by: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    current_state: Mapped[str] = mapped_column(String(64), default="START")
    job_version: Mapped[int] = mapped_column(Integer, default=1)
    index_version: Mapped[str] = mapped_column(String(64), default="resume-index-v1")
    config_version: Mapped[str] = mapped_column(String(64), default="ranking-config-v1")
    params_json: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    retrieval_snapshot: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    job: Mapped["Job"] = relationship("Job", back_populates="ranking_runs")
    results: Mapped[List["RankingResult"]] = relationship(
        "RankingResult", back_populates="run", cascade="all, delete-orphan"
    )
    traces: Mapped[List["AgentTrace"]] = relationship(
        "AgentTrace", back_populates="run", cascade="all, delete-orphan"
    )
    checkpoints: Mapped[List["RunCheckpoint"]] = relationship(
        "RunCheckpoint", back_populates="run", cascade="all, delete-orphan"
    )


class RankingResult(Base):
    __tablename__ = "ranking_results"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(String(64), ForeignKey("ranking_runs.id"), index=True)
    candidate_id: Mapped[str] = mapped_column(String(64), ForeignKey("candidates.id"), index=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    score_version: Mapped[str] = mapped_column(String(64), default="weights-v1")
    weights_json: Mapped[dict] = mapped_column(JSON, default=dict)
    must_have_gaps: Mapped[list] = mapped_column(JSON, default=list)
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    model_ids: Mapped[list] = mapped_column(JSON, default=list)
    explanation_status: Mapped[str] = mapped_column(String(32), default="verified")
    explanation_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    warnings: Mapped[list] = mapped_column(JSON, default=list)
    decision_status: Mapped[str] = mapped_column(String(32), default="pending", index=True)

    run: Mapped["RankingRun"] = relationship("RankingRun", back_populates="results")
    breakdowns: Mapped[List["ScoreBreakdown"]] = relationship(
        "ScoreBreakdown", back_populates="result", cascade="all, delete-orphan"
    )


class ScoreBreakdown(Base):
    __tablename__ = "score_breakdowns"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    result_id: Mapped[str] = mapped_column(String(64), ForeignKey("ranking_results.id"), index=True)
    criterion: Mapped[str] = mapped_column(String(64), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    contribution: Mapped[float] = mapped_column(Float, nullable=False)
    calculation_version: Mapped[str] = mapped_column(String(64), default="weights-v1")

    result: Mapped["RankingResult"] = relationship("RankingResult", back_populates="breakdowns")


class ModelRegistry(Base):
    __tablename__ = "model_registry"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    model_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(128), nullable=False)
    task: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    licence: Mapped[str] = mapped_column(String(128), nullable=False)
    cost: Mapped[str] = mapped_column(String(255), nullable=False)
    latency: Mapped[str] = mapped_column(String(255), nullable=False)
    p95_latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    dimensions: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fallback: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    owner: Mapped[str] = mapped_column(String(128), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    card: Mapped[Optional["ModelCard"]] = relationship(
        "ModelCard", back_populates="model", uselist=False, cascade="all, delete-orphan"
    )


class ModelCard(Base):
    __tablename__ = "model_cards"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    model_id: Mapped[str] = mapped_column(String(128), ForeignKey("model_registry.id"), unique=True)
    training_summary: Mapped[str] = mapped_column(Text, nullable=False)
    evaluation: Mapped[str] = mapped_column(Text, nullable=False)
    limitations: Mapped[str] = mapped_column(Text, nullable=False)
    intended_use: Mapped[str] = mapped_column(Text, nullable=False)
    prohibited_use: Mapped[str] = mapped_column(Text, nullable=False)
    dataset_info: Mapped[str] = mapped_column(Text, default="")
    hardware_info: Mapped[str] = mapped_column(Text, default="")
    preprocessing: Mapped[str] = mapped_column(Text, default="")
    change_history: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    model: Mapped["ModelRegistry"] = relationship("ModelRegistry", back_populates="card")


class AgentTrace(Base):
    __tablename__ = "agent_traces"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(String(64), ForeignKey("ranking_runs.id"), index=True)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(64), nullable=False)
    tool_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    input_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    output_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    model_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="completed")
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    run: Mapped["RankingRun"] = relationship("RankingRun", back_populates="traces")


class RunCheckpoint(Base):
    __tablename__ = "run_checkpoints"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(String(64), ForeignKey("ranking_runs.id"), index=True)
    state: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    run: Mapped["RankingRun"] = relationship("RankingRun", back_populates="checkpoints")


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    result_id: Mapped[str] = mapped_column(String(64), ForeignKey("ranking_results.id"), index=True)
    recruiter_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)  # approved|declined|needs_review
    action_type: Mapped[str] = mapped_column(String(32), default="shortlist_review")  # reject|offer|shortlist_review
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    role_at_time: Mapped[str] = mapped_column(String(32), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    supersedes_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("approvals.id"), nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    actor_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)
    metadata_json: Mapped[Optional[dict]] = mapped_column("metadata", JSON, default=dict)


class DeletionRequest(Base):
    __tablename__ = "deletion_requests"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    candidate_id: Mapped[str] = mapped_column(String(64), index=True)
    requested_by: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(32), default="requested")
    verification_summary: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    endpoint: Mapped[str] = mapped_column(String(128), primary_key=True)
    response_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    response_body: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    status_code: Mapped[int] = mapped_column(Integer, default=200)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value_json: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class ShortlistEntry(Base):
    __tablename__ = "shortlist_entries"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    job_id: Mapped[str] = mapped_column(String(64), ForeignKey("jobs.id"), index=True)
    candidate_id: Mapped[str] = mapped_column(String(64), ForeignKey("candidates.id"), index=True)
    result_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("ranking_results.id"), nullable=True)
    stage: Mapped[str] = mapped_column(String(32), default="recommended", index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_by: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


Index("ix_ranking_results_run_rank", RankingResult.run_id, RankingResult.rank)
