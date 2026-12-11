import hashlib
import json
from typing import Any, Optional

from sqlalchemy.orm import Session

from backend.app.models.entities import IdempotencyKey


def get_idempotent_response(
    db: Session,
    key: Optional[str],
    user_id: str,
    endpoint: str,
) -> Optional[IdempotencyKey]:
    if not key:
        return None
    return (
        db.query(IdempotencyKey)
        .filter(
            IdempotencyKey.key == key,
            IdempotencyKey.user_id == user_id,
            IdempotencyKey.endpoint == endpoint,
        )
        .first()
    )


def save_idempotent_response(
    db: Session,
    key: Optional[str],
    user_id: str,
    endpoint: str,
    response_body: Any,
    status_code: int = 200,
) -> None:
    if not key:
        return
    serialized = json.dumps(response_body, sort_keys=True, default=str)
    resp_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    existing = get_idempotent_response(db, key, user_id, endpoint)
    if existing:
        return
    record = IdempotencyKey(
        key=key,
        user_id=user_id,
        endpoint=endpoint,
        response_hash=resp_hash,
        response_body=json.loads(serialized),
        status_code=status_code,
    )
    db.add(record)
    db.flush()
