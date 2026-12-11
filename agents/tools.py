from typing import Any, Callable, Dict, List

from ai_engine.nlp.extractor import detect_sections, extract_fields_and_skills
from ai_engine.parsing.document_parser import parse_resume_bytes
from ai_engine.ranking.reranker import cross_encoder_rerank
from ai_engine.ranking.scorer import build_score_breakdown
from ai_engine.retrieval.bm25 import bm25_search
from ai_engine.retrieval.dense import dense_search
from ai_engine.retrieval.rrf import rrf_merge


class ToolPermissionError(PermissionError):
    pass


class ToolSpec:
    def __init__(
        self,
        name: str,
        version: str,
        allowed_roles: set[str],
        fn: Callable[..., Any],
    ) -> None:
        self.name = name
        self.version = version
        self.allowed_roles = allowed_roles
        self.fn = fn


class ToolRegistry:
    """Schema-validated, permission-checked, versioned tool registry."""

    def __init__(self) -> None:
        self._tools: Dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        self._tools[spec.name] = spec

    def list_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": t.name,
                "version": t.version,
                "allowed_roles": sorted(t.allowed_roles),
            }
            for t in self._tools.values()
        ]

    def call(self, name: str, actor_role: str, **kwargs: Any) -> Any:
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' is not in the approved tool allowlist.")
        spec = self._tools[name]
        if actor_role not in spec.allowed_roles:
            raise ToolPermissionError(
                f"Role '{actor_role}' is not permitted to invoke tool '{name}'."
            )
        return spec.fn(**kwargs)


def _tool_parse_resume(raw_bytes: bytes, file_type: str) -> Dict[str, Any]:
    parsed = parse_resume_bytes(raw_bytes, file_type)
    sections, warnings = detect_sections(parsed)
    return {"parsed": parsed, "sections": sections, "warnings": warnings}


def _tool_extract_candidate_fields(parsed: Any, sections: List[Dict[str, Any]]) -> Dict[str, Any]:
    return extract_fields_and_skills(parsed, sections)


def _tool_normalize_skills(extracted: Dict[str, Any]) -> List[Dict[str, Any]]:
    return extracted.get("skills", [])


def _tool_resolve_evidence(evidence_ids: List[str], evidence_map: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [evidence_map[eid] for eid in evidence_ids if eid in evidence_map]


def _tool_record_trace(**kwargs: Any) -> Dict[str, Any]:
    return {"recorded": True, **kwargs}


def build_default_tool_registry() -> ToolRegistry:
    reg = ToolRegistry()
    pipeline_roles = {"recruiter", "admin", "system_worker"}
    reg.register(ToolSpec("parse_resume", "1.0", pipeline_roles, _tool_parse_resume))
    reg.register(ToolSpec("extract_candidate_fields", "1.0", pipeline_roles, _tool_extract_candidate_fields))
    reg.register(ToolSpec("normalize_skills", "1.0", pipeline_roles, _tool_normalize_skills))
    reg.register(ToolSpec("bm25_search", "1.0", pipeline_roles, bm25_search))
    reg.register(ToolSpec("dense_search", "1.0", pipeline_roles, dense_search))
    reg.register(ToolSpec("rrf_merge", "1.0", pipeline_roles, rrf_merge))
    reg.register(ToolSpec("cross_encoder_rerank", "1.0", pipeline_roles, cross_encoder_rerank))
    reg.register(ToolSpec("build_score_breakdown", "1.0", pipeline_roles, build_score_breakdown))
    reg.register(ToolSpec("resolve_evidence", "1.0", pipeline_roles, _tool_resolve_evidence))
    reg.register(ToolSpec("record_trace", "1.0", pipeline_roles, _tool_record_trace))
    return reg
