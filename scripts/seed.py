import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agents.graph import execute_ranking_workflow
from agents.job_analyzer import analyze_job_description
from ai_engine.ingestion.validator import safe_storage_path, validate_upload_bytes
from backend.app.core.config import get_settings
from backend.app.core.security import hash_password
from backend.app.database.session import SessionLocal, init_db
from backend.app.models.entities import (
    Candidate,
    Job,
    JobRequirement,
    RankingRun,
    Resume,
    User,
)
from backend.app.services.resume_service import process_resume_pipeline
from model_registry.registry import sync_model_registry


def seed_jobs_for_recruiter(db, recruiter_id: str, max_jobs: int = 15) -> list[Job]:
    jobs_file = ROOT / "data" / "sample_jobs" / "it_jobs_15.json"
    if not jobs_file.exists():
        return []
    jobs_data = json.loads(jobs_file.read_text(encoding="utf-8"))[:max_jobs]
    created_jobs = []
    for jitem in jobs_data:
        job = Job(
            recruiter_id=recruiter_id,
            title=jitem["title"],
            description=jitem["description"],
            status="active",
            version=1,
            requirements_confirmed=True,
        )
        db.add(job)
        db.flush()

        analysis = analyze_job_description(job.title, job.description)
        reqs = analysis["requirements"]
        if not reqs:
            reqs = [
                {
                    "criterion": jitem.get("category", "Software Development"),
                    "normalized_value": jitem.get("category", "software"),
                    "type": "skill",
                    "importance": "must_have",
                    "source_span": jitem["description"][:200],
                }
            ]
        for req in reqs:
            db.add(
                JobRequirement(
                    job_id=job.id,
                    criterion=req["criterion"],
                    normalized_value=req.get("normalized_value"),
                    type=req["type"],
                    importance=req["importance"],
                    source_span=req.get("source_span"),
                    confirmed_by=recruiter_id,
                )
            )
        db.flush()
        created_jobs.append(job)
    return created_jobs


def seed_all(max_jobs: int = 15, max_resumes_per_type: int = 20) -> None:
    init_db()
    settings = get_settings()
    db = SessionLocal()
    try:
        sync_model_registry(db)

        demo_users = [
            ("Recruiter Account", "recruiter@ats.example", "recruiter"),
            ("Approver Account", "approver@ats.example", "approver"),
            ("Admin Account", "admin@ats.example", "admin"),
            ("Evaluator Account", "evaluator@ats.example", "evaluator"),
            ("Operator Account", "operator@ats.example", "operator"),
        ]
        user_map = {}
        for name, email, role in demo_users:
            u = db.query(User).filter(User.email == email).first()
            if not u:
                u = User(
                    name=name,
                    email=email,
                    password_hash=hash_password("Password123!"),
                    role=role,
                    status="active",
                )
                db.add(u)
                db.flush()
            user_map[role] = u

        recruiter = user_map["recruiter"]

        if db.query(Job).count() == 0:
            created_jobs = seed_jobs_for_recruiter(db, recruiter.id, max_jobs=max_jobs)
            if not created_jobs:
                raise FileNotFoundError("Dataset jobs file not found.")

            primary_job = created_jobs[0]

            # Load real resumes from data/sample_resumes/docx and data/sample_resumes/pdf
            resume_files = []
            docx_dir = ROOT / "data" / "sample_resumes" / "docx"
            pdf_dir = ROOT / "data" / "sample_resumes" / "pdf"
            if docx_dir.exists():
                resume_files.extend(sorted(docx_dir.glob("*.docx"))[:max_resumes_per_type])
            if pdf_dir.exists():
                resume_files.extend(sorted(pdf_dir.glob("*.pdf"))[:max_resumes_per_type])

            for rpath in resume_files:
                raw = rpath.read_bytes()
                try:
                    ftype, checksum = validate_upload_bytes(raw, rpath.name, max_mb=settings.MAX_UPLOAD_MB)
                except ValueError:
                    continue
                dest = safe_storage_path(settings.storage_dir, checksum, ftype)
                dest.write_bytes(raw)

                cand = Candidate(
                    display_name=rpath.stem,
                    privacy_alias=f"CAND-{checksum[:8].upper()}",
                    contact_fields=None,
                )
                db.add(cand)
                db.flush()

                res = Resume(
                    candidate_id=cand.id,
                    job_id=primary_job.id,
                    uploaded_by=recruiter.id,
                    original_filename=rpath.name,
                    file_key=dest.name,
                    file_type=ftype,
                    checksum=checksum,
                    parse_status="queued",
                )
                db.add(res)
                db.flush()
                process_resume_pipeline(db, res, dest)

            run = RankingRun(
                job_id=primary_job.id,
                requested_by=recruiter.id,
                status="queued",
                job_version=primary_job.version,
                index_version="resume-index-v1",
                config_version="ranking-config-v1",
                params_json={"top_k_retrieval": 50, "rrf_k": 60},
            )
            db.add(run)
            db.commit()
            db.refresh(primary_job)
            execute_ranking_workflow(db, run, top_k_retrieval=50, rrf_k=60)

        db.commit()
        print("Seed completed using real collected dataset.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_all()
