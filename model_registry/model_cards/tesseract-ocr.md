# Model Card: tesseract-ocr

- **Model ID:** `tesseract-ocr`
- **Model Key:** `tesseract-ocr/tesseract`
- **Task:** Optical Character Recognition (`ocr`)
- **Version / Revision:** `5.x`
- **Licence:** `Apache-2.0`
- **Owner:** Ingestion & NLP Team
- **Cost:** Local CPU ($0)
- **Latency:** Depends on page DPI and scan count (p95 ~380ms/page)
- **Fallback:** `pymupdf-image-flag`

## Intended Use
OCR fallback for scanned PDF resumes when digital text extraction is absent or below quality threshold, preserving page references and OCR confidence.

## Prohibited / Unsupported Use
Silent replacement of digital text or unflagged low-confidence claims.

## Known Limits
Degrades on skewed scans, low DPI (<150), or decorative fonts; low-confidence outputs are flagged for manual review.
