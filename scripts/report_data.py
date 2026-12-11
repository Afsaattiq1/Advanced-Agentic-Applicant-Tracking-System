from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "report_assets"
LGU_LOGO = ASSETS / "lgu_logo.png"

UNIVERSITY_INFO = {
    "university": "Lahore Garrison University",
    "department": "Department of Computer Science",
    "project_title": "Indigo ATS – Advanced Agent Requirement",
    "subtitle": "AI-Powered Recruitment and Applicant Tracking System",
    "course": "Web Development",
    "submitted_to": "Sir Asar Haseeb-ur-Rehman",
    "submission_date": "10 December 2026",
    "members": [
        ("1", "Ayesha Amir", "FA-23/BSCS/670"),
        ("2", "Afsa Attiq", "FA-23/BSCS/693"),
        ("3", "M Hassan", "FA-23/BSCS/340"),
        ("4", "M Umer Shahzad", "FA-23/BSCS/297"),
        ("5", "Hassaan", "FA-23/BSCS/677"),
    ],
}

ABBREVIATIONS = [
    ("ATS", "Applicant Tracking System"),
    ("API", "Application Programming Interface"),
    ("BM25", "Best Matching 25 (Okapi Sparse Retrieval)"),
    ("BOLA", "Broken Object-Level Authorization"),
    ("CI", "Confidence Interval"),
    ("CRUD", "Create, Read, Update, Delete"),
    ("DOCX", "Office Open XML Document Format"),
    ("ERD", "Entity Relationship Diagram"),
    ("ESCO", "European Skills, Competences, Qualifications and Occupations"),
    ("FR", "Functional Requirement"),
    ("IR", "Information Retrieval"),
    ("JD", "Job Description"),
    ("JWT", "JSON Web Token"),
    ("MRR", "Mean Reciprocal Rank"),
    ("nDCG@10", "Normalized Discounted Cumulative Gain at Rank 10"),
    ("NER", "Named Entity Recognition"),
    ("NFR", "Non-Functional Requirement"),
    ("NLP", "Natural Language Processing"),
    ("OCR", "Optical Character Recognition"),
    ("ORM", "Object-Relational Mapping"),
    ("PDF", "Portable Document Format"),
    ("PII", "Personally Identifiable Information"),
    ("RBAC", "Role-Based Access Control"),
    ("RRF", "Reciprocal Rank Fusion"),
    ("SRS", "Software Requirements Specification"),
    ("UI/UX", "User Interface / User Experience"),
]


def read_snippet(rel_path: str, start_line: int, end_line: int) -> str:
    p = ROOT / rel_path
    if not p.exists():
        return f"# [Not Found in Provided Source Code: {rel_path}]"
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    slice_lines = lines[max(0, start_line - 1) : min(len(lines), end_line)]
    return "\n".join(slice_lines)
