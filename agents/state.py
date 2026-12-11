from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set


class WorkflowStage(str, Enum):
    START = "START"
    REQUEST_RECEIVED = "REQUEST_RECEIVED"
    PLAN_CREATED = "PLAN_CREATED"
    JOB_ANALYSIS = "JOB_ANALYSIS"
    JOB_REQUIREMENTS_REVIEWED = "JOB_REQUIREMENTS_REVIEWED"
    RESUME_INGESTION = "RESUME_INGESTION"
    PARSING_AND_NORMALIZATION = "PARSING_AND_NORMALIZATION"
    INDEX_READY = "INDEX_READY"
    RETRIEVAL_BM25_AND_DENSE = "RETRIEVAL_BM25_AND_DENSE"
    RRF_MERGED = "RRF_MERGED"
    RERANKING = "RERANKING"
    CRITIC_VALIDATION = "CRITIC_VALIDATION"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    RETRY_ALLOWED = "RETRY_ALLOWED"
    VALIDATION_PASSED = "VALIDATION_PASSED"
    EXPLANATION_BUILD = "EXPLANATION_BUILD"
    RESULTS_READY = "RESULTS_READY"
    HUMAN_REVIEW = "HUMAN_REVIEW"
    AUDIT_RECORDED = "AUDIT_RECORDED"
    COMPLETED = "COMPLETED"

    # Terminal failure states
    FAILED_VALIDATION = "FAILED_VALIDATION"
    FAILED_PROCESSING = "FAILED_PROCESSING"
    CANCELLED = "CANCELLED"
    TIMED_OUT = "TIMED_OUT"


TERMINAL_STATES: Set[WorkflowStage] = {
    WorkflowStage.COMPLETED,
    WorkflowStage.FAILED_VALIDATION,
    WorkflowStage.FAILED_PROCESSING,
    WorkflowStage.CANCELLED,
    WorkflowStage.TIMED_OUT,
}

ALLOWED_TRANSITIONS: Dict[WorkflowStage, Set[WorkflowStage]] = {
    WorkflowStage.START: {WorkflowStage.REQUEST_RECEIVED, WorkflowStage.CANCELLED},
    WorkflowStage.REQUEST_RECEIVED: {WorkflowStage.PLAN_CREATED, WorkflowStage.FAILED_PROCESSING, WorkflowStage.CANCELLED},
    WorkflowStage.PLAN_CREATED: {WorkflowStage.JOB_ANALYSIS, WorkflowStage.JOB_REQUIREMENTS_REVIEWED, WorkflowStage.FAILED_PROCESSING},
    WorkflowStage.JOB_ANALYSIS: {WorkflowStage.JOB_REQUIREMENTS_REVIEWED, WorkflowStage.FAILED_VALIDATION},
    WorkflowStage.JOB_REQUIREMENTS_REVIEWED: {WorkflowStage.RESUME_INGESTION, WorkflowStage.INDEX_READY, WorkflowStage.FAILED_VALIDATION},
    WorkflowStage.RESUME_INGESTION: {WorkflowStage.PARSING_AND_NORMALIZATION, WorkflowStage.FAILED_PROCESSING},
    WorkflowStage.PARSING_AND_NORMALIZATION: {WorkflowStage.INDEX_READY, WorkflowStage.FAILED_PROCESSING},
    WorkflowStage.INDEX_READY: {WorkflowStage.RETRIEVAL_BM25_AND_DENSE, WorkflowStage.FAILED_PROCESSING, WorkflowStage.CANCELLED},
    WorkflowStage.RETRIEVAL_BM25_AND_DENSE: {WorkflowStage.RRF_MERGED, WorkflowStage.RETRY_ALLOWED, WorkflowStage.FAILED_PROCESSING},
    WorkflowStage.RRF_MERGED: {WorkflowStage.RERANKING, WorkflowStage.RETRY_ALLOWED, WorkflowStage.FAILED_PROCESSING},
    WorkflowStage.RERANKING: {WorkflowStage.CRITIC_VALIDATION, WorkflowStage.RETRY_ALLOWED, WorkflowStage.FAILED_PROCESSING},
    WorkflowStage.RETRY_ALLOWED: {
        WorkflowStage.RETRIEVAL_BM25_AND_DENSE,
        WorkflowStage.RRF_MERGED,
        WorkflowStage.RERANKING,
        WorkflowStage.FAILED_PROCESSING,
    },
    WorkflowStage.CRITIC_VALIDATION: {
        WorkflowStage.VALIDATION_PASSED,
        WorkflowStage.VALIDATION_FAILED,
        WorkflowStage.RETRY_ALLOWED,
    },
    WorkflowStage.VALIDATION_FAILED: {WorkflowStage.REVIEW_REQUIRED, WorkflowStage.FAILED_VALIDATION},
    WorkflowStage.REVIEW_REQUIRED: {WorkflowStage.EXPLANATION_BUILD, WorkflowStage.FAILED_VALIDATION},
    WorkflowStage.VALIDATION_PASSED: {WorkflowStage.EXPLANATION_BUILD, WorkflowStage.FAILED_VALIDATION},
    WorkflowStage.EXPLANATION_BUILD: {WorkflowStage.RESULTS_READY, WorkflowStage.FAILED_PROCESSING},
    WorkflowStage.RESULTS_READY: {WorkflowStage.HUMAN_REVIEW, WorkflowStage.AUDIT_RECORDED},
    WorkflowStage.HUMAN_REVIEW: {WorkflowStage.AUDIT_RECORDED, WorkflowStage.COMPLETED},
    WorkflowStage.AUDIT_RECORDED: {WorkflowStage.COMPLETED},
    WorkflowStage.COMPLETED: set(),
    WorkflowStage.FAILED_VALIDATION: set(),
    WorkflowStage.FAILED_PROCESSING: set(),
    WorkflowStage.CANCELLED: set(),
    WorkflowStage.TIMED_OUT: set(),
}


class InvalidTransitionError(ValueError):
    pass


class IterationCapExceededError(RuntimeError):
    pass


@dataclass
class WorkflowState:
    job_id: str
    run_id: str
    actor_id: str
    actor_role: str
    current_state: WorkflowStage = WorkflowStage.START
    resume_ids: List[str] = field(default_factory=list)
    requirements: List[Dict[str, Any]] = field(default_factory=list)
    bm25_list: List[Dict[str, Any]] = field(default_factory=list)
    dense_list: List[Dict[str, Any]] = field(default_factory=list)
    rrf_list: List[Dict[str, Any]] = field(default_factory=list)
    reranked_list: List[Dict[str, Any]] = field(default_factory=list)
    scores: List[Dict[str, Any]] = field(default_factory=list)
    evidence_refs: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    model_ids: List[str] = field(default_factory=list)
    retry_counters: Dict[str, int] = field(default_factory=dict)
    total_steps: int = 0
    max_stage_retries: int = 2
    max_total_steps: int = 25
    errors: List[str] = field(default_factory=list)
    plan: Optional[Dict[str, Any]] = None
    critic_report: Optional[Dict[str, Any]] = None

    def transition(self, next_state: WorkflowStage) -> None:
        if self.total_steps >= self.max_total_steps:
            raise IterationCapExceededError(
                f"Total workflow step cap ({self.max_total_steps}) exceeded."
            )
        allowed = ALLOWED_TRANSITIONS.get(self.current_state, set())
        if next_state not in allowed:
            raise InvalidTransitionError(
                f"Invalid state transition: {self.current_state.value} -> {next_state.value}"
            )
        self.current_state = next_state
        self.total_steps += 1

    def record_retry(self, stage_name: str) -> int:
        count = self.retry_counters.get(stage_name, 0) + 1
        if count > self.max_stage_retries:
            raise IterationCapExceededError(
                f"Retry cap ({self.max_stage_retries}) exceeded for stage '{stage_name}'."
            )
        self.retry_counters[stage_name] = count
        return count

    def add_model(self, model_id: str) -> None:
        if model_id and model_id not in self.model_ids:
            self.model_ids.append(model_id)
