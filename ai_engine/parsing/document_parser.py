import io
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ParsedPage:
    page: int
    text: str
    extraction_method: str  # "text" | "ocr"
    confidence: float
    blocks: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class ParsedDocument:
    file_type: str  # "pdf" | "docx" | "scanned_pdf"
    parser_version: str
    ocr_used: bool
    pages: List[ParsedPage]
    full_text: str
    parse_confidence: float
    warnings: List[str] = field(default_factory=list)


def _is_clean_text_line(s: str) -> bool:
    if not s or len(s) < 2:
        return False
    if s in ("Adobe", "Identity", "Adobe-Identity"):
        return False
    printable = sum(1 for ch in s if 32 <= ord(ch) <= 126)
    alpha = sum(1 for ch in s if ch.isalpha())
    if printable / len(s) < 0.85 or alpha == 0:
        return False
    # Reject high-symbol binary noise
    symbols = sum(1 for ch in s if not ch.isalnum() and ch not in " .,;:-_/()+@#&*'\"!?%[]")
    if symbols / len(s) > 0.25:
        return False
    return True


def _extract_pdf_operators(chunk_bytes: bytes) -> List[str]:
    text = chunk_bytes.decode("latin-1", errors="ignore")
    out: List[str] = []
    # Extract TJ arrays: [(abc) -10 (def)] TJ
    for tj_arr in re.findall(r"\[(.*?)\]\s*TJ", text, flags=re.DOTALL):
        parts = re.findall(r"\(([^()]*)\)", tj_arr)
        joined = "".join(parts)
        joined = joined.replace("\\(", "(").replace("\\)", ")").replace("\\n", " ").replace("\\r", " ").strip()
        if _is_clean_text_line(joined):
            out.append(joined)
    # Extract Tj strings: (abc) Tj
    for s in re.findall(r"\(([^()]{1,400})\)\s*Tj", text):
        cleaned = s.replace("\\(", "(").replace("\\)", ")").replace("\\n", " ").replace("\\r", " ").strip()
        if _is_clean_text_line(cleaned):
            out.append(cleaned)
    return out


def _fallback_pdf_text_extract(raw_bytes: bytes) -> List[str]:
    """
    Pure-Python PDF text extractor when PyMuPDF is unavailable.
    Decompresses FlateDecode content streams with zlib and extracts Tj/TJ text operators,
    filtering out binary/font/CMap streams.
    """
    import zlib

    lines: List[str] = []
    # 1. Inspect uncompressed Tj/TJ operators
    lines.extend(_extract_pdf_operators(raw_bytes))

    # 2. Decompress FlateDecode streams using built-in zlib
    for m in re.finditer(rb"stream[\r\n]+(.*?)[\r\n]*endstream", raw_bytes, flags=re.DOTALL):
        stream_data = m.group(1)
        for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
            try:
                decompressed = zlib.decompress(stream_data, wbits)
                lines.extend(_extract_pdf_operators(decompressed))
                break
            except Exception:
                continue

    # Deduplicate consecutive identical lines while preserving order
    deduped: List[str] = []
    for ln in lines:
        if not deduped or deduped[-1] != ln:
            deduped.append(ln)

    if not deduped:
        return []
    return ["\n".join(deduped)]


def parse_pdf_bytes(raw_bytes: bytes, min_chars_per_page: int = 40) -> ParsedDocument:
    """
    Extract text per page with PyMuPDF + bounding boxes.
    Invokes Tesseract OCR fallback only when text extraction is absent or below quality threshold.
    """
    warnings: List[str] = []
    pages: List[ParsedPage] = []
    ocr_used = False

    try:
        import fitz  # PyMuPDF

        doc = fitz.open(stream=raw_bytes, filetype="pdf")
        for idx, page in enumerate(doc, start=1):
            text = (page.get_text("text") or "").strip()
            blocks_out: List[Dict[str, Any]] = []
            try:
                for b in page.get_text("blocks"):
                    if len(b) >= 5 and isinstance(b[4], str) and b[4].strip():
                        blocks_out.append(
                            {
                                "bbox": [round(float(b[0]), 1), round(float(b[1]), 1), round(float(b[2]), 1), round(float(b[3]), 1)],
                                "text": b[4].strip(),
                            }
                        )
            except Exception:
                pass

            if len(text) >= min_chars_per_page:
                pages.append(
                    ParsedPage(
                        page=idx,
                        text=text,
                        extraction_method="text",
                        confidence=0.96,
                        blocks=blocks_out,
                    )
                )
            else:
                # Invoke OCR fallback
                ocr_used = True
                ocr_text, ocr_conf = _run_ocr_on_pdf_page(page)
                if not ocr_text:
                    warnings.append(f"page_{idx}_low_text_ocr_unavailable")
                    ocr_text = text or "[SCANNED_PAGE_REQUIRES_OCR_REVIEW]"
                    ocr_conf = 0.25
                elif ocr_conf < 0.7:
                    warnings.append("low_ocr_confidence")
                pages.append(
                    ParsedPage(
                        page=idx,
                        text=ocr_text,
                        extraction_method="ocr",
                        confidence=round(ocr_conf, 3),
                        blocks=blocks_out,
                    )
                )
    except ImportError:
        # Try pure-Python pypdf first (handles ToUnicode CMaps, FlateDecode, multi-page)
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(raw_bytes))
            for idx, page in enumerate(reader.pages, start=1):
                raw_txt = (page.extract_text() or "").strip()
                clean_lines = [ln.strip() for ln in raw_txt.splitlines() if _is_clean_text_line(ln.strip())]
                deduped = []
                for ln in clean_lines:
                    if not deduped or deduped[-1] != ln:
                        deduped.append(ln)
                txt = "\n".join(deduped).strip()
                if len(txt) >= min_chars_per_page:
                    pages.append(
                        ParsedPage(
                            page=idx,
                            text=txt,
                            extraction_method="text",
                            confidence=0.94,
                        )
                    )
                else:
                    ocr_used = True
                    warnings.append("low_ocr_confidence")
                    warnings.append("scanned_pdf_requires_ocr_engine")
                    pages.append(
                        ParsedPage(
                            page=idx,
                            text=txt or "[SCANNED_PDF_NO_TEXT_LAYER]",
                            extraction_method="ocr",
                            confidence=0.30,
                        )
                    )
        except Exception:
            extracted_pages = _fallback_pdf_text_extract(raw_bytes)
            if extracted_pages:
                for idx, txt in enumerate(extracted_pages, start=1):
                    pages.append(
                        ParsedPage(
                            page=idx,
                            text=txt,
                            extraction_method="text",
                            confidence=0.88,
                        )
                    )
            else:
                ocr_used = True
                warnings.append("low_ocr_confidence")
                warnings.append("scanned_pdf_requires_ocr_engine")
                pages.append(
                    ParsedPage(
                        page=1,
                        text="[SCANNED_PDF_NO_TEXT_LAYER]",
                        extraction_method="ocr",
                        confidence=0.30,
                    )
                )

    if not pages:
        warnings.append("empty_pdf_pages")
        pages.append(
            ParsedPage(page=1, text="", extraction_method="text", confidence=0.0)
        )

    full_text = "\n\n".join(p.text for p in pages if p.text).strip()
    avg_conf = sum(p.confidence for p in pages) / max(len(pages), 1)
    file_type = "scanned_pdf" if ocr_used else "pdf"

    return ParsedDocument(
        file_type=file_type,
        parser_version="parser-v1.0",
        ocr_used=ocr_used,
        pages=pages,
        full_text=full_text,
        parse_confidence=round(avg_conf, 3),
        warnings=sorted(set(warnings)),
    )


def _run_ocr_on_pdf_page(page: Any) -> tuple[str, float]:
    """Render page to image and run Tesseract OCR if available."""
    try:
        import pytesseract
        from PIL import Image

        pix = page.get_pixmap(dpi=200)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        words = []
        confs = []
        for txt, conf in zip(data.get("text", []), data.get("conf", [])):
            if txt and txt.strip():
                words.append(txt.strip())
                try:
                    c = float(conf)
                    if c >= 0:
                        confs.append(c / 100.0)
                except (TypeError, ValueError):
                    pass
        joined = " ".join(words).strip()
        avg_c = sum(confs) / len(confs) if confs else 0.5
        return joined, avg_c
    except Exception:
        return "", 0.0


def parse_docx_bytes(raw_bytes: bytes) -> ParsedDocument:
    """Extract paragraphs and tables from DOCX preserving heading/section cues."""
    from docx import Document

    doc = Document(io.BytesIO(raw_bytes))
    lines: List[str] = []
    warnings: List[str] = []

    for para in doc.paragraphs:
        txt = para.text.strip()
        if txt:
            lines.append(txt)

    for table in doc.tables:
        for row in table.rows:
            row_vals = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_vals:
                lines.append(" | ".join(row_vals))

    full_text = "\n".join(lines).strip()
    if not full_text:
        warnings.append("empty_docx_content")

    conf = 0.96 if full_text else 0.1
    return ParsedDocument(
        file_type="docx",
        parser_version="parser-v1.0",
        ocr_used=False,
        pages=[
            ParsedPage(
                page=1,
                text=full_text,
                extraction_method="text",
                confidence=conf,
            )
        ],
        full_text=full_text,
        parse_confidence=conf,
        warnings=warnings,
    )


def parse_resume_bytes(raw_bytes: bytes, file_type: str) -> ParsedDocument:
    if file_type == "docx":
        return parse_docx_bytes(raw_bytes)
    return parse_pdf_bytes(raw_bytes)
