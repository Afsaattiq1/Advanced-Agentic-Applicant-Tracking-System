from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from backend.app.core.security import redact_pii
from backend.app.models.entities import AuditLog


def _sanitize_meta(meta: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not meta:
        return {}
    cleaned: Dict[str, Any] = {}
    for k, v in meta.items():
        lk = k.lower()
        if any(secret in lk for secret in ("password", "token", "secret", "raw_text", "resume_text")):
            cleaned[k] = "[REDACTED]"
        elif isinstance(v, str):
            cleaned[k] = redact_pii(v[:300])
        else:
            cleaned[k] = v
    return cleaned


def record_audit(
    db: Session,
    actor_id: Optional[str],
    action: str,
    target_type: str,
    target_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        metadata_json=_sanitize_meta(metadata),
    )
    db.add(entry)
    db.flush()
    return entry
