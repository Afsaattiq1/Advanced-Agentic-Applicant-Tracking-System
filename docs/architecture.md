# System Architecture

Modular monolith under `/api/v1`:
1. **React Frontend (`frontend/`)**: 19 screens + Explanation Drawer + Resume Source Viewer.
2. **FastAPI Application (`backend/app/`)**: Auth/RBAC, Jobs, Resumes, Candidates, Async Rankings, Approvals, Model Registry, Audit & Privacy, Evaluation.
3. **Agent Orchestrator (`agents/`)**: Typed `WorkflowState`, `ALLOWED_TRANSITIONS` graph, `ToolRegistry`, `RunCheckpoint` & `AgentTrace` persistence.
4. **AI Engine (`ai_engine/`)**: Ingestion validator, PDF/DOCX/OCR parser, NLP/skill normalizer, BM25, dense embeddings, RRF, cross-encoder reranker, deterministic scorer, and offline evaluation metrics.
5. **Model Registry (`model_registry/`)**: Database-synced registry + markdown model cards in `model_registry/model_cards/`.
