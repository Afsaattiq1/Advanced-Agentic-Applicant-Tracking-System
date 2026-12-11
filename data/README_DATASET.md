# Dataset Inventory & Provenance

- **Job Descriptions (`data/sample_jobs/it_jobs_15.json`):** 15 IT job descriptions across 6 categories (`Software Development`: 3, `Network Engineering`: 3, `Cybersecurity`: 3, `Data Analytics`: 3, `Data Science`: 2, `UI/UX Design`: 1) extracted from `IT Job Description Role Classification Dataset`.
- **Resumes (`data/sample_resumes/`):**
  - `docx/`: **96** deduplicated, magic-byte validated (`PK\x03\x04`) `.docx` resumes (`resume_docx_001.docx` … `resume_docx_096.docx`).
  - `pdf/`: **136** deduplicated, magic-byte validated (`%PDF-`) `.pdf` resumes (`resume_pdf_001.pdf` … `resume_pdf_136.pdf`).
  - `images_for_ocr/`: **40** image resumes (`.jpg`, `.png`, `.jfif`) preserved separately for conversion to scanned PDFs for OCR testing.
- **Total Upload-Ready Resumes (PDF + DOCX):** **232** unique resumes (plus 40 image resumes).
- **Preprocessing & Privacy:** Duplicate files removed via SHA-256 checksum; invalid/renamed `.doc` files excluded; filenames anonymized (`resume_<type>_<idx>`). Do not expose any real contact PII in public repositories or logs.
