from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from ai_engine.nlp.extractor import detect_sections, extract_fields_and_skills
from ai_engine.parsing.document_parser import parse_resume_bytes
from ai_engine.retrieval.embeddings import INDEX_VERSION, chunk_text, embed_texts
from backend.app.models.entities import (
    Candidate,
    CandidateSkill,
    Embedding,
    EvidenceSpan,
    Resume,
    ResumeSection,
)


def process_resume_pipeline(db: Session, resume: Resume, file_path: Path) -> Resume:
    """
    Execute full ingestion pipeline:
    1. Text extraction / OCR fallback
    2. Section detection + warnings
    3. Field & skill extraction + ESCO normalization + provenance spans
    4. Chunking & dense embedding indexing (only after parse/normalize succeeds)
    """
    try:
        raw_bytes = file_path.read_bytes()
        resume.parse_status = "extracting"
        db.flush()

        parsed = parse_resume_bytes(raw_bytes, resume.file_type)
        resume.file_type = parsed.file_type
        resume.parser_version = parsed.parser_version
        resume.ocr_used = parsed.ocr_used
        resume.parse_confidence = parsed.parse_confidence
        resume.page_count = len(parsed.pages)
        resume.raw_text = parsed.full_text

        resume.parse_status = "parsing"
        db.flush()

        sections, warnings = detect_sections(parsed)
        resume.warnings = warnings

        # Clear previous derived records on retry
        db.query(ResumeSection).filter(ResumeSection.resume_id == resume.id).delete()
        db.query(EvidenceSpan).filter(EvidenceSpan.resume_id == resume.id).delete()
        db.query(Embedding).filter(Embedding.resume_id == resume.id).delete()

        for sec in sections:
            db.add(
                ResumeSection(
                    resume_id=resume.id,
                    section_name=sec["section_name"],
                    text=sec["text"],
                    page_start=sec["page_start"],
                    page_end=sec["page_end"],
                    offsets={"start": sec["start_offset"], "end": sec["end_offset"]},
                )
            )

        resume.parse_status = "normalizing"
        db.flush()

        extracted = extract_fields_and_skills(parsed, sections)
        candidate = db.query(Candidate).filter(Candidate.id == resume.candidate_id).first()
        if candidate:
            if extracted["display_name"] != "Unknown Candidate":
                candidate.display_name = extracted["display_name"]
            candidate.contact_fields = extracted["contact_fields"]
            db.query(CandidateSkill).filter(CandidateSkill.candidate_id == candidate.id).delete()

        span_ids: list[str] = []
        for sp in extracted["evidence_spans"]:
            ev = EvidenceSpan(
                resume_id=resume.id,
                page=sp["page"],
                section=sp["section"],
                text=sp["text"],
                start_offset=sp["start_offset"],
                end_offset=sp["end_offset"],
                bbox=sp["bbox"],
                confidence=sp["confidence"],
                extraction_method=sp["extraction_method"],
            )
            db.add(ev)
            db.flush()
            span_ids.append(ev.id)

        if candidate:
            for sk in extracted["skills"]:
                ev_id = span_ids[sk["span_index"]] if sk["span_index"] < len(span_ids) else None
                db.add(
                    CandidateSkill(
                        candidate_id=candidate.id,
                        original_phrase=sk["original_phrase"],
                        canonical_skill_id=sk["canonical_skill_id"],
                        canonical_name=sk["canonical_name"],
                        taxonomy_version=sk["taxonomy_version"],
                        confidence=sk["confidence"],
                        resolved=sk["resolved"],
                        evidence_id=ev_id,
                    )
                )

        # Index chunks only after parse/normalize succeeds
        chunks = chunk_text(parsed.full_text)
        if chunks:
            vectors, model_id = embed_texts(chunks)
            for idx, (chunk_str, vec) in enumerate(zip(chunks, vectors)):
                db.add(
                    Embedding(
                        resume_id=resume.id,
                        chunk_id=f"{resume.id}_chunk_{idx}",
                        chunk_text=chunk_str,
                        model_id=model_id,
                        vector=vec,
                        index_version=INDEX_VERSION,
                    )
                )

        resume.parse_status = "indexed"
        db.commit()
        db.refresh(resume)
        return resume
    except Exception as exc:
        resume.parse_status = "failed"
        resume.warnings = list(set((resume.warnings or []) + [f"parse_error:{type(exc).__name__}"]))
        db.commit()
        return resume
