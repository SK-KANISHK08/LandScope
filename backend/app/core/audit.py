import json
from typing import Optional, Any
from sqlalchemy.orm import Session
from app.models.user_models import AuditLog

def log_audit(
    db: Session,
    user_id: Optional[int],
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    details: Optional[Any] = None,
):
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=json.dumps(details) if isinstance(details, (dict, list)) else str(details or ""),
    )
    db.add(entry)
    db.commit()