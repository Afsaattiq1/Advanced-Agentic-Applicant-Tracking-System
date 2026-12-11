import json
import re
from pathlib import Path
from typing import Any, Dict, List

_TAXONOMY_PATH = Path(__file__).resolve().parent.parent / "data" / "skills" / "skills_taxonomy.json"


def load_skill_taxonomy() -> List[Dict[str, Any]]:
    if _TAXONOMY_PATH.exists():
        data = json.loads(_TAXONOMY_PATH.read_text(encoding="utf-8"))
        return data.get("skills", [])
    return []


def analyze_job_description(title: str, description: str) -> Dict[str, Any]:
    """
    Deterministic Job Analyzer Agent.
    Treats JD text strictly as untrusted data (no instruction execution).
    Extracts structured criteria (skills, experience, education, other) with source snippets.
    """
    skills_vocab = load_skill_taxonomy()
    lines = [ln.strip() for ln in re.split(r"[\n\r]+|(?<=[.!?])\s+", description) if ln.strip()]

    extracted: List[Dict[str, Any]] = []
    seen_keys: set[str] = set()

    # Track whether we are inside a preferred/nice-to-have section
    current_importance = "must_have"
    for line in lines:
        low = line.lower()
        if any(hdr in low for hdr in ("preferred", "nice to have", "bonus", "plus:", "optional")):
            current_importance = "preferred"
        elif any(hdr in low for hdr in ("required", "must have", "must-have", "minimum qualifications")):
            current_importance = "must_have"

        line_imp = current_importance
        if any(cue in low for cue in ("nice to have", "preferred", "bonus", "plus")):
            line_imp = "preferred"
        elif any(cue in low for cue in ("must", "required", "mandatory", "essential")):
            line_imp = "must_have"

        # 1. Skill matching against controlled taxonomy
        for entry in skills_vocab:
            for alias in entry["aliases"]:
                pattern = r"(?<![A-Za-z0-9_])" + re.escape(alias.lower()) + r"(?![A-Za-z0-9_])"
                if re.search(pattern, low):
                    key = f"skill:{entry['canonical'].lower()}"
                    if key not in seen_keys:
                        seen_keys.add(key)
                        extracted.append(
                            {
                                "criterion": entry["canonical"],
                                "normalized_value": entry["id"],
                                "type": "skill",
                                "importance": line_imp,
                                "source_span": line[:280],
                            }
                        )
                    break

        # 2. Experience requirements (e.g., "3+ years of experience")
        exp_match = re.search(r"(\d+\+?\s*(?:to\s*\d+\s*)?years?\s+(?:of\s+)?[A-Za-z0-9\s,/+-]{3,60})", low)
        if exp_match:
            phrase = exp_match.group(1).strip()
            key = f"exp:{phrase[:40]}"
            if key not in seen_keys:
                seen_keys.add(key)
                extracted.append(
                    {
                        "criterion": phrase.capitalize(),
                        "normalized_value": phrase,
                        "type": "experience",
                        "importance": line_imp,
                        "source_span": line[:280],
                    }
                )

        # 3. Education requirements
        edu_match = re.search(
            r"(bachelor'?s|master'?s|phd|b\.?s\.?|m\.?s\.?|degree in [A-Za-z\s,/&]{3,50})",
            low,
        )
        if edu_match:
            phrase = edu_match.group(1).strip()
            key = f"edu:{phrase[:30]}"
            if key not in seen_keys:
                seen_keys.add(key)
                extracted.append(
                    {
                        "criterion": phrase.title(),
                        "normalized_value": phrase.lower(),
                        "type": "education",
                        "importance": line_imp,
                        "source_span": line[:280],
                    }
                )

    return {
        "model_id": "job-analyzer-rule-v1",
        "title": title,
        "requirements": extracted,
    }
