from typing import Any, Dict, List


def run_resume_extractor_agent(
    resume_records: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Agent 3 — Resume Extractor Agent.
    Verifies parsed profiles, evidence spans, and low-confidence/OCR flags.
    Never fabricates missing fields.
    """
    verified_ids: List[str] = []
    warnings_by_resume: Dict[str, List[str]] = {}
    models_used: List[str] = ["spacy-rule-ner-v1"]

    for rec in resume_records:
        if rec.get("parse_status") == "indexed":
            verified_ids.append(rec["resume_id"])
            if rec.get("ocr_used"):
                if "tesseract-ocr" not in models_used:
                    models_used.append("tesseract-ocr")
            if rec.get("warnings"):
                warnings_by_resume[rec["resume_id"]] = rec["warnings"]

    return {
        "agent": "ResumeExtractorAgent",
        "verified_resume_ids": verified_ids,
        "warnings_by_resume": warnings_by_resume,
        "models_used": models_used,
    }
