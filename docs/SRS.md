# Software Requirements Specification (SRS) Summary

- **FR-01 – FR-02:** Argon2 + JWT access/refresh auth, least-privilege RBAC (`recruiter`, `approver`, `admin`, `evaluator`, `operator`), object-level ownership checks.
- **FR-03 – FR-05:** Job CRUD, text/file JD ingestion, `JobAnalyzerAgent` extracting must-have vs preferred criteria with source snippets, human recruiter confirmation gate.
- **FR-06 – FR-11:** Magic-byte validated PDF/DOCX upload, PyMuPDF + python-docx + Tesseract OCR fallback, section detection, character-offset provenance spans, ESCO/custom skill normalization.
- **FR-12 – FR-17:** BM25 sparse search, `bge-m3` dense search, RRF fusion, bounded `bge-reranker-v2-m3` reranking, decomposed 0–100 score (`weights-v1`), evidence resolution gate.
- **FR-18 – FR-20:** 6-agent explicit state machine with checkpoints, retry caps, sanitized traces; `GET /api/v1/models` registry + model cards; authenticated human Approval Center; append-only audit logs, retention policy, and verified end-to-end erasure.
- **NFR-01 – NFR-10:** Security, PII minimization, async `202 Accepted` ranking runs, reproducibility metadata, offline operation, auditability, erasure, WCAG AA accessibility, reliability, and observability.
