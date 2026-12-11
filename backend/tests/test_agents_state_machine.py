import pytest

from agents.critic_agent import run_critic_agent
from agents.state import (
    InvalidTransitionError,
    IterationCapExceededError,
    WorkflowStage,
    WorkflowState,
)
from agents.tools import ToolPermissionError, build_default_tool_registry


def test_valid_and_invalid_state_transitions():
    st = WorkflowState(job_id="j1", run_id="r1", actor_id="u1", actor_role="system_worker")
    st.transition(WorkflowStage.REQUEST_RECEIVED)
    st.transition(WorkflowStage.PLAN_CREATED)
    with pytest.raises(InvalidTransitionError):
        # Cannot jump directly from PLAN_CREATED to COMPLETED
        st.transition(WorkflowStage.COMPLETED)


def test_retry_iteration_cap():
    st = WorkflowState(
        job_id="j1",
        run_id="r1",
        actor_id="u1",
        actor_role="system_worker",
        max_stage_retries=2,
    )
    assert st.record_retry("RERANKING") == 1
    assert st.record_retry("RERANKING") == 2
    with pytest.raises(IterationCapExceededError):
        st.record_retry("RERANKING")


def test_tool_registry_allowlist_and_permissions():
    reg = build_default_tool_registry()
    with pytest.raises(KeyError):
        reg.call("shell_exec", "system_worker")
    with pytest.raises(ToolPermissionError):
        reg.call("bm25_search", "operator", query="python", documents=[])


def test_critic_blocks_sensitive_attribute_and_cannot_decide():
    res = run_critic_agent(
        ranked_results=[],
        stored_spans_by_id={},
        requirements=[{"criterion": "Age under 30", "importance": "must_have"}],
    )
    assert res["passed"] is False
    assert res["can_finalize_decision"] is False
    assert any("sensitive_attribute_in_criteria" in v for v in res["policy_violations"])
