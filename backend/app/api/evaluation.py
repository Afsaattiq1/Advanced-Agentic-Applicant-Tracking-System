import json
from pathlib import Path

from fastapi import APIRouter, Depends

from backend.app.core.security import require_roles

router = APIRouter(tags=["evaluation"])

_EVAL_OUTPUT_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent / "data" / "qrels" / "eval_summary.json"
)


@router.get("/evaluation/summary")
def get_evaluation_summary(
    _: dict = Depends(require_roles("recruiter", "approver", "admin", "evaluator")),
):
    if not _EVAL_OUTPUT_PATH.exists():
        return {"has_results": False, "summary": None}
    data = json.loads(_EVAL_OUTPUT_PATH.read_text(encoding="utf-8"))
    return {"has_results": True, "summary": data}
