import hashlib
from pathlib import Path
from typing import Tuple

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"  # DOCX is a ZIP container


def validate_upload_bytes(
    data: bytes,
    filename: str,
    max_mb: int = 10,
) -> Tuple[str, str]:
    """
    Validate file size, extension, and magic-byte signature.
    Returns (detected_type, sha256_hex).
    Raises ValueError on invalid input.
    """
    if not data:
        raise ValueError("Uploaded file is empty.")
    max_bytes = max_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise ValueError(f"File exceeds maximum size limit of {max_mb} MB.")

    ext = Path(filename or "").suffix.lower()
    if ext == ".pdf":
        if not data.startswith(PDF_MAGIC):
            raise ValueError("Invalid PDF signature: file header does not match %PDF-.")
        detected = "pdf"
    elif ext == ".docx":
        if not data.startswith(ZIP_MAGIC):
            raise ValueError("Invalid DOCX signature: file header does not match ZIP/OOXML.")
        detected = "docx"
    else:
        raise ValueError("Unsupported file type. Only PDF and DOCX resumes are accepted.")

    checksum = hashlib.sha256(data).hexdigest()
    return detected, checksum


def safe_storage_path(storage_root: Path, checksum: str, ext: str) -> Path:
    """Store files outside web root using content-hash naming to prevent path traversal."""
    storage_root.mkdir(parents=True, exist_ok=True)
    clean_ext = ".pdf" if ext == "pdf" else ".docx"
    return storage_root / f"{checksum}{clean_ext}"
