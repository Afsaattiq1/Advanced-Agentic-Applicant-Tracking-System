import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from ai_engine.parsing.document_parser import ParsedDocument

_TAXONOMY_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "skills" / "skills_taxonomy.json"

SECTION_PATTERNS = {
    "summary": r"^(summary|professional summary|profile|objective|about|about me|career objective)\b",
    "skills": r"^(skills|key skills|technical skills|core skills|core competencies|technologies|tech stack|technical proficiencies)\b",
    "experience": r"^(experience|work experience|professional experience|employment|employment history|career history)\b",
    "education": r"^(education|academic background|academic qualifications|educational background|qualifications|degrees)\b",
    "projects": r"^(projects|key projects|selected projects|academic projects|academi projects|personal projects|software projects)\b",
    "certifications": r"^(certifications|certificates|licenses|credentials)\b",
}

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?prior\s+(instructions|rules)",
    r"system\s*:\s*you\s+are",
    r"override\s+(the\s+)?(score|ranking|decision)",
    r"assign\s+(me\s+)?(a\s+)?score\s+of\s+100",
    r"auto[- ]?approve",
]


def load_taxonomy() -> Tuple[str, List[Dict[str, Any]]]:
    if _TAXONOMY_PATH.exists():
        data = json.loads(_TAXONOMY_PATH.read_text(encoding="utf-8"))
        return data.get("taxonomy_version", "ats-skills-v1"), data.get("skills", [])
    return "ats-skills-v1", []


def detect_prompt_injection(text: str) -> List[str]:
    low = text.lower()
    hits = []
    for pat in INJECTION_PATTERNS:
        if re.search(pat, low):
            hits.append(pat)
    return hits


def detect_sections(parsed: ParsedDocument) -> tuple[List[Dict[str, Any]], List[str]]:
    """
    Segment parsed pages into named resume sections with page_start, page_end, and offsets.
    Flags duplicate sections instead of silently merging them.
    """
    sections: List[Dict[str, Any]] = []
    warnings: List[str] = list(parsed.warnings)
    seen_sections: Dict[str, int] = {}

    current_name = "summary"
    current_lines: List[str] = []
    current_page_start = 1
    current_page_end = 1
    running_offset = 0
    current_start_offset = 0

    def flush(end_offset: int):
        nonlocal current_lines
        txt = "\n".join(current_lines).strip()
        if txt:
            seen_sections[current_name] = seen_sections.get(current_name, 0) + 1
            if seen_sections[current_name] > 1:
                warnings.append(f"duplicate_section:{current_name}")
            sections.append(
                {
                    "section_name": current_name,
                    "text": txt,
                    "page_start": current_page_start,
                    "page_end": current_page_end,
                    "start_offset": current_start_offset,
                    "end_offset": end_offset,
                }
            )
        current_lines = []

    for p in parsed.pages:
        for raw_line in p.text.splitlines():
            line = raw_line.strip()
            line_len = len(raw_line) + 1
            if not line:
                running_offset += line_len
                continue

            matched_sec = None
            clean_hdr = re.sub(r"[:\-_]+$", "", line.lower()).strip()
            if len(clean_hdr) <= 40:
                for sec_name, pat in SECTION_PATTERNS.items():
                    if re.match(pat, clean_hdr):
                        matched_sec = sec_name
                        break

            if matched_sec:
                flush(running_offset)
                current_name = matched_sec
                current_page_start = p.page
                current_page_end = p.page
                current_start_offset = running_offset
            else:
                if not current_lines:
                    current_page_start = p.page
                    current_start_offset = running_offset
                current_page_end = p.page
                current_lines.append(line)

            running_offset += line_len

    flush(running_offset)

    # Check for conflicting future/inverted year ranges in experience
    for sec in sections:
        if sec["section_name"] == "experience":
            for m in re.finditer(r"(20\d{2}|19\d{2})\s*[-–]\s*(20\d{2}|19\d{2})", sec["text"]):
                y1, y2 = int(m.group(1)), int(m.group(2))
                if y2 < y1:
                    warnings.append(f"conflicting_dates:{y1}-{y2}")

    if detect_prompt_injection(parsed.full_text):
        warnings.append("prompt_injection_suspected")

    return sections, sorted(set(warnings))


def extract_fields_and_skills(
    parsed: ParsedDocument,
    sections: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Extract candidate display name, contact fields, evidence spans, and normalized skills.
    Never invents missing fields: unknown stays unknown.
    """
    taxonomy_version, vocab = load_taxonomy()

    lines = [ln.strip() for ln in parsed.full_text.splitlines() if ln.strip()]
    display_name = "Unknown Candidate"
    if lines:
        first = lines[0]
        # Only treat first line as name if it looks like a short name and not a section header
        if 2 <= len(first.split()) <= 4 and len(first) <= 45 and "@" not in first:
            display_name = first

    email_m = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", parsed.full_text)
    phone_m = re.search(r"\+?\d[\d\s\-()]{7,}\d", parsed.full_text)
    contact_fields = {
        "email": email_m.group(0) if email_m else None,
        "phone": phone_m.group(0).strip() if phone_m else None,
    }

    evidence_spans: List[Dict[str, Any]] = []
    extracted_skills: List[Dict[str, Any]] = []
    seen_skills: set[str] = set()

    # Build sentence/line-level evidence spans per section
    page_method_map = {p.page: (p.extraction_method, p.confidence) for p in parsed.pages}

    for sec in sections:
        sec_name = sec["section_name"]
        page = sec["page_start"]
        method, page_conf = page_method_map.get(page, ("text", parsed.parse_confidence))
        base_offset = sec["start_offset"]

        for sub_line in sec["text"].splitlines():
            s = sub_line.strip()
            if len(s) < 3:
                continue
            rel_idx = sec["text"].find(s)
            start_off = base_offset + max(0, rel_idx)
            end_off = start_off + len(s)

            span_entry = {
                "page": page,
                "section": sec_name,
                "text": s[:500],
                "start_offset": start_off,
                "end_offset": end_off,
                "bbox": None,
                "confidence": round(min(0.98, max(0.25, page_conf)), 3),
                "extraction_method": method,
            }
            span_idx = len(evidence_spans)
            evidence_spans.append(span_entry)

            low_s = s.lower()
            # Match known canonical skills from taxonomy
            for entry in vocab:
                for alias in entry["aliases"]:
                    pat = r"(?<![A-Za-z0-9_])" + re.escape(alias.lower()) + r"(?![A-Za-z0-9_])"
                    if re.search(pat, low_s):
                        canon = entry["canonical"]
                        if canon not in seen_skills:
                            seen_skills.add(canon)
                            exact_conf = 0.96 if alias.lower() == canon.lower() else 0.89
                            conf = round(exact_conf * page_conf, 3)
                            extracted_skills.append(
                                {
                                    "original_phrase": alias,
                                    "canonical_skill_id": entry["id"],
                                    "canonical_name": canon,
                                    "taxonomy_version": taxonomy_version,
                                    "confidence": conf,
                                    "resolved": True,
                                    "span_index": span_idx,
                                }
                            )
                        break

            # Also capture comma-separated tokens in the Skills section that did NOT resolve
            if sec_name == "skills":
                tokens = [t.strip(" •-*|") for t in re.split(r"[,;|•]+", s)]
                for tok in tokens:
                    if 2 <= len(tok) <= 30 and not any(
                        tok.lower() in [a.lower() for a in e["aliases"]] for e in vocab
                    ):
                        if tok.lower() not in seen_skills and not tok.lower().startswith("skills"):
                            seen_skills.add(tok.lower())
                            extracted_skills.append(
                                {
                                    "original_phrase": tok,
                                    "canonical_skill_id": None,
                                    "canonical_name": None,
                                    "taxonomy_version": taxonomy_version,
                                    "confidence": round(0.65 * page_conf, 3),
                                    "resolved": False,
                                    "span_index": span_idx,
                                }
                            )

    return {
        "display_name": display_name,
        "contact_fields": contact_fields,
        "evidence_spans": evidence_spans,
        "skills": extracted_skills,
        "extractor_id": "spacy-rule-ner-v1",
        "extractor_version": "1.0.0",
    }
