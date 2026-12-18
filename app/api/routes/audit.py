from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import Authenticated, DbSession
from app.models.entities import AuditEvent
from app.services.audit import verify_chain

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


@router.get("/verify")
def verify(db: DbSession, _: Authenticated):
    return verify_chain(db)


@router.get("/events")
def events(db: DbSession, _: Authenticated, limit: int = 100):
    rows = db.scalars(
        select(AuditEvent).order_by(AuditEvent.id.desc()).limit(max(1, min(limit, 500)))
    ).all()
    return [
        {
            "id": e.id,
            "event_type": e.event_type,
            "entity_type": e.entity_type,
            "entity_id": e.entity_id,
            "previous_hash": e.previous_hash,
            "event_hash": e.event_hash,
            "created_at": e.created_at,
        }
        for e in rows
    ]
